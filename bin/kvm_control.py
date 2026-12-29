"""Démarre et arrête le serveur IPKVM depuis le clavier, et lit son état."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading

SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kvm_server.py")


class KvmControl:
    def __init__(self, changed=lambda: None) -> None:
        self.changed = changed
        self.proc: subprocess.Popen | None = None
        self.info: dict = {}

    @property
    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self) -> None:
        if self.running:
            return
        self.info = {}
        try:
            self.proc = subprocess.Popen([sys.executable, SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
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
        proc.wait()
        if proc is self.proc and not self.info.get("error"):
            self.info = {"error": "Le serveur s'est arrêté"} if proc.returncode else {}
        self.changed()

    def stop(self) -> None:
        proc, self.proc, self.info = self.proc, None, {}
        if not proc:
            return
        try:
            proc.stdin.close()
            proc.wait(timeout=3)
        except (OSError, subprocess.TimeoutExpired):
            proc.kill()
        self.changed()
