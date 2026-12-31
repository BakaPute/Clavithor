"""Démarre et arrête le serveur IPKVM depuis le clavier, et lit son état."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time

import capture_stall
import top_feed

# Présent tant que l'utilisateur n'a pas désactivé. En mémoire vive : effacé au redémarrage de la console.
FLAG = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000"), "omnithor-kvm.json")


def wanted() -> bool:
    return os.path.exists(FLAG)


RESTART = 75  # le serveur s'est arrêté lui-même pour repartir de zéro (vidéo bloquée)
CALM_S = 600.0

SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kvm_server.py")


class KvmControl:
    def __init__(self, changed=lambda: None) -> None:
        self.changed = changed
        self.proc: subprocess.Popen | None = None
        self.info: dict = {}
        self._restarts: list[float] = []

    @property
    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self) -> None:
        if self.running:
            return
        self.info = {}
        try:
            os.close(os.open(FLAG, os.O_WRONLY | os.O_CREAT, 0o600))
        except OSError:
            pass  # sans ce fichier, il faudra réactiver après un changement de mode
        try:
            now = time.monotonic()
            self._restarts = [at for at in self._restarts if now - at < CALM_S]
            self.proc = subprocess.Popen([sys.executable, SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                         env=dict(os.environ, OMNITHOR_KVM_RESTARTS=str(len(self._restarts))))
        except OSError as err:
            self.info = {"error": str(err)}
            return
        threading.Thread(target=self._read, args=(self.proc,), daemon=True).start()

    def _read(self, proc) -> None:
        for line in proc.stdout:
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if proc is not self.proc:
                return
            if "fatal" in msg:
                self.info = {"error": msg["fatal"]}
            elif "progress" in msg:
                self.info = {"progress": msg["progress"]}
            else:
                self.info = msg
            self.changed()
        if proc.wait():  # parti brusquement, il a pu garder des tampons de gamescope
            capture_stall.ask()
            top_feed.forget()
        if proc is self.proc and proc.returncode == RESTART and wanted() and len(self._restarts) < 5:
            self._restarts.append(time.monotonic())
            time.sleep(1.0)
            if proc is self.proc:  # pas désactivé entre-temps
                self.start()
                self.changed()
            return
        if proc is self.proc and not self.info.get("error"):
            self.info = {"error": "Le serveur s'est arrêté"} if proc.returncode else {}
        self.changed()

    def stop(self, forget: bool = True) -> None:
        """forget=False : le clavier s'arrête (changement de mode), le prochain relancera le serveur."""
        if forget and os.path.exists(FLAG):
            os.remove(FLAG)
        proc, self.proc, self.info = self.proc, None, {}
        if not proc:
            return
        try:
            proc.stdin.close()
            proc.wait(timeout=3)
        except (OSError, subprocess.TimeoutExpired):
            proc.kill()
            capture_stall.ask()  # tué net, il emporte des tampons de gamescope
        top_feed.forget()
        self.changed()
