"""IPKVM : capture des deux écrans et du son, envoyés au navigateur en WebRTC."""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import threading
import time

import gi

gi.require_version("Gst", "1.0")
gi.require_version("GstWebRTC", "1.0")
gi.require_version("GstSdp", "1.0")
from gi.repository import Gio, GLib, Gst, GstSdp, GstWebRTC  # noqa: E402

PLUGIN_ROOT = os.path.expanduser("~/.local/share/clavithor/gst")
TOKEN_PATH = os.path.expanduser("~/.config/thor-input/kvm/portal-token")


def _run(cmd, **kw) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=True, **kw).stdout


def ensure_pipewiresrc(say=lambda m: None) -> None:
    """Armada n'installe pas le module GStreamer de PipeWire. On le récupère dans le dossier personnel,
    à la même version que PipeWire (une mise à jour d'Armada en redemande une autre)."""
    Gst.init(None)
    if Gst.ElementFactory.find("pipewiresrc"):
        return
    version = _run(["rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}", "pipewire-libs"]).strip()
    folder = os.path.join(PLUGIN_ROOT, version)
    so = os.path.join(folder, "usr/lib64/gstreamer-1.0/libgstpipewire.so")
    if not os.path.exists(so):
        say("Téléchargement du module de capture…")
        os.makedirs(folder, exist_ok=True)
        _run(["dnf", "download", f"pipewire-gstreamer-{version}"], cwd=folder)
        for rpm in glob.glob(os.path.join(folder, "*.rpm")):
            archive = subprocess.run(["rpm2cpio", rpm], capture_output=True, timeout=60, check=True).stdout
            subprocess.run(["cpio", "-idm", "--quiet"], input=archive, cwd=folder, timeout=60, check=True)
            os.remove(rpm)
    Gst.Registry.get().scan_path(os.path.dirname(so))
    if not Gst.ElementFactory.find("pipewiresrc"):
        raise RuntimeError("Module de capture introuvable (pipewiresrc)")


def gamescope_sources(dump: str) -> dict:
    """Les flux des deux gamescope, reconnus à leur taille : le plus large est l'écran du haut."""
    found = []
    for obj in json.loads(dump):
        info = obj.get("info") or {}
        props = info.get("props") or {}
        if props.get("media.class") != "Video/Source" or props.get("node.name") != "gamescope":
            continue
        formats = (info.get("params") or {}).get("EnumFormat") or [{}]
        size = formats[0].get("size") or {}
        found.append((size.get("width", 0), obj["id"]))
    found.sort(reverse=True)
    return {name: {"path": str(node)} for name, (_, node) in zip(("top", "bottom"), found)}


def desktop_outputs(report: str) -> list[tuple]:
    """Les écrans de Plasma (nom, x, y, largeur, hauteur) d'après « kscreen-doctor -o »."""
    out, name = [], ""
    for line in re.sub(r"\x1b\[[0-9;]*m", "", report).splitlines():
        if m := re.search(r"Output:\s*\d+\s+(\S+)", line):
            name = m[1]
        elif (m := re.search(r"Geometry:\s*(-?\d+),(-?\d+)\s+(\d+)x(\d+)", line)) and name:
            out.append((name, *map(int, m.groups())))
            name = ""
    return out


def union(outputs: list[tuple]) -> tuple:
    """Le rectangle qui contient tous les écrans : x, y, largeur, hauteur."""
    x0, y0 = min(o[1] for o in outputs), min(o[2] for o in outputs)
    return x0, y0, max(o[1] + o[3] for o in outputs) - x0, max(o[2] + o[4] for o in outputs) - y0


def split_workspace(stream_size: tuple, outputs: list[tuple]) -> dict | None:
    """KDE peut envoyer une seule image de tout le bureau : où y découper chaque écran (pixels logiques)."""
    if len(outputs) < 2:
        return None
    x0, y0, width, height = union(outputs)
    w, h = stream_size
    if not w or not h or abs(w / h - width / height) > 0.03 * width / height:
        return None
    ordered = sorted(outputs, key=lambda o: (-o[3], o[2]))[:2]
    crops = {}
    for name, (_, x, y, ow, oh) in zip(("top", "bottom"), ordered):
        left, top = x - x0, y - y0
        crops[name] = (left, top, width - left - ow, height - top - oh)  # gauche, haut, droite, bas
    return {"size": (width, height), "crops": crops}


