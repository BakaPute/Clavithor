"""Quel affichage X est celui de l'écran du haut ?

Chaque écran a son gamescope, et chacun prend le premier numéro libre : selon l'ordre de démarrage, le haut est « :0 »
ou « :1 ». Armada note le bon dans un fichier ; à défaut, c'est celui qui n'est pas à l'écran du bas.
"""
from __future__ import annotations

import os
import re

SOCKETS = "/tmp/.X11-unix"


def _noted(name: str, runtime: str) -> str:
    try:
        with open(os.path.join(runtime, name), encoding="utf-8", errors="replace") as f:
            found = re.search(r"^DISPLAY=['\"]?(:\d+)", f.read(8192), re.M)
        return found[1] if found else ""
    except OSError:
        return ""


def running(sockets: str = SOCKETS) -> list[str]:
    try:
        return [f":{n}" for n in sorted(int(name[1:]) for name in os.listdir(sockets) if re.fullmatch(r"X\d+", name))]
    except OSError:
        return []


def top(runtime: str | None = None, sockets: str = SOCKETS) -> str:
    runtime = runtime or os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000")
    alive, bottom = running(sockets), _noted("armada-bottom-env", runtime)
    noted = _noted("gamescope-environment", runtime)
    if noted and noted != bottom and (noted in alive or not alive):
        return noted
    return next((name for name in alive if name != bottom), ":0")
