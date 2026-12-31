"""Compagnon de jeu : un morceau de l'écran du haut (une mini-carte, par exemple) recopié sur l'écran du bas.

Deux moitiés. Lancé seul, ce fichier capture l'écran du haut comme le contrôle à distance, garde la zone voulue et la
dépose en mémoire partagée. La classe Mirror, elle, vit dans l'écran du bas : si la capture plante, l'écran reste."""
from __future__ import annotations

import fcntl
import json
import mmap
import os
import signal
import subprocess
import sys
import threading
import time

import capture_stall
import top_feed

FPS = 25
SLOTS = 2
SILENT_S = 4.0
LOST_S = 15.0        # plus aucun signe du programme qui filme : il est figé
BEGIN_S = 30.0       # le temps de plus qu'on lui laisse pour démarrer
DOWNLOAD_S = 900.0   # la première fois, il peut avoir un module à télécharger
EMPTY_S = (8.0, 16.0, 32.0, 60.0)    # sans première image, il repart à neuf
MIN_PART = 0.05
SOURCE_SIZE = (1920, 1080)
MAX_SIZE = (1240, 1080)


def clean_box(raw) -> list[float]:
    """[x, y, largeur, hauteur] en fractions de l'écran, toujours à l'intérieur."""
    try:
        x, y, w, h = (float(v) for v in raw)
        if not all(-9 < v < 9 for v in (x, y, w, h)):  # écarte aussi « nan »
            raise ValueError
    except (TypeError, ValueError):
        return [0.0, 0.0, 1.0, 1.0]
    w, h = min(1.0, max(MIN_PART, w)), min(1.0, max(MIN_PART, h))
    return [round(v, 4) for v in (min(1 - w, max(0.0, x)), min(1 - h, max(0.0, y)), w, h)]