# Disposition de la Thor, si Plasma ne répond pas
THOR_OUTPUTS = [("DSI-2", 0, 0, 1280, 720), ("DSI-1", 226, 720, 827, 720)]


def read_outputs() -> list[tuple]:
    try:
        return desktop_outputs(_run(["kscreen-doctor", "-o"], env=dict(os.environ, QT_QPA_PLATFORM="wayland")))
    except (OSError, subprocess.SubprocessError):
        return []


class Portal:
    """Partage d'écran de Plasma (mode bureau). KDE demande l'accord sur la console la première fois."""

    DEST, PATH, IFACE = "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop", "org.freedesktop.portal.ScreenCast"

    def __init__(self) -> None:
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.session = None
        self.streams: list = []
        self.outputs: list = []
        self._remote: tuple = (None, -1)
        self._n = 0

    def _call(self, method: str, signature: str, args: tuple, options: dict, wait: float = 60.0) -> dict:
        self._n += 1
        token = f"clavithor{os.getpid()}_{self._n}"
        sender = self.bus.get_unique_name()[1:].replace(".", "_")
        request = f"/org/freedesktop/portal/desktop/request/{sender}/{token}"
        done, result, context = threading.Event(), {}, GLib.MainContext.new()
        context.push_thread_default()
        try:
            loop = GLib.MainLoop.new(context, False)

            def on_response(*call):
                code, values = call[5].unpack()
                result.update(code=code, values=values)
                done.set()
                loop.quit()

            sub = self.bus.signal_subscribe(self.DEST, "org.freedesktop.portal.Request", "Response", request, None,
                                            Gio.DBusSignalFlags.NONE, on_response)
            options = dict(options, handle_token=GLib.Variant("s", token))
            self.bus.call_sync(self.DEST, self.PATH, self.IFACE, method, GLib.Variant(signature, (*args, options)),
                               None, Gio.DBusCallFlags.NONE, 10000, None)
            timer = GLib.timeout_source_new(int(wait * 1000))
            timer.set_callback(lambda *_: loop.quit())
            timer.attach(context)
            if not done.is_set():
                loop.run()
            timer.destroy()
            self.bus.signal_unsubscribe(sub)
        finally:
            context.pop_thread_default()
        if result.get("code") != 0:
            raise RuntimeError("Partage d'écran refusé ou sans réponse sur la Thor")
        return result["values"]

    def start(self) -> None:
        if self.session:
            return
        made = self._call("CreateSession", "(a{sv})", (),
                          {"session_handle_token": GLib.Variant("s", f"clavithor{os.getpid()}_{self._n}")})
        session = made["session_handle"]
        options = {"types": GLib.Variant("u", 1), "multiple": GLib.Variant("b", True),
                   "cursor_mode": GLib.Variant("u", 2), "persist_mode": GLib.Variant("u", 2)}
        try:
            with open(TOKEN_PATH, encoding="utf-8") as f:
                options["restore_token"] = GLib.Variant("s", f.read().strip())
        except OSError:
            pass
        self._call("SelectSources", "(oa{sv})", (session,), options)
        started = self._call("Start", "(osa{sv})", (session, ""), {})
        if started.get("restore_token"):
            os.makedirs(os.path.dirname(TOKEN_PATH), exist_ok=True)
            with open(TOKEN_PATH, "w", encoding="utf-8") as f:
                f.write(started["restore_token"])
        self.session, self.streams = session, started["streams"]

    def fd(self) -> int:
        """Ouvert une fois par partage et jamais refermé entre deux connexions."""
        if self._remote[0] == self.session:
            return self._remote[1]
        reply, fds = self.bus.call_with_unix_fd_list_sync(
            self.DEST, self.PATH, self.IFACE, "OpenPipeWireRemote", GLib.Variant("(oa{sv})", (self.session, {})),
            GLib.VariantType("(h)"), Gio.DBusCallFlags.NONE, 10000, None, None)
        self._remote = (self.session, fds.get(reply.unpack()[0]))
        return self._remote[1]

    def sources(self) -> dict:
        self.start()
        self.outputs = read_outputs()
        if not self.outputs and len(self.streams) == 1 and tuple(self.streams[0][1].get("size", ())) == (1280, 1440):
            self.outputs = THOR_OUTPUTS
        if len(self.streams) == 1:
            node, props = self.streams[0]
            split = split_workspace(props.get("size", (0, 0)), self.outputs)
            if split:
                whole = {"path": str(node), "fd": self.fd()}
                return {"top": dict(whole, crop=split["crops"]["top"]), "bottom": {"crop": split["crops"]["bottom"]},
                        "workspace": split["size"]}
        ordered = sorted(self.streams, key=lambda s: -s[1].get("size", (0, 0))[0])
        return {name: {"path": str(node), "fd": self.fd()} for name, (node, _) in zip(("top", "bottom"), ordered)}

    def top_geometry(self) -> tuple:
        """L'écran du haut dans l'ensemble du bureau, en fractions (pour le pointeur absolu)."""
        boxes = [o[1:] for o in self.outputs] or \
            [(*s[1].get("position", (0, 0)), *s[1].get("size", (1, 1))) for s in self.streams]
        if not boxes:
            return (0.0, 0.0, 1.0, 1.0)
        x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        width = max(b[0] + b[2] for b in boxes) - x0
        height = max(b[1] + b[3] for b in boxes) - y0
        x, y, w, h = max(boxes, key=lambda b: b[2])
        return ((x - x0) / width, (y - y0) / height, w / width, h / height)


