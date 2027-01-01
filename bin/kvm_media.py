"""IPKVM : capture des deux écrans et du son, envoyés au navigateur en WebRTC."""
from __future__ import annotations

import gc
import fcntl
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

import gi

gi.require_version("Gst", "1.0")
gi.require_version("GstWebRTC", "1.0")
gi.require_version("GstSdp", "1.0")
gi.require_version("GstVideo", "1.0")
from gi.repository import Gio, GLib, Gst, GstSdp, GstVideo, GstWebRTC  # noqa: E402

import capture_stall  # noqa: E402
import kvm_audio  # noqa: E402
import rtp_delay  # noqa: E402
import top_feed  # noqa: E402

CLOSE_S = 4.0  # le temps laissé aux captures pour s'arrêter ; kvm_control attend un peu plus avant de tuer le serveur
PLUGIN_ROOT = os.path.expanduser("~/.local/share/omnithor-gst")
TOKEN_PATH = os.path.expanduser("~/.config/omnithor/kvm/portal-token")


def _run(cmd, timeout: float = 180, **kw) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=True, **kw).stdout


PLUGIN_FOLDER = "usr/lib64/gstreamer-1.0"
PLUGIN_FILE = PLUGIN_FOLDER + "/libgstpipewire.so"


def stock_version(version: str) -> str:
    """La version de Fedora dont Armada est parti : elle ajoute « .armada » à ses propres reconstructions,
    et n'en publie pas le module de capture. 1.6.12-1.fc45.armada -> 1.6.12-1.fc45"""
    return re.sub(r"(\.fc\d+)\..*$", r"\1", version)


def _fetch_plugin(package: str, folder: str) -> None:
    os.makedirs(folder, exist_ok=True)
    # la toute première fois, dnf télécharge aussi la liste des paquets de Fedora : plusieurs minutes si le Wi-Fi est lent
    subprocess.run(["dnf", "download", package], cwd=folder, capture_output=True, text=True, timeout=900, check=True)
    for rpm in glob.glob(os.path.join(folder, "*.rpm")):
        archive = subprocess.run(["rpm2cpio", rpm], capture_output=True, timeout=60, check=True).stdout
        subprocess.run(["cpio", "-idmu", "--quiet"], input=archive, cwd=folder, timeout=60, check=True)
        os.remove(rpm)


def _load_plugin(folder: str) -> bool:
    if not os.path.exists(os.path.join(folder, PLUGIN_FILE)):
        return False
    Gst.Registry.get().scan_path(os.path.dirname(os.path.join(folder, PLUGIN_FILE)))
    return bool(Gst.ElementFactory.find("pipewiresrc"))


def ensure_pipewiresrc(say=lambda m: None) -> None:
    """Armada n'installe pas le module GStreamer de PipeWire. On le récupère dans le dossier personnel, à la même
    version que PipeWire ; à défaut la plus récente de Fedora, ou une déjà téléchargée (l'interface de PipeWire est stable)."""
    Gst.init(None)
    if Gst.ElementFactory.find("pipewiresrc"):
        return
    version = stock_version(_run(["rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}", "pipewire-libs"]).strip())
    exact, latest = os.path.join(PLUGIN_ROOT, version), os.path.join(PLUGIN_ROOT, version + "-proche")
    if _load_plugin(exact) or _load_plugin(latest):  # déjà téléchargé pour cette version
        return
    say("Téléchargement du module de capture… Cela peut prendre quelques minutes, une seule fois.")
    problem = ""
    for package, folder in ((f"pipewire-gstreamer-{version}", exact), ("pipewire-gstreamer", latest)):
        try:
            _fetch_plugin(package, folder)
        except (OSError, subprocess.SubprocessError) as err:
            lines = str(getattr(err, "stderr", "") or err).strip().splitlines()
            problem = problem or (lines[-1] if lines else "")
        if _load_plugin(folder):
            return
    others = sorted(glob.glob(os.path.join(PLUGIN_ROOT, "*")), key=os.path.getmtime, reverse=True)
    if any(_load_plugin(folder) for folder in others):
        return
    raise RuntimeError(f"Module de capture introuvable pour PipeWire {version}. Internet est-il actif ? {problem}"[:200])


# Ce que la connexion avec le navigateur demande à GStreamer, et le paquet de Fedora qui l'apporte. Selon la version
# d'Armada, le second n'est pas toujours là.
NEEDED = (("webrtcbin", "gstreamer1-plugins-bad-free"), ("nicesink", "libnice-gstreamer1"))


def ensure_webrtc(say=lambda m: None) -> None:
    """Récupère dans le dossier personnel un module manquant de la connexion vidéo."""
    Gst.init(None)
    for element, package in NEEDED:
        if Gst.ElementFactory.find(element):
            continue
        folder = os.path.join(PLUGIN_ROOT, "modules", package)
        plugins = os.path.join(folder, PLUGIN_FOLDER)
        problem = ""
        if not os.path.isdir(plugins):
            say("Téléchargement du module vidéo…")
            try:
                _fetch_plugin(package, folder)
            except (OSError, subprocess.SubprocessError) as err:
                lines = str(getattr(err, "stderr", "") or err).strip().splitlines()
                problem = lines[-1] if lines else ""
        if os.path.isdir(plugins):
            Gst.Registry.get().scan_path(plugins)
        if not Gst.ElementFactory.find(element):
            raise RuntimeError(f"Module vidéo « {package} » introuvable. Internet est-il actif ? {problem}"[:200])


def dumped_objects(dump: str) -> list[dict]:
    """Les objets de « pw-dump ». Si quelque chose change pendant la lecture, il écrit plusieurs listes à la suite."""
    objects, at, decoder = {}, 0, json.JSONDecoder()
    while at < len(dump):
        if dump[at].isspace():
            at += 1
            continue
        part, at = decoder.raw_decode(dump, at)
        for obj in part:
            objects[obj.get("id")] = dict(objects.get(obj.get("id"), {}), **obj)
    return [obj for obj in objects.values() if obj.get("info")]  # « info » vide : objet disparu


