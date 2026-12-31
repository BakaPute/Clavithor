"""IPKVM : souris, clavier, texte et presse-papiers venant du navigateur."""
from __future__ import annotations

import fcntl
import os
import shutil
import struct
import subprocess
import sys
import threading
import time

import displays
import finger
import ipc_util
import keyboard_layout as kl

SOCKET_PATH = "/run/user/1000/omnithor.sock"

EV_SYN, EV_KEY, EV_REL, EV_ABS = 0, 1, 2, 3
REL_X, REL_Y, REL_HWHEEL, REL_WHEEL = 0, 1, 6, 8
BUTTONS = (0x110, 0x112, 0x111, 0x113, 0x114)  # ordre du navigateur : gauche, milieu, droit, précédent, suivant
ABS_MAX = 32767
UI_SET_EVBIT, UI_SET_KEYBIT, UI_SET_RELBIT, UI_SET_ABSBIT = 0x40045564, 0x40045565, 0x40045566, 0x40045567
UI_DEV_SETUP, UI_ABS_SETUP, UI_DEV_CREATE, UI_DEV_DESTROY = 0x405C5503, 0x401C5504, 0x5501, 0x5502
EVENT = struct.Struct("llHHi")


def _device(name: str, keys=(), rels=(), absolute=()) -> int:
    fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
    for bit, setter, codes in ((EV_KEY, UI_SET_KEYBIT, keys), (EV_REL, UI_SET_RELBIT, rels), (EV_ABS, UI_SET_ABSBIT, absolute)):
        if codes:
            fcntl.ioctl(fd, UI_SET_EVBIT, bit)
            for c in codes:
                fcntl.ioctl(fd, setter, c)
    fcntl.ioctl(fd, UI_DEV_SETUP, struct.pack("=4H80sI", 3, 0x1209, 0x7E02, 1, name.encode(), 0))
    for c in absolute:
        fcntl.ioctl(fd, UI_ABS_SETUP, struct.pack("=H2x6i", c, 0, 0, ABS_MAX, 0, 0, 0))
    fcntl.ioctl(fd, UI_DEV_CREATE)
    return fd


class Devices:
    """Les trois périphériques virtuels. Tout ce qui est enfoncé est mémorisé pour être relâché à la déconnexion."""

    def __init__(self) -> None:
        self.kb = _device("OmniThor KVM clavier", keys=range(1, 249))
        self.mouse = _device("OmniThor KVM souris", keys=BUTTONS, rels=(REL_X, REL_Y, REL_WHEEL, REL_HWHEEL))
        self.tablet = _device("OmniThor KVM pointeur", keys=BUTTONS, absolute=(0, 1))

    def emit(self, fd: int, *events) -> None:
        os.write(fd, b"".join(EVENT.pack(0, 0, *e) for e in events) + EVENT.pack(0, 0, EV_SYN, 0, 0))

    def close(self) -> None:
        for fd in (self.kb, self.mouse, self.tablet):
            try:
                fcntl.ioctl(fd, UI_DEV_DESTROY)
                os.close(fd)
            except OSError:
                pass


def _char_map() -> dict[str, tuple[int, int]]:
    """caractère -> (code touche, modificateur 0 | Maj | AltGr), tiré du clavier AZERTY de l'écran du bas."""
    table: dict[str, tuple[int, int]] = {" ": (kl.KEY_SPACE, 0), "\n": (kl.KEY_ENTER, 0), "\t": (kl.KEY_TAB, 0)}
    layout = kl.KeyboardLayout(0, 0, 1240, 880)
    for row in layout.rows:
        for k in row:
            if k.special or len(k.label) != 1 or k.code in (103, 105, 106, 108):
                continue
            table.setdefault(k.label, (k.code, 0))
            if len(k.shift_label) == 1:
                table.setdefault(k.shift_label, (k.code, kl.KEY_LEFTSHIFT))
            if k.alt_label:
                table.setdefault(k.alt_label, (k.code, kl.KEY_RIGHTALT))
    for dead in "^¨`~":
        table.pop(dead, None)  # touches mortes : elles attendent la lettre suivante
    return table


def keystrokes(text: str) -> tuple[list[tuple[int, int]], int]:
    """La suite de frappes pour ce texte, et le nombre de caractères impossibles à taper."""
    table, out, missed = _char_map(), [], 0
    for ch in text.replace("\r\n", "\n"):
        hit = table.get({"’": "'", "«": '"', "»": '"'}.get(ch, ch))
        if hit:
            out.append(hit)
        else:
            missed += 1
    return out, missed


