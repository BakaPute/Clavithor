"""L'écran du haut n'est filmé que par un seul programme à la fois.

gamescope partage quatre tampons entre tous ceux qui le filment : à plusieurs, l'image pouvait s'arrêter pour tout le
monde. Quand le contrôle à distance filme, les cases « Carte » et « Écran du haut » lâchent donc gamescope et lisent les
images qu'il dépose ici, en mémoire partagée.

Il doit le prouver sans cesse : à chaque image reçue, il rafraîchit sa demande (« claim »). S'il se fige, même en gardant
le verrou, elle vieillit et les cases filment de nouveau elles-mêmes.
"""
from __future__ import annotations

import fcntl
import glob
import mmap
import os
import struct
import time

HEAD = struct.Struct("=QII16sIII4Q4iQ")  # numéro, emplacement, version, format, largeur, hauteur, plans, débuts, lignes, taille
START = 4096
FPS = 25
CLAIM_S = 4.0        # une demande plus vieille ne compte plus
STARTING_S = 10.0    # le temps laissé à la première image


def _file(name: str) -> str:
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000"), name)


def mirrors() -> list[str]:
    return sorted(glob.glob(os.path.join(glob.escape(_file("")), "omnithor-mirror-*")))


class Lock:
    """Partagé entre les cases qui filment elles-mêmes, ou exclusif pour le contrôle à distance."""

    def __init__(self) -> None:
        self.fd: int | None = None

    def take(self, kind: int) -> bool:
        if self.fd is None:
            self.fd = os.open(_file("omnithor-top.lock"), os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        try:
            fcntl.flock(self.fd, kind | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def drop(self) -> None:
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


def claimed() -> bool:
    """Le contrôle à distance veut filmer, ou filme."""
    try:
        return time.time() - os.stat(_file("omnithor-top-claim")).st_mtime < CLAIM_S
    except OSError:
        return False


def forget() -> None:
    """Le contrôle à distance est arrêté, ou figé : les cases peuvent filmer tout de suite."""
    try:
        os.unlink(_file("omnithor-top-claim"))
    except OSError:
        pass


class Writer:
    """Côté contrôle à distance."""

    def __init__(self) -> None:
        self.lock = Lock()
        self.owned = False
        self._map: mmap.mmap | None = None
        self._size = self._number = 0
        self._served: list[str] = []
        self._mirrors: list[str] = []
        self._look_at = self._due = self._beat_at = 0.0

    def beat(self) -> None:
        """La capture vit : une image vient d'arriver, ou elle démarre."""
        now = time.monotonic()
        if now - self._beat_at > 0.5:
            self._beat_at = now
            with open(_file("omnithor-top-claim"), "w"):
                pass
            os.utime(_file("omnithor-top-claim"))

    def claim(self, patience: float = 3.0) -> bool:
        """Attend que les cases aient lâché gamescope."""
        end = time.monotonic() + patience
        self._beat_at = 0.0
        self.beat()
        while not self.owned:
            self.beat()
            self.owned = self.lock.take(fcntl.LOCK_EX)
            if time.monotonic() > end:
                break
            if not self.owned:
                time.sleep(0.05)
        return self.owned

    def release(self) -> None:
        self.owned = False
        forget()
        self.lock.drop()
        self._served = []

    def due(self, repeated: bool) -> bool:
        """Faut-il déposer cette image ? Une image répétée ne sert qu'à une case qui vient de s'ouvrir."""
        now = time.monotonic()
        if now >= self._look_at:
            self._look_at, self._mirrors = now + 0.25, mirrors()
        if not self._mirrors or now < self._due - 0.3 / FPS:
            return False
        if repeated and set(self._mirrors) <= set(self._served):
            return False
        self._due, self._served = max(self._due + 1 / FPS, now), self._mirrors
        return True

    def put(self, data, kind: str, width: int, height: int, offsets, strides) -> None:
        size = len(data)
        if self._map is None or size > self._size:
            path = _file("omnithor-top-feed")
            new = path + ".new"
            fd = os.open(new, os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
            os.ftruncate(fd, START + 2 * size)
            self._map, self._size = mmap.mmap(fd, START + 2 * size), size
            os.close(fd)
            os.replace(new, path)
        self._number += 1
        slot, start = self._number % 2, START + self._number % 2 * self._size
        self._map[start:start + size] = data
        planes = len(offsets)
        self._map[:HEAD.size] = HEAD.pack(self._number, slot, self._size, kind.encode(), width, height, planes,
                                          *(*offsets, 0, 0, 0, 0)[:4], *(*strides, 0, 0, 0, 0)[:4], size)

    def close(self) -> None:
        self.release()
        self._map, self._size = None, 0  # la même capture peut repartir : il lui faudra un nouveau fichier
        try:
            os.unlink(_file("omnithor-top-feed"))
        except OSError:
            pass


class Reader:
    """Côté case : get() rend la dernière image déposée si elle est nouvelle."""

    def __init__(self) -> None:
        self._map: mmap.mmap | None = None
        self._ident = None
        self._number = 0

    def get(self) -> tuple | None:
        try:
            with open(_file("omnithor-top-feed"), "rb") as f:
                stat = os.fstat(f.fileno())
                if (stat.st_dev, stat.st_ino) != self._ident:
                    self._map = mmap.mmap(f.fileno(), 0, prot=mmap.PROT_READ)
                    self._ident, self._number = (stat.st_dev, stat.st_ino), 0
        except (OSError, ValueError):
            return None
        for _ in range(3):
            number, slot, room, kind, width, height, planes, *rest = HEAD.unpack(self._map[:HEAD.size])
            if number == self._number:
                return None
            start, size = START + slot * room, rest[8]
            data = self._map[start:start + size]
            if HEAD.unpack(self._map[:HEAD.size])[0] <= number + 1:  # la suivante va dans l'autre emplacement
                self._number = number
                return data, kind.rstrip(b"\0").decode(), width, height, rest[:planes], rest[4:4 + planes]
        return None