def gamescope_sources(dump: str) -> dict:
    """Les flux des deux gamescope, reconnus à leur taille : le plus large est l'écran du haut."""
    found = []
    for obj in dumped_objects(dump):
        info = obj.get("info") or {}
        props = info.get("props") or {}
        if props.get("media.class") != "Video/Source" or props.get("node.name") != "gamescope":
            continue
        if not obj.get("type", "Node").endswith("Node"):  # le programme peut porter les mêmes noms que son flux
            continue
        formats = (info.get("params") or {}).get("EnumFormat") or [{}]
        size = formats[0].get("size") or {}
        found.append((size.get("width", 0), obj["id"]))
    return _by_width(found)


BOTTOM_WIDTH = capture_stall.BOTTOM_WIDTH


def _by_width(found: list[tuple[int, int]]) -> dict:
    found = sorted(found, reverse=True)
    if [width for width, _ in found] == [BOTTOM_WIDTH]:  # le gamescope du haut redémarre : ne pas filmer celui du bas à sa place
        return {"bottom": {"path": str(found[0][1])}}
    return {name: {"path": str(node)} for name, (_, node) in zip(("top", "bottom"), found)}


def listed_sources() -> dict:
    """La même chose sans « pw-dump », absent de certaines versions d'Armada : le module de capture sait lister PipeWire."""
    factory = Gst.DeviceProviderFactory.find("pipewiredeviceprovider")
    provider = factory and factory.get()
    found = []
    for device in (provider.get_devices() if provider else None) or []:
        props, caps = device.get_properties(), device.get_caps()
        if device.get_device_class() != "Video/Source" or not props or props.get_string("node.name") != "gamescope":
            continue
        widths = [caps.get_structure(i).get_int("width") for i in range(caps.get_size())] if caps else []
        found.append((max((width for known, width in widths if known), default=0), device.get_property("id")))
    return _by_width(found)


def screen_sources() -> dict:
    if shutil.which("pw-dump"):
        try:
            return gamescope_sources(_run(["pw-dump"], timeout=8))
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    return listed_sources()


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
        token = f"omnithor{os.getpid()}_{self._n}"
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
                          {"session_handle_token": GLib.Variant("s", f"omnithor{os.getpid()}_{self._n}")})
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
    if os.environ.get("OMNITHOR_KVM_TEST") == "workspace":
        split = split_workspace((1280, 1440), [("DSI-2", 0, 0, 1280, 720), ("DSI-1", 226, 720, 827, 720)])
        return {"top": {"desc": "videotestsrc is-live=true pattern=smpte ! video/x-raw,width=1920,height=2160",
                        "crop": split["crops"]["top"]}, "bottom": {"crop": split["crops"]["bottom"]},
                "workspace": split["size"], "audio": "audiotestsrc is-live=true wave=ticks volume=0.2"}
    if os.environ.get("OMNITHOR_KVM_TEST"):
        return {"top": {"desc": "videotestsrc is-live=true pattern=smpte", "size": (1920, 1080)},
                "bottom": {"desc": "videotestsrc is-live=true pattern=ball", "size": (1240, 1080)},
                "audio": "audiotestsrc is-live=true wave=ticks volume=0.2"}
    found = portal.sources() if portal else screen_sources()
    if "top" not in found:
        raise RuntimeError("Aucun écran à capturer pour le moment")
    return found  # le son est capté à part : kvm_audio


OUTPUT = {"top": (1280, 720, 6_000_000), "bottom": (928, 808, 2_500_000)}  # largeur, hauteur, débit

# Mode jeu : l'écran du haut seul, réglé pour le retard le plus court
GAME_SIZES = {720: (1280, 720), 900: (1600, 900), 1080: (1920, 1080)}
GAME_FPS = (30, 60, 90, 120)
NORMAL_FPS = 30
REPEAT_S = 1.0  # écran immobile : une image par seconde suffit
RATE_MIN, RATE_MAX = 1_000_000, 80_000_000


def clean_game(raw) -> dict | None:
    """Les réglages du mode jeu envoyés par la page, ramenés à des valeurs prévues."""
    if not isinstance(raw, dict):
        return None
    try:
        height, fps, bitrate = int(raw.get("height", 0)), int(raw.get("fps", 0)), int(raw.get("bitrate", 0))
    except (TypeError, ValueError, OverflowError):
        height = fps = bitrate = 0
    return {"height": height if height in GAME_SIZES else 720, "fps": fps if fps in GAME_FPS else 60,
            "bitrate": min(RATE_MAX, max(RATE_MIN, bitrate or 10_000_000)), "fast": raw.get("fast") is not False}


def h264_level(height: int, fps: int) -> str:
    load = GAME_SIZES[height][0] * height * fps
    return "4" if load <= 1280 * 720 * 60 else "4.2" if load <= 1920 * 1080 * 60 else "5.1"


def encoder(codec: str, bitrate: int, name: str = "top", game: dict | None = None) -> str:
    if codec == "h264":
        gop, more, level = 60, "", "4"
        if game:  # débit constant et images complètes rares : pas de pointes qui font attendre
            gop, more, level = game["fps"] * 4, ",video_bitrate_mode=1", h264_level(game["height"], game["fps"])
        return ("video/x-raw,format=NV12 ! "
                f'v4l2h264enc name=enc_{name} '
                f'extra-controls="controls,video_bitrate={bitrate},repeat_sequence_header=1,video_gop_size={gop}{more}" ! '
                f"video/x-h264,level=(string){level} ! h264parse config-interval=-1 ! "
                "rtph264pay config-interval=-1 aggregate-mode=zero-latency pt={pt} ! "
                "application/x-rtp,media=video,encoding-name=H264,payload={pt},clock-rate=90000")
    return ("video/x-raw,format=I420 ! "
            f"vp8enc name=enc_{name} deadline=1 cpu-used={16 if game else 8} threads=4 end-usage=cbr target-bitrate={bitrate} "
            f"keyframe-max-dist={game['fps'] * 4 if game else 60} "
            "lag-in-frames=0 error-resilient=default ! rtpvp8pay pt={pt} ! "
            "application/x-rtp,media=video,encoding-name=VP8,payload={pt},clock-rate=90000")


H264_CAPS: dict[str, str] = {}  # niveau -> ce que l'encodeur de la console annonce (profil), pour l'offre faite au navigateur