def sources(portal: Portal | None) -> dict:
    """Où lire chaque image et le son : {"top": {...}, "bottom": {...}, "audio": "..."}."""
    if os.environ.get("CLAVITHOR_KVM_TEST") == "workspace":
        split = split_workspace((1280, 1440), [("DSI-2", 0, 0, 1280, 720), ("DSI-1", 226, 720, 827, 720)])
        return {"top": {"desc": "videotestsrc is-live=true pattern=smpte ! video/x-raw,width=1920,height=2160",
                        "crop": split["crops"]["top"]}, "bottom": {"crop": split["crops"]["bottom"]},
                "workspace": split["size"], "audio": "audiotestsrc is-live=true wave=ticks volume=0.2"}
    if os.environ.get("CLAVITHOR_KVM_TEST"):
        return {"top": {"desc": "videotestsrc is-live=true pattern=smpte", "size": (1920, 1080)},
                "bottom": {"desc": "videotestsrc is-live=true pattern=ball", "size": (1240, 1080)},
                "audio": "audiotestsrc is-live=true wave=ticks volume=0.2"}
    found = portal.sources() if portal else gamescope_sources(_run(["pw-dump"]))
    if "top" not in found:
        raise RuntimeError("Aucun écran à capturer pour le moment")
    found["audio"] = "pulsesrc device=@DEFAULT_MONITOR@ buffer-time=40000 latency-time=10000"
    return found


OUTPUT = {"top": (1280, 720, 6_000_000), "bottom": (928, 808, 2_500_000)}  # largeur, hauteur, débit


def encoder(codec: str, bitrate: int) -> str:
    if codec == "h264":
        return ("video/x-raw,format=NV12 ! "
                f'v4l2h264enc extra-controls="controls,video_bitrate={bitrate},repeat_sequence_header=1,video_gop_size=60" ! '
                "video/x-h264,level=(string)4 ! h264parse config-interval=-1 ! "
                "rtph264pay config-interval=-1 aggregate-mode=zero-latency pt={pt} ! "
                "application/x-rtp,media=video,encoding-name=H264,payload={pt},clock-rate=90000")
    return ("video/x-raw,format=I420 ! "
            f"vp8enc deadline=1 cpu-used=8 threads=4 end-usage=cbr target-bitrate={bitrate} keyframe-max-dist=60 "
            "lag-in-frames=0 error-resilient=default ! rtpvp8pay pt={pt} ! "
            "application/x-rtp,media=video,encoding-name=VP8,payload={pt},clock-rate=90000")


def hardware_h264_works() -> bool:
    Gst.init(None)
    if os.environ.get("CLAVITHOR_KVM_TEST") or not Gst.ElementFactory.find("v4l2h264enc"):
        return False
    pipe = Gst.parse_launch("videotestsrc num-buffers=10 ! video/x-raw,format=NV12,width=1280,height=720 ! "
                            "v4l2h264enc ! video/x-h264,level=(string)4 ! fakesink")
    pipe.set_state(Gst.State.PLAYING)
    msg = pipe.get_bus().timed_pop_filtered(5 * Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR)
    pipe.set_state(Gst.State.NULL)
    return bool(msg) and msg.type == Gst.MessageType.EOS


