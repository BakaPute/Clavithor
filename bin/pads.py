"""Les cases qu'on place soi-même sur l'écran du bas, pour tous les jeux ou pour un seul. Sans dessin.

La grille est fine (24 × 16) : une case se pose et s'étire presque où l'on veut, par exemple sur une image d'inventaire.
Une case fait des actions (voir pad_items), joue une macro, montre un morceau de l'écran du haut ou des mesures de la
console (voir measures), ou sert de stick ou de pavé tactile."""
from __future__ import annotations

import copy
import json
import os
import threading
import time

import atomic_json
import measures
import mirror
import pad_items

COLS, ROWS = 24, 16
SMALL, USUAL = 2, 4       # côté le plus petit, et celui d'une case neuve
MAX_TILES, MAX_ITEMS, MAX_STEPS, MAX_NAME, MAX_MAPS = 60, 8, 200, 24, 3
HOW = ("hold", "toggle")                # maintenue tant qu'on appuie, verrouillée d'un toucher à l'autre
REPEATS = ("once", "hold", "toggle")    # macro : une fois, tant qu'on appuie, en boucle jusqu'au prochain toucher
KINDS = ("act", "macro", "map", "stick", "pad", "area", "info")
WAIT_MAX = 10_000
STYLES = ("solid", "glass", "line", "bare")  # l'aspect des cases, surtout sur un fond


def _steps(raw) -> list[list]:
    """Une macro : ["down", action], ["up", action] ou ["wait", millisecondes]."""
    found = []
    for step in raw if isinstance(raw, list) else []:
        try:
            do, what = step
        except (TypeError, ValueError):
            continue
        if do in ("down", "up") and pad_items.valid(what):
            found.append([do, what])
        elif do == "wait" and isinstance(what, (int, float)) and not isinstance(what, bool) and 0 < what <= WAIT_MAX:
            found.append(["wait", int(what)])
    return found[:MAX_STEPS]


def clean_tile(raw) -> dict | None:
    try:
        x, y, w, h = (int(raw[k]) for k in ("x", "y", "w", "h"))
    except (TypeError, ValueError, KeyError, OverflowError):
        return None
    kind = raw.get("kind") if raw.get("kind") in KINDS else "act"
    if w < SMALL or h < SMALL or not (0 <= x <= COLS - w and 0 <= y <= ROWS - h):
        return None
    tile = {"x": x, "y": y, "w": w, "h": h, "kind": kind, "name": str(raw.get("name") or "")[:MAX_NAME]}
    if kind == "act":
        items = raw.get("items") if isinstance(raw.get("items"), list) else []
        tile["items"] = list(dict.fromkeys(i for i in items if pad_items.valid(i)))[:MAX_ITEMS]
        tile["how"] = raw.get("how") if raw.get("how") in HOW else "hold"
    elif kind == "macro":
        tile["steps"], tile["repeat"] = _steps(raw.get("steps")), raw.get("repeat") if raw.get("repeat") in REPEATS else "once"
    elif kind == "stick":
        tile["side"] = "R" if raw.get("side") == "R" else "L"
    elif kind == "info":
        tile["show"] = measures.clean(raw.get("show"))
    elif kind in ("map", "area"):
        tile["box"] = mirror.clean_box(raw.get("box"))
        if kind == "map":
            # own : son propre morceau d'écran ; sinon elle suit la carte du jeu (page Carte)
            tile["round"], tile["touch"], tile["own"] = raw.get("round") is True, raw.get("touch") is True, raw.get("own") is not False
    return tile


def _old_tile(raw) -> dict | None:
    """Les cases de la 1.3.0 : une grille de 6 × 4, des touches de clavier ou des clics."""
    try:
        clicks = {0x110: "m:left", 0x111: "m:right", 0x112: "m:middle"}
        items = [clicks.get(int(k), f"k:{int(k)}") for k in raw.get("keys", [])]
        place = {k: int(raw[k]) * 4 for k in ("x", "y", "w", "h")}
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError):
        return None
    if raw.get("how") == "steps":
        steps = [s for i in items for s in (["down", i], ["wait", 45], ["up", i], ["wait", 45])]
        return clean_tile({**place, "name": raw.get("name"), "kind": "macro", "steps": steps[:-1]})
    return clean_tile({**place, "name": raw.get("name"), "items": items, "how": raw.get("how")})


