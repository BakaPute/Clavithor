"""Pendant le contrôle à distance : passer avant le reste pour le processeur, et garder le Wi-Fi éveillé en mode jeu.

Le serveur (utilisateur) écrit son numéro dans un petit fichier ; la partie administrateur vérifie que c'est bien lui
et applique deux réglages fixes, rendus dès qu'il s'arrête. Rien d'autre ne peut être demandé.
"""
from __future__ import annotations

import glob
import os
import subprocess

NAME = "omnithor-direct"
NICE = -10


def path_for(uid: int) -> str:
    return f"/run/user/{uid}/{NAME}"


def tell(playing: bool, path: str | None = None) -> None:
    """Côté serveur : « je tourne », et si l'on joue."""
    path = path or path_for(os.getuid())
    try:
        with open(path + ".new", "w", encoding="ascii") as f:
            f.write(f"{os.getpid()} {int(playing)}")
        os.replace(path + ".new", path)
    except OSError:
        pass  # sans lui, tout marche, juste moins vite


def quiet(path: str | None = None) -> None:
    try:
        os.unlink(path or path_for(os.getuid()))
    except OSError:
        pass


class Boost:
    """Côté administrateur."""

    def __init__(self, uid: int, path: str | None = None, proc: str = "/proc", net: str = "/sys/class/net", run=subprocess.run,
                 setpriority=os.setpriority) -> None:
        self.uid, self.path = uid, path or path_for(uid)
        self.proc, self.net, self.run, self.setpriority = proc, net, run, setpriority
        self.done: set[int] = set()
        self.awake: list[str] = []  # cartes Wi-Fi dont l'économie d'énergie a été coupée ici

    def _asked(self) -> tuple[int, bool] | None:
        try:
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "rb") as f:
                pid, playing = f.read(32).split()
            pid = int(pid)
            if os.stat(f"{self.proc}/{pid}").st_uid != self.uid:
                return None
            with open(f"{self.proc}/{pid}/cmdline", "rb") as f:
                if not any(os.path.basename(part) == b"kvm_server.py" for part in f.read(4096).split(b"\0")):
                    return None
            return pid, playing == b"1"
        except (OSError, ValueError):
            return None

    def _iw(self, *args: str) -> str:
        try:
            return self.run(["iw", "dev", *args], capture_output=True, text=True, timeout=5).stdout or ""
        except (OSError, subprocess.SubprocessError):
            return ""

    def step(self) -> None:
        asked = self._asked()
        if asked:
            for thread in glob.glob(f"{self.proc}/{asked[0]}/task/*"):
                ident = int(os.path.basename(thread))
                if ident not in self.done:  # les fils créés ensuite héritent de la priorité
                    try:
                        self.setpriority(os.PRIO_PROCESS, ident, NICE)
                        self.done.add(ident)
                    except OSError:
                        pass
        else:
            self.done.clear()
        if asked and asked[1]:
            if not self.awake:
                for card in sorted(glob.glob(f"{self.net}/*/phy80211")):
                    name = card.split("/")[-2]
                    if "on" in self._iw(name, "get", "power_save").lower().split(":")[-1].split():
                        self._iw(name, "set", "power_save", "off")
                        self.awake.append(name)
        elif self.awake:
            self.stop()

    def stop(self) -> None:
        for name in self.awake:
            self._iw(name, "set", "power_save", "on")
        self.awake = []