def pipeline_description(found: dict, codec: str) -> tuple[str, list[str]]:
    parts, names = ["webrtcbin name=web bundle-policy=max-bundle latency=0"], []
    payload = 96
    workspace = found.get("workspace")
    for name in ("top", "bottom"):
        src = found.get(name)
        if not src:
            continue
        width, height, bitrate = OUTPUT[name]
        read = src.get("desc") or ("pipewiresrc " + (f"fd={src['fd']} " if "fd" in src else "")
                                   + f"path={src.get('path')} do-timestamp=true"
                                   # gamescope seulement : en bureau, ce renvoi d'images ralentit la capture
                                   + ("" if "fd" in src else " keepalive-time=100"))
        if not workspace or name == "top":
            read += f" ! identity name=capture_{name}"
        if workspace:  # lu et réduit une seule fois, puis découpé
            if name == "top":
                parts.append(f"{read} ! queue max-size-buffers=2 leaky=downstream ! videorate drop-only=true max-rate=30 ! "
                             f"videoscale n-threads=4 ! video/x-raw,width={workspace[0]},height={workspace[1]},"
                             "pixel-aspect-ratio=1/1 ! tee name=whole")
            left, top, right, bottom = src["crop"]
            read = f"whole. ! queue max-size-buffers=2 leaky=downstream ! videocrop left={left} top={top} right={right} bottom={bottom}"
        else:
            read += " ! queue max-size-buffers=2 leaky=downstream ! videorate drop-only=true max-rate=30"
        parts.append(
            f"{read} ! videoconvert n-threads=4 ! videoscale n-threads=4 add-borders=true ! "
            f"video/x-raw,width={width},height={height},pixel-aspect-ratio=1/1 ! videoconvert ! "
            + encoder(codec, bitrate).replace("{pt}", str(payload)) + " ! web.")
        names.append(name)
        payload += 1
    parts.append(f"{found['audio']} ! queue max-size-time=200000000 leaky=downstream ! audioconvert ! audioresample ! "
                 "audio/x-raw,rate=48000,channels=2 ! opusenc bitrate=96000 frame-size=10 ! rtpopuspay pt=111 ! "
                 "application/x-rtp,media=audio,encoding-name=OPUS,payload=111,clock-rate=48000 ! web.")
    names.append("audio")
    return "  ".join(parts), names


def isolate(description: str, names: list[str]) -> tuple[str, str]:
    """Sépare la capture de l'envoi : deux chaînes, reliées paquet par paquet.

    En mode bureau, la capture de KWin s'effondre quand elle partage la chaîne et l'horloge du son et de WebRTC.
    """
    web = "webrtcbin name=web bundle-policy=max-bundle latency=0"
    capture, audio = description.replace(web, "").rsplit("  ", 1)
    feeds, done = [], 0
    for name in names:
        if name == "audio":
            continue
        start = capture.index("application/x-rtp,", done)
        end = capture.index(" ! web.", start)
        caps = capture[start:end]
        capture = (capture[:end] + f" ! appsink name=out_{name} emit-signals=true sync=false async=false max-buffers=600"
                   + capture[end + len(" ! web."):])
        done = capture.index(f"name=out_{name}")
        feeds.append(f'appsrc name=in_{name} is-live=true format=time caps="{caps}" ! web.')
    return capture, "  ".join([web, *feeds, audio])


