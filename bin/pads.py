"""Les boutons qu'on place soi-même sur l'écran du bas, pour tous les jeux ou pour un seul. Sans dessin."""
from __future__ import annotations

import json
import os
import threading
import time

import atomic_json

COLS, ROWS = 6, 4
SIZES = ((1, 1), (2, 1), (1, 2), (2, 2))
HOW = ("hold", "toggle", "steps")  # maintenu tant qu'on appuie, verrouillé d'un toucher à l'autre, touches à la suite
MAX_KEYS, MAX_NAME = 12, 16
CLICKS = {0x110: "Clic gauche", 0x111: "Clic droit", 0x112: "Clic milieu"}
STEP_S = 0.045


def _clean(raw) -> dict | None:
    try:
        x, y, w, h = (int(raw[k]) for k in ("x", "y", "w", "h"))
        keys = [int(k) for k in raw.get("keys", [])][:MAX_KEYS]
    except (TypeError, ValueError, KeyError, AttributeError):
        return None
    if (w, h) not in SIZES or not (0 <= x <= COLS - w and 0 <= y <= ROWS - h) or not all(0 < k < 0x200 for k in keys):
        return None
    return {"x": x, "y": y, "w": w, "h": h, "keys": keys, "how": raw.get("how") if raw.get("how") in HOW else "hold",
            "name": str(raw.get("name") or "")[:MAX_NAME]}


class Pads:
    """layouts : {"" : les boutons de tous les jeux, appid : ceux d'un jeu}."""

    def __init__(self, path: str) -> None:
        self.path = path
        self.layouts: dict[str, list[dict]] = {"": []}
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            for appid, buttons in data.items():
                kept: list[dict] = []
                for button in filter(None, map(_clean, buttons)):
                    if self.free(kept, button):
                        kept.append(button)
                self.layouts[str(appid)] = kept
        except (OSError, ValueError, AttributeError, TypeError):
            pass

    def save(self) -> bool:
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            atomic_json.write_json_atomic(self.path, self.layouts)
            return True
        except OSError:
            return False

    def own(self, appid: str | None) -> bool:
        return bool(appid) and appid in self.layouts

    def shown(self, appid: str | None) -> list[dict]:
        return self.layouts[appid] if self.own(appid) else self.layouts[""]

    def set_own(self, appid: str, on: bool) -> None:
        """Ses propres boutons : ils partent d'une copie de ceux de tous les jeux."""
        if on:
            self.layouts.setdefault(appid, [dict(b, keys=list(b["keys"])) for b in self.layouts[""]])
        else:
            self.layouts.pop(appid, None)
        self.save()

    @staticmethod
    def free(buttons: list[dict], wanted: dict, but: dict | None = None) -> bool:
        if not (0 <= wanted["x"] <= COLS - wanted["w"] and 0 <= wanted["y"] <= ROWS - wanted["h"]):
            return False
        return not any(b is not but and wanted["x"] < b["x"] + b["w"] and b["x"] < wanted["x"] + wanted["w"]
                       and wanted["y"] < b["y"] + b["h"] and b["y"] < wanted["y"] + wanted["h"] for b in buttons)

    @staticmethod
    def at(buttons: list[dict], x: int, y: int) -> dict | None:
        return next((b for b in buttons if b["x"] <= x < b["x"] + b["w"] and b["y"] <= y < b["y"] + b["h"]), None)

    def add(self, buttons: list[dict], x: int, y: int) -> dict:
        button = {"x": x, "y": y, "w": 1, "h": 1, "keys": [], "how": "hold", "name": ""}
        buttons.append(button)
        self.save()
        return button

    def reshape(self, buttons: list[dict], button: dict, **where) -> bool:
        """Déplace ou redimensionne, si la place est libre."""
        wanted = dict(button, **where)
        if not self.free(buttons, wanted, button):
            return False
        button.update(where)
        self.save()
        return True


class Player:
    """Appuie sur les touches. press(code, enfoncée) : clavier ou souris virtuels. Rien ne reste enfoncé après release()."""

    def __init__(self, press, sleep=time.sleep) -> None:
        self.press, self.sleep = press, sleep
        self.locked: list[dict] = []       # boutons verrouillés
        self.touched: dict[int, dict] = {}  # doigt -> bouton
        self.count: dict[int, int] = {}     # touche -> nombre de boutons qui la tiennent
        self._lock = threading.RLock()

    def _hold(self, button: dict, down: bool) -> None:
        for code in button["keys"] if down else reversed(button["keys"]):
            held = self.count.get(code, 0)
            self.count[code] = max(0, held + (1 if down else -1))
            if (held == 0) if down else (held == 1):  # deux boutons sur la même touche : elle reste enfoncée
                self.press(code, down)

    def down(self, tid: int, button: dict) -> None:
        with self._lock:
            if button["how"] == "steps":
                threading.Thread(target=self._steps, args=(list(button["keys"]),), daemon=True).start()
            elif button["how"] == "toggle":
                known = next((b for b in self.locked if b is button), None)
                if known is not None:
                    self.locked = [b for b in self.locked if b is not button]
                else:
                    self.locked.append(button)
                self._hold(button, known is None)
            else:
                self._hold(button, True)
            self.touched[tid] = button

    def up(self, tid: int) -> None:
        with self._lock:
            button = self.touched.pop(tid, None)
            if button and button["how"] == "hold":
                self._hold(button, False)

    def _steps(self, keys: list[int]) -> None:
        for code in keys:
            self.press(code, True)
            self.sleep(STEP_S)
            self.press(code, False)
            self.sleep(STEP_S)

    def on(self, button: dict) -> bool:
        return any(b is button for b in (*self.locked, *self.touched.values()))

    def release(self) -> None:
        with self._lock:
            for code, held in self.count.items():
                if held:
                    self.press(code, False)
            self.count, self.locked, self.touched = {}, [], {}