def _not_ctrl(items: list) -> list:
    """Jusqu'à la 1.4.0, les menus de Steam étaient des raccourcis clavier, que le jeu recevait aussi."""
    return {("k:29", "k:2"): ["a:steam"], ("k:29", "k:3"): ["a:quick"]}.get(tuple(items), items)


def clean_layout(raw) -> dict:
    old = isinstance(raw, list)
    raw = {"tiles": raw} if old else raw if isinstance(raw, dict) else {}
    tiles: list[dict] = []
    for tile in filter(None, map(_old_tile if old else clean_tile, raw.get("tiles") if isinstance(raw.get("tiles"), list) else [])):
        if Pads.free(tiles, tile) and len(tiles) < MAX_TILES:
            tiles.append(tile)
    back = raw.get("back")
    # seulement un nom de fichier du dossier des fonds, jamais un chemin
    back = back if isinstance(back, str) and back and os.path.basename(back) == back and not back.startswith(".") else ""
    return {"tiles": tiles, "back": back, "style": raw.get("style") if raw.get("style") in STYLES else "solid"}


class Pads:
    """layouts : {appid : les cases de ce jeu, "" : celles qu'on voit sans jeu}."""

    def __init__(self, path: str) -> None:
        self.path = path
        self.layouts: dict[str, dict] = {}
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            version = data.get("version")
            for appid, layout in (data["layouts"] if version else data).items():
                self.layouts[str(appid)] = clean_layout(layout)
                for tile in self.layouts[str(appid)]["tiles"] if version != 3 else ():
                    if tile["kind"] == "act":
                        tile["items"] = _not_ctrl(tile["items"])
        except OSError:
            pass
        except (ValueError, AttributeError, TypeError, KeyError):
            atomic_json.aside(path)

    def save(self) -> bool:
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            atomic_json.write_json_atomic(self.path, {"version": 3, "layouts": {k: v for k, v in self.layouts.items() if v["tiles"] or v["back"]}})
            return True
        except OSError:
            return False

    def shown(self, appid: str | None) -> dict:
        return self.layouts.setdefault(appid or "", clean_layout({}))

    def others(self, appid: str | None) -> list[str]:
        """Les jeux dont on peut reprendre les cases."""
        return [key for key, layout in self.layouts.items() if key != (appid or "") and layout["tiles"]]

    def borrow(self, appid: str | None, source: str) -> None:
        self.layouts[appid or ""] = copy.deepcopy(self.layouts[source])
        self.save()

    @staticmethod
    def free(tiles: list[dict], wanted: dict, but: dict | None = None) -> bool:
        if wanted["w"] < SMALL or wanted["h"] < SMALL or not (0 <= wanted["x"] <= COLS - wanted["w"] and 0 <= wanted["y"] <= ROWS - wanted["h"]):
            return False
        return not any(t is not but and wanted["x"] < t["x"] + t["w"] and t["x"] < wanted["x"] + wanted["w"]
                       and wanted["y"] < t["y"] + t["h"] and t["y"] < wanted["y"] + wanted["h"] for t in tiles)

    @staticmethod
    def at(tiles: list[dict], x: float, y: float) -> dict | None:
        """La case sous le point (x, y), en unités de la grille."""
        return next((t for t in tiles if t["x"] <= x < t["x"] + t["w"] and t["y"] <= y < t["y"] + t["h"]), None)

    @classmethod
    def spot(cls, tiles: list[dict], x: float, y: float, w: int = USUAL, h: int = USUAL) -> dict | None:
        """La place libre d'une case neuve, au plus près du point touché ; plus petite s'il le faut."""
        for wide, high in dict.fromkeys(((w, h), (USUAL, USUAL), (3, 3), (SMALL, SMALL))):
            tries = [{"x": i, "y": j, "w": wide, "h": high} for i in range(COLS - wide + 1) for j in range(ROWS - high + 1)]
            tries = [t for t in tries if t["x"] <= x < t["x"] + wide and t["y"] <= y < t["y"] + high and cls.free(tiles, t)]
            if tries:
                return min(tries, key=lambda t: abs(t["x"] + wide / 2 - x) + abs(t["y"] + high / 2 - y))
        return None

    def reshape(self, tiles: list[dict], tile: dict, **where) -> bool:
        """Déplace ou étire, si la place est libre."""
        if not self.free(tiles, dict(tile, **where), tile):
            return False
        tile.update(where)
        self.save()
        return True

    def duplicate(self, tiles: list[dict], tile: dict) -> dict | None:
        if len(tiles) >= MAX_TILES or tile["kind"] == "map" and sum(t["kind"] == "map" for t in tiles) >= MAX_MAPS:
            return None
        for y in range(ROWS - tile["h"] + 1):
            for x in range(COLS - tile["w"] + 1):
                new = dict(copy.deepcopy(tile), x=x, y=y)
                if self.free(tiles, new):
                    tiles.append(new)
                    self.save()
                    return new
        return None


