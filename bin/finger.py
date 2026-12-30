"""Un doigt virtuel sur l'écran du haut (mode jeu).

Steam ne fait défiler ses listes qu'au toucher, pas en tirant avec une souris. gamescope lit un écran tactile
uinput comme un vrai ; sans bus i2c ni usb, il ne le rattache à aucune dalle et prend les coordonnées telles
quelles : 0..1 sur l'image, dans le sens de lecture.
"""
from __future__ import annotations

import fcntl
import os
import struct
import threading
import time

EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
BTN_TOUCH = 0x14A
ABS_X, ABS_Y, MT_SLOT, MT_X, MT_Y, MT_ID = 0x00, 0x01, 0x2F, 0x35, 0x36, 0x39
UI_SET_EVBIT, UI_SET_KEYBIT, UI_SET_ABSBIT, UI_SET_PROPBIT = 0x40045564, 0x40045565, 0x40045567, 0x4004556E
UI_DEV_SETUP, UI_ABS_SETUP, UI_DEV_CREATE, UI_DEV_DESTROY = 0x405C5503, 0x401C5504, 0x5501, 0x5502
MAX = 32767
EVENT = struct.Struct("llHHi")
# En deçà, le clic reste un clic de souris. Steam aussi attend une quinzaine de pixels avant de faire défiler : un doigt
# posé puis levé avant cela est un simple toucher, qu'il perd souvent quand la souris survole déjà le bouton.
DRAG_START_PX = 16


class Finger:
    def __init__(self, fd: int | None = None) -> None:
        self.down = False
        self._id = 0
        self.lock = threading.RLock()
        self.fd = self._create() if fd is None else fd

    @staticmethod
    def _create() -> int:
        fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
        try:
            fcntl.ioctl(fd, UI_SET_EVBIT, EV_KEY)
            fcntl.ioctl(fd, UI_SET_KEYBIT, BTN_TOUCH)
            fcntl.ioctl(fd, UI_SET_EVBIT, EV_ABS)
            axes = ((ABS_X, MAX, 250), (ABS_Y, MAX, 440), (MT_SLOT, 0, 0), (MT_ID, 65535, 0), (MT_X, MAX, 250), (MT_Y, MAX, 440))
            for code, _, _ in axes:
                fcntl.ioctl(fd, UI_SET_ABSBIT, code)
            fcntl.ioctl(fd, UI_SET_PROPBIT, 1)  # INPUT_PROP_DIRECT : un écran tactile
            fcntl.ioctl(fd, UI_DEV_SETUP, struct.pack("=4H80sI", 6, 0x1209, 0x7E03, 1, b"Thor Virtual Finger", 0))
            for code, maximum, res in axes:
                fcntl.ioctl(fd, UI_ABS_SETUP, struct.pack("=H2x6i", code, 0, 0, maximum, 0, 0, res))
            fcntl.ioctl(fd, UI_DEV_CREATE)
        except OSError:
            os.close(fd)
            raise
        return fd

    def _write(self, events) -> None:
        os.write(self.fd, b"".join(EVENT.pack(0, 0, *e) for e in events) + EVENT.pack(0, 0, EV_SYN, 0, 0))

    def touch(self, x: float, y: float) -> None:
        """Pose le doigt, ou le déplace s'il est déjà posé. x et y entre 0 et 1."""
        px, py = (round(min(1.0, max(0.0, v)) * MAX) for v in (x, y))
        with self.lock:
            events = [(EV_ABS, MT_X, px), (EV_ABS, MT_Y, py)]
            if not self.down:
                self._id = (self._id + 1) % 65536
                events = [(EV_ABS, MT_SLOT, 0), (EV_ABS, MT_ID, self._id), *events, (EV_KEY, BTN_TOUCH, 1)]
            self._write(events + [(EV_ABS, ABS_X, px), (EV_ABS, ABS_Y, py)])
            self.down = True

    def lift(self) -> None:
        with self.lock:
            if self.down:
                self._write([(EV_ABS, MT_SLOT, 0), (EV_ABS, MT_ID, -1), (EV_KEY, BTN_TOUCH, 0)])
                self.down = False

    def close(self) -> None:
        try:
            self.lift()
            fcntl.ioctl(self.fd, UI_DEV_DESTROY)
            os.close(self.fd)
        except OSError:
            pass


class FingerDrag:
    """Le pavé : « toucher puis glisser » (ou Clic gauche maintenu) devient un doigt qui part du pointeur.

    Le clic gauche est retenu jusqu'à savoir s'il y a glissement ; sans mouvement, c'est un clic ordinaire.
    pointer() donne (x, y, largeur, hauteur) en pixels, ou None : le bouton garde alors son effet habituel.
    """

    LEFT = 0x110

    def __init__(self, bridge, finger: Finger, pointer, enabled) -> None:
        self.finger, self.pointer, self.enabled = finger, pointer, enabled
        self.pending = None  # [dx, dy] accumulés tant que le bouton est retenu
        self.at = None       # [x, y, largeur, hauteur] pendant le glissement
        self.lock = threading.RLock()  # le relâchement différé vient d'un autre fil
        self._button, self._move, self._release = bridge.mouse_button, bridge.emit_mouse_rel, bridge.release_all
        bridge.mouse_button, bridge.emit_mouse_rel, bridge.release_all = self.mouse_button, self.emit_mouse_rel, self.release_all

    def mouse_button(self, code: int, down: bool) -> None:
        with self.lock:
            if code != self.LEFT:
                self._button(code, down)
            elif down:
                if self.enabled():
                    self.pending = [0, 0]
                else:
                    self._button(code, True)
            elif self.at is not None:
                self.finger.lift()
                self.at = None
            elif self.pending is not None:
                self.pending = None
                self._button(code, True)
                time.sleep(0.02)  # un appui de durée nulle passe parfois inaperçu
                self._button(code, False)
            else:
                self._button(code, False)

    def emit_mouse_rel(self, dx: int, dy: int) -> None:
        with self.lock:
            if self.pending is not None:
                self.pending[0] += dx
                self.pending[1] += dy
                if max(map(abs, self.pending)) < DRAG_START_PX:
                    return
                start = self.pointer()
                dx, dy = self.pending
                self.pending = None
                if start is None:
                    self._button(self.LEFT, True)
                else:
                    self.at = list(start)
                    self.finger.touch(start[0] / start[2], start[1] / start[3])
            if self.at is None:
                self._move(dx, dy)
                return
            x, y, width, height = self.at
            self.at[0], self.at[1] = min(width, max(0, x + dx)), min(height, max(0, y + dy))
            self.finger.touch(self.at[0] / width, self.at[1] / height)

    def release_all(self) -> None:
        with self.lock:
            self.pending = self.at = None
            self.finger.lift()
        self._release()