def hardware_h264_works(width: int = 1280, height: int = 720, level: str = "4") -> bool:
    Gst.init(None)
    if os.environ.get("OMNITHOR_KVM_TEST") or not Gst.ElementFactory.find("v4l2h264enc"):
        return False
    try:
        pipe = Gst.parse_launch(f"videotestsrc num-buffers=10 ! video/x-raw,format=NV12,width={width},height={height} ! "
                                f"v4l2h264enc ! video/x-h264,level=(string){level} ! h264parse config-interval=-1 ! "
                                "rtph264pay name=pay config-interval=-1 aggregate-mode=zero-latency ! fakesink")
    except GLib.Error:
        return False
    pipe.set_state(Gst.State.PLAYING)
    msg = pipe.get_bus().timed_pop_filtered(5 * Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR)
    caps = pipe.get_by_name("pay").get_static_pad("src").get_current_caps()
    pipe.set_state(Gst.State.NULL)
    works = bool(msg) and msg.type == Gst.MessageType.EOS
    if works and caps:
        found = caps.get_structure(0)
        # sans « level-asymmetry-allowed », Chrome refuse un niveau plus élevé que le sien, et la piste avec
        H264_CAPS[level] = "".join(f",{key}=(string){found.get_string(key)}" for key in ("packetization-mode", "profile-level-id")
                                   if found.get_string(key)) + ",level-asymmetry-allowed=(string)1"
    return works


_checked: dict[tuple, bool] = {}


def fit_game(game: dict, codec: str, works=hardware_h264_works) -> dict:
    """Les réglages demandés, ou les plus proches que l'encodeur de la console accepte."""
    if codec != "h264":
        return game
    for height, fps in ((game["height"], game["fps"]), (game["height"], min(60, game["fps"])), (720, min(60, game["fps"]))):
        key = (*GAME_SIZES[height], h264_level(height, fps))
        if key not in _checked:
            _checked[key] = works(*key)
        if _checked[key]:
            return dict(game, height=height, fps=fps)
    return dict(game, height=720, fps=min(60, game["fps"]))


def direct_video(name: str, src: dict, codec: str, payload: int, game: dict | None, fast: bool) -> str:
    """Rien d'inutile entre l'écran et l'encodeur. « fast » : gamescope prépare lui-même les couleurs, sur la puce graphique."""
    playing = game if name == "top" else None
    width, height, bitrate = OUTPUT[name]
    if playing:
        (width, height), bitrate = GAME_SIZES[game["height"]], game["bitrate"]
    elif name == "top" and codec == "h264":
        width, height, bitrate = 1920, 1080, 8_000_000  # taille d'origine : aucune réduction à calculer
    read = src.get("desc") or f"pipewiresrc path={src.get('path')} do-timestamp=true keepalive-time=100"
    if "desc" not in src:
        read += " ! video/x-raw,format=" + ("NV12" if fast else "BGRx")
    # gamescope n'annonce pas de cadence ; l'encodeur en a besoin pour répartir le débit. Placé avant les
    # conversions : plus loin, cet élément cacherait à celles-ci le format que l'encodeur demande.
    fps = game["fps"] if playing else NORMAL_FPS
    pace = f"capssetter join=true caps=video/x-raw,framerate={fps}/1 ! " if Gst.ElementFactory.find("capssetter") else ""
    return (f"{read} ! identity name=capture_{name} ! queue max-size-buffers=1 max-size-time=0 max-size-bytes=0 leaky=downstream ! "
            f"{pace}videoconvert n-threads=4 ! videoscale n-threads=4 add-borders=true ! "
            f"video/x-raw,width={width},height={height},pixel-aspect-ratio=1/1 ! videoconvert n-threads=4 ! "
            + encoder(codec, bitrate, name, playing).replace("{pt}", str(payload)) + f" ! {OUT.format(name=name)}")


OUT = "appsink name=out_{name} emit-signals=true sync=false async=false max-buffers=600 buffer-list=true"
PAYLOAD = {"top": 96, "bottom": 97}


def desktop_video(found: dict, codec: str, views: dict) -> str:
    """Le bureau de KDE : une seule chaîne pour les deux écrans, que KWin donne souvent en une seule image à découper.
    Une vanne arrête l'écran qui n'est pas regardé, avant tout calcul."""
    parts, workspace = [], found.get("workspace")
    for name in ("top", "bottom"):
        src = found.get(name)
        if not src:
            continue
        width, height, bitrate = OUTPUT[name]
        # sans « keepalive » : ce renvoi d'images ralentit la capture de KWin
        read = src.get("desc") or f"pipewiresrc fd={src.get('fd')} path={src.get('path')} do-timestamp=true"
        if not workspace or name == "top":
            read += f" ! identity name=capture_{name}"
        if workspace:  # lu et réduit une seule fois, puis découpé
            if name == "top":
                parts.append(f"{read} ! queue max-size-buffers=2 leaky=downstream ! videorate drop-only=true max-rate=30 ! "
                             f"videoscale n-threads=4 ! video/x-raw,width={workspace[0]},height={workspace[1]},"
                             "pixel-aspect-ratio=1/1 ! tee name=whole")
            left, top, right, bottom = src["crop"]
            read = (f"whole. ! queue max-size-buffers=2 leaky=downstream ! valve name=valve_{name} drop={str(not views[name]).lower()} ! "
                    f"videocrop left={left} top={top} right={right} bottom={bottom}")
        else:
            read += (f" ! queue max-size-buffers=2 leaky=downstream ! valve name=valve_{name} drop={str(not views[name]).lower()} ! "
                     "videorate drop-only=true max-rate=30")
        parts.append(
            f"{read} ! videoconvert n-threads=4 ! videoscale n-threads=4 add-borders=true ! "
            f"video/x-raw,width={width},height={height},pixel-aspect-ratio=1/1 ! videoconvert ! "
            + encoder(codec, bitrate, name).replace("{pt}", str(PAYLOAD[name])) + f" ! {OUT.format(name=name)}")
    return "  ".join(parts)


def rtp_caps(name: str, codec: str, ssrc: int) -> str:
    """Le format des paquets, connu d'avance : la connexion se fait sans attendre une première image."""
    more = H264_CAPS.get("4", ",packetization-mode=(string)1,level-asymmetry-allowed=(string)1") if codec == "h264" else ""
    return (f"application/x-rtp,media=(string)video,encoding-name=(string){codec.upper()},payload=(int){PAYLOAD[name]},"
            f"clock-rate=(int)90000,ssrc=(uint){ssrc}{more}")