def bench(found_of, motion, seconds: float = 4.0) -> list[str]:
    """Images par seconde obtenues avec plusieurs réglages de capture, l'écran étant animé par `motion`."""
    convert = " ! videoconvert n-threads=4 ! videoscale n-threads=4 ! video/x-raw,format=NV12,width=1280,height=720"
    queue = " ! queue max-size-buffers=2 leaky=downstream"
    variants = [("lecture seule", "", ""), ("renvoi d'images", " keepalive-time=100", ""),
                ("copie", " always-copy=true", ""), ("conversion", "", convert),
                ("file + conversion", "", queue + convert),
                ("limite à 30", "", queue + " ! videorate drop-only=true max-rate=30" + convert),
                ("chaîne complète", None, None)]
    results, stop = [], threading.Event()

    def move():
        i = 0
        while not stop.wait(1 / 60):
            motion(i)
            i += 1

    threading.Thread(target=move, daemon=True).start()
    try:
        for label, options, tail in variants:
            found = found_of()
            if options is None:
                description, names = pipeline_description(found, "h264" if hardware_h264_works() else "vp8")
                description = description.replace("webrtcbin name=web bundle-policy=max-bundle latency=0", "")
                for name in names:
                    description = description.replace("! web.", f"! fakesink name=end_{name} sync=false async=false", 1)
                probe_on = "capture_top"
            else:
                src = found["top"]
                read = src.get("desc") or f"pipewiresrc fd={src.get('fd', -1)} path={src.get('path')} do-timestamp=true"
                description = f"{read}{'' if 'desc' in src else options} ! identity name=capture_top{tail} ! fakesink name=end_top sync=false"
                probe_on = "end_top"
            pipe, count = Gst.parse_launch(description), [0]

            def seen(_pad, info):
                if label != "chaîne complète" or info.get_buffer() is not None:
                    count[0] += 1
                return Gst.PadProbeReturn.OK

            element = pipe.get_by_name(probe_on)
            element.get_static_pad("src" if probe_on.startswith("capture") else "sink").add_probe(Gst.PadProbeType.BUFFER, seen)
            start_cpu, start = sum(os.times()[:2]), time.monotonic()
            pipe.set_state(Gst.State.PLAYING)
            error = pipe.get_bus().timed_pop_filtered(int(seconds * Gst.SECOND), Gst.MessageType.ERROR)
            elapsed = time.monotonic() - start
            line = f"{label} : {count[0] / elapsed:.1f} images/s, processeur {100 * (sum(os.times()[:2]) - start_cpu) / elapsed:.0f} %"
            results.append(line + (f" (erreur : {error.parse_error()[0].message})" if error else ""))
            pipe.set_state(Gst.State.NULL)
    finally:
        stop.set()
    return results


