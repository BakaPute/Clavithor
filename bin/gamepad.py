"""La manette de la Thor, commandée depuis l'écran du bas.

Armada fait passer la vraie manette par InputPlumber, qui accepte aussi des événements envoyés par un programme. Ils
sortent par la même manette virtuelle : le jeu ne voit pas de deuxième joueur. Sticks : -1 à 1, vers le bas = positif."""
from __future__ import annotations

import math
import threading
import time

SERVICE = "org.shadowblip.InputPlumber"
PATH = "/org/shadowblip/InputPlumber/CompositeDevice{}"
IFACE = "org.shadowblip.Input.CompositeDevice"
STICKS = {"L": "Gamepad:Axis:LeftStick", "R": "Gamepad:Axis:RightStick"}
TRIGGERS = {"L": "LeftTrigger", "R": "RightTrigger"}
WAYS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
# (tangage, roulis, lacet), en radians par seconde
TURNS = {"up": (1, 0, 0), "down": (-1, 0, 0), "left": (0, 0, 1), "right": (0, 0, -1), "rollleft": (0, -1, 0), "rollright": (0, 1, 0)}
TURN_SPEED = 1.6
AGAIN_S = 0.03       # un stick tenu est répété : le moindre frémissement du vrai stick l'effacerait
GYRO_AGAIN_S = 0.004  # le vrai capteur parle sans arrêt


class Bus:
    """L'envoi, par le bus du système. Sans réponse attendue : un appui ne doit jamais bloquer l'écran."""

    def __init__(self) -> None:
        self._bus = self._path = None
        self._ask_at = 0.0

    def ready(self) -> bool:
        if self._path:
            return True
        if time.monotonic() < self._ask_at:
            return False
        self._ask_at = time.monotonic() + 5
        from gi.repository import Gio, GLib
        try:
            self._bus = self._bus or Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            for number in range(3):
                path = PATH.format(number)
                try:
                    known = self._bus.call_sync(SERVICE, path, "org.freedesktop.DBus.Properties", "Get",
                                                GLib.Variant("(ss)", (IFACE, "Name")), None, Gio.DBusCallFlags.NO_AUTO_START, 800, None)
                except GLib.Error:
                    continue
                if known:
                    self._path = path
                    return True
        except GLib.Error:
            pass
        return False

    def send(self, event: str, value) -> None:
        if not self.ready():
            return
        from gi.repository import Gio, GLib
        kind = "b" if isinstance(value, bool) else "ad" if isinstance(value, (tuple, list)) else "d"
        self._bus.call(SERVICE, self._path, IFACE, "SendEvent", GLib.Variant("(sv)", (event, GLib.Variant(kind, value))),
                       None, Gio.DBusCallFlags.NO_AUTO_START, 1000, None, self._answered)

    def _answered(self, bus, result) -> None:
        from gi.repository import GLib
        try:
            bus.call_finish(result)
        except GLib.Error:  # service redémarré, par exemple après un changement de manette dans Armada Control
            self._path = None


class Gamepad:
    def __init__(self, bus=None) -> None:
        self.bus = bus or Bus()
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