AUDIO = (f'appsrc name=in_audio is-live=true format=time caps="{kvm_audio.CAPS}" ! '
         "queue max-size-time=60000000 leaky=downstream ! audioconvert ! opusenc bitrate=128000 frame-size=10 ! rtpopuspay pt=111 ! "
         "application/x-rtp,media=audio,encoding-name=OPUS,payload=111,clock-rate=48000 ! web.")


def link_description(names: list[str], codec: str, ssrcs: dict[str, int]) -> str:
    """La connexion avec le navigateur, sans aucune capture : les paquets lui sont apportés."""
    return "  ".join(["webrtcbin name=web bundle-policy=max-bundle latency=0",
                      *(f'appsrc name=in_{name} is-live=true format=time max-bytes=0 caps="{rtp_caps(name, codec, ssrcs[name])}" ! web.'
                        for name in names), AUDIO])


FIRST_PICTURE_S = 4.0  # sans image au bout de ce temps, la capture est relancée autrement
TRIES = 4
AGAIN_S = 8.0
LINGER_S = 20.0  # un écran qu'on ne regarde plus : sa capture attend un peu, pour un aller-retour immédiat


class Capture:
    """La capture et l'encodage d'un écran (ou du bureau entier), démarrés et arrêtés sans toucher à la connexion.

    want(réglages) ou want(None) : un fil dédié s'en occupe, et relance la capture si aucune image ne vient.
    """

    def __init__(self, names: tuple, describe, deliver, nudge=lambda name: None, base=lambda: 0, limit: bool = True,
                 shift=lambda name, amount: None) -> None:
        self.names, self.describe, self.deliver, self.nudge = names, describe, deliver, nudge
        self.shift, self._unknown_shift = shift, set(names)
        self.base, self.limit = base, limit  # base : l'origine du temps, la même que celle de la connexion
        self.pipe = None
        self.counts: dict[str, int] = {}
        self.delays: list[float] = []
        self.error = ""
        self.gave_up = False
        self.busy_since: float | None = None  # une opération de GStreamer en cours : le serveur surveille qu'elle finisse
        self._entered: dict = {}
        self._waiting = set(names)  # écrans dont le navigateur attend une image complète
        self._first: set[str] = set()  # écrans dont une image est sortie de l'encodeur depuis le démarrage
        self._sequence: dict[str, int] = {}
        self._wanted, self._running, self._closed = None, None, False
        self._handlers: list = []
        self._share_failed = False
        self._leave_at: float | None = None  # écran caché : le moment d'arrêter sa capture
        self.still = False  # la capture marche, mais l'écran est immobile et n'a encore rien envoyé
        self._watch = capture_stall.Watch(capture_stall.poker()) if limit and names == ("top",) else None
        self._feed = top_feed.Writer() if self._watch else None  # les cases de l'écran du bas reçoivent l'image d'ici
        self._change = threading.Condition()
        self._thread = threading.Thread(target=self._run, name="kvm-capture", daemon=True)
        self._thread.start()

    # -- demandes, depuis n'importe quel fil ------------------------------------------------------------------
    def want(self, settings: dict | None, linger: float = 0.0) -> None:
        with self._change:
            if settings is None and linger and isinstance(self._running, dict) and self._wanted is not None:
                self._leave_at = time.monotonic() + linger
            else:
                self._wanted, self._leave_at = settings, None
            self.gave_up = False
            self._change.notify()

    def restart(self) -> None:
        with self._change:
            self._running = ("à relancer",)
            self._change.notify()

    def close(self) -> None:
        with self._change:
            self._closed = True
            self._change.notify()

    def join(self, timeout: float) -> bool:
        self._thread.join(timeout)
        return not self._thread.is_alive()

    def ask_picture(self) -> None:
        """Le navigateur vient de se connecter, ou a perdu le fil : lui donner une image complète."""
        pipe = self.pipe
        for name in self.names:
            self._waiting.add(name)
            sink = pipe and pipe.get_by_name(f"out_{name}")
            if sink:
                sink.send_event(Gst.Event.new_custom(
                    Gst.EventType.CUSTOM_UPSTREAM, Gst.Structure.new_from_string("GstForceKeyUnit,all-headers=(boolean)true")))

    # -- le fil ------------------------------------------------------------------------------------------------
    def _run(self) -> None:
        tries, began, nudged, again_at = 0, 0.0, 0.0, 0.0
        while True:
            with self._change:
                if not self._closed and self._wanted == self._running:
                    self._change.wait(0.1 if self._running and not self._complete() else 0.25 if self._running and self._watch else 1.0)
                now = time.monotonic()
                if self._leave_at and now > self._leave_at:
                    self._wanted, self._leave_at = None, None
                wanted, closed = self._wanted, self._closed
            if not closed and self.pipe and self._turn_valves(wanted):
                began, nudged = now, 0.0
                continue
            if closed or wanted != self._running:
                self._guard(self._stop)
                if self._feed and (closed or wanted is None):
                    self._feed.close()
                if closed:
                    return
                self._running, tries, began, nudged = wanted, 0, now, 0.0
                if wanted is not None:
                    self._claim()
                    self._guard(self._start, wanted, 0)
                    began = time.monotonic()
                continue
            if wanted is None or self.gave_up and now < again_at:
                continue
            if self._feed and not self.gave_up:
                if not self._complete() and now - began < top_feed.STARTING_S:
                    self._feed.beat()  # la suite dépend des images : voir _limiter
                if not self._feed.owned and top_feed.claimed():  # une case finissait de lâcher
                    self._feed.owned = self._feed.lock.take(fcntl.LOCK_EX)
            if self.gave_up:
                self._claim()
                self._guard(self._start, wanted, 0)
                self.gave_up, tries, began, nudged = False, 0, time.monotonic(), 0.0
                continue
            broken = self._failure()
            if self._complete() and not broken:
                tries, self.still = 0, False
                if self._watch and self._watch.step():  # bloquée : voir capture_stall
                    self._guard(self._stop)
                    time.sleep(self._watch.pause())
                    self._guard(self._start, wanted, 0)
                    began, nudged = time.monotonic(), 0.0
                continue
            # Raccordée mais sans image : l'écran est immobile. Une seule relance, avec l'autre format, puis on patiente.
            linked = not broken and all(self._linked(name) for name in self._active())
            self.still = linked and tries > 0
            if broken or now - began > FIRST_PICTURE_S and not (linked and tries):
                tries = max(tries + 1, 2 if linked else 0)
                if tries >= TRIES:
                    self.error, self.gave_up = broken or "aucune image", True
                    self._guard(self._stop)  # rien ne vient : rendre l'écran aux cases, et réessayer plus tard
                    if self._feed:
                        self._feed.close()
                    again_at = time.monotonic() + AGAIN_S
                    continue
                self._guard(self._stop)
                self._guard(self._start, wanted, tries)
                began, nudged = time.monotonic(), 0.0
            elif now - nudged > 0.3:  # gamescope n'envoie une image que si le contenu change
                nudged = now
                for name in self._active():
                    if name not in self._first:
                        try:
                            self.nudge(name)
                        except Exception:  # un écran qu'on n'arrive pas à réveiller se réveillera tout seul
                            pass

    def _claim(self) -> None:
        if self._feed:
            self._feed.claim()

    def _turn_valves(self, wanted: dict | None) -> bool:
        """Le bureau : changer d'écran ouvre ou ferme une vanne, la capture continue."""
        before = self._running.get("views") if isinstance(self._running, dict) else None
        if not (wanted and before and wanted != self._running and wanted.get("views")):
            return False
        for name, shown in wanted["views"].items():
            self.pipe.get_by_name(f"valve_{name}").set_property("drop", not shown)
            if shown and not before.get(name):
                self._first.discard(name)
                self._waiting.add(name)
        self._running = wanted
        return True

    def _guard(self, action, *args) -> None:
        self.busy_since = time.monotonic()
        try:
            action(*args)
        except Exception as err:
            self.error = str(err)[:200]
        finally:
            self.busy_since = None

    def _active(self) -> list[str]:
        shown = self._running.get("views") if isinstance(self._running, dict) else None
        return [name for name in self.names if shown is None or shown.get(name)]

    def _linked(self, name: str) -> bool:
        source = self.pipe and self.pipe.get_by_name(f"capture_{name}")
        return bool(source and source.get_static_pad("src").get_current_caps())

    def _complete(self) -> bool:
        return all(name in self._first for name in self._active())

    def _failure(self) -> str:
        message = self.pipe and self.pipe.get_bus().pop_filtered(Gst.MessageType.ERROR | Gst.MessageType.EOS)
        if not self.pipe:
            return self.error or "capture non démarrée"
        if not message:
            return ""
        return message.parse_error()[0].message[:200] if message.type == Gst.MessageType.ERROR else "fin de la capture"

    def _start(self, settings: dict, attempt: int) -> None:
        self._first, self._waiting, self._entered = set(), set(self.names), {}
        self._unknown_shift = set(self.names)
        if self._watch:
            self._watch.last = None
        pipe = Gst.parse_launch(self.describe(self.names, settings, attempt))
        # l'horloge du système, jamais celle d'un flux : gamescope arrête la sienne quand l'image est immobile
        pipe.use_clock(Gst.SystemClock.obtain())
        # Écran immobile : pipewiresrc renvoie la dernière image datée de l'heure absolue de l'horloge, et non du temps
        # écoulé. Pour gamescope, on compte donc le temps depuis zéro ; sinon les images suivantes, « plus vieilles » de
        # plusieurs heures, sont toutes jetées et l'image reste figée.
        pipe.set_start_time(Gst.CLOCK_TIME_NONE)
        pipe.set_base_time(self.base())
        for name in self.names:
            sink = pipe.get_by_name(f"out_{name}")
            if not sink:
                continue
            pay = pipe.get_by_name(f"pay_{name}")
            if name in self._sequence:  # la suite de la même piste, pour le navigateur
                pay.set_property("seqnum-offset", self._sequence[name])
            self._on(sink, "new-sample", self._sample, name)
            encoder_, source = pipe.get_by_name(f"enc_{name}"), pipe.get_by_name(f"capture_{name}")
            self._probe(encoder_, Gst.PadProbeType.BUFFER, self._encoded, name)
            self._probe(encoder_, Gst.PadProbeType.EVENT_UPSTREAM, self._asked, name)
            if source:
                fps = (settings.get("game") or {}).get("fps", NORMAL_FPS) if name == "top" else NORMAL_FPS
                self._probe(source, Gst.PadProbeType.BUFFER, self._limiter(name, fps) if self.limit else self._seen, name)
        self.pipe = pipe
        if pipe.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            raise RuntimeError(self._failure() or "capture refusée")

    def _stop(self) -> None:
        """Ne rend la main qu'une fois la capture arrêtée : gamescope ne sert qu'un format à la fois."""
        pipe = self.pipe
        if not pipe:
            return
        pipe.set_state(Gst.State.NULL)
        for name in self.names:
            pay = pipe.get_by_name(f"pay_{name}")
            if pay and name in self._first:
                self._sequence[name] = (pay.get_property("seqnum") + 1) & 0xFFFF
        for release in self._handlers:  # sans cela, rien de cette capture n'est jamais libéré
            release()
        self._handlers.clear()
        self.pipe = None

    def _on(self, element, signal: str, action, *args) -> None:
        ident = element.connect(signal, action, *args)
        self._handlers.append(lambda: element.disconnect(ident))

    def _probe(self, element, kind, action, *args) -> None:
        pad = element.get_static_pad("src")
        ident = pad.add_probe(kind, action, *args)
        self._handlers.append(lambda: pad.remove_probe(ident))

    # -- appelés par GStreamer ---------------------------------------------------------------------------------
    def _sample(self, sink, name: str) -> Gst.FlowReturn:
        sample = sink.emit("pull-sample")
        if sample:
            packets = sample.get_buffer_list()
            first = packets.get(0) if packets else sample.get_buffer()
            if name in self._unknown_shift and first and first.pts != Gst.CLOCK_TIME_NONE:
                # certains encodeurs décalent toutes leurs dates (x264 : de 1000 heures) et l'indiquent à part
                self._unknown_shift.discard(name)
                running = sample.get_segment().to_running_time(Gst.Format.TIME, first.pts)
                self.shift(name, first.pts - running if running != Gst.CLOCK_TIME_NONE else 0)
            self.deliver(name, sample)
        return Gst.FlowReturn.OK

    def _add(self, name: str) -> None:
        self.counts[name] = self.counts.get(name, 0) + 1

    def _seen(self, _pad, _info, name: str):
        self._add(f"capture_{name}")
        return Gst.PadProbeReturn.OK

    def _asked(self, _pad, info, name: str):
        """Le navigateur redemande une image complète : ne pas attendre que l'écran bouge."""
        if info.get_event().type == Gst.EventType.CUSTOM_UPSTREAM:
            self._waiting.add(name)
        return Gst.PadProbeReturn.OK

    def _encoded(self, _pad, info, name: str):
        self._add(f"envoi_{name}")
        began = self._entered.pop(info.get_buffer().pts, None) if name == "top" else None
        if began:
            self.delays.append(time.monotonic() - began)
            del self.delays[:-500]
        self._first.add(name)
        self._waiting.discard(name)
        return Gst.PadProbeReturn.OK

    def _share(self, pad, buffer) -> None:
        """Dépose l'image pour les cases « Carte » et « Écran du haut »."""
        try:
            shape = GstVideo.VideoInfo.new_from_caps(pad.get_current_caps())
            meta = GstVideo.buffer_get_video_meta(buffer)
            planes = shape.finfo.n_planes
            offsets, strides = (meta.offset[:planes], meta.stride[:planes]) if meta else (shape.offset[:planes], shape.stride[:planes])
            ok, data = buffer.map(Gst.MapFlags.READ)
            if ok:
                try:
                    self._feed.put(data.data, shape.finfo.name, shape.width, shape.height, offsets, strides)
                finally:
                    buffer.unmap(data)
        except Exception as err:  # jamais au prix de l'image envoyée au navigateur
            if not self._share_failed:
                self._share_failed = True
                print(f"omnithor: image non partagée : {err}", file=sys.stderr, flush=True)

    def _limiter(self, name: str, fps: int):
        """Limite les images par seconde sans en retenir aucune, et tait celles que pipewiresrc répète quand rien ne bouge."""
        period, due, last, sent_at, missed = 1.0 / fps, 0.0, None, 0.0, False

        def enter(pad, info, _name):
            nonlocal due, last, sent_at, missed
            now, buffer = time.monotonic(), info.get_buffer()
            repeated = buffer.offset != Gst.BUFFER_OFFSET_NONE and buffer.offset == last  # gamescope numérote ses images
            last = buffer.offset
            if self._watch and not repeated:
                self._watch.saw()
            if self._feed:
                self._feed.beat()
            if self._feed and self._feed.due(repeated):
                self._share(pad, buffer)
            if repeated:
                if not missed and name not in self._waiting and now - sent_at < REPEAT_S:
                    return Gst.PadProbeReturn.DROP
            elif now < due - 0.3 * period:
                missed = True  # si plus rien ne vient, la répétition montrera cette image
                return Gst.PadProbeReturn.DROP
            due, sent_at, missed = max(due + period, now), now, False
            self._add(f"capture_{name}")
            if name == "top":
                if len(self._entered) > 200:
                    self._entered.clear()
                self._entered[buffer.pts] = now
            return Gst.PadProbeReturn.OK

        return enter