def recorded(events: list[tuple[float, str, str]], fixed: int | None = None) -> list[list]:
    """[(instant, "down" ou "up", action)] → une macro. fixed : tous les délais à cette durée, sinon les vrais."""
    steps: list[list] = []
    last = None
    for at, do, item in events:
        if last is not None:
            wait = fixed if fixed is not None else round((at - last) * 1000)
            if wait > 0:
                steps.append(["wait", min(WAIT_MAX, wait)])
        steps.append([do, item])
        last = at
    for item in open_items(steps):  # l'enregistrement s'est arrêté touche enfoncée
        steps += [["wait", fixed or 40], ["up", item]]
    return steps[:MAX_STEPS]


def open_items(steps: list[list]) -> list[str]:
    """Ce qui reste enfoncé à la fin d'une macro."""
    held: list[str] = []
    for do, what in steps:
        if do == "down" and what not in held:
            held.append(what)
        elif do == "up" and what in held:
            held.remove(what)
    return held


class Player:
    """Appuie. act(action, enfoncée) fait le geste. Rien ne reste enfoncé après release()."""

    def __init__(self, act, wait=lambda stop, seconds: stop.wait(seconds)) -> None:
        self.act, self.wait = act, wait
        self.locked: list[dict] = []        # cases verrouillées
        self.touched: dict[int, dict] = {}  # doigt -> case
        self.count: dict[str, int] = {}     # action -> combien la tiennent
        self.macros: list[tuple[dict, threading.Event]] = []
        self.ended = lambda tile: None      # une macro vient de finir, sur son propre fil
        self._lock = threading.RLock()

    def _press(self, item: str, down: bool) -> None:
        with self._lock:
            held = self.count.get(item, 0)
            self.count[item] = max(0, held + (1 if down else -1))
            if (held == 0) if down else (held == 1):  # deux cases sur la même touche : elle reste enfoncée
                self.act(item, down)

    def _hold(self, tile: dict, down: bool) -> None:
        for item in tile["items"] if down else reversed(tile["items"]):
            self._press(item, down)

    def down(self, tid: int, tile: dict) -> None:
        with self._lock:
            self.up(tid)  # déjà posé (un relâchement perdu) : sans cela, la touche compterait deux doigts
            self.touched[tid] = tile
            if tile["kind"] == "macro":
                running = [stop for t, stop in self.macros if t is tile]
                if running and tile["repeat"] == "toggle":
                    for stop in running:
                        stop.set()
                elif not running:
                    self.play(tile)
            elif tile["kind"] != "act":
                return
            elif tile["how"] == "toggle":
                known = any(t is tile for t in self.locked)
                self.locked = [t for t in self.locked if t is not tile] if known else [*self.locked, tile]
                self._hold(tile, not known)
            else:
                self._hold(tile, True)

    def up(self, tid: int) -> None:
        with self._lock:
            tile = self.touched.pop(tid, None)
            if not tile:
                return
            if tile["kind"] == "act" and tile["how"] == "hold":
                self._hold(tile, False)
            elif tile["kind"] == "macro" and tile["repeat"] == "hold":
                for t, stop in self.macros:
                    if t is tile:
                        stop.set()

    def play(self, tile: dict) -> None:
        if not tile["steps"]:
            return
        stop = threading.Event()
        with self._lock:
            self.macros.append((tile, stop))
        threading.Thread(target=self._run, args=(tile, [list(s) for s in tile["steps"]], stop), name="macro", daemon=True).start()

    def _run(self, tile: dict, steps: list[list], stop: threading.Event) -> None:
        held: list[str] = []
        try:
            while not stop.is_set():
                waited = 0
                for do, what in steps:
                    if stop.is_set():
                        break
                    if do == "wait":
                        waited += what
                        self.wait(stop, what / 1000)
                    elif do == "down" and what not in held:
                        held.append(what)
                        self._press(what, True)
                    elif do == "up" and what in held:
                        held.remove(what)
                        self._press(what, False)
                if tile["repeat"] == "once":
                    break
                if waited < 30:  # une boucle sans délai noierait le jeu
                    self.wait(stop, 0.03)
        finally:
            for item in reversed(held):
                self._press(item, False)
            with self._lock:
                self.macros = [(t, s) for t, s in self.macros if s is not stop]
            self.ended(tile)

    def on(self, tile: dict) -> bool:
        return any(t is tile for t in (*self.locked, *self.touched.values(), *(t for t, _ in self.macros)))

    def release(self) -> None:
        with self._lock:
            for _, stop in self.macros:
                stop.set()
            locked, touched = self.locked, [t for t in self.touched.values() if t["kind"] == "act" and t["how"] == "hold"]
            self.locked, self.touched = [], {}
            for tile in (*locked, *touched):
                self._hold(tile, False)


