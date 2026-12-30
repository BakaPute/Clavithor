"""IPKVM : capture des deux écrans et du son, envoyés au navigateur en WebRTC."""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import threading
import time

import gi

gi.require_version("Gst", "1.0")
gi.require_version("GstWebRTC", "1.0")
gi.require_version("GstSdp", "1.0")
from gi.repository import Gio, GLib, Gst, GstSdp, GstWebRTC  # noqa: E402

import kvm_audio  # noqa: E402
import rtp_delay  # noqa: E402

PLUGIN_ROOT = os.path.expanduser("~/.local/share/clavithor/gst")
TOKEN_PATH = os.path.expanduser("~/.config/thor-input/kvm/portal-token")


def _run(cmd, **kw) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=True, **kw).stdout


PLUGIN_FOLDER = "usr/lib64/gstreamer-1.0"
PLUGIN_FILE = PLUGIN_FOLDER + "/libgstpipewire.so"


def stock_version(version: str) -> str:
    """La version de Fedora dont Armada est parti : elle ajoute « .armada » à ses propres reconstructions,
    et n'en publie pas le module de capture. 1.6.12-1.fc45.armada -> 1.6.12-1.fc45"""
    return re.sub(r"(\.fc\d+)\..*$", r"\1", version)


def _fetch_plugin(package: str, folder: str) -> None:
    os.makedirs(folder, exist_ok=True)
    _run(["dnf", "download", package], cwd=folder)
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
    say("Téléchargement du module de capture…")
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
        formats = (info.get("params") or {}).get("EnumFormat") or [{}]
        size = formats[0].get("size") or {}
        found.append((size.get("width", 0), obj["id"]))
    return _by_width(found)


def _by_width(found: list[tuple[int, int]]) -> dict:
    found = sorted(found, reverse=True)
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
            return gamescope_sources(_run(["pw-dump"]))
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


def hardware_h264_works(width: int = 1280, height: int = 720, level: str = "4") -> bool:
    Gst.init(None)
    if os.environ.get("CLAVITHOR_KVM_TEST") or not Gst.ElementFactory.find("v4l2h264enc"):
        return False
    pipe = Gst.parse_launch(f"videotestsrc num-buffers=10 ! video/x-raw,format=NV12,width={width},height={height} ! "
                            f"v4l2h264enc ! video/x-h264,level=(string){level} ! fakesink")
    pipe.set_state(Gst.State.PLAYING)
    msg = pipe.get_bus().timed_pop_filtered(5 * Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR)
    pipe.set_state(Gst.State.NULL)
    return bool(msg) and msg.type == Gst.MessageType.EOS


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
            + encoder(codec, bitrate, name, playing).replace("{pt}", str(payload)) + " ! web.")


AUDIO = (f'appsrc name=in_audio is-live=true format=time caps="{kvm_audio.CAPS}" ! '
         "queue max-size-time=60000000 leaky=downstream ! audioconvert ! opusenc bitrate=128000 frame-size=10 ! rtpopuspay pt=111 ! "
         "application/x-rtp,media=audio,encoding-name=OPUS,payload=111,clock-rate=48000 ! web.")


def pipeline_description(found: dict, codec: str, game: dict | None = None, fast: bool = True) -> tuple[str, list[str]]:
    parts, names = ["webrtcbin name=web bundle-policy=max-bundle latency=0"], []
    payload = 96
    workspace = found.get("workspace")
    for name in ("top", "bottom"):
        src = found.get(name)
        if not src:
            continue
        if "fd" not in src and not workspace:  # gamescope ; plus bas, le bureau de KDE
            parts.append(direct_video(name, src, codec, payload, game, game["fast"] if game else fast))
            names.append(name)
            payload += 1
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
            read = f"whole. ! queue max-size-buffers=2 leaky=downstream ! videocrop left={left} top={top} right={right} bottom={bottom}"
        else:
            read += " ! queue max-size-buffers=2 leaky=downstream ! videorate drop-only=true max-rate=30"
        parts.append(
            f"{read} ! videoconvert n-threads=4 ! videoscale n-threads=4 add-borders=true ! "
            f"video/x-raw,width={width},height={height},pixel-aspect-ratio=1/1 ! videoconvert ! "
            + encoder(codec, bitrate, name).replace("{pt}", str(payload)) + " ! web.")
        names.append(name)
        payload += 1
    parts.append(AUDIO)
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


