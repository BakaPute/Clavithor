"""Limite de charge : installe et pilote le démon Gleipnir (github.com/venatrix-ritz/Gleipnir).

Exécuté par le module Decky, en administrateur. La logique de charge et ses sécurités sont dans le script
`gleipnir/gleipnir` (GPL-2.0-or-later, modifié pour que la limite soit réglable de 60 à 100 %) ; ici on le copie,
l'active, lui donne ses réglages et lance son test.
Adapté du module Decky de Gleipnir (MIT).
"""
from __future__ import annotations

import contextlib
import fcntl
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
        self.mark = state / "ui-test.was"  # pendant le test : la limite était-elle active avant ?
        self.env = env
        self.test: threading.Thread | None = None

    def _call(self, *cmd: str, check: bool = False, timeout: float = 30) -> str:
        done = self.run(list(cmd), capture_output=True, text=True, timeout=timeout, env=self.env, check=check)
        return done.stdout or ""

    def _files(self) -> list:
        files = [(self.source / "gleipnir", self.binary, 0o755)]
        return files + [(self.source / name, self.units / name, 0o644) for name in (SERVICE, SLEEP)]

    def _copy(self) -> None:
        for src, dst, mode in self._files():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            os.chmod(dst, mode)
        self._call("systemctl", "daemon-reload", check=True)

    def install(self) -> None:
        self._copy()
        self.enable()

    def refresh(self) -> None:
        """Après une mise à jour de OmniThor : remplace la copie installée, sans rien activer de plus."""
        if not self.binary.exists() or (self.test and self.test.is_alive()):
            return
        if all(dst.exists() and dst.read_bytes() == src.read_bytes() for src, dst, _ in self._files()):
            return
        self._copy()
        self._call("systemctl", "try-restart", SERVICE, timeout=120)

    def set_target(self, target: int) -> None:
        if self.binary.exists():  # sinon, la valeur sera donnée à l'installation
            self.refresh()
            self._call(str(self.binary), "--set-target", str(int(target)), check=True)

    def set_sleep(self, charges: bool) -> None:
        """En veille complète le démon est figé : soit la charge y est coupée (0), soit elle y est libre (101)."""
        if self.binary.exists():
            self.refresh()
            self._call(str(self.binary), "--set-sleep-floor", "101" if charges else "0", check=True)

    def enable(self) -> None:
        if not self.binary.exists():
            return self.install()
        self._call("systemctl", "enable", "--now", SERVICE, check=True)
        self._call("systemctl", "enable", SLEEP)

    def disable(self) -> None:
        self._call("systemctl", "disable", SLEEP)
        self._call("systemctl", "disable", "--now", SERVICE, timeout=120)  # l'arrêt rend la charge normale, sans se presser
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

    @contextlib.contextmanager
    def _hold(self):
        """Tenu tant que le test tourne, même si ce programme-ci est tué : le test hérite du verrou."""
        fd = os.open(self.state / "ui-test.lock", os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield fd
        finally:
            os.close(fd)

    def _active(self) -> bool:
        return self._call("systemctl", "is-active", SERVICE).strip() == "active"

    def _start(self) -> None:
        self._call("systemctl", "start", SERVICE)

    def _test(self) -> None:
        """Le démon est arrêté pendant le test, pour que les deux ne touchent pas la limite en même temps."""
        was = self._active()
        self.mark.write_text("1" if was else "0", encoding="utf-8")
        try:
            if was:
                self._call("systemctl", "stop", SERVICE, timeout=120)
            with self._hold() as lock, open(self.out, "w", encoding="utf-8") as out:
                self.run([str(self.binary), "--test", "--run"], stdout=out, stderr=subprocess.STDOUT,
                         env=self.env, timeout=900, check=False, pass_fds=(lock,))
        except (OSError, subprocess.SubprocessError) as error:
            with open(self.out, "a", encoding="utf-8") as out:
                out.write(f"Refusing: {error}\n")
        if was:
            self._start()
        self.mark.unlink(missing_ok=True)

    def resume(self) -> None:
        """Un test coupé par l'arrêt de Decky ou de la console : la limite revient, et l'écran ne l'attend plus."""
        if self.test and self.test.is_alive():
            return
        marked = self.mark.exists()
        cut = verdict(self.out) == "running"
        if not (marked or cut):
            return
        try:
            with self._hold():
                pass
        except BlockingIOError:
            return  # le test tourne encore, seul
        if cut:
            with open(self.out, "a", encoding="utf-8") as out:
                out.write("\nABORTED: interrupted\n")
        if marked and self.mark.read_text(encoding="utf-8") == "1":
            self._start()
        elif self.binary.exists() and not self._active():  # en marche, il tient la limite : ne pas la lever dans son dos
            self._call(str(self.binary), "--restore", timeout=200)
        self.mark.unlink(missing_ok=True)

    def do(self, action: str, target: int = 80, sleep: bool = False) -> None:
        if action == "sleep":
            return self.set_sleep(sleep)
        if action == "target":
            return self.set_target(target)
        if action != "disable":
            self.refresh()
        {"install": self.install, "test": self.start_test, "enable": self.enable, "disable": self.disable}[action]()
        if action != "disable":
            self.set_target(target)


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