SILENT_S = 3.0
MAX_TYPED = 5000


class Input:
    def __init__(self, devices=None, geometry=None, warp=None) -> None:
        self.dev = devices or Devices()
        # position de l'écran du haut dans l'ensemble du bureau : x, y, largeur, hauteur en fractions
        self.geometry = geometry or (lambda: (0.0, 0.0, 1.0, 1.0))
        self.warp = warp  # mode jeu : placement absolu par gamescope
        self.finger = None  # mode jeu : doigt virtuel, pour faire défiler Steam
        self.finger_wanted = lambda: True  # faux dans un jeu : le bouton gauche reste alors une souris
        self.finger_mouse = False  # le geste en cours est fait à la souris
        self.press = None  # dans Steam : où le bouton a été enfoncé, tant qu'on ne sait pas si c'est un clic ou un défilement
        self.screen = (1920, 1080)
        self.held: set[tuple[int, int]] = set()
        self.touching = False
        self.visit = 0
        self.heard, self.beats = 0.0, False  # la page dit chaque seconde qu'elle est là, tant qu'elle tient quelque chose
        self.lock = threading.RLock()

    def _key(self, fd: int, code: int, down: bool) -> None:
        self.dev.emit(fd, (EV_KEY, code, 1 if down else 0))
        (self.held.add if down else self.held.discard)((fd, code))

    def handle(self, msg: dict) -> None:
        """Un message du navigateur. Toute valeur hors limites est ignorée ou bornée."""
        kind = msg.get("t")
        with self.lock:
            self.heard = time.monotonic()
            if kind == "here":
                self.beats = True
            elif kind == "k":
                code = int(msg["c"])
                if 1 <= code <= 248:
                    self._key(self.dev.kb, code, bool(msg["d"]))
            elif kind == "b":
                i = int(msg["b"])
                if 0 <= i < len(BUTTONS):
                    fd = self.dev.tablet if msg.get("abs") and not self.warp else self.dev.mouse
                    self._key(fd, BUTTONS[i], bool(msg["d"]))
            elif kind == "m":
                dx, dy = (max(-2000, min(2000, int(msg[a]))) for a in ("dx", "dy"))
                if dx or dy:
                    self.dev.emit(self.dev.mouse, (EV_REL, REL_X, dx), (EV_REL, REL_Y, dy))
            elif kind == "a":
                x, y = (min(1.0, max(0.0, float(msg[a]))) for a in ("x", "y"))
                if self.warp:
                    self.warp.move(x, y)
                    return
                gx, gy, gw, gh = self.geometry()
                self.dev.emit(self.dev.tablet, (EV_ABS, 0, round((gx + x * gw) * ABS_MAX)),
                              (EV_ABS, 1, round((gy + y * gh) * ABS_MAX)))
            elif kind == "w":
                for axis, value in ((REL_WHEEL, -int(msg.get("dy", 0))), (REL_HWHEEL, int(msg.get("dx", 0)))):
                    if value:
                        self.dev.emit(self.dev.mouse, (EV_REL, axis, max(-10, min(10, value))))
            elif kind == "f" and msg.get("p") in ("down", "move", "up"):
                self._finger(msg["p"], float(msg.get("x", 0)), float(msg.get("y", 0)))
            elif kind == "touch" and msg.get("p") in ("down", "move", "up"):
                self._touch(msg["p"], float(msg.get("x", 0)), float(msg.get("y", 0)))
            elif kind == "release":
                self.release_all()

    def _finger(self, phase: str, x: float, y: float) -> None:
        """Le bouton gauche de la page. Dans un jeu : la souris. Dans l'interface Steam : un clic de souris s'il ne bouge
        pas, un doigt s'il tire (Steam ne fait défiler qu'au doigt)."""
        if phase == "down":
            self.finger_mouse = not (self.finger and self.finger_wanted())
            if not self.finger_mouse:
                self.press = (x, y)
                self.handle({"t": "a", "x": x, "y": y})
                return
        if not self.finger_mouse:
            if phase == "move":
                if self.press:
                    if max(abs(x - self.press[0]) * self.screen[0], abs(y - self.press[1]) * self.screen[1]) < finger.DRAG_START_PX:
                        return
                    self.finger.touch(*self.press)  # le doigt part de l'endroit où l'on a appuyé
                    self.press = None
                self.finger.touch(x, y)
            elif self.press:
                self.press = None
                for down in (True, False):
                    self.handle({"t": "b", "b": 0, "d": down, "abs": True})
                    if down:
                        time.sleep(0.03)  # un appui de durée nulle passe parfois inaperçu
            else:
                self.finger.lift()
            return
        if phase != "up":
            self.handle({"t": "a", "x": x, "y": y})
        if phase != "move":
            self.handle({"t": "b", "b": 0, "d": phase == "down", "abs": True})

    def _touch(self, phase: str, x: float, y: float) -> None:
        """L'écran du bas est dessiné par le clavier : le toucher lui est transmis par son socket."""
        self.touching = phase != "up"
        try:
            ipc_util.request(SOCKET_PATH, {"action": "kvm_touch", "phase": phase, "x": min(1.0, max(0.0, x)),
                                           "y": min(1.0, max(0.0, y))}, timeout=1.0)
        except (OSError, ValueError):
            pass

    def nudge(self) -> None:
        """Un aller-retour d'un pixel, pour que l'écran se redessine."""
        with self.lock:
            self.dev.emit(self.dev.mouse, (EV_REL, REL_X, 1))
            self.dev.emit(self.dev.mouse, (EV_REL, REL_X, -1))

    def watch(self) -> None:
        """Réseau coupé : la connexion met une demi-minute à le voir, et tout resterait enfoncé pendant ce temps."""
        with self.lock:
            if self.beats and time.monotonic() - self.heard > SILENT_S:
                self.beats = False
                self.release_all()

    def leave(self) -> None:
        """La page est partie : tout relâcher, et arrêter le texte en cours de frappe."""
        with self.lock:
            self.visit += 1
            self.release_all()

    def release_all(self) -> None:
        with self.lock:
            for fd, code in list(self.held):
                self._key(fd, code, False)
            if self.touching:
                self._touch("up", 0, 0)
            self.press = None
            if self.finger:
                self.finger.lift()

    def type_text(self, text: str, delay: float = 0.008) -> int:
        strokes, missed = keystrokes(text[:MAX_TYPED])
        missed += max(0, len(text) - MAX_TYPED)
        visit = self.visit
        for done, (code, mod) in enumerate(strokes):
            with self.lock:
                if visit != self.visit:  # la page est partie
                    return missed + len(strokes) - done
                if mod:
                    self._key(self.dev.kb, mod, True)
                self._key(self.dev.kb, code, True)
                time.sleep(delay)
                self._key(self.dev.kb, code, False)
                if mod:
                    self._key(self.dev.kb, mod, False)
            time.sleep(delay)
        return missed