class Session:
    """Une connexion WebRTC. La console fait l'offre, le navigateur répond ; la saisie passe par un canal de données."""

    def __init__(self, found: dict, codec: str, on_message, on_closed) -> None:
        self.on_message, self.on_closed, self.closed = on_message, on_closed, False
        description, self.tracks = pipeline_description(found, codec)
        self.capture = None
        desktop = any(isinstance(s, dict) and "fd" in s for s in found.values())
        if desktop or os.environ.get("CLAVITHOR_KVM_ISOLATE"):
            capture, description = isolate(description, self.tracks)
            self.capture = Gst.parse_launch(capture)
        self.pipe = Gst.parse_launch(description)
        if self.capture:
            self._bridge()
        self.web = self.pipe.get_by_name("web")
        self.channel = None
        self.error = ""
        self.counts: dict[str, int] = {}
        self.since = time.monotonic()

    def offer(self, nudge=lambda: None, timeout: float = 6.0) -> str:
        for i in range(len(self.tracks)):
            trans = self.web.emit("get-transceiver", i)
            if trans:
                trans.set_property("direction", GstWebRTC.WebRTCRTPTransceiverDirection.SENDONLY)
        self._count_frames()
        self.pipe.set_state(Gst.State.PAUSED)
        self.channel = self.web.emit("create-data-channel", "input", None)
        if not self.channel:
            raise RuntimeError("Canal de saisie impossible à créer")
        self.channel.connect("on-message-string", lambda _c, text: self.on_message(text))
        self.channel.connect("on-close", lambda _c: self.close())
        self.web.connect("notify::connection-state", self._state)
        self.pipe.set_state(Gst.State.PLAYING)
        if self.capture:
            self.capture.set_state(Gst.State.PLAYING)
        # les formats doivent être connus avant l'offre, sinon une piste manque
        deadline = time.monotonic() + timeout
        pads = [p for p in self.web.sinkpads]
        while not all(p.get_current_caps() for p in pads):
            msg = self.pipe.get_bus().pop_filtered(Gst.MessageType.ERROR) or \
                (self.capture and self.capture.get_bus().pop_filtered(Gst.MessageType.ERROR))
            if msg:
                raise RuntimeError("Capture : " + msg.parse_error()[0].message)
            if time.monotonic() > deadline:
                break  # écran immobile : on connecte quand même, l'image suivra au premier changement
            nudge()  # gamescope n'envoie une image que lorsque quelque chose bouge
            time.sleep(0.1)
        promise = Gst.Promise.new()
        self.web.emit("create-offer", None, promise)
        promise.wait()
        reply = promise.get_reply()  # à garder en vie : l'offre lui appartient
        offer = reply.get_value("offer")
        if offer is None:
            raise RuntimeError("Offre WebRTC impossible")
        done = Gst.Promise.new()
        self.web.emit("set-local-description", offer, done)
        done.wait()
        deadline = time.monotonic() + timeout
        while self.web.get_property("ice-gathering-state") != GstWebRTC.WebRTCICEGatheringState.COMPLETE:
            if time.monotonic() > deadline:
                break
            time.sleep(0.05)
        return self.web.get_property("local-description").sdp.as_text()

    def _bridge(self) -> None:
        for name in self.tracks:
            if name == "audio":
                continue
            out, into = self.capture.get_by_name(f"out_{name}"), self.pipe.get_by_name(f"in_{name}")

            def forward(sink, into=into):
                into.emit("push-sample", sink.emit("pull-sample"))
                return Gst.FlowReturn.OK

            def upstream(_pad, info, sink=out):  # image complète redemandée par le navigateur
                event = info.get_event()
                if event.type == Gst.EventType.CUSTOM_UPSTREAM:
                    sink.send_event(Gst.Event.new_custom(Gst.EventType.CUSTOM_UPSTREAM, event.get_structure().copy()))
                return Gst.PadProbeReturn.OK

            out.connect("new-sample", forward)
            into.get_static_pad("src").add_probe(Gst.PadProbeType.EVENT_UPSTREAM, upstream)

    def _count_frames(self) -> None:
        def probe(pad, name, only_last_packet):
            def seen(_pad, info):
                if not only_last_packet or info.get_buffer().has_flags(Gst.BufferFlags.MARKER):
                    self.counts[name] = self.counts.get(name, 0) + 1
                return Gst.PadProbeReturn.OK
            pad.add_probe(Gst.PadProbeType.BUFFER, seen)

        for name in ("top", "bottom"):
            element = (self.capture or self.pipe).get_by_name(f"capture_{name}")
            if element:
                probe(element.get_static_pad("src"), f"capture_{name}", False)
        for name, pad in zip(self.tracks, self.web.sinkpads):
            if name != "audio":
                probe(pad, f"envoi_{name}", True)  # dernier paquet de chaque image

    def rates(self) -> dict:
        """Images par seconde depuis le dernier appel : lues à la capture et envoyées."""
        now = time.monotonic()
        elapsed, self.since = max(0.1, now - self.since), now
        counts, self.counts = self.counts, {}
        return {name: round(n / elapsed, 1) for name, n in counts.items()}

    def answer(self, sdp: str) -> None:
        result, message = GstSdp.SDPMessage.new_from_text(sdp)
        if result != GstSdp.SDPResult.OK:
            raise ValueError("réponse SDP illisible")
        promise = Gst.Promise.new()
        self.web.emit("set-remote-description",
                      GstWebRTC.WebRTCSessionDescription.new(GstWebRTC.WebRTCSDPType.ANSWER, message), promise)
        promise.wait()

    def _state(self, *_) -> None:
        state = self.web.get_property("connection-state")
        if state in (GstWebRTC.WebRTCPeerConnectionState.FAILED, GstWebRTC.WebRTCPeerConnectionState.CLOSED,
                     GstWebRTC.WebRTCPeerConnectionState.DISCONNECTED):
            self.close()

    @property
    def connected(self) -> bool:
        return not self.closed and self.web.get_property("connection-state") == GstWebRTC.WebRTCPeerConnectionState.CONNECTED

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.on_closed()

        def stop():
            if self.capture:
                self.capture.set_state(Gst.State.NULL)
            self.pipe.set_state(Gst.State.NULL)

        threading.Thread(target=stop, daemon=True).start()  # jamais depuis un fil de GStreamer
