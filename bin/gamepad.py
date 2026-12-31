"""La manette de la Thor, commandée depuis l'écran du bas.

Armada fait passer la vraie manette par InputPlumber, qui accepte aussi des événements envoyés par un programme. Ils
sortent par la même manette virtuelle : le jeu ne voit pas de deuxième joueur. Sticks : -1 à 1, vers le bas = positif."""
from __future__ import annotations

import fcntl
import json
import math
import os
import queue
import re
import socket
import struct
import threading
import time

import finger
import pad_items

SERVICE = "org.shadowblip.InputPlumber"
ROOT = "/org/shadowblip/InputPlumber"
IFACE = "org.shadowblip.Input.CompositeDevice"
STICKS = {"L": "Gamepad:Axis:LeftStick", "R": "Gamepad:Axis:RightStick"}
TRIGGERS = {"L": "LeftTrigger", "R": "RightTrigger"}
WAYS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
# (tangage, roulis, lacet), en radians par seconde
TURNS = {"up": (1, 0, 0), "down": (-1, 0, 0), "left": (0, 0, 1), "right": (0, 0, -1), "rollleft": (0, -1, 0), "rollright": (0, 1, 0)}
TURN_SPEED = 1.6
AGAIN_S = 0.03       # un stick tenu est répété : le moindre frémissement du vrai stick l'effacerait
GYRO_AGAIN_S = 0.01  # le vrai capteur parle sans arrêt


EVENTS = {*STICKS.values(), "Gyroscope:Center", *(f"Gamepad:Trigger:{t}" for t in TRIGGERS.values()),
          *(f"Gamepad:Button:{b}" for b in pad_items.BUTTONS)}
RELAY = "/run/omnithor-pad.sock"


def allowed(event, value) -> bool:
    """Ce que la partie administrateur accepte de transmettre : des boutons et des axes de manette, rien d'autre."""
    if not isinstance(event, str) or event not in EVENTS:
        return False
    if event.startswith("Gamepad:Button:"):
        return isinstance(value, bool)
    numbers = value if isinstance(value, (list, tuple)) else [value]
    size = {"Gamepad:Axis": 2, "Gyroscope:Center": 3, "Gamepad:Trigger": 1}[event if event == "Gyroscope:Center" else event.rsplit(":", 1)[0]]
    return len(numbers) == size and all(isinstance(n, (int, float)) and not isinstance(n, bool) and -10 <= n <= 10 for n in numbers)


class Bus:
    """InputPlumber, par le bus du système. Chaque envoi attend la réponse : à utiliser hors du fil de l'écran."""

    def __init__(self) -> None:
        self._bus = self._path = None
        self.name = self.error = ""

    def _call(self, path: str, iface: str, method: str, args, seconds: float = 1.0):
        from gi.repository import Gio
        return self._bus.call_sync(SERVICE, path, iface, method, args, None, Gio.DBusCallFlags.NO_AUTO_START, int(seconds * 1000), None)

    def find(self) -> bool:
        """La manette, parmi les appareils d'InputPlumber : leur numéro change après une veille ou un branchement."""
        from gi.repository import Gio, GLib
        try:
            self._bus = self._bus or Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            tree = self._call(ROOT, "org.freedesktop.DBus.Introspectable", "Introspect", None).unpack()[0]
            nodes = sorted(set(re.findall(r'<node name="(CompositeDevice\d+)"', tree))) or ["CompositeDevice0"]
            best = None
            for node in nodes:
                path = f"{ROOT}/{node}"
                try:
                    known = self._call(path, "org.freedesktop.DBus.Properties", "GetAll", GLib.Variant("(s)", (IFACE,)), 2.0).unpack()[0]
                except GLib.Error:  # une propriété réservée suffit à tout refuser : le nom seul est public
                    try:
                        ask = GLib.Variant("(ss)", (IFACE, "Name"))
                        known = {"Name": self._call(path, "org.freedesktop.DBus.Properties", "Get", ask, 2.0).unpack()[0]}
                    except GLib.Error as err:
                        self.error = err.message
                        continue
                able = "Gamepad:Button:South" in (known.get("TargetCapabilities") or known.get("Capabilities") or [])
                if best is None or able and not best[0]:
                    best = (able, path, str(known.get("Name") or node))
            if best:
                _, self._path, self.name = best
                return True
            self.error = self.error or "aucune manette chez InputPlumber"
        except GLib.Error as err:
            self.error = err.message
        return False

    def send(self, event: str, value) -> bool:
        from gi.repository import GLib
        if not self._path and not self.find():
            return False
        kind = "b" if isinstance(value, bool) else "ad" if isinstance(value, (tuple, list)) else "d"
        args = GLib.Variant("(sv)", (event, GLib.Variant(kind, value)))
        for again in (False, True):
            try:
                self._call(self._path, IFACE, "SendEvent", args)
                self.error = ""
                return True
            except GLib.Error as err:  # l'appareil a pu changer de numéro
                self.error = err.message
                if again or not self.find():
                    return False
        return False


