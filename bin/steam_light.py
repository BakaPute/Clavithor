"""La luminosité de l'écran du haut, réglée par Steam. En mode jeu, elle lui appartient : il la garde, la remet après une
veille ou un redémarrage, et Armada l'adapte à l'écran. On la lui demande donc, par le module Decky (main.next_brightness
et watchBrightness dans dist/index.js), qui renvoie aussi chaque changement fait dans Steam."""
from __future__ import annotations

import json
import os
import socket
import threading
import time

SOCKET = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000"), "omnithor-light.sock")
KEPT = os.path.expanduser("~/.local/state/omnithor/steam-light.json")
ANSWER_S = 1.0    # Steam répond en moins de 0,1 s
PACE_S = 0.08     # pendant un glissement, une douzaine de demandes par seconde suffisent
SETTLED_S = 3.0   # l'écran a fini de suivre un nouveau niveau
SILENT_S = 10.0   # sans réponse : ne plus l'attendre pendant ce temps, pour que la glissière reste fluide


class SteamLight:
    def __init__(self, path: str = SOCKET, answer_s: float = ANSWER_S, kept: str | None = None) -> None:
        self.path, self.answer_s = path, answer_s
        self.level: int | None = None  # le pourcentage affiché par Steam, None tant qu'il ne l'a pas dit
        self.since = 0.0  # depuis quand
        self._heard = threading.Event()
        self._silent_until = 0.0
        self._asked_at = 0.0
        self._kept_path, self._pair = kept, (0, 0)  # (le pourcentage de Steam, le réglage de l'écran qui va avec)
        try:
            with open(kept or os.devnull, encoding="utf-8") as f:
                percent, raw = json.load(f)
            self._pair = (int(percent), int(raw))
        except (OSError, ValueError, TypeError):
            pass

    def note(self, raw: int) -> None:
        """Retient à quel réglage de l'écran correspond le pourcentage de Steam, pour le reconnaître au prochain démarrage."""
        level = self.level
        if not level or raw <= 0 or time.monotonic() - self.since < SETTLED_S:
            return
        if level == self._pair[0] and raw <= self._pair[1]:
            return  # déjà connu, ou Steam atténue une console laissée seule
        self._pair = (level, raw)
        if self._kept_path:
            try:
                os.makedirs(os.path.dirname(self._kept_path), exist_ok=True)
                with open(self._kept_path + ".tmp", "w", encoding="utf-8") as f:
                    json.dump(self._pair, f)
                os.replace(self._kept_path + ".tmp", self._kept_path)
            except OSError:
                pass  # seulement quelques secondes de confort

    def percent(self, raw: int) -> int | None:
        """Le pourcentage de Steam : ce qu'il a dit, sinon celui de ce réglage de l'écran s'il est connu."""
        if self.level is not None:
            return self.level
        return self._pair[0] if raw > 0 and raw == self._pair[1] else None

    def _send(self, text: str) -> bool:
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
                s.setblocking(False)
                s.sendto(text.encode("ascii"), self.path)
            return True
        except OSError:
            return False  # pas de module Decky

    def hello(self) -> None:
        """Au démarrage : quelle est ta luminosité ?"""
        self._send("?")

    def heard(self, percent) -> int | None:
        """Steam annonce sa luminosité."""
        try:
            level = round(float(percent))
        except (TypeError, ValueError, OverflowError):
            return None
        if not 0 <= level <= 100:
            return None
        if level != self.level:
            self.since = time.monotonic()
        self.level, self._silent_until = level, 0.0
        self._heard.set()
        return level

    def ask(self, percent: int) -> bool:
        """Demande cette luminosité et attend la réponse. Faux : Steam ne répond pas, il faut s'en passer."""
        time.sleep(max(0.0, min(PACE_S, self._asked_at + PACE_S - time.monotonic())))
        self._asked_at = time.monotonic()
        self._heard.clear()
        sent = self._send(str(int(percent)))
        if sent and time.monotonic() >= self._silent_until and self._heard.wait(self.answer_s):
            return True
        if not self._heard.is_set():
            self.level = None  # ce qu'on savait ne vaut plus rien
            self._silent_until = time.monotonic() + SILENT_S
        return self._heard.is_set()