class Session:
    """Une connexion WebRTC. La console fait l'offre, le navigateur répond ; la saisie passe par un canal de données."""

    def __init__(self, found: dict, codec: str, on_message, on_closed, game: dict | None = None,
                 cursor_hidden=None, fast: bool = True) -> None:
        self.cursor_hidden = cursor_hidden  # mode jeu : fonction qui dit si le jeu cache son curseur
        self.on_message, self.on_closed, self.closed = on_message, on_closed, False
        self.game = game
        description, self.tracks = pipeline_description(found, codec, game, fast)
        self.capture = None
        desktop = any(isinstance(s, dict) and "fd" in s for s in found.values())
        if desktop or os.environ.get("CLAVITHOR_KVM_ISOLATE"):
            capture, description = isolate(description, self.tracks)
            self.capture = Gst.parse_launch(capture)
        self.pipe = Gst.parse_launch(description)
        if self.capture:
            self._bridge()
        # l'horloge du système, jamais celle d'un flux : gamescope arrête la sienne quand l'image est immobile
        self.pipe.use_clock(Gst.SystemClock.obtain())
        if not self.capture:
            # Écran immobile : pipewiresrc renvoie la dernière image datée de l'heure absolue de l'horloge, et non du
            # temps écoulé. On compte donc le temps depuis zéro pour les deux ; sinon les images suivantes, « plus
            # vieilles » de plusieurs heures, sont toutes jetées et l'image reste figée.
            self.pipe.set_start_time(Gst.CLOCK_TIME_NONE)
            self.pipe.set_base_time(0)
        self.web = self.pipe.get_by_name("web")
        self._audio, self._audio_at = self.pipe.get_by_name("in_audio"), None
        self.sound = kvm_audio.Sound(self._push_audio, found.get("audio"))
        self._stopping: threading.Thread | None = None
        self._entered, self._delays = {}, []
        self._picture_wanted = True  # le navigateur attend une image complète
        self.channel = self.mouse = None
        self.error = ""
        self.counts: dict[str, int] = {}
        self.since = time.monotonic()

    def offer(self, nudge=lambda: None, timeout: float = 6.0) -> str:
        for i in range(len(self.tracks)):
            trans = self.web.emit("get-transceiver", i)
            if trans:
                trans.set_property("direction", GstWebRTC.WebRTCRTPTransceiverDirection.SENDONLY)
                if self.game and self.tracks[i] == "top":  # un paquet perdu est renvoyé, sans attendre une image complète
                    trans.set_property("do-nack", True)
                sender = trans.get_property("sender")  # Wi-Fi : passer devant les téléchargements
                if sender and sender.find_property("priority"):
                    sender.set_property("priority", GstWebRTC.WebRTCPriorityType.HIGH)
        for name in ("top", "bottom"):
            fps = self.game["fps"] if self.game and name == "top" else NORMAL_FPS
            source = None if self.capture else self.pipe.get_by_name(f"capture_{name}")
            if source:
                self._limit(source, name, fps)
        self._count_frames()
        self.pipe.set_state(Gst.State.PAUSED)
        self.channel = self.web.emit("create-data-channel", "input", None)
        if not self.channel:
            raise RuntimeError("Canal de saisie impossible à créer")
        self.channel.connect("on-message-string", self._receive)
        self.channel.connect("on-close", lambda _c: self.close())
        if self.game:  # la souris : un message perdu ne retient pas les suivants
            options = Gst.Structure.new_from_string("options,ordered=(boolean)false,max-retransmits=(int)0")
            self.mouse = self.web.emit("create-data-channel", "mouse", options)
            if self.mouse:
                self.mouse.connect("on-message-string", self._receive)
            if self.cursor_hidden:
                threading.Thread(target=self._watch_cursor, name="kvm-cursor", daemon=True).start()
        self.web.connect("notify::connection-state", self._state)
        self.pipe.set_state(Gst.State.PLAYING)
        if self.capture:
            self.capture.set_state(Gst.State.PLAYING)
        self.sound.push(bytes(48000 * 4 // 25))  # 40 ms de silence : la piste son existe même si rien ne joue
        self.sound.start()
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
        return rtp_delay.announce(self.web.get_property("local-description").sdp.as_text())

    def _watch_cursor(self) -> None:
        """Prévient la page quand le curseur du jeu apparaît ou disparaît (deux lectures d'accord : pas de clignotement)."""
        told, before = None, None
        while not self.closed:
            time.sleep(0.12)
            if self.channel.get_property("ready-state") != GstWebRTC.WebRTCDataChannelState.OPEN:
                continue
            hidden = self.cursor_hidden()
            if hidden is not None and hidden == before and hidden != told:
                told = hidden
                self.channel.emit("send-string", json.dumps({"t": "cursor", "hidden": hidden}))
            before = hidden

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
        if text.startswith('{"t":"ping"') and len(text) < 100:  # mesure du trajet : renvoyé tel quel
            channel.emit("send-string", text)
        elif text.startswith('{"t":"sound"') and len(text) < 100:
            self.sound.wanted('"on":true' in text)
        elif text.startswith('{"t":"rate"') and len(text) < 100:
            try:
                self.set_bitrate(int(json.loads(text)["v"]))
            except (ValueError, KeyError, TypeError, OverflowError):
                pass
        else:
            self.on_message(text)

    def set_bitrate(self, bitrate: int) -> None:
        """Change le débit de l'image sans couper."""
        enc = self.pipe.get_by_name("enc_top") if self.game else None
        if not enc:
            return
        bitrate = min(RATE_MAX, max(RATE_MIN, bitrate))
        if enc.find_property("target-bitrate"):
            enc.set_property("target-bitrate", bitrate)
        elif enc.find_property("extra-controls"):
            enc.set_property("extra-controls", Gst.Structure.new_from_string(f"controls,video_bitrate=(int){bitrate}"))

    def _limit(self, source, name: str, fps: int) -> None:
        """Limite les images par seconde sans en retenir aucune, et tait celles que pipewiresrc répète quand rien ne bouge."""
        period, due, last, sent_at, missed = 1.0 / fps, 0.0, None, 0.0, False

        def enter(_pad, info):
            nonlocal due, last, sent_at, missed
            now, buffer = time.monotonic(), info.get_buffer()
            repeated = buffer.offset != Gst.BUFFER_OFFSET_NONE and buffer.offset == last  # gamescope numérote ses images
            last = buffer.offset
            if repeated:
                if not missed and not self._picture_wanted and now - sent_at < REPEAT_S:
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

        source.get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, enter)

    def _add(self, name: str) -> None:
        self.counts[name] = self.counts.get(name, 0) + 1

    def delay_ms(self) -> float | None:
        """Temps moyen entre l'arrivée d'une image et son départ, depuis le dernier appel."""
        delays, self._delays = self._delays, []
        return round(1000 * sum(delays) / len(delays), 1) if delays else None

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
        """Compte les images à la sortie de l'encodeur : une fois par image, et non pour chaque paquet du réseau."""
        pipe = self.capture or self.pipe

        def encoded(_pad, info, name):
            self._add(f"envoi_{name}")
            if began := self._entered.pop(info.get_buffer().pts, None) if name == "top" else None:
                self._delays.append(time.monotonic() - began)
                self._picture_wanted = False
            return Gst.PadProbeReturn.OK

        def asked(_pad, info):  # le navigateur redemande une image complète : ne pas attendre que l'écran bouge
            if info.get_event().type == Gst.EventType.CUSTOM_UPSTREAM:
                self._picture_wanted = True
            return Gst.PadProbeReturn.OK

        for name in ("top", "bottom"):
            enc, source = pipe.get_by_name(f"enc_{name}"), self.capture and pipe.get_by_name(f"capture_{name}")
            if enc:
                enc.get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, encoded, name)
                enc.get_static_pad("src").add_probe(Gst.PadProbeType.EVENT_UPSTREAM, asked)
            if source:
                source.get_static_pad("src").add_probe(
                    Gst.PadProbeType.BUFFER, lambda _pad, _info, name=name: (self._add(f"capture_{name}"), Gst.PadProbeReturn.OK)[1])
        for name, pad in zip(self.tracks, self.web.sinkpads):
            if name != "audio":
                rtp_delay.no_wait(pad)

    def rates(self) -> dict:
        """Images par seconde depuis le dernier appel : lues à la capture et envoyées."""
        now = time.monotonic()
        elapsed, self.since = max(0.1, now - self.since), now
        counts, self.counts = self.counts, {}
        return {name: round(n / elapsed, 1) for name, n in counts.items()}

    def answer(self, sdp: str) -> None:
        result, message = GstSdp.SDPMessage.new_from_text(rtp_delay.forget(sdp))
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

    def close(self, wait: bool = False) -> None:
        """« wait » : ne rend la main qu'une fois la capture arrêtée. gamescope ne sert qu'un format à la fois."""
        if self.closed:
            if wait and self._stopping:
                self._stopping.join(4.0)
            return
        self.closed = True
        self.sound.stop()
        self.on_closed()

        def stop():
            if self.capture:
                self.capture.set_state(Gst.State.NULL)
            self.pipe.set_state(Gst.State.NULL)

        self._stopping = threading.Thread(target=stop, daemon=True)  # jamais depuis un fil de GStreamer
        self._stopping.start()
        if wait:
            self._stopping.join(4.0)