class Relay:
    """Côté administrateur : transmet à InputPlumber ce que demande l'écran du bas. InputPlumber demande son avis au
    service des autorisations à chaque événement ; l'administrateur, lui, passe toujours, et sans remplir le journal."""

    def __init__(self, owner: int, path: str = RELAY, bus=None) -> None:
        self.path, self.bus = path, bus or Bus()
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        old = os.umask(0o177)
        try:
            self.server.bind(path)
        finally:
            os.umask(old)
        os.chown(path, owner, -1)
        self.server.listen(2)
        threading.Thread(target=self._serve, name="pad-relay", daemon=True).start()

    def _serve(self) -> None:
        while True:
            try:
                link, _ = self.server.accept()
            except OSError:
                return
            threading.Thread(target=self._talk, args=(link,), daemon=True).start()

    def _talk(self, link: socket.socket) -> None:
        rest, told = b"", None
        with link:
            while True:
                try:
                    data = link.recv(16384)
                except OSError:
                    return
                if not data or len(rest) > 65536:
                    return
                *lines, rest = (rest + data).split(b"\n")
                for event, value in latest(lines):
                    ok = self.bus.find() if event is None else self.bus.send(event, value)
                    now = {"ok": ok, "name": self.bus.name, "error": "" if ok else self.bus.error[:200]}
                    if now != told or event is None:
                        told = now
                        try:
                            link.sendall(json.dumps(now).encode() + b"\n")
                        except OSError:
                            return

    def close(self) -> None:
        self.server.close()
        try:
            os.unlink(self.path)
        except OSError:
            pass


def latest(lines) -> list[tuple]:
    """Les demandes d'un paquet. D'un axe répété, seule la dernière position compte ; un bouton n'est jamais sauté."""
    found: list[tuple] = []
    for line in lines:
        try:
            asked = json.loads(line)
            event, value = asked["e"], asked.get("v")
        except (ValueError, KeyError, TypeError):
            continue
        if event is not None and not allowed(event, value):
            continue
        axis = event is not None and not event.startswith("Gamepad:Button:")
        if axis:  # depuis le dernier bouton : l'ordre entre un bouton et un stick, lui, compte
            for i in range(len(found) - 1, -1, -1):
                if found[i][0] == event:
                    del found[i]
                    break
                if found[i][0] is None or found[i][0].startswith("Gamepad:Button:"):
                    break
        found.append((event, value))
    return found


