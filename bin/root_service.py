"""Partie administrateur, lancée par le module Decky avec le Python du système (celui de Decky est incomplet).

Elle applique ce que l'écran du bas demande : ventilateur, profil perso, limite de charge, lumières des sticks,
et donne la priorité au contrôle à distance pendant qu'il sert.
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
import rgb  # noqa: E402
import tuning  # noqa: E402


def step(home: str, limiter) -> bool:
    folder = os.path.join(home, ".config/thor-input")
    try:
        st = os.stat(home)
    except OSError:
        return False
    return tuning.serve(os.path.join(folder, "tuning-request.json"), os.path.join(folder, "tuning-result.json"),
                        (st.st_uid, st.st_gid), charge=limiter.do)


def main(home: str, plugin: str) -> None:
    limiter = charge.Charge(os.path.join(plugin, "gleipnir"))
    try:
        limiter.refresh()
    except Exception as error:
        print(f"clavithor: {error}", file=sys.stderr, flush=True)
    lights = rgb.Lights(os.path.join(home, ".config/thor-input/rgb.json"))
    lights.start()
    signal.signal(signal.SIGTERM, lambda *args: sys.exit(0))  # pour rendre les lumières à Armada avant de partir
    try:
        remote = boost.Boost(os.stat(home).st_uid)
    except OSError:
        remote = None
    parent = os.getppid()
    try:
        while os.getppid() == parent:  # Decky arrêté : on s'arrête aussi
            try:
                step(home, limiter)
                if remote:
                    remote.step()
            except Exception as error:
                print(f"clavithor: {error}", file=sys.stderr, flush=True)
            time.sleep(1.0)
    finally:
        if remote:
            remote.stop()
        lights.stop()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
