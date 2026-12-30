"""Limite de charge à 80 % : installe et pilote le démon Gleipnir (github.com/venatrix-ritz/Gleipnir).

Exécuté par le module Decky, en administrateur. La logique de charge et ses sécurités sont dans le script
`gleipnir/gleipnir` (GPL-2.0-or-later), repris tel quel ; ici on ne fait que le copier, l'activer et lancer son test.
Adapté du module Decky de Gleipnir (MIT).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import threading
from pathlib import Path

BIN = Path("/var/local/bin/gleipnir")
UNITS = Path("/etc/systemd/system")
STATE = Path("/var/lib/gleipnir")
TEST_OUT = STATE / "ui-test.out"
SERVICE, SLEEP = "gleipnir.service", "gleipnir-sleep.service"


class Charge:
    def __init__(self, source: Path, run=subprocess.run, binary: Path = BIN, units: Path = UNITS, state: Path = STATE,
                 env: dict | None = None) -> None:
        self.source, self.run, self.binary, self.units, self.state = Path(source), run, binary, units, state
        self.out = state / "ui-test.out"
        self.env = env
        self.test: threading.Thread | None = None

    def _call(self, *cmd: str, check: bool = False, timeout: float = 30) -> str:
        done = self.run(list(cmd), capture_output=True, text=True, timeout=timeout, env=self.env, check=check)
        return done.stdout or ""

    def install(self) -> None:
        files = [(self.source / "gleipnir", self.binary, 0o755)]
        files += [(self.source / name, self.units / name, 0o644) for name in (SERVICE, SLEEP)]
        for src, dst, mode in files:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            os.chmod(dst, mode)
        self._call("systemctl", "daemon-reload", check=True)
        self.enable()

    def enable(self) -> None:
        if not self.binary.exists():
            return self.install()
        self._call("systemctl", "enable", "--now", SERVICE, check=True)
        self._call("systemctl", "enable", SLEEP)

    def disable(self) -> None:
        self._call("systemctl", "disable", SLEEP)
        self._call("systemctl", "disable", "--now", SERVICE)  # l'arrêt rend la charge normale
        if self.binary.exists():
            self._call(str(self.binary), "--restore", timeout=200)

    def start_test(self) -> None:
        if self.test and self.test.is_alive():
            return
        if not self.binary.exists():
            self.install()
        self.state.mkdir(parents=True, exist_ok=True)
        self.out.write_text("", encoding="utf-8")
        os.chmod(self.out, 0o644)
        self.test = threading.Thread(target=self._test, daemon=True)
        self.test.start()

    def _test(self) -> None:
        """Le démon est arrêté pendant le test, pour que les deux ne touchent pas la limite en même temps."""
        was = self._call("systemctl", "is-active", SERVICE).strip() == "active"
        try:
            if was:
                self._call("systemctl", "stop", SERVICE, timeout=120)
            with open(self.out, "w", encoding="utf-8") as out:
                self.run([str(self.binary), "--test", "--run"], stdout=out, stderr=subprocess.STDOUT,
                         env=self.env, timeout=900, check=False)
        except (OSError, subprocess.SubprocessError) as error:
            with open(self.out, "a", encoding="utf-8") as out:
                out.write(f"Refusing: {error}\n")
        finally:
            if was:
                self._call("systemctl", "start", SERVICE)

    def do(self, action: str) -> None:
        {"install": self.install, "test": self.start_test, "enable": self.enable, "disable": self.disable}[action]()


def verdict(path: Path = TEST_OUT) -> str | None:
    """None : pas de test ; "running", "pass", "fail", "aborted" ou "refused"."""
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        for start, word in (("PASS", "pass"), ("FAIL", "fail"), ("ABORTED", "aborted"), ("Refusing", "refused")):
            if line.startswith(start):
                return word
    return "running"