class ApartPad:
    """Une deuxième manette, de type Xbox 360, si celle de la Thor n'est pas joignable. Le jeu la voit à part."""

    KEYS = {"South": 0x130, "East": 0x131, "West": 0x133, "North": 0x134, "LeftBumper": 0x136, "RightBumper": 0x137, "Select": 0x13A,
            "Start": 0x13B, "Guide": 0x13C, "LeftStick": 0x13D, "RightStick": 0x13E}
    HATS = {"DPadLeft": (0x10, -1), "DPadRight": (0x10, 1), "DPadUp": (0x11, -1), "DPadDown": (0x11, 1)}
    AXES = {STICKS["L"]: (0x00, 0x01), STICKS["R"]: (0x03, 0x04)}
    PULLS = {"Gamepad:Trigger:LeftTrigger": 0x02, "Gamepad:Trigger:RightTrigger": 0x05}

    def __init__(self, fd: int | None = None) -> None:
        self.fd = self._create() if fd is None else fd

    def _create(self) -> int:
        fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
        try:
            fcntl.ioctl(fd, finger.UI_SET_EVBIT, finger.EV_KEY)
            for code in self.KEYS.values():
                fcntl.ioctl(fd, finger.UI_SET_KEYBIT, code)
            fcntl.ioctl(fd, finger.UI_SET_EVBIT, finger.EV_ABS)
            axes = [(c, -32768, 32767, 16, 128) for pair in self.AXES.values() for c in pair]
            axes += [(c, 0, 255, 0, 0) for c in self.PULLS.values()] + [(0x10, -1, 1, 0, 0), (0x11, -1, 1, 0, 0)]
            for code, *_ in axes:
                fcntl.ioctl(fd, finger.UI_SET_ABSBIT, code)
            fcntl.ioctl(fd, finger.UI_DEV_SETUP, struct.pack("=4H80sI", 3, 0x045E, 0x028E, 0x110, b"Microsoft X-Box 360 pad", 0))
            for code, low, high, fuzz, flat in axes:
                fcntl.ioctl(fd, finger.UI_ABS_SETUP, struct.pack("=H2x6i", code, 0, low, high, fuzz, flat, 0))
            fcntl.ioctl(fd, finger.UI_DEV_CREATE)
        except OSError:
            os.close(fd)
            raise
        return fd

    def events(self, event: str, value) -> list[tuple[int, int, int]]:
        name = event.rsplit(":", 1)[1]
        if event in self.AXES:
            return [(finger.EV_ABS, code, round(max(-1.0, min(1.0, v)) * 32767)) for code, v in zip(self.AXES[event], value)]
        if event in self.PULLS:
            return [(finger.EV_ABS, self.PULLS[event], round(max(0.0, min(1.0, value)) * 255))]
        if name in self.HATS:
            code, way = self.HATS[name]
            return [(finger.EV_ABS, code, way if value else 0)]
        return [(finger.EV_KEY, self.KEYS[name], int(value))] if name in self.KEYS and event.startswith("Gamepad:Button:") else []

    def send(self, event: str, value) -> None:
        events = self.events(event, value)
        if events:
            os.write(self.fd, b"".join(finger.EVENT.pack(0, 0, *e) for e in events) + finger.EVENT.pack(0, 0, finger.EV_SYN, 0, 0))

    def close(self) -> None:
        try:
            fcntl.ioctl(self.fd, finger.UI_DEV_DESTROY)
        except OSError:
            pass
        os.close(self.fd)


class Link:
    """Le chemin vers la manette, vu de l'écran du bas : la partie administrateur, sinon le bus directement, sinon une
    manette à part. send() ne bloque jamais."""

    def __init__(self, on_change=lambda: None, path: str = RELAY, bus=Bus, apart=ApartPad) -> None:
        self.on_change, self.path, self._new_bus, self._new_apart = on_change, path, bus, apart
        self.way = ""            # "relay", "bus" ou "apart"
        self.name = self.error = ""
        self.forced = False      # manette à part, choisie par l'utilisateur
        self._jobs: queue.Queue = queue.Queue()
        self._apart = self._socket = self._bus = None
        self._thread: threading.Thread | None = None
        self._try_at = self._open_at = 0.0

    def ready(self) -> bool:
        """Se prépare sans attendre ; vrai dès qu'un chemin marche."""
        if not self.way and time.monotonic() >= self._try_at:
            self._try_at = time.monotonic() + 5
            self._put(None, None)
        return bool(self.way)

    def send(self, event: str, value) -> None:
        self._put(event, value)

    def _put(self, event, value) -> None:
        self._jobs.put((event, value))
        if self._thread is None:
            self._thread = threading.Thread(target=self._work, name="pad-link", daemon=True)
            self._thread.start()

    def force(self, apart: bool) -> None:
        self.forced, self._socket, self.way, self._try_at = apart, None, "", 0.0
        self.ready()

    def _set(self, way: str, name: str = "", error: str = "") -> None:
        if (way, name, error) != (self.way, self.name, self.error):
            self.way, self.name, self.error = way, name, error
            self.on_change()

    def _open(self) -> None:
        """Choisit un chemin."""
        problem = ""
        if self._apart and not self.forced:  # la vraie manette d'abord ; pas deux manettes dans le jeu
            self.close()
        if not self.forced:
            try:
                link = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                link.settimeout(6)
                link.connect(self.path)
                link.sendall(b'{"e": null}\n')
                said = json.loads(link.makefile("rb").readline() or b"{}")
                if said.get("ok"):
                    link.settimeout(1)
                    self._socket = link
                    threading.Thread(target=self._listen, args=(link,), daemon=True).start()
                    return self._set("relay", said.get("name", ""))
                problem = said.get("error", "")
                link.close()
            except (OSError, ValueError) as err:
                problem = str(err)
            self._bus = self._new_bus()
            if self._bus.find():
                return self._set("bus", self._bus.name)
            problem = self._bus.error or problem
        try:
            self._apart = self._apart or self._new_apart()
            self._set("apart", "", problem)
        except OSError as err:
            self._set("", "", problem or str(err))

    def _listen(self, link: socket.socket) -> None:
        """La partie administrateur dit si un envoi a été refusé."""
        link.settimeout(None)
        try:
            for line in link.makefile("rb"):
                said = json.loads(line)
                if not said.get("ok") and self._socket is link:
                    self._refused(said.get("error", ""))
        except (OSError, ValueError):
            pass
        if self._socket is link:  # Decky redémarre
            self._socket, self.way = None, ""

    def _refused(self, error: str) -> None:
        self._socket = self._bus = None
        try:
            self._apart = self._apart or self._new_apart()
            self._set("apart", "", error)
        except OSError:
            self._set("", "", error)

    def _work(self) -> None:
        while True:
            event, value = self._jobs.get()
            if not self.way and (event is None or time.monotonic() >= self._open_at):
                self._open()
                self._open_at = time.monotonic() + 3  # sans manette, chaque appui n'attend pas à nouveau
            if event is None or not self.way:
                continue
            try:
                if self.way == "relay" and self._socket:
                    self._socket.sendall(json.dumps({"e": event, "v": value}).encode() + b"\n")
                elif self.way == "bus" and not self._bus.send(event, value):
                    self._refused(self._bus.error)
                if self.way == "apart":
                    self._apart.send(event, value)
            except OSError:
                self._socket, self.way = None, ""

    def close(self) -> None:
        if self._apart:
            self._apart.close()
            self._apart = None


