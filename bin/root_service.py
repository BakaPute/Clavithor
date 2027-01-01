"""Partie administrateur, lancée par le module Decky avec le Python du système (celui de Decky est incomplet).

Elle applique ce que l'écran du bas demande : ventilateur, profil perso, limite de charge, lumières des sticks,
donne la priorité au contrôle à distance pendant qu'il sert, et laisse l'écran du bas régler sa luminosité.
Rien d'autre.
"""
from __future__ import annotations

import os
import signal
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boost  # noqa: E402
import charge  # noqa: E402
import device  # noqa: E402
import gamepad  # noqa: E402
import rgb  # noqa: E402
import tuning  # noqa: E402


def step(home: str, limiter) -> bool:
    try:
        st = os.stat(home)
        fd = os.open(os.path.join(home, ".config/omnithor"), os.O_RDONLY | os.O_DIRECTORY)
    except OSError:
        return False
    try:
        if os.fstat(fd).st_uid != st.st_uid:  # un lien peut mener ailleurs : ne rien y lire ni écrire en administrateur
            return False
        folder = f"/proc/self/fd/{fd}"  # celui qu'on vient de vérifier, même si le lien change entre-temps
        served = [tuning.serve(f"{folder}/{name}-request.json", f"{folder}/{name}-result.json",
                               (st.st_uid, st.st_gid), charge=limiter.do) for name in ("tuning", "charge")]
        return any(served)
    finally:
        os.close(fd)


def _lend(path: str, owner: int, first) -> None:
    """Donne ce fichier d'Armada à l'utilisateur, sans jamais suivre un lien. first() : ce qu'il contient s'il manque."""
    if os.path.islink(path):
        return
    if not os.path.exists(path):
        text = first()
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, "w", encoding="ascii") as f:
            f.write(f"{text}\n")
    if os.stat(path).st_uid != owner:
        os.chown(path, owner, -1, follow_symlinks=False)


def lend_brightness(owner: int, path: str = "/etc/armada/bottom-screen-brightness", backlight: str = device.BOTTOM_BACKLIGHT) -> None:
    """Le niveau que garde Armada pour l'écran du bas, et son réglage « Sync Brightness » (actif quand le fichier manque).
    Sur une console neuve ils n'existent pas encore, et Armada Control les recrée à son nom : sans cela, le réglage fait en
    bas ne tient pas."""
    def level() -> int:
        with open(os.path.join(backlight, "brightness"), encoding="ascii") as now, \
                open(os.path.join(backlight, "max_brightness"), encoding="ascii") as most:
            return max(1, min(100, round(100 * int(now.read()) / int(most.read()))))

    try:
        _lend(path, owner, level)
        if device.has_sync():
            _lend(path + "-sync", owner, lambda: 1)
    except (OSError, ValueError, ZeroDivisionError):
        pass  # pas d'écran du bas réglable


def main(home: str, plugin: str) -> None:
    parent, turn = os.getppid(), 0  # avant tout le reste : Decky peut s'arrêter pendant la préparation
    limiter = charge.Charge(os.path.join(plugin, "gleipnir"))
    try:
        limiter.refresh()
    except Exception as error:
        print(f"omnithor: {error}", file=sys.stderr, flush=True)
    lights = rgb.Lights(os.path.join(home, ".config/omnithor/rgb.json"))
    lights.start()
    signal.signal(signal.SIGTERM, lambda *args: sys.exit(0))  # pour rendre les lumières à Armada avant de partir
    try:
        remote = boost.Boost(os.stat(home).st_uid)
    except OSError:
        remote = None
    try:
        pad = gamepad.Relay(os.stat(home).st_uid)  # les cases « Manette » de l'écran du bas
    except OSError as error:
        pad = None
        print(f"omnithor: {error}", file=sys.stderr, flush=True)
    try:
        while os.getppid() == parent:  # Decky arrêté : on s'arrête aussi
            turn += 1
            try:
                lend_brightness(os.stat(home).st_uid)
                if turn % 10 == 1:
                    limiter.resume()
            except Exception as error:  # le reste est servi quand même
                print(f"omnithor: {error}", file=sys.stderr, flush=True)
            try:
                step(home, limiter)
                if remote:
                    remote.step()
            except Exception as error:
                print(f"omnithor: {error}", file=sys.stderr, flush=True)
            time.sleep(1.0)
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)  # une deuxième demande d'arrêt couperait ce qui suit
        if pad:
            pad.close()
        if remote:
            remote.stop()
        lights.stop()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