class Session:
    """Une connexion WebRTC. La console fait l'offre, le navigateur répond ; la saisie passe par un canal de données.

    La connexion porte toujours les deux écrans. Ce que l'on regarde (show) ne change que les captures en marche.
    """

    def __init__(self, found: dict, codec: str, on_message, on_closed, view: str = "both", game: dict | None = None,
                 cursor_hidden=None, fast: bool = True, nudge=lambda name: None, locate=None) -> None:
        self.cursor_hidden = cursor_hidden  # mode jeu : fonction qui dit si le jeu cache son curseur
        self.on_message, self.on_closed, self.closed = on_message, on_closed, False
        self.codec, self.found, self.locate = codec, found, locate
        self.names = [name for name in ("top", "bottom") if name in found]
        self.tracks = [*self.names, "audio"]
        self.desktop = any(isinstance(s, dict) and "fd" in s for s in found.values()) or "workspace" in found
        self.game, self.view, self.fast = game, view, fast
        self.error = ""
        self._ready = False  # le navigateur est connecté : avant, les paquets s'entasseraient
        self._bitrate: int | None = None
        self._ssrc = {name: 1 + int.from_bytes(os.urandom(4), "big") % 0xFFFFFFF0 for name in self.names}
        self._stamp = {name: int.from_bytes(os.urandom(4), "big") % 0xFFFFFFF0 for name in self.names}
        self._handlers: list = []
        self.pipe = Gst.parse_launch(link_description(self.names, codec, self._ssrc))
        self.pipe.use_clock(Gst.SystemClock.obtain())
        if not self.desktop:  # le même temps que les captures de gamescope
            self.pipe.set_start_time(Gst.CLOCK_TIME_NONE)
            self.pipe.set_base_time(0)
        self.web = self.pipe.get_by_name("web")
        self._inputs = {name: self.pipe.get_by_name(f"in_{name}") for name in self.names}
        self._audio, self._audio_at = self.pipe.get_by_name("in_audio"), None
        self.sound = kvm_audio.Sound(self._push_audio, found.get("audio"))
        self._stopping: threading.Thread | None = None
        self.channel = self.mouse = None
        self.since = time.monotonic()
        self.connected_at: float | None = None
        groups = [tuple(self.names)] if self.desktop else [(name,) for name in self.names]
        self.captures = [Capture(names, self._describe, self._deliver, nudge, self.pipe.get_base_time, not self.desktop, self._shift)
                         for names in groups]

    # -- ce que l'on regarde -----------------------------------------------------------------------------------
    def show(self, view: str, game: dict | None, fast: bool) -> None:
        """Change d'écran ou de mode sans couper la connexion."""
        self.view, self.game, self.fast = view, None if self.desktop else game, fast
        self._bitrate = None
        for capture in self.captures:
            if self.desktop:
                capture.want({"views": {name: view in ("both", name) for name in self.names}})
            elif view in ("both", capture.names[0]):
                top = capture.names[0] == "top"
                capture.want({"game": dict(self.game) if self.game and top else None, "fast": bool(self.fast)})
            else:
                capture.want(None, 0.0 if self.game else LINGER_S)

    def _describe(self, names: tuple, settings: dict, attempt: int) -> str:
        """La chaîne de capture. À la troisième tentative, sans la conversion faite par gamescope."""
        if attempt and self.locate:  # les écrans ont pu changer de numéro
            fresh = self.locate()
            self.found.update({name: fresh[name] for name in self.names if name in fresh})
        if self.desktop:
            text = desktop_video(self.found, self.codec, settings["views"])
        else:
            name, game = names[0], settings["game"]
            fast = (game["fast"] if game else settings["fast"]) and attempt < 2
            text = direct_video(name, self.found[name], self.codec, PAYLOAD[name], game, fast)
        for name in names:
            kind = "rtph264pay" if self.codec == "h264" else "rtpvp8pay"
            at = text.index(kind, text.index(f"name=enc_{name}")) + len(kind)
            text = f"{text[:at]} name=pay_{name} ssrc={self._ssrc[name]} timestamp-offset={self._stamp[name]}{text[at:]}"
        return text

    def _shift(self, name: str, amount: int) -> None:
        self._inputs[name].get_static_pad("src").set_offset(-amount)

    def _deliver(self, name: str, sample) -> None:
        if not self._ready or self.closed:
            return
        packets = sample.get_buffer_list()
        if packets:
            self._inputs[name].emit("push-buffer-list", packets)
        elif sample.get_buffer():
            self._inputs[name].emit("push-buffer", sample.get_buffer())

    def refresh(self) -> None:
        """L'image n'arrive pas dans le navigateur : relancer les captures."""
        for capture in self.captures:
            capture.restart()

    @property
    def stuck_for(self) -> float:
        """Depuis combien de temps une opération de capture ne se termine pas."""
        now = time.monotonic()
        return max((now - began for began in (c.busy_since for c in self.captures) if began), default=0.0)

    # -- connexion ---------------------------------------------------------------------------------------------
    def _on(self, thing, signal: str, action) -> None:
        ident = thing.connect(signal, action)
        self._handlers.append(lambda: thing.disconnect(ident))

    def _probe(self, pad, kind, action, *args) -> None:
        ident = pad.add_probe(kind, action, *args)
        self._handlers.append(lambda: pad.remove_probe(ident))

    def offer(self, timeout: float = 6.0) -> str:
        for i, name in enumerate(self.tracks):
            trans = self.web.emit("get-transceiver", i)
            if trans:
                trans.set_property("direction", GstWebRTC.WebRTCRTPTransceiverDirection.SENDONLY)
                if name == "top":  # un paquet perdu est renvoyé, sans attendre une image complète
                    trans.set_property("do-nack", True)
                sender = trans.get_property("sender")  # Wi-Fi : passer devant les téléchargements
                if sender and sender.find_property("priority"):
                    sender.set_property("priority", GstWebRTC.WebRTCPriorityType.HIGH)
        for name in self.names:
            pad = self._inputs[name].get_static_pad("src")
            self._probe(pad, Gst.PadProbeType.EVENT_UPSTREAM, self._upstream, name)
            rtp_delay.no_wait(pad)
        self.pipe.set_state(Gst.State.PAUSED)
        self.channel = self.web.emit("create-data-channel", "input", None)
        if not self.channel:
            raise RuntimeError("Canal de saisie impossible à créer")
        self._on(self.channel, "on-message-string", self._receive)
        self._on(self.channel, "on-close", lambda _c: self.close())
        # la souris du mode jeu : un message perdu ne retient pas les suivants
        options = Gst.Structure.new_from_string("options,ordered=(boolean)false,max-retransmits=(int)0")
        self.mouse = self.web.emit("create-data-channel", "mouse", options)
        if self.mouse:
            self._on(self.mouse, "on-message-string", self._receive)
        if self.cursor_hidden:
            threading.Thread(target=self._watch_cursor, name="kvm-cursor", daemon=True).start()
        self._on(self.web, "notify::connection-state", self._state)
        self.pipe.set_state(Gst.State.PLAYING)
        self.show(self.view, self.game, self.fast)  # les captures démarrent pendant que la connexion se fait
        self.sound.push(bytes(48000 * 4 // 25))  # 40 ms de silence : la piste son existe même si rien ne joue
        self.sound.start()
        # les formats doivent être connus avant l'offre, sinon une piste manque
        deadline = time.monotonic() + timeout
        while not all(p.get_current_caps() for p in list(self.web.sinkpads)) and time.monotonic() < deadline:
            msg = self.pipe.get_bus().pop_filtered(Gst.MessageType.ERROR)
            if msg:
                raise RuntimeError("Connexion vidéo : " + msg.parse_error()[0].message)
            time.sleep(0.01)
        made = self._ask("create-offer", None, timeout)  # à garder en vie : l'offre lui appartient
        reply = made.get_reply()
        if not reply or not reply.has_field("offer"):
            raise RuntimeError("Offre WebRTC impossible")
        offer = reply.get_value("offer")
        self._ask("set-local-description", offer, timeout)
        deadline = time.monotonic() + timeout
        while self.web.get_property("ice-gathering-state") != GstWebRTC.WebRTCICEGatheringState.COMPLETE:
            if time.monotonic() > deadline:
                break
            time.sleep(0.01)
        return rtp_delay.announce(self.web.get_property("local-description").sdp.as_text())

    def _ask(self, action: str, value, timeout: float = 6.0):
        """Une demande à webrtcbin. Sans réponse, une erreur plutôt qu'une attente sans fin."""
        done = threading.Event()
        promise = Gst.Promise.new_with_change_func(lambda _promise, *_: done.set())
        self.web.emit(action, value, promise)
        if not done.wait(timeout):
            raise RuntimeError("La connexion vidéo ne répond pas")
        return promise

    def _upstream(self, _pad, info, name: str):
        """Image complète redemandée par le navigateur : la demande est passée à l'encodeur."""
        event = info.get_event()
        if event.type == Gst.EventType.CUSTOM_UPSTREAM:
            for capture in self.captures:
                sink = capture.pipe.get_by_name(f"out_{name}") if name in capture.names and capture.pipe else None
                if sink:
                    sink.send_event(Gst.Event.new_custom(Gst.EventType.CUSTOM_UPSTREAM, event.get_structure().copy()))
        return Gst.PadProbeReturn.OK

    def _watch_cursor(self) -> None:
        """Prévient la page quand le curseur du jeu apparaît ou disparaît (deux lectures d'accord : pas de clignotement)."""
        told, before = None, None
        while not self.closed:
            time.sleep(0.12)
            if not self.game:
                told = before = None
                continue
            if not self._ready:
                continue
            hidden = self.cursor_hidden()
            if hidden is not None and hidden == before and hidden != told:
                told = hidden
                self.tell({"t": "cursor", "hidden": hidden})
            before = hidden

    def tell(self, message: dict) -> None:
        """Un mot à la page."""
        channel = self.channel
        if not self.closed and channel and channel.get_property("ready-state") == GstWebRTC.WebRTCDataChannelState.OPEN:
            channel.emit("send-string", json.dumps(message))

    def _push_audio(self, data: bytes) -> None:
        """Date le son au nombre d'échantillons : daté à l'arrivée, par à-coups, le navigateur en jetterait une partie."""
        clock = self.pipe.get_clock()
        now = clock.get_time() - self.pipe.get_base_time() if clock else 0
        if self._audio_at is None or abs(now - self._audio_at) > 80 * Gst.MSECOND:  # début, coupure ou dérive
            self._audio_at = max(0, now)
        buffer = Gst.Buffer.new_wrapped(data)
        buffer.pts, buffer.duration = self._audio_at, len(data) * Gst.SECOND // (48000 * 4)
        self._audio_at += buffer.duration
        self._audio.emit("push-buffer", buffer)

    def _receive(self, channel, text: str) -> None:
        if self.closed:  # tout est déjà relâché : rien ne doit plus s'enfoncer
            return
        if text.startswith('{"t":"ping"') and len(text) < 100:  # mesure du trajet : renvoyé tel quel
            channel.emit("send-string", text)
        elif text.startswith('{"t":"sound"') and len(text) < 100:
            self.sound.wanted('"on":true' in text)
        elif text.startswith('{"t":"rate"') and len(text) < 100:
            try:
                self.set_bitrate(int(json.loads(text)["v"]))
            except (ValueError, KeyError, TypeError, OverflowError):
                pass
        elif text.startswith('{"t":"refresh"') and len(text) < 100:
            self.refresh()
        else:
            self.on_message(text)

    def set_bitrate(self, bitrate: int) -> None:
        """Change le débit de l'image sans couper."""
        pipe = next((c.pipe for c in self.captures if "top" in c.names), None)
        enc = pipe.get_by_name("enc_top") if self.game and pipe else None
        if not enc:
            return
        bitrate = min(RATE_MAX, max(RATE_MIN, bitrate))
        if enc.find_property("target-bitrate"):
            enc.set_property("target-bitrate", bitrate)
        elif enc.find_property("extra-controls"):
            enc.set_property("extra-controls", Gst.Structure.new_from_string(f"controls,video_bitrate=(int){bitrate}"))

    def delay_ms(self) -> float | None:
        """Temps moyen entre l'arrivée d'une image et son départ, depuis le dernier appel."""
        delays = []
        for capture in self.captures:
            found, capture.delays = capture.delays, []
            delays += found
        return round(1000 * sum(delays) / len(delays), 1) if delays else None

    def rates(self) -> dict:
        """Images par seconde depuis le dernier appel : lues à la capture et envoyées."""
        now = time.monotonic()
        elapsed, self.since = max(0.1, now - self.since), now
        total: dict[str, int] = {}
        for capture in self.captures:
            counts, capture.counts = capture.counts, {}
            total.update(counts)
        return {name: round(n / elapsed, 1) for name, n in total.items()}

    @property
    def still(self) -> bool:
        return any(capture.still for capture in self.captures)

    def problem(self) -> str:
        """Pourquoi il n'y a pas d'image, si une capture a renoncé."""
        return next((c.error for c in self.captures if c.gave_up), "")

    def answer(self, sdp: str) -> None:
        result, message = GstSdp.SDPMessage.new_from_text(rtp_delay.forget(sdp))
        if result != GstSdp.SDPResult.OK:
            raise ValueError("réponse SDP illisible")
        self._ask("set-remote-description", GstWebRTC.WebRTCSessionDescription.new(GstWebRTC.WebRTCSDPType.ANSWER, message))

    def _state(self, *_) -> None:
        state = self.web.get_property("connection-state")
        if state == GstWebRTC.WebRTCPeerConnectionState.CONNECTED and not self._ready:
            self._ready, self.connected_at = True, time.monotonic()
            for capture in self.captures:
                capture.ask_picture()
        if state in (GstWebRTC.WebRTCPeerConnectionState.FAILED, GstWebRTC.WebRTCPeerConnectionState.CLOSED,
                     GstWebRTC.WebRTCPeerConnectionState.DISCONNECTED):
            self.close()

    @property
    def connected(self) -> bool:
        return not self.closed and self.web.get_property("connection-state") == GstWebRTC.WebRTCPeerConnectionState.CONNECTED

    def close(self, wait: bool = False) -> bool:
        """« wait » : ne rend la main qu'une fois les captures arrêtées ; faux si elles ne s'arrêtent pas."""
        if self.closed:
            stopping = self._stopping
            if wait and stopping:
                stopping.join(CLOSE_S)
            return not (wait and stopping and stopping.is_alive())
        self.closed = True
        self.sound.stop()
        self.on_closed()

        def stop():
            for capture in self.captures:
                capture.close()
            for capture in self.captures:
                capture.join(30.0)
            self.pipe.set_state(Gst.State.NULL)
            for release in self._handlers:  # sans cela, la connexion garde ses fichiers ouverts pour toujours
                release()
            self._handlers.clear()
            self.captures.clear()
            self._inputs.clear()
            gc.collect()

        self._stopping = threading.Thread(target=stop, daemon=True)  # jamais depuis un fil de GStreamer
        self._stopping.start()
        if wait:
            self._stopping.join(CLOSE_S)
            return not self._stopping.is_alive()
        return True
