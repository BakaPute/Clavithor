"""Des réglages propres à chaque jeu, repris quand il démarre ; les réglages habituels reviennent quand il se ferme.

Rien à remplir : tant qu'un jeu qui a son profil tourne, ce qu'on change est retenu pour lui."""
from __future__ import annotations

import json
import os

import atomic_json

SETTLE_S = 12.0  # après avoir appliqué des réglages, le temps que la console les confirme


class PerGame:
    def __init__(self, path: str) -> None:
        self.path = path
        self.games: dict[str, dict] = {}
        self.usual: dict | None = None   # les réglages habituels, pendant qu'un jeu a les siens
        self.active: str | None = None
        self._quiet_until = 0.0
        self.load()

    def load(self) -> None:
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            self.games = {str(k): v for k, v in data["games"].items() if isinstance(v, dict)}
            self.usual = data["usual"] if isinstance(data.get("usual"), dict) else None
            self.active = data.get("active") if data.get("active") in self.games and self.usual else None
        except OSError:
            pass
        except (ValueError, KeyError, TypeError, AttributeError):
            atomic_json.aside(self.path)

    def save(self) -> None:
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            atomic_json.write_json_atomic(self.path, {"games": self.games, "usual": self.usual, "active": self.active})
        except OSError:
            pass

    def switch(self, appid: str | None, now_set: dict, now: float) -> dict | None:
        """Le jeu en cours a changé (None : plus de jeu). Rend les réglages à appliquer, ou None s'il n'y a rien à faire."""
        if appid == self.active:
            return None
        wanted = None
        if self.active:  # y compris après une coupure en pleine partie
            wanted, self.usual, self.active = self.usual, None, None
        if appid in self.games:
            self.usual, self.active = wanted or now_set, appid
            wanted = self.games[appid]
        if wanted is not None:
            self._quiet_until = now + SETTLE_S
            self.save()
        return wanted

    def notice(self, now_set: dict, now: float) -> None:
        """À appeler régulièrement : retient ce qui a été changé pendant la partie."""
        if not self.active or now < self._quiet_until:
            return
        known = self.games[self.active]
        merged = {**known, **{k: v for k, v in now_set.items() if v is not None or k in ("fan", "custom")}}
        if merged != known:
            self.games[self.active] = merged
            self.save()

    def keep(self, appid: str, now_set: dict) -> None:
        self.games[appid], self.usual, self.active = dict(now_set), dict(now_set), appid
        self._quiet_until = 0.0
        self.save()

    def removed(self, key: str, index: int) -> None:
        """Une courbe (« fan ») ou un profil (« custom ») est supprimé : les suivants changent de numéro."""
        for known in (*self.games.values(), self.usual or {}):
            number = known.get(key)
            if isinstance(number, int) and number >= index:
                known[key] = number - 1 if number > index else None
        self.save()

    def forget(self, appid: str, now: float) -> dict | None:
        self.games.pop(appid, None)
        wanted = None
        if appid == self.active:
            wanted, self.usual, self.active = self.usual, None, None
            self._quiet_until = now + SETTLE_S
        self.save()
        return wanted