class Gamepad:
    def __init__(self, bus=None) -> None:
        self.bus = bus or Link()
        self.buttons: set[str] = set()
        self.ways: dict[str, set[str]] = {"L": set(), "R": set()}
        self.free: dict[str, tuple] = {}  # stick à l'écran : sa position exacte
        self.turns: set[str] = set()
        self._lock = threading.RLock()
        self._thread: threading.Thread | None = None

    def ready(self) -> bool:
        return self.bus.ready()

    def button(self, name: str, down: bool) -> None:
        with self._lock:
            (self.buttons.add if down else self.buttons.discard)(name)
            if name in TRIGGERS.values():  # la gâchette est analogique, et certains jeux ne lisent que sa course
                self.bus.send("Gamepad:Trigger:" + name, 1.0 if down else 0.0)
            self.bus.send("Gamepad:Button:" + name, down)

    def stick(self, side: str, way: str, down: bool) -> None:
        with self._lock:
            (self.ways[side].add if down else self.ways[side].discard)(way)
            self._send_stick(side)
        self._run()

    def place(self, side: str, x: float, y: float) -> None:
        """Le stick dessiné à l'écran. (0, 0) le relâche."""
        with self._lock:
            if x or y:
                size = max(1.0, math.hypot(x, y))
                self.free[side] = (x / size, y / size)
            else:
                self.free.pop(side, None)
            self._send_stick(side)
        self._run()

    def _position(self, side: str) -> tuple[float, float]:
        if side in self.free:
            return self.free[side]
        x, y = (sum(WAYS[w][i] for w in self.ways[side]) for i in (0, 1))
        size = max(1.0, math.hypot(x, y))
        return x / size, y / size

    def _send_stick(self, side: str) -> None:
        self.bus.send(STICKS[side], tuple(float(v) for v in self._position(side)))

    def turn(self, way: str, down: bool) -> None:
        with self._lock:
            (self.turns.add if down else self.turns.discard)(way)
            self._send_turn()
        self._run()

    def _send_turn(self) -> None:
        self.bus.send("Gyroscope:Center", tuple(float(TURN_SPEED * sum(TURNS[t][i] for t in self.turns)) for i in range(3)))

    def _busy(self) -> bool:
        return bool(self.turns or self.free or self.ways["L"] or self.ways["R"])

    def _run(self) -> None:
        if self._busy() and not (self._thread and self._thread.is_alive()):
            self._thread = threading.Thread(target=self._repeat, name="gamepad", daemon=True)
            self._thread.start()

    def _repeat(self) -> None:
        sticks_at = 0.0
        while True:
            with self._lock:
                if not self._busy():
                    self._thread = None
                    return
                if time.monotonic() >= sticks_at:
                    sticks_at = time.monotonic() + AGAIN_S
                    for side in STICKS:
                        if side in self.free or self.ways[side]:
                            self._send_stick(side)
                if self.turns:
                    self._send_turn()
                pause = GYRO_AGAIN_S if self.turns else AGAIN_S
            time.sleep(pause)

    def release(self) -> None:
        with self._lock:
            for name in list(self.buttons):
                self.button(name, False)
            for side in STICKS:
                if side in self.free or self.ways[side]:
                    self.free.pop(side, None)
                    self.ways[side].clear()
                    self._send_stick(side)
            if self.turns:
                self.turns.clear()
                self._send_turn()