class Hands:
    """Fait le geste de chaque action : clavier, souris, manette, doigt. Répète ce qui doit durer.

    bridge() et finger() : créés après cette page, et parfois absents."""

    TICK_S = 0.012

    def __init__(self, bridge, gamepad, finger=lambda: None, command=lambda name: None) -> None:
        self.bridge, self.gamepad, self.finger, self.command = bridge, gamepad, finger, command
        self.going: set[str] = set()  # molette et mouvements en cours
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None

    def act(self, item: str, down: bool) -> None:
        kind, _, rest = item.partition(":")
        if kind == "k":
            self.bridge().key(int(rest), down)
        elif kind == "m" and rest in ("left", "right", "middle"):
            self.bridge().mouse_button({"left": 0x110, "right": 0x111, "middle": 0x112}[rest], down)
        elif kind in ("m", "v"):
            with self._lock:
                (self.going.add if down else self.going.discard)(item)
                if self.going and not (self._thread and self._thread.is_alive()):
                    self._thread = threading.Thread(target=self._keep_going, name="pad-hands", daemon=True)
                    self._thread.start()
        elif kind == "g":
            self.gamepad.button(rest, down)
        elif kind == "s":
            side, _, way = rest.partition(":")
            self.gamepad.stick(side, way, down)
        elif kind == "p":
            finger = self.finger()
            if finger:
                finger.touch(*pad_items.point(item)) if down else finger.lift()
        elif kind == "a" and down:
            self.command(item)

    def _keep_going(self) -> None:
        began, wheel_at = time.monotonic(), 0.0
        while True:
            with self._lock:
                going = set(self.going)
                if not going:
                    self._thread = None
                    return
            now = time.monotonic()
            fast = 4 + 10 * min(1.0, (now - began) / 0.6)  # part doucement, pour viser
            dx = (("v:right" in going) - ("v:left" in going)) * fast
            dy = (("v:down" in going) - ("v:up" in going)) * fast
            if dx or dy:
                self.bridge().emit_mouse_rel(round(dx), round(dy))
            if now >= wheel_at and going & {"m:up", "m:down", "m:wleft", "m:wright"}:
                wheel_at = now + 0.09
                self.bridge().emit_scroll((("m:wright" in going) - ("m:wleft" in going)) * 120, (("m:up" in going) - ("m:down" in going)) * 120)
            time.sleep(self.TICK_S)