def fit(box, width: float, height: float, source=SOURCE_SIZE) -> tuple[int, int]:
    """La plus grande image de cette zone, sans la déformer, dans width × height. En nombres pairs."""
    w, h = box[2] * source[0], box[3] * source[1]
    scale = min(width / w, height / h)
    return max(2, int(w * scale) // 2 * 2), max(2, int(h * scale) // 2 * 2)


# -- la capture, dans son propre programme -----------------------------------------------------------------
def pipeline(src: dict | None, size: tuple[int, int]) -> str:
    """src : l'écran à filmer, ou None : les images que dépose le contrôle à distance (voir top_feed)."""
    read = "appsrc name=feed is-live=true format=time do-timestamp=true block=false" if src is None else \
        src.get("desc") or f"pipewiresrc path={src['path']} do-timestamp=true"  # sans « keepalive » : il garde un tampon de gamescope, qui n'en a que quatre
    return (f"{read} ! video/x-raw,format=(string){{NV12,BGRx}} ! identity name=entry ! "
            "queue max-size-buffers=1 max-size-time=0 max-size-bytes=0 leaky=downstream ! videocrop name=crop ! "
            f"videoconvert n-threads=2 ! videoscale n-threads=2 ! video/x-raw,format=BGRx,width={size[0]},height={size[1]},"
            "pixel-aspect-ratio=1/1 ! appsink name=out emit-signals=true sync=false async=false max-buffers=1 drop=true")


def margins(box, width: int, height: int) -> dict:
    left, top = int(box[0] * width) // 2 * 2, int(box[1] * height) // 2 * 2
    wide, high = max(2, int(box[2] * width) // 2 * 2), max(2, int(box[3] * height) // 2 * 2)
    return {"left": left, "top": top, "right": max(0, width - left - wide), "bottom": max(0, height - top - high)}


def capture(path: str, box, size: tuple[int, int]) -> None:
    import kvm_gamescope
    import kvm_media
    from kvm_media import GLib, Gst, GstVideo

    def tell(**message) -> None:
        print(json.dumps(message), flush=True)

    kvm_media.ensure_pipewiresrc(lambda text: tell(progress=text))
    stride = size[0] * 4
    with open(path, "r+b") as f:
        shared = mmap.mmap(f.fileno(), SLOTS * stride * size[1])
    state = {"due": 0.0, "slot": 0, "seen": 0, "wanted": list(box), "size": None, "done": None, "sent": [], "beat": 0, "pipe": None,
             "fed": None, "shape": None}
    watch, lock, reader = capture_stall.Watch(capture_stall.poker()), top_feed.Lock(), top_feed.Reader()
    loop, waker = GLib.MainLoop(), None
    tries = int(os.environ.get("OMNITHOR_MIRROR_TRIES", "0"))
    empty_at = time.monotonic() + EMPTY_S[min(tries, len(EMPTY_S) - 1)]

    def anew(why: str, more: int = 0) -> None:
        """Repartir à neuf, dans un programme tout frais, sans que l'écran du bas perde la dernière image."""
        tell(note=why)
        stop()
        lock.drop()
        os.environ["OMNITHOR_MIRROR_TRIES"] = str(more)
        os.execv(sys.executable, [sys.executable, *sys.orig_argv[1:-1], json.dumps([list(state["wanted"]), list(size)])])

    def limited(_pad, _info):
        watch.saw()
        now = time.monotonic()
        if now < state["due"] - 0.3 / FPS:
            return Gst.PadProbeReturn.DROP
        state["due"] = max(state["due"] + 1 / FPS, now)
        return Gst.PadProbeReturn.OK

    def ready(sink):
        sample = sink.emit("pull-sample")
        ok, data = sample.get_buffer().map(Gst.MapFlags.READ) if sample else (False, None)
        if not ok:
            return Gst.FlowReturn.OK
        try:
            slot = state["slot"] = (state["slot"] + 1) % SLOTS
            wanted = stride * size[1]
            shared[slot * wanted:(slot + 1) * wanted] = bytes(data.data[:wanted])
        finally:
            sample.get_buffer().unmap(data)
        state["seen"] += 1
        tell(frame=slot, box=state["sent"])
        return Gst.FlowReturn.OK

    def failed(_bus, message, pipe) -> None:
        if message.type in (Gst.MessageType.ERROR, Gst.MessageType.EOS) and pipe is state["pipe"]:
            tell(error=message.parse_error()[0].message if message.type == Gst.MessageType.ERROR else "capture arrêtée")
            loop.quit()

    def start(fed: bool) -> None:
        """fed : lire les images du contrôle à distance ; sinon, filmer soi-même."""
        stop()
        pipe = Gst.parse_launch(pipeline(None if fed else kvm_media.sources(None)["top"], size))
        pipe.use_clock(Gst.SystemClock.obtain())
        pipe.set_start_time(Gst.CLOCK_TIME_NONE)  # comme le contrôle à distance : voir kvm_media.Capture
        pipe.set_base_time(0)
        crop = pipe.get_by_name("crop")

        def measured(_pad, info):
            event = info.get_event()
            if event.type == Gst.EventType.CAPS:  # la vraie taille n'est connue qu'ici
                shape = event.parse_caps().get_structure(0)
                state["size"], state["done"] = (shape.get_value("width"), shape.get_value("height")), None
                cut()
            return Gst.PadProbeReturn.OK

        def cut() -> None:
            """La zone peut changer en route (zoom) : appliquée juste avant une image, dans le même fil que le découpage."""
            if state["size"] and state["wanted"] != state["done"]:
                state["done"] = state["wanted"]
                for side, value in margins(state["done"], *state["size"]).items():
                    crop.set_property(side, value)

        def before(_pad, _info):
            cut()
            state["sent"] = state["done"]
            return Gst.PadProbeReturn.OK
        crop.get_static_pad("sink").add_probe(Gst.PadProbeType.EVENT_DOWNSTREAM, measured)
        crop.get_static_pad("sink").add_probe(Gst.PadProbeType.BUFFER, before)
        pipe.get_by_name("entry").get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, limited)
        pipe.get_by_name("out").connect("new-sample", ready)
        pipe.get_bus().add_signal_watch()
        pipe.get_bus().connect("message", failed, pipe)
        state.update(seen=0, size=None, done=None, pipe=pipe, fed=fed, shape=None)
        tell(note="images du contrôle à distance" if fed else "filme l'écran du haut")
        if pipe.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            raise RuntimeError("capture refusée")
        if not fed:
            GLib.timeout_add(300, wake, pipe)

    def stop() -> None:
        pipe, state["pipe"] = state["pipe"], None
        if pipe:
            pipe.set_state(Gst.State.NULL)
            pipe.get_bus().remove_signal_watch()

    def turn() -> bool:
        """Un seul programme filme : dès que le contrôle à distance le demande, on lâche gamescope et on lit ses images."""
        if state["fed"] is False and not state["pipe"] and not top_feed.claimed():
            return True  # le rendez-vous de capture_stall : personne ne reprend avant les autres
        try:
            if state["fed"] is False:
                if top_feed.claimed():
                    stop()
                    lock.drop()
                    start(True)
            elif state["fed"] is None:
                if not top_feed.claimed():
                    lock.take(fcntl.LOCK_SH)  # refusé si un contrôle à distance figé le garde : tant pis pour lui
                start(top_feed.claimed())
            elif not top_feed.claimed():
                anew("contrôle à distance arrêté")
            if not state["seen"] and not state["fed"] and time.monotonic() > empty_at:
                anew("aucune image", tries + 1)
        except Exception as err:
            tell(error=str(err))
            loop.quit()
            return False
        return True

    def feed() -> bool:
        frame = reader.get() if state["fed"] else None
        if frame:
            data, kind, width, height, offsets, strides = frame
            source, shape = state["pipe"].get_by_name("feed"), (kind, width, height)
            if shape != state["shape"]:
                state["shape"] = shape
                source.set_property("caps", Gst.Caps.from_string(f"video/x-raw,format={kind},width={width},height={height},framerate=0/1"))
            buffer = Gst.Buffer.new_wrapped(data)
            GstVideo.buffer_add_video_meta_full(buffer, GstVideo.VideoFrameFlags.NONE, GstVideo.VideoFormat.from_string(kind), width, height,
                                                len(offsets), [*offsets, 0, 0, 0, 0][:4], [*strides, 0, 0, 0, 0][:4])
            source.emit("push-buffer", buffer)
        return True

    def wake(pipe) -> bool:
        nonlocal waker
        if state["seen"] or pipe is not state["pipe"]:
            return False
        try:  # écran immobile : gamescope n'envoie rien tant que l'image ne change pas
            waker = waker or kvm_gamescope.Waker()
            waker.poke()
        except Exception:
            pass
        return True

    def tick() -> bool:
        tell(tick=True)
        return True

    def look() -> bool:
        if state["fed"] is False and state["pipe"] and watch.step():  # bloquée : tout le monde lâche gamescope un instant, puis reprend
            tell(note="image bloquée")
            stop()
            state["seen"] = 0
            GLib.timeout_add(int(watch.pause() * 1000), again)
        elif state["seen"] and (state["fed"] or not watch.waiting):
            state["beat"] = (state["beat"] + 1) % 4
            if not state["beat"]:
                tell(alive=True)  # l'écran est immobile, mais la capture marche
        return True

    def again() -> bool:
        nonlocal empty_at
        if state["fed"] is False and not state["pipe"]:
            try:
                start(False)
                empty_at = time.monotonic() + EMPTY_S[min(tries, len(EMPTY_S) - 1)]
            except Exception as err:
                tell(error=str(err))
                loop.quit()  # l'écran du bas en relance un autre
        return False

    def orders() -> None:
        # l'écran du bas ferme notre entrée pour nous arrêter, et le système la ferme s'il disparaît
        for line in sys.stdin:
            try:
                state["wanted"] = clean_box(json.loads(line))
            except ValueError:
                continue
        GLib.idle_add(loop.quit)
    threading.Thread(target=orders, daemon=True).start()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, loop.quit)  # tué net, il garderait ses tampons
    try:
        if turn():
            GLib.timeout_add(100, turn)
            GLib.timeout_add(15, feed)
            GLib.timeout_add(250, look)
            GLib.timeout_add(2000, tick)
            loop.run()
    finally:
        stop()
        lock.drop()