def redraw_bottom() -> None:
    """Demande au clavier de redessiner l'écran du bas."""
    try:
        ipc_util.request(SOCKET_PATH, {"action": "redraw"}, timeout=1.0)
    except (OSError, ValueError):
        pass


def desktop_mode() -> bool:
    return os.environ.get("OMNITHOR_DESKTOP") == "1"


def copy_to_thor(text: str) -> bool:
    """Met le texte dans le presse-papiers du bureau (mode bureau uniquement)."""
    if not (desktop_mode() and shutil.which("wl-copy")):
        return False
    env = dict(os.environ, WAYLAND_DISPLAY=os.environ.get("WAYLAND_DISPLAY", "wayland-0"))
    try:
        # wl-copy reste en arrière-plan : ne pas capturer ses sorties, sinon l'appel attend sa fin
        return subprocess.run(["wl-copy"], input=text.encode(), env=env, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=3).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def paste_from_thor() -> str | None:
    """Le texte du presse-papiers de la Thor, ou None si on ne peut pas le lire."""
    if desktop_mode() and shutil.which("wl-paste"):
        cmd, env = ["wl-paste", "--no-newline", "--type", "text"], dict(os.environ)
    else:  # mode jeu : le presse-papiers est celui du Xwayland de l'écran du haut
        code = ("import gi,sys;gi.require_version('Gtk','3.0');from gi.repository import Gtk,Gdk;"
                "t=Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text();sys.stdout.write(t or '')")
        cmd, env = [sys.executable, "-c", code], dict(os.environ, DISPLAY=displays.top(), GDK_BACKEND="x11")
    try:
        res = subprocess.run(cmd, env=env, capture_output=True, timeout=4)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return res.stdout.decode("utf-8", "replace")[:100_000] if res.returncode == 0 else None