# -- côté écran du bas -------------------------------------------------------------------------------------
def sweep() -> None:
    """Efface les images laissées par un écran du bas disparu sans prévenir (changement de mode, plantage)."""
    for path in top_feed.mirrors():
        pid = path.rsplit("-", 2)[1]
        if pid.isdigit() and not os.path.exists(f"/proc/{pid}"):
            try:
                os.unlink(path)
            except OSError:
                pass


class Mirror:
    """want(zone, taille) ou want(None). picture() rend la dernière image reçue, prête à dessiner."""

    made = 0
    log = staticmethod(lambda text: None)  # le journal de l'écran du bas

    def __init__(self, on_frame=lambda: None, command=(sys.executable, os.path.abspath(__file__))) -> None:
        self.on_frame, self.command = on_frame, list(command)
        Mirror.made += 1
        self.path = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000"), f"omnithor-mirror-{os.getpid()}-{Mirror.made}")
        self.wanted: tuple | None = None
        self.proc: subprocess.Popen | None = None
        self.message, self.frame_at, self._retry_at, self.heard_at = "", 0.0, 0.0, 0.0
        self._lock = threading.RLock()  # demandée par le fil de l'affichage et par celui du toucher
        self._surfaces: list = []
        self._slot = -1
        self.box: list[float] | None = None  # la zone que montre la dernière image

    def want(self, box, size: tuple[int, int] | None = None) -> None:
        with self._lock:
            self._want(None if box is None else (tuple(clean_box(box)), tuple(size)))

    def _want(self, wanted: tuple | None) -> None:
        if wanted and self.wanted and self.proc and wanted[1] == self.wanted[1] and wanted != self.wanted:
            try:  # même taille : la capture en cours change de zone sans s'arrêter
                self.proc.stdin.write(json.dumps(wanted[0]) + "\n")
                self.proc.stdin.flush()
                self.wanted = wanted
            except OSError:
                pass
        if wanted != self.wanted:
            self.stop()
            self.wanted, self.message, self._retry_at = wanted, "", 0.0
        if self.proc and time.monotonic() - max(self.frame_at, self.heard_at) > LOST_S:
            Mirror.log(f"mirror {self.proc.pid}: figé")
            self.proc.kill()
            capture_stall.ask()
            self.heard_at = time.monotonic()  # _read s'en aperçoit et fait place à un autre
        if wanted and self.proc is None and time.monotonic() >= self._retry_at:
            self._start()

    def _start(self) -> None:
        import cairo
        box, (width, height) = self.wanted
        length = width * height * 4
        try:
            with open(os.open(self.path, os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600), "r+b") as f:
                f.truncate(length * SLOTS)
                shared = mmap.mmap(f.fileno(), length * SLOTS)
            view = memoryview(shared)
            self._surfaces = [cairo.ImageSurface.create_for_data(view[i * length:(i + 1) * length], cairo.FORMAT_RGB24,
                                                                 width, height, width * 4) for i in range(SLOTS)]
            self._slot = -1
            self.proc = subprocess.Popen([*self.command, self.path, json.dumps([list(box), [width, height]])],
                                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
            self.heard_at = time.monotonic() + BEGIN_S
        except OSError as err:
            self.message, self._retry_at = str(err)[:120], time.monotonic() + 10
            return
        threading.Thread(target=self._read, args=(self.proc,), daemon=True).start()

    def _read(self, proc) -> None:
        for line in proc.stdout:
            try:
                said = json.loads(line)
            except ValueError:
                continue
            if proc is not self.proc:
                break
            if "tick" in said or "note" in said:
                self.heard_at = time.monotonic()
            elif "progress" in said:
                self.heard_at = time.monotonic() + DOWNLOAD_S
            if "frame" in said:
                self.box = said.get("box") or list(self.wanted[0] if self.wanted else (0, 0, 1, 1))
                self._slot, self.frame_at, self.message = said["frame"], time.monotonic(), ""
            elif said.get("alive"):
                self.frame_at = time.monotonic()
                continue
            elif "tick" in said:
                continue
            elif "note" in said:
                Mirror.log(f"mirror {proc.pid}: {said['note']}")
                continue
            else:
                self.message = str(said.get("error") or said.get("progress") or "")[:160]
            self.on_frame()
        if proc is not self.proc:  # plus personne ne la suit : elle doit rendre gamescope
            self._close(proc)
            self._end(proc)
            return
        proc.wait()
        with self._lock:
            if proc is not self.proc:
                return
            self.proc, self._retry_at = None, time.monotonic() + 3  # arrêtée toute seule : un nouvel essai un peu plus tard
        self.on_frame()

    def picture(self):
        with self._lock:
            surface = self._surfaces[self._slot] if self._slot >= 0 and self._surfaces else None
        if surface:
            surface.mark_dirty()
        return surface

    @property
    def live(self) -> bool:
        return time.monotonic() - self.frame_at < SILENT_S

    def stop(self) -> None:
        with self._lock:
            proc, self.proc, self.wanted, self._slot = self.proc, None, None, -1
            if proc:
                self._close(proc)
                threading.Thread(target=self._end, args=(proc,), daemon=True).start()
            self._surfaces = []
            try:
                os.unlink(self.path)
            except OSError:
                pass

    @staticmethod
    def _close(proc) -> None:
        try:
            proc.stdin.close()
        except OSError:
            pass

    @staticmethod
    def _end(proc) -> None:
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            capture_stall.ask()  # il emporte ses tampons : tout le monde repart avec des neufs


if __name__ == "__main__":
    zone, shape = json.loads(sys.argv[2])
    try:
        capture(sys.argv[1], clean_box(zone), (min(MAX_SIZE[0], int(shape[0])), min(MAX_SIZE[1], int(shape[1]))))
    except Exception as error:
        print(json.dumps({"error": str(error)[:160]}), flush=True)
        sys.exit(1)
