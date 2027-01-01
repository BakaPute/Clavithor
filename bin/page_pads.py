"""Accès → Touches : les cases placées soi-même. Partie de l'écran du bas (voir ui.ModernApp).

Trois temps, un écran à la fois : la page (placer, étirer, nommer), le choix du type, puis les touches de ce type."""
from __future__ import annotations

import copy
import glob
import hashlib
import math
import os
import threading
import time

import gamepad
import game_art
import i18n
import info_layout
import kvm_files
import measures
import mirror
import pad_items
import pads
import shelf
import thor_app as core
import ui as U  # utilisé seulement une fois ui chargé en entier
import zonepick

HOLD_NAMES = (("hold", "Maintenue"), ("toggle", "Verrouillée"))
REPEAT_NAMES = (("once", "Une fois"), ("hold", "Tant que je tiens"), ("toggle", "En boucle"))
STYLE_NAMES = (("solid", "Pleines"), ("glass", "Transparentes"), ("line", "Contours"), ("bare", "Texte seul"))
AREA = (14.0, 92.0, 1212.0, 784.0)
BACKS = os.path.join(os.path.dirname(core.CONFIG_PATH), "backgrounds")
FIXED_MS = 40
HANDLE = 46.0


def _boxes(category: str) -> list[tuple]:
    """Le dessin d'un type : [(actions, texte, x, y, largeur, hauteur, rond)]."""
    out: list[tuple] = []
    left, top = 14.0, 252.0

    def put(items, x, y, w, h, name="", round_=False):
        out.append(((items,) if isinstance(items, str) else tuple(items), name, left + x, top + y, w, h, round_))

    def cross(prefix, cx, cy, s, middle=""):
        for way, dx, dy in (("up", 0, -1), ("down", 0, 1), ("left", -1, 0), ("right", 1, 0)):
            put(prefix(way), cx - s / 2 + dx * (s + 6), cy - s / 2 + dy * (s + 6), s, s, "arrow" + {"up": "103", "down": "108", "left": "105", "right": "106"}[way])
        if middle:
            put(middle, cx - s / 2, cy - s / 2, s, s, "", True)

    if category == "keyboard":
        for i, (name, code) in enumerate(pad_items.EXTRA_KEYS):
            put(f"k:{code}", (i % 9) * 135.6, (i // 9) * 92, 126, 84, name)
    elif category == "keypad":
        for j, row in enumerate(pad_items.KEYPAD):
            for i, (name, code) in enumerate(row):
                put(f"k:{code}", 254 + i * 178, 10 + j * 168, 168, 158, name)
    elif category == "mouse":
        put("m:left", 296, 0, 236, 230)
        put("m:right", 680, 0, 236, 230)
        for i, name in enumerate(("up", "middle", "down")):
            put("m:" + name, 542, i * 78, 128, 72)
        put("m:wleft", 296, 240, 305, 70)
        put("m:wright", 611, 240, 305, 70)
        for way, x, y in (("up", 506, 340), ("left", 296, 452), ("right", 716, 452), ("down", 506, 564)):
            put("v:" + way, x, y, 200, 102)
    elif category == "pad":
        for x, a, b in ((0, "LeftTrigger", "LeftBumper"), (200, "LeftPaddle1", "LeftPaddle2"), (892, "RightPaddle1", "RightPaddle2"), (1022, "RightTrigger", "RightBumper")):
            wide = 120 if x in (200, 892) else 190
            put("g:" + a, x, 0, wide, 72)
            put("g:" + b, x, 80, wide, 72)
        for x, name in ((340, "Select"), (517, "Guide"), (694, "Start")):
            put("g:" + name, x, 0, 168, 72)
        put("g:QuickAccess", 517, 80, 168, 72)
        cross(lambda way: "g:DPad" + way.capitalize(), 190, 292, 82)
        for name, x, y in (("North", 0, -1), ("West", -1, 0), ("East", 1, 0), ("South", 0, 1)):
            put("g:" + name, 1022 - 45 + x * 92, 292 - 45 + y * 92, 90, 90, "", True)
        cross(lambda way: "s:L:" + way, 390, 562, 84, "g:LeftStick")
        cross(lambda way: "s:R:" + way, 822, 562, 84, "g:RightStick")
    elif category == "other":
        for i, (name, items) in enumerate(pad_items.READY):
            put(items, (i % 4) * 306, (i // 4) * 104 + 40, 294, 94, name)
        for i, (name, code) in enumerate(pad_items.MEDIA):
            put(f"k:{code}", i * 204, 316, 192, 94, name)
        for i, item in enumerate(a for a in pad_items.ACTIONS if a not in ("a:steam", "a:quick")):  # déjà plus haut
            put(item, (i % 3) * 408, (i // 3) * 104 + 478, 396, 94)
    return out


class PadsPage:
    def _pads_init(self) -> None:
        self.pads = pads.Pads(os.path.join(os.path.dirname(core.CONFIG_PATH), "pads.json"))
        self.gamepad = gamepad.Gamepad(gamepad.Link(lambda: U.GLib.idle_add(self._pad_link_changed)))
        self.hands = pads.Hands(lambda: self.bridge, self.gamepad, self._pad_finger, lambda name: U.GLib.idle_add(self._pad_command, name))
        self.player = pads.Player(lambda item, down: self.hands.act(item, down))
        self._info_plans: dict = {}           # la mise en page déjà calculée d'une case, et la largeur des textes
        self._info_widths: dict = {}
        self.player.ended = lambda tile: U.GLib.idle_add(self._macro_ended, tile)
        self._pads_game: str | None = None    # le jeu dont les cases sont à l'écran
        self._pads_edit = False
        self._edit_game: str | None = None    # le jeu dont on modifie les cases
        self._tile: dict | None = None        # la case choisie sur la page
        self._tile_drag: list | None = None   # [doigt, case, "move" ou "size", x, y, place visée, a bougé]
        self._pad_fingers: dict[int, tuple] = {}  # doigt -> (case, x, y, …) pour les cases qui suivent le doigt
        self._info_seen: dict[int, list] = {}  # case « Infos » -> ce qu'elle montre
        self._tiles_full = 0.0                # dernier dessin de toute la page
        self._draft: dict | None = None       # la case en cours de réglage : {"tile", "to"} ; to = l'originale, ou None
        self._sheet = ""                      # "", types, items, macro, touch, zone, name, back, info
        self._category = "keyboard"
        self._insert = False                  # on choisit des touches pour les ajouter à la macro
        self._combo: list[str] = []
        self._picker: zonepick.ZonePicker | None = None
        self._picker_for = ""                 # map, area, point, back
        self._recording: dict | None = None   # {"events", "held": {doigt: action}, "fixed"}
        self._fixed_delays = False
        self._step = -1
        self._steps = shelf.Shelf(U.M, 172.0, 640.0, 690.0)
        self._steps_tid: int | None = None
        self._tile_mirrors: dict[int, mirror.Mirror] = {}
        self._backs: list[str] = []
        self._backs_page = 0
        self._backs_tidy = False
        self._back_wait: tuple | None = None  # (zone, taille, moment) d'un fond en train d'être pris
        self._back_image: tuple = ("", None)
        self._thumbs = game_art.Art(lambda: U.GLib.idle_add(self._redraw), load=game_art.load_fit, seek=lambda path, home: path)

    # -- ce que les cases peuvent faire --------------------------------------------------------------------
    def _pad_finger(self):
        return self.finger_drag.finger if self.finger_drag else None

    def _pad_command(self, name: str) -> bool:
        if name.startswith("a:page:"):
            self.set_mode(name[7:], restart_hint=False)
        elif name == "a:off":
            self.blank_now()
        elif name in ("a:steam", "a:quick"):
            self.steam_menu(name[2:])
        return False

    def _pad_link_changed(self) -> bool:
        link = self.gamepad.bus
        self.logger.log(core.DebugCode.UINPUT_OK if link.up else core.DebugCode.ERR_UINPUT_SETUP, f"gamepad: {link.name} {link.error}")
        return self._redraw()

    def _pads_leave(self) -> None:
        self._pads_release()
        self._pad_deaf()
        self._pads_edit, self._sheet, self._draft, self._tile, self._tile_drag = False, "", None, None, None
        self._picker = self._recording = self._back_wait = None

    def _pads_release(self) -> None:
        self.player.release()
        follows = any(held[0]["kind"] in ("area", "map") for held in list(self._pad_fingers.values()))
        self._pad_fingers.clear()
        if follows and self._pad_finger():  # une zone ou une carte tactile : l'écran du haut resterait touché
            self._pad_finger().lift()
        self.gamepad.release()

    def _pads_lose_fingers(self) -> None:
        """L'écran tactile a perdu le fil : lâcher ce que des doigts tiennent. Une case verrouillée le reste."""
        for tid in list(self.player.touched):
            self.player.up(tid)
        held, self._pad_fingers = list(self._pad_fingers.values()), {}
        for tile in (h[0] for h in held):
            if tile["kind"] == "stick":
                self.gamepad.place(tile["side"], 0, 0)
            elif tile["kind"] in ("area", "map") and self._pad_finger():
                self._pad_finger().lift()
        self._tile_drag = self._steps_tid = None
        for tid in list(self._picker.fingers) if self._picker else ():
            self._picker.up(tid)
        if self._recording:
            for tid in [t for t in self._recording["held"] if not isinstance(t, tuple)]:
                self._recording["events"] += [(time.monotonic(), "up", item) for item in reversed(self._recording["held"].pop(tid))]

    def _pads_on(self) -> bool:
        return self.mode == "pads" and not self.screen_off and not self.ui_hidden

    def _pads_borrow(self) -> bool:
        """La capture sert ici à choisir une zone, un point ou un fond."""
        if not self._pads_on() or self.desktop:
            return False
        if self._picker:
            self.mirror.want(self._picker.view, self._picker.size)
        elif self._back_wait:
            self.mirror.want(*self._back_wait[:2])
        else:
            return False
        return True

    def _pads_awake(self) -> bool:
        """Pendant une partie, les cases restent allumées, comme la carte."""
        if self._pads_on() and self._recording is not None:  # les vrais boutons ne comptent pas comme un toucher de l'écran
            return True
        return self._pads_on() and bool(self.game.data["appid"]) and not self._pads_edit and bool(self._layout()["tiles"])

    def _tile_zone(self, tile: dict) -> tuple[list, bool]:
        """(zone, ronde) : la sienne, ou celle de la page Carte pour ce jeu."""
        zone = None if tile["own"] else self._map_zone()
        return (zone["box"], zone["round"]) if zone else (tile["box"], tile["round"])

    def _watch_tiles(self) -> None:
        """Une capture par case « Carte », seulement quand la page est à l'écran."""
        with self._captures:
            self._start_tiles()

    def _start_tiles(self) -> None:
        shown = {}
        if self._pads_on() and not self._sheet and not self.desktop:
            maps = [t for t in self._layout()["tiles"] if t["kind"] == "map"][:pads.MAX_MAPS]
            shown = {id(t): t for t in maps}
        for key in [k for k in self._tile_mirrors if k not in shown]:
            self._tile_mirrors.pop(key).want(None)
        for key, tile in shown.items():
            if key not in self._tile_mirrors:
                self._tile_mirrors[key] = mirror.Mirror(lambda tile=tile: U.GLib.idle_add(self._redraw_tile, tile))
            _, _, w, h = self._tile_box(tile)
            box = self._tile_zone(tile)[0]
            self._tile_mirrors[key].want(box, mirror.fit(box, w, h))

    def _macro_ended(self, tile: dict) -> bool:
        if self._pads_on() and "x" in tile:  # « Essayer » joue une macro sans case
            self._redraw_tile(tile)
        return False

    def _redraw_tile(self, tile: dict) -> bool:
        """Une nouvelle image : seulement sa case. Pendant qu'on modifie, elle peut être dessinée ailleurs."""
        if self._pads_edit:
            return self._redraw()
        x, y, w, h = self._tile_box(tile)
        self._redraw_area(x - 4, y - 4, w + 8, h + 8)
        return False

    # -- géométrie ----------------------------------------------------------------------------------------
    def _pads_appid(self) -> str | None:
        """Le jeu dont on voit les cases. Pendant qu'on les modifie, elles restent les siennes même s'il se ferme."""
        return self._edit_game if self._pads_edit else self.game.data["appid"]

    def _layout(self) -> dict:
        return self.pads.shown(self._pads_appid())

    @staticmethod
    def _tile_box(t: dict) -> tuple[float, float, float, float]:
        cw, ch = AREA[2] / pads.COLS, AREA[3] / pads.ROWS
        return AREA[0] + t["x"] * cw + 3, AREA[1] + t["y"] * ch + 3, t["w"] * cw - 6, t["h"] * ch - 6

    @staticmethod
    def _cell(x: float, y: float) -> tuple[float, float]:
        return (x - AREA[0]) / (AREA[2] / pads.COLS), (y - AREA[1]) / (AREA[3] / pads.ROWS)

    def _key_name(self, code: int) -> str:
        return next((k.label.upper() if len(k.label) == 1 else k.label for row in self.kb_layout.rows for k in row if k.code == code), str(code))

    def _item_name(self, item: str) -> str:
        return pad_items.label(item, self._key_name, i18n.tr)

    def _tile_title(self, t: dict) -> str:
        if t["name"] or t["kind"] in ("map", "info"):
            return t["name"]
        if t["kind"] == "act" and pad_items.ready_name(t["items"]):
            return i18n.tr(pad_items.ready_name(t["items"]))
        if t["kind"] == "act":
            return " + ".join(self._item_name(i) for i in t["items"])
        return i18n.tr({"macro": "Macro", "stick": "Stick gauche" if t.get("side") == "L" else "Stick droit", "pad": "Pavé tactile", "area": "Zone tactile"}[t["kind"]])

    # -- widgets ------------------------------------------------------------------------------------------
    def _pads_widgets(self) -> list:
        if self._sheet:
            return getattr(self, "_sheet_" + self._sheet)()
        Widget, y, tile = U.Widget, 888, self._tile
        if not self._pads_edit:
            return [Widget("pads_edit", U.W - U.M - 260, y, 260, 70, "button", "Modifier", self._flip_pads_edit)]
        step = (U.W - 2 * U.M + 10) / 5
        if tile is not None:
            cells = (("tile_keys", "button", "Régler", self._tile_edit), ("tile_name", "button", "Renommer", lambda: self._open_sheet("name", tile)),
                     ("tile_copy", "button", "Dupliquer", self._tile_copy), ("tile_drop", "danger", "Supprimer", self._tile_drop),
                     ("tile_done", "primary", "OK", lambda: setattr(self, "_tile", None)))
            return [Widget(wid, U.M + i * step, y, step - 10, 70, kind, name, act) for i, (wid, kind, name, act) in enumerate(cells)]
        out = [Widget("pads_back", U.M, y, step * 1.5 - 10, 70, "button", "Fond et aspect", lambda: self._open_sheet("back")),
               Widget("pads_edit", U.M + 4 * step, y, step - 10, 70, "primary", "Terminé", self._flip_pads_edit)]
        if self.pads.others(self._pads_appid()):
            out.append(Widget("pads_copy", U.M + 1.5 * step, y, step * 1.5 - 10, 70, "button", "Reprendre d'un jeu", lambda: self._open_sheet("copy")))
        return out

    # -- écran : reprendre les cases d'un autre jeu -------------------------------------------------------
    def _game_title(self, appid: str) -> str:
        if not appid:
            return i18n.tr("Sans jeu")
        return dict(self.game.data["games"]).get(appid) or (self.past.get(appid) or {}).get("name") or appid

    def _sheet_copy(self) -> list:
        out = []
        for i, source in enumerate(self.pads.others(self._pads_appid())[:14]):
            count = len(self.pads.layouts[source]["tiles"])
            out.append(U.Widget("copy_" + source, U.M + (i % 2) * 613, 152 + (i // 2) * 102, 599, 92, "button", f"{self._game_title(source)}  ·  {count}",
                                lambda source=source: self._copy_from(source)))
        return out + [U.Widget("copy_back", U.M, 888, 300, 70, "button", "Retour", self._close_sheet)]

    def _copy_from(self, source: str) -> None:
        if self._layout()["tiles"] and not self._sure("copy", "Touche encore : les cases actuelles seront remplacées"):
            return
        self.pads.borrow(self._pads_appid(), source)
        self._close_sheet()

    def _draw_sheet_copy(self, cr) -> None:
        U.text(cr, "Reprendre les cases de :", U.M + 8, 122, 24, U.SUB, "l", False)

    def _flip_pads_edit(self) -> None:
        self._pads_release()
        self._edit_game = self.game.data["appid"]
        self._pads_edit, self._tile = not self._pads_edit, None
        if self._pads_edit and self._layout()["tiles"]:
            self.say("Touche une case pour la régler, un endroit vide pour en ajouter", 5.0)

    def _open_sheet(self, name: str, tile: dict | None = None) -> None:
        if tile is not None:
            self._draft = {"tile": copy.deepcopy(tile), "to": tile}
        self._sheet = name
        if name == "back":
            self._backs_page = 0
            threading.Thread(target=self._look_backs, daemon=True).start()
        self.update_mode_bounds()

    def _close_sheet(self) -> None:
        self._pad_deaf()
        self._sheet, self._draft, self._insert, self._picker, self._recording = "", None, False, None, None
        self.update_mode_bounds()

    def _keep_draft(self) -> None:
        """La case réglée rejoint la page."""
        tile, to = pads.clean_tile(self._draft["tile"]), self._draft["to"]
        layout = self._layout()
        if tile is not None:
            if to is None:
                if tile["kind"] == "map" and sum(t["kind"] == "map" for t in layout["tiles"]) >= pads.MAX_MAPS:
                    self.say("Trois cartes au plus sur la même page")
                    return
                layout["tiles"].append(tile)
                self._tile = tile
            else:
                to.clear()
                to.update(tile)
            if not self.pads.save():
                self.say("Réglage non enregistré")
        self._close_sheet()

    def _tile_edit(self) -> None:
        tile = self._tile
        self._draft = {"tile": copy.deepcopy(tile), "to": tile}
        kind = tile["kind"]
        if kind == "act":
            self._combo = list(tile["items"])
            first = tile["items"][0] if tile["items"] else ""
            if first.startswith("p:"):
                self._pick("point", list(pad_items.point(first)))
                return
            self._category = self._category_of(first)
            self._open_sheet("items")
        elif kind == "macro":
            self._open_macro()
        elif kind == "map":
            box, self._draft["tile"]["round"] = self._tile_zone(tile)
            self._pick("view" if tile["own"] else "map", box)
        elif kind == "area":
            self._pick(kind, tile["box"])
        elif kind == "info":
            self._open_sheet("info", tile)
        else:
            self._open_sheet("touch" if kind == "pad" else "types")

    @staticmethod
    def _category_of(item: str) -> str:
        kind, _, rest = item.partition(":")
        if kind == "k":
            code = int(rest)
            return "keypad" if code in pad_items.KEYPAD_NAMES else "other" if code in dict((c, n) for n, c in pad_items.MEDIA) else "keyboard"
        return {"m": "mouse", "v": "mouse", "g": "pad", "s": "pad", "a": "other"}.get(kind, "keyboard")

    def _tile_copy(self) -> None:
        new = self.pads.duplicate(self._layout()["tiles"], self._tile)
        if new is None:
            self.say("Pas assez de place pour une copie")
        else:
            self._tile = new

    def _tile_drop(self) -> None:
        tiles = self._layout()["tiles"]
        tiles[:] = [t for t in tiles if t is not self._tile]
        self._tile = None
        self.pads.save()

    # -- écran : le type ----------------------------------------------------------------------------------
    def _sheet_types(self) -> list:
        mixing = bool(self._combo) or self._insert
        shown = [t for t in pad_items.TYPES if not mixing or t[0] in pad_items.MIXED]
        rows = math.ceil(len(shown) / 3)
        height = (784 + 12) / rows
        out = [U.Widget("type_" + key, U.M + (i % 3) * 408, 92 + (i // 3) * height, 396, height - 12, "tile", name + "\n" + note,
                        lambda key=key: self._pick_type(key), icon=pic) for i, (key, name, note, pic) in enumerate(shown)]
        return out + [U.Widget("type_back", U.M, 888, 300, 70, "button", "Retour",
                               self._back_to_items if self._combo and not self._insert else self._back_to_macro if self._insert else self._close_sheet)]

    def _back_to_items(self) -> None:
        self._sheet = "items"
        self.update_mode_bounds()

    def _pick_type(self, key: str) -> None:
        if key == "map":
            zone = self._map_zone()
            if zone:  # déjà découpée pour ce jeu : rien à refaire
                self._keep_view(zone["box"], zone["round"], False)
            else:
                self._pick("map", None)
        elif key == "view":
            self._pick("view", None)
        elif key == "touch":
            self._sheet = "touch"
        elif key == "macro":
            self._open_macro()
        elif key == "info":
            self._draft["tile"].update(kind="info", show=[])
            self._sheet = "info"
        else:
            self._category, self._sheet = key, "items"
        self.update_mode_bounds()

    # -- écran : les touches d'un type --------------------------------------------------------------------
    def _sheet_items(self) -> list:
        Widget, inner = U.Widget, U.W - 2 * U.M
        if self._recording is not None:
            shown = [t for t in pad_items.TYPES if t[0] in pad_items.MIXED]
            out = self._row("rec", U.M, 172, inner, 68, [
                (key, name, lambda key=key: self._show_category(key), lambda key=key: self._category == key) for key, name, _, _ in shown], 8)
            if self._recording["pad"]:
                out = [Widget("rec_alone", U.M, 172, inner, 68, "switch", "Le jeu reçoit aussi les boutons", self._flip_rec_shared,
                              lambda: self.prefs["rec_shared"])]
            return out + [Widget("rec_stop", U.W - U.M - 300, 92, 300, 70, "danger", "Arrêter", self._stop_recording)]
        out = []
        if self._combo:
            wide = min(230.0, (inner - 12) / len(self._combo) - 34)
            for i, item in enumerate(self._combo):
                out.append(Widget(f"combo_{i}", U.M + 12 + i * (wide + 34), 98, wide, 58, "chip", self._item_name(item), lambda i=i: self._combo.pop(i)))
        cells = [("items_more", 330, "button", "+ Autre type de touche", lambda: self._open_sheet("types"))]
        x = U.M
        for wid, w, kind, name, act in cells:
            out.append(Widget(wid, x, 172, w, 68, kind, name, act))
            x += w + 10
        if not self._insert:
            tile = self._draft["tile"]
            out += self._row("how", x, 172, 390, 68, [
                (k, name, lambda k=k: tile.update(how=k), lambda k=k: tile.get("how", "hold") == k) for k, name in HOLD_NAMES], 8)
            x += 400
        out.append(Widget("items_clear", x, 172, 200, 68, "button", "Effacer", self._combo.clear))
        out.append(Widget("items_ok", U.W - U.M - 250, 172, 250, 68, "primary", "Valider", self._keep_items))
        if self._category == "pad" and not self._insert:
            for side, y in (("L", 470), ("R", 546)):
                out.append(Widget("stick_" + side, 476, y, 288, 66, "button", "Stick gauche complet" if side == "L" else "Stick droit complet",
                                  lambda side=side: self._keep_stick(side)))
        return out

    def _show_category(self, key: str) -> None:
        self._category = key
        self.update_mode_bounds()

    def _keep_stick(self, side: str) -> None:
        self._draft["tile"].update(kind="stick", side=side)
        self._keep_draft()

    def _keep_items(self) -> None:
        if self._insert:
            items = list(self._combo)
            steps = [["down", i] for i in items] + [["wait", FIXED_MS]] + [["up", i] for i in reversed(items)] if items else []
            known = self._draft["tile"]["steps"]
            at = self._step + 1 if self._step >= 0 else len(known)
            if at and at == len(known) and steps and known[-1][0] != "wait":
                steps = [["wait", FIXED_MS], *steps]
            known[at:at] = steps
            del known[pads.MAX_STEPS:]
            self._step = at + len(steps) - 1 if steps else self._step
            self._back_to_macro()
            return
        if not self._combo:
            self.say("Choisis au moins une touche")
            return
        self._draft["tile"].update(kind="act", items=list(self._combo))
        self._draft["tile"].setdefault("how", "hold")
        self._keep_draft()

    def _items_at(self, x: float, y: float) -> tuple[str, ...]:
        for items, _, bx, by, bw, bh, _ in _boxes(self._category):
            if bx <= x <= bx + bw and by <= y <= by + bh:
                return items
        if self._category == "keyboard" and 450 <= y < U.NAV_Y:
            key = self.kb_layout.hit_test(x, y)
            if key:
                return (f"k:{key.code}",)
        return ()

    def _toggle_items(self, items: tuple[str, ...]) -> None:
        if len(items) > 1:  # un raccourci tout prêt remplace ce qui était choisi
            self._combo = list(items)
        elif items[0] in self._combo:
            self._combo.remove(items[0])
        elif len(self._combo) < pads.MAX_ITEMS:
            self._combo.append(items[0])
        else:
            self.say("Huit touches au plus en même temps")

    # -- écran : mesures de la console ----------------------------------------------------------------------
    def _measures_now(self) -> dict:
        session = getattr(self.game, "session", None)
        return {**self.stats.get_stats(), **self.dash.data, "played_s": session.played() if session else None, "game": self.game.data["name"]}

    def _info_keys(self) -> list[str] | None:
        """Les mesures que la page montre en ce moment."""
        if not self._pads_on():
            return None
        if self._sheet:
            return self._draft["tile"].get("show") if self._sheet == "info" else None
        return [key for t in self._layout()["tiles"] if t["kind"] == "info" for key in t["show"]]

    def _sheet_info(self) -> list:
        Widget, show = U.Widget, self._draft["tile"]["show"]
        step, high = (U.W - 2 * U.M + 10) / 4, 92.0
        out = [Widget("info_" + key, U.M + (i % 4) * step, 316 + (i // 4) * high, step - 10, high - 10, "segment", m.name,
                      lambda key=key: self._flip_measure(key), lambda key=key: key in show) for i, (key, m) in enumerate(measures.ALL.items())]
        return out + [Widget("info_back", U.M, 888, 300, 70, "button", "Retour", self._info_back),
                      Widget("info_clear", U.M + 310, 888, 300, 70, "button", "Effacer", show.clear),
                      Widget("info_ok", U.W - U.M - 592, 888, 592, 70, "primary", "Valider", self._keep_info)]

    def _flip_measure(self, key: str) -> None:
        show = self._draft["tile"]["show"]
        if key in show:
            show.remove(key)
        elif measures.clean([*show, key]) == show:
            self.say("Douze mesures au plus dans une case")
        else:
            show.append(key)

    def _info_back(self) -> None:
        if self._draft["to"] is None:
            self._draft["tile"].update(kind="act")
            self._sheet = "types"
        else:
            self._close_sheet()

    def _keep_info(self) -> None:
        if not self._draft["tile"]["show"]:
            self.say("Choisis au moins une mesure")
            return
        self._keep_draft()

    def _draw_sheet_info(self, cr) -> None:
        """La case telle qu'elle sera, à sa taille tant qu'elle tient ici."""
        tile = self._draft["tile"]
        _, _, w, h = self._tile_box(tile)
        w, h = min(w, 760.0), min(h, 196.0)
        x, y = U.W - U.M - w, 92 + (196 - h) / 2
        U.text(cr, "MESURES DE LA CASE", U.M + 8, 112, 20, U.SUB, "l")
        for i, line in enumerate(("Touche celles que tu veux voir,", "dans l'ordre où elles doivent s'afficher.")):
            U.text(cr, line, U.M + 8, 160 + i * 36, 24, U.TXT, "l", False, max_w=420)
        U.rrect(cr, x, y, w, h, 18)
        cr.set_source_rgb(*U.CARD)
        cr.fill_preserve()
        cr.set_source_rgb(*U.LINE)
        cr.set_line_width(2)
        cr.stroke()
        if tile["show"]:
            self._draw_info(cr, tile, x, y, w, h, U.TXT, False, True)

    def _tick_infos(self) -> None:
        """Seulement les cases dont une mesure a changé."""
        data, seen = self._measures_now(), {}
        for tile in self._layout()["tiles"]:
            if tile["kind"] == "info":
                seen[id(tile)] = measures.read(tile["show"], data)
                if seen[id(tile)] != self._info_seen.get(id(tile)):
                    self._redraw_tile(tile)
        self._info_seen = seen

    def _redraw_tick(self) -> None:
        """Chaque seconde. Sur la page Touches, seuls l'heure et les cases qui changent sont redessinés ; le reste l'est
        toutes les dix secondes (burn_in.py déplace l'image peu à peu)."""
        now = time.monotonic()
        if self._pads_on() and not self._sheet and not self._pads_edit and self.notice_until <= self._tiles_full and now - self._tiles_full < 10.0:
            self._redraw_area(0, 0, U.W - 1, U.TOP_H - 1)
            self._tick_infos()
            return
        self._tiles_full = now
        self._redraw_if_on()

    # -- écran : macro ------------------------------------------------------------------------------------
    def _open_macro(self) -> None:
        tile = self._draft["tile"]
        tile["kind"] = "macro"
        tile.setdefault("steps", [])
        tile.setdefault("repeat", "once")
        self._step = -1
        self._back_to_macro()

    def _back_to_macro(self) -> None:
        self._insert, self._combo, self._sheet = False, [], "macro"
        self._steps.setup("list", len(self._draft["tile"]["steps"]))
        if self._step >= 0:
            self._steps.reveal(self._step, False)
        self.update_mode_bounds()

    def _sheet_macro(self) -> list:
        Widget, tile = U.Widget, self._draft["tile"]
        steps, x, w = tile["steps"], 672.0, U.W - U.M - 672.0
        half = (w - 10) / 2
        out = [Widget("mac_rec", x, 92, w, 60, "primary", "Enregistrer à l'écran", self._start_recording),
               Widget("mac_rec_pad", x, 160, w, 60, "primary", "Enregistrer avec les vrais boutons", lambda: self._start_recording(True)),
               Widget("mac_add", x, 228, half, 60, "button", "+ Appui", self._add_press),
               Widget("mac_wait", x + half + 10, 228, half, 60, "button", "+ Délai", self._add_wait)]
        out += self._row("md", x, 296, w, 58, [
            ("real", "Vrais délais", lambda: setattr(self, "_fixed_delays", False), lambda: not self._fixed_delays),
            ("fixed", "Délais de 40 ms", self._fix_delays, lambda: self._fixed_delays)], 10)
        out += self._row("mr", x, 402, w, 62, [
            (k, name, lambda k=k: tile.update(repeat=k), lambda k=k: tile["repeat"] == k) for k, name in REPEAT_NAMES], 10)
        if 0 <= self._step < len(steps):
            third = (w - 20) / 3
            for i, (wid, kind, name, act) in enumerate((("mac_up", "button", "Monter", lambda: self._move_step(-1)), ("mac_down", "button", "Descendre", lambda: self._move_step(1)),
                                                         ("mac_del", "danger", "Retirer", self._drop_step))):
                out.append(Widget(wid, x + i * (third + 10), 540, third, 66, kind, name, act))
            if steps[self._step][0] == "wait":
                quarter = (w - 30) / 4
                for i, d in enumerate((-100, -10, 10, 100)):
                    out.append(Widget(f"mac_ms{d}", x + i * (quarter + 10), 616, quarter, 66, "button", f"{d:+d} ms", lambda d=d: self._change_wait(d)))
        if steps:
            out.append(Widget("mac_try", x, 710, half, 68, "button", "Essayer", self._try_macro))
            out.append(Widget("mac_clear", x + half + 10, 710, half, 68, "danger", "Tout effacer", self._clear_steps))
        out.append(Widget("mac_back", U.M, 888, 300, 70, "button", "Retour", self._close_sheet))
        out.append(Widget("mac_ok", x, 888, w, 70, "primary", "Valider", self._keep_macro))
        return out

    def _keep_macro(self) -> None:
        if not self._draft["tile"]["steps"]:
            self.say("Enregistre une suite, ou ajoute un appui")
            return
        self._keep_draft()

    def _add_press(self) -> None:
        self._insert, self._combo = True, []
        self._open_sheet("types")

    def _add_wait(self) -> None:
        steps = self._draft["tile"]["steps"]
        at = self._step + 1 if self._step >= 0 else len(steps)
        if len(steps) < pads.MAX_STEPS:
            steps.insert(at, ["wait", 100])
            self._step = at
            self._steps.setup("list", len(steps))
            self._steps.reveal(at, False)

    def _fix_delays(self) -> None:
        self._fixed_delays = True
        for step in self._draft["tile"]["steps"]:
            if step[0] == "wait":
                step[1] = FIXED_MS

    def _move_step(self, by: int) -> None:
        steps, i = self._draft["tile"]["steps"], self._step
        if 0 <= i + by < len(steps):
            steps[i], steps[i + by] = steps[i + by], steps[i]
            self._step = i + by
            self._steps.reveal(self._step, False)

    def _drop_step(self) -> None:
        """Retirer un appui retire aussi son relâchement : la macro reste jouable."""
        steps, (do, what) = self._draft["tile"]["steps"], self._draft["tile"]["steps"][self._step]
        gone = {self._step}
        if do == "down":
            gone.add(next((i for i in range(self._step + 1, len(steps)) if steps[i] == ["up", what]), self._step))
        elif do == "up":
            gone.add(next((i for i in range(self._step - 1, -1, -1) if steps[i] == ["down", what]), self._step))
        steps[:] = [s for i, s in enumerate(steps) if i not in gone]
        self._step = min(self._step, len(steps) - 1)
        self._steps.setup("list", len(steps))

    def _change_wait(self, by: int) -> None:
        step = self._draft["tile"]["steps"][self._step]
        step[1] = min(pads.WAIT_MAX, max(10, step[1] + by))
        self._fixed_delays = False

    def _clear_steps(self) -> None:
        self._draft["tile"]["steps"].clear()
        self._step = -1
        self._steps.setup("list", 0)

    def _try_macro(self) -> None:
        self.player.play({"kind": "macro", "repeat": "once", "steps": copy.deepcopy(self._draft["tile"]["steps"])})

    def _start_recording(self, pad: bool = False) -> None:
        """pad : avec les boutons de la Thor. Ceux de l'écran restent utilisables, pour mélanger les deux."""
        self._recording = {"events": [], "held": {}, "pad": pad}
        self._category, self._sheet = "pad" if pad else "keyboard", "items"
        if pad:
            self.gamepad.bus.on_press = lambda item, down, at: U.GLib.idle_add(self._pad_heard, item, down, at)
            self._keep_hearing()
            U.GLib.timeout_add(1000, self._keep_hearing)
        self.update_mode_bounds()

    def _keep_hearing(self) -> bool:
        """L'écoute s'arrête toute seule si elle n'est plus redemandée : la manette revient toujours au jeu."""
        if not (self._recording and self._recording["pad"]):
            return False
        if self._pads_on():  # page masquée ou écran éteint : la manette revient au jeu, et on réécoute ensuite
            self.gamepad.bus.listen("shared" if self.prefs["rec_shared"] else "alone")
        return True

    def _pad_deaf(self) -> None:
        if self._recording and self._recording["pad"]:
            self.gamepad.bus.listen("")

    def _flip_rec_shared(self) -> None:
        self.pref("rec_shared", not self.prefs["rec_shared"])
        self.gamepad.bus.listen("shared" if self.prefs["rec_shared"] else "alone")

    def _pad_heard(self, item: str, down: bool, at: float) -> bool:
        """Un vrai bouton vient d'être appuyé ou relâché."""
        rec = self._recording
        if rec and rec["pad"] and down != (("real", item) in rec["held"]):
            if down:
                rec["held"][("real", item)] = [item]
            else:
                del rec["held"][("real", item)]
            rec["events"].append((at, "down" if down else "up", item))
            self._redraw()
        return False

    def _stop_recording(self) -> None:
        self._pad_deaf()
        steps = pads.recorded(sorted(self._recording["events"], key=lambda e: e[0]), FIXED_MS if self._fixed_delays else None)
        self._recording = None
        known = self._draft["tile"]["steps"]
        if steps:
            known += ([["wait", FIXED_MS]] if known else []) + steps
            del known[pads.MAX_STEPS:]
        self._step = -1
        self._back_to_macro()

    # -- écran : tactile ----------------------------------------------------------------------------------
    def _sheet_touch(self) -> list:
        cards = (("pad", "Mini pavé tactile", "Il déplace la souris. Un toucher bref fait un clic.", "trackpad"),
                 ("point", "Point de l'écran du haut", "La case touche toujours le même endroit, comme un bouton de menu.", "top"),
                 ("area", "Zone de l'écran du haut", "Ton doigt sur la case touche la zone choisie, au même endroit.", "windows"))
        out = [U.Widget("touch_" + key, U.M, 92 + i * 262, U.W - 2 * U.M, 250, "tile", name + "\n" + note, lambda key=key: self._pick_touch(key), icon=pic)
               for i, (key, name, note, pic) in enumerate(cards)]
        return out + [U.Widget("touch_back", U.M, 888, 300, 70, "button", "Retour", lambda: setattr(self, "_sheet", "types"))]

    def _pick_touch(self, key: str) -> None:
        if key == "pad":
            self._draft["tile"]["kind"] = "pad"
            self._keep_draft()
        else:
            self._pick(key, None)

    # -- écran : zone ou point ----------------------------------------------------------------------------
    def _pick(self, what: str, box) -> None:
        if self.desktop:
            self.say("La carte marche en mode jeu, pas sur le bureau.")
            return
        tile = self._draft["tile"] if self._draft else {}
        self._picker, self._picker_for, self._sheet = zonepick.ZonePicker(box, what == "point", tile.get("round", False)), what, "zone"

    def _sheet_zone(self) -> list:
        Widget, pick, tile = U.Widget, self._picker, self._draft["tile"] if self._draft else None
        out = pick.tools()
        if self._picker_for in ("map", "view"):
            out.append(Widget("zone_round", U.M, 878, 290, 76, "switch", "Ronde", lambda: setattr(pick, "round", not pick.round), lambda: pick.round))
            out.append(Widget("zone_touch", U.M + 300, 878, 380, 76, "switch", "Touchable", lambda: tile.update(touch=not tile.get("touch")), lambda: bool(tile.get("touch"))))
        out.append(Widget("zone_back", 704, 878, 230, 76, "button", "Retour", self._zone_back))
        out.append(Widget("zone_ok", 944, 878, 282, 76, "primary", "Valider", self._zone_keep))
        return out

    def _zone_back(self) -> None:
        self._picker = None
        if self._picker_for == "back":
            self._sheet = "back"
        elif self._draft and self._draft["to"] is None:
            self._sheet = "types"
        else:
            self._close_sheet()

    def _zone_keep(self) -> None:
        pick, what, self._picker = self._picker, self._picker_for, None
        if what == "back":
            box = mirror.clean_box(pick.box)
            self._back_wait, self._sheet = (box, mirror.fit(box, AREA[2], AREA[3]), time.monotonic()), "back"
            return
        tile = self._draft["tile"]
        if what in ("map", "view"):
            if what == "map":  # la page Carte et cette case montrent la même
                self._keep_zone(pick.box, pick.round)
            self._keep_view(pick.box, pick.round, what == "view")
            return
        if what == "point":
            tile.update(kind="act", items=[f"p:{pick.box[0]:.4f},{pick.box[1]:.4f}"], how="hold")
        else:
            tile.update(kind=what, box=mirror.clean_box(pick.box))
        self._keep_draft()

    def _keep_view(self, box, round_: bool, own: bool) -> None:
        """Une case qui montre un morceau de l'écran du haut. Neuve, elle prend la forme de ce morceau."""
        tile, box = self._draft["tile"], mirror.clean_box(box)
        tile.update(kind="map", box=box, round=round_, own=own)
        if self._draft["to"] is None:
            cells = box[2] * 1920 / (box[3] * 1080) * (AREA[3] / pads.ROWS) / (AREA[2] / pads.COLS)
            w, h = (8, max(pads.SMALL, round(8 / cells))) if cells >= 1 else (max(pads.SMALL, round(8 * cells)), 8)
            tile.update(pads.Pads.spot(self._layout()["tiles"], tile["x"] + 0.5, tile["y"] + 0.5, w, min(h, pads.ROWS)) or {})
        self._keep_draft()

    # -- écran : nom --------------------------------------------------------------------------------------
    def _sheet_name(self) -> list:
        tile = self._draft["tile"]
        return [U.Widget("name_clear", U.M, 340, 300, 80, "button", "Effacer", lambda: tile.update(name="")),
                U.Widget("name_back", U.M + 310, 340, 300, 80, "button", "Retour", self._close_sheet),
                U.Widget("name_ok", U.W - U.M - 592, 340, 592, 80, "primary", "Valider", self._keep_draft)]

    def _type_name(self, code: int) -> None:
        tile = self._draft["tile"]
        key = next((k for row in self.kb_layout.rows for k in row if k.code == code), None)
        if code == 14:
            tile["name"] = tile["name"][:-1]
        elif code == 28:
            self._keep_draft()
        elif code == 57:
            tile["name"] = (tile["name"] + " ")[:pads.MAX_NAME]
        elif key and len(key.label) == 1:
            tile["name"] = (tile["name"] + (key.label.upper() if not tile["name"] or tile["name"].endswith(" ") else key.label))[:pads.MAX_NAME]

    # -- écran : fond et aspect ---------------------------------------------------------------------------
    def _look_backs(self) -> None:
        self._tidy_backs()
        found = []
        folders = [BACKS, *kvm_files.screenshot_dirs()]
        try:
            folders.append(kvm_files.download_dir())
        except OSError:
            pass
        for folder in folders:
            found += [p for p in glob.glob(os.path.join(glob.escape(folder), "*")) if p.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
        copies = {self._copy_name(p) for p in found if os.path.dirname(p) != BACKS}
        found = [p for p in found if os.path.basename(p) not in copies]  # l'original suffit, pas sa copie
        self._backs = sorted(found, key=lambda p: -os.path.getmtime(p) if os.path.exists(p) else 0)[:96]
        U.GLib.idle_add(self._redraw)

    @staticmethod
    def _copy_name(path: str) -> str:
        """Toujours le même nom pour la même image : la choisir deux fois ne la copie pas deux fois."""
        try:
            stat = os.stat(path)
        except OSError:
            return ""
        return "image-" + hashlib.sha1(f"{path}|{stat.st_size}|{int(stat.st_mtime)}".encode()).hexdigest()[:12] + ".png"

    def _tidy_backs(self) -> None:
        """La 1.4.0 copiait l'image à chaque choix : ces doublons s'en vont, une seule fois."""
        old = [p for p in sorted(glob.glob(os.path.join(glob.escape(BACKS), "*.png"))) if os.path.basename(p)[:-4].isdigit()]
        if self._backs_tidy or not old:
            return
        self._backs_tidy = True
        sources = [p for d in (*kvm_files.screenshot_dirs(), kvm_files.download_dir()) for p in glob.glob(os.path.join(glob.escape(d), "*"))
                   if p.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
        seen = [(p, game_art.sketch(p)) for p in sorted(sources, key=os.path.getmtime, reverse=True)[:200]]
        for path in old:
            look = game_art.sketch(path)
            twin = next((p for p, other in seen if game_art.alike(look, other)), None)
            name = os.path.basename(path)
            if twin is None:  # une vraie prise de l'écran du haut
                kept = os.path.join(BACKS, "ecran-" + name)
                os.replace(path, kept)
                seen.append((kept, look))
            else:
                kept = twin if os.path.dirname(twin) == BACKS else os.path.join(BACKS, self._copy_name(twin))
                if not os.path.exists(kept):
                    os.replace(path, kept)
                else:
                    os.remove(path)
            for layout in list(self.pads.layouts.values()):
                if layout["back"] == name:
                    layout["back"] = os.path.basename(kept)
        self.pads.save()

    def _drop_back(self) -> None:
        name = self._layout()["back"]
        if not self._sure("back", "Touche encore pour effacer cette image"):
            return
        for layout in self.pads.layouts.values():
            if layout["back"] == name:
                layout["back"] = ""
        self.pads.save()
        path = os.path.join(BACKS, name)
        self._backs = [p for p in self._backs if p != path]
        if os.path.exists(path):
            os.remove(path)

    def _sheet_back(self) -> list:
        Widget, layout, inner = U.Widget, self._layout(), U.W - 2 * U.M
        out = self._row("style", U.M, 128, inner, 66, [
            (k, name, lambda k=k: self._set_layout("style", k), lambda k=k: layout["style"] == k) for k, name in STYLE_NAMES], 10)
        out += [Widget("back_shot", U.M, 240, 599, 80, "primary", "Prendre l'écran du haut", lambda: self._pick("back", [0.0, 0.0, 1.0, 1.0])),
                Widget("back_none", U.M + 613, 240, 599, 80, "button", "Aucun fond", lambda: self._set_layout("back", ""))]
        step, start = (inner + 12) / 4, self._backs_page * 8
        for i, path in enumerate(self._backs[start:start + 8]):
            out.append(Widget(f"thumb_{path}", U.M + (i % 4) * step, 368 + (i // 4) * 240, step - 12, 228, "thumb", os.path.basename(path), lambda path=path: self._use_back(path)))
        if layout["back"].startswith("ecran-"):  # prise ici : c'est le seul exemplaire
            out.append(Widget("back_drop", U.M, 888, 300, 70, "danger", "Effacer l'image", self._drop_back))
        last = max(0, (len(self._backs) - 1) // 8)
        if last:
            out.append(Widget("back_prev", 340, 888, 200, 70, "button", "Précédent", lambda: setattr(self, "_backs_page", max(0, self._backs_page - 1))))
            out.append(Widget("back_next", 550, 888, 200, 70, "button", "Suivant", lambda: setattr(self, "_backs_page", min(last, self._backs_page + 1))))
        return out + [Widget("back_ok", U.W - U.M - 300, 888, 300, 70, "primary", "Terminé", self._close_sheet)]

    def _set_layout(self, key: str, value: str) -> None:
        self._layout()[key] = value
        self.pads.save()

    def _use_back(self, path: str) -> None:
        def work():
            try:
                name = os.path.basename(path)
                if os.path.dirname(path) != BACKS:
                    name = self._copy_name(path)
                    if not os.path.exists(os.path.join(BACKS, name)):
                        game_art.shrink(path, os.path.join(BACKS, name), int(AREA[2]), int(AREA[3]))
                U.GLib.idle_add(self._set_layout, "back", name)
            except Exception:  # image abîmée, disque plein
                U.GLib.idle_add(self.say, "Cette image ne s'ouvre pas")
            U.GLib.idle_add(self._redraw)
        threading.Thread(target=work, daemon=True).start()

    def _take_back(self) -> None:
        """Le fond demandé : dès que la capture montre la bonne zone."""
        if not self._back_wait:
            return
        box, size, since = self._back_wait
        picture = self.mirror.picture()
        if picture and self.mirror.box == box and picture.get_width() == size[0]:
            self._back_wait, name = None, f"ecran-{int(time.time())}.png"
            try:
                os.makedirs(BACKS, exist_ok=True)
                picture.write_to_png(os.path.join(BACKS, name))
                self._set_layout("back", name)
                self._backs = [os.path.join(BACKS, name), *self._backs]
                self.say("Fond enregistré")
            except OSError:
                self.say("Réglage non enregistré")
        elif time.monotonic() - since > 12:
            self._back_wait = None
            self.say(self.mirror.message or "Pas d'image de l'écran du haut")

    # -- toucher ------------------------------------------------------------------------------------------
    def _pads_touch_down(self, tid: int, x: float, y: float) -> bool:
        if not self._pads_on():
            return False
        if self._sheet:
            return self._sheet_touch_down(tid, x, y)
        if not (AREA[0] <= x < AREA[0] + AREA[2] and AREA[1] <= y < AREA[1] + AREA[3]):
            return False
        tiles, (cx, cy) = self._layout()["tiles"], self._cell(x, y)
        tile = pads.Pads.at(tiles, cx, cy)
        self._touch_owner[tid] = "pads"
        if self._pads_edit:
            if self._tile_drag is None:
                self._edit_down(tid, x, y, cx, cy, tiles, tile)
            return True
        if tile is not None:
            if tile["kind"] != "info":
                self._haptic()
            self._play_down(tid, tile, x, y)
        return True

    def _edit_down(self, tid, x, y, cx, cy, tiles, tile) -> None:
        chosen = self._tile
        if chosen is not None:  # la poignée dépasse un peu de la case
            bx, by, bw, bh = self._tile_box(chosen)
            if math.hypot(x - bx - bw, y - by - bh) < HANDLE:
                self._tile_drag = [tid, chosen, "size", x, y, dict(chosen), False]
                return
        self._haptic()
        if tile is not None:
            self._tile = tile
            self._tile_drag = [tid, tile, "move", x, y, dict(tile), False]
        elif chosen is not None:
            self._tile = None  # un toucher à côté lâche la case ; le suivant en ajoute une
        elif len(tiles) >= pads.MAX_TILES:
            self.say("Cette page est pleine")
        else:
            spot = pads.Pads.spot(tiles, cx, cy)
            if spot is None:
                self.say("Pas assez de place ici")
                return
            self._draft = {"tile": {**spot, "kind": "act", "name": "", "items": [], "how": "hold"}, "to": None}
            self._combo, self._insert = [], False
            self._open_sheet("types")

    def _play_down(self, tid: int, tile: dict, x: float, y: float) -> None:
        kind = tile["kind"]
        if kind == "info":  # elle montre, elle ne fait rien
            return
        self.player.down(tid, tile)
        if kind in ("stick", "pad"):
            self._pad_fingers[tid] = (tile, x, y, time.monotonic(), x, y)
            if kind == "stick":
                self._stick_at(tile, x, y)
        elif kind == "area" or kind == "map" and tile["touch"]:
            finger = self._pad_finger()
            if finger and not finger.down:
                self._pad_fingers[tid] = (tile, x, y, 0.0, x, y)
                finger.touch(*self._through(tile, x, y))

    def _stick_at(self, tile: dict, x: float, y: float) -> None:
        bx, by, bw, bh = self._tile_box(tile)
        reach = min(bw, bh) * 0.38
        self.gamepad.place(tile["side"], (x - bx - bw / 2) / reach or 0.001, (y - by - bh / 2) / reach)

    def _through(self, tile: dict, x: float, y: float) -> tuple[float, float]:
        """Le point de l'écran du haut sous le doigt."""
        bx, by, bw, bh = self._tile_box(tile)
        if tile["kind"] == "map":  # l'image garde sa forme : elle est centrée dans la case
            w, h = mirror.fit(self._tile_zone(tile)[0], bw, bh)
            bx, by, bw, bh = bx + (bw - w) / 2, by + (bh - h) / 2, w, h
        zx, zy, zw, zh = self._tile_zone(tile)[0] if tile["kind"] == "map" else tile["box"]
        return zx + min(1.0, max(0.0, (x - bx) / bw)) * zw, zy + min(1.0, max(0.0, (y - by) / bh)) * zh

    def _pads_touch_move(self, tid: int, x: float, y: float) -> bool:
        owner = self._touch_owner.get(tid)
        if owner == "pads_zone":
            if self._picker:
                self._picker.move(tid, x, y)
            return True
        if owner == "pads_steps":
            self._steps.move(x, y, time.monotonic())
            return True
        if owner not in ("pads", "pads_rec"):
            return False
        drag = self._tile_drag
        if drag and drag[0] == tid:
            tile, place = drag[1], drag[5]
            drag[6] = drag[6] or abs(x - drag[3]) + abs(y - drag[4]) > U.DRAG_PX
            dx, dy = round((x - drag[3]) / (AREA[2] / pads.COLS)), round((y - drag[4]) / (AREA[3] / pads.ROWS))
            if drag[2] == "size":
                place.update(w=min(pads.COLS - tile["x"], max(pads.SMALL, tile["w"] + dx)), h=min(pads.ROWS - tile["y"], max(pads.SMALL, tile["h"] + dy)))
            else:
                place.update(x=min(pads.COLS - tile["w"], max(0, tile["x"] + dx)), y=min(pads.ROWS - tile["h"], max(0, tile["y"] + dy)))
            return True
        held = self._pad_fingers.get(tid)
        if held:
            tile, px, py, began, x0, y0 = held
            if tile["kind"] == "stick":
                self._stick_at(tile, x, y)
            elif tile["kind"] == "pad":
                speed = 1.4 * self.gesture.sensitivity
                dx, dy = (x - px) * speed, (y - py) * speed
                self.bridge.emit_mouse_rel(int(dx), int(dy))
                self._pad_fingers[tid] = (tile, x - (dx - int(dx)) / speed, y - (dy - int(dy)) / speed, began, x0, y0)  # le reste compte au prochain pas
            else:
                self._pad_finger().touch(*self._through(tile, x, y))
        return True

    def _pads_touch_up(self, tid: int) -> bool:
        owner = self._touch_owner.get(tid)
        if owner == "pads_zone":
            self._touch_owner.pop(tid)
            if self._picker:
                self._picker.up(tid)
            return True
        if owner == "pads_steps":
            self._touch_owner.pop(tid)
            self._steps_tid = None
            if self._steps.up(time.monotonic()):
                index = self._steps.at(*self._steps_at)
                self._step = -1 if index is None or index == self._step else index
            U.GLib.timeout_add(16, self._steps_glide)
            return True
        if owner == "pads_rec":
            self._touch_owner.pop(tid)
            if self._recording:
                for item in reversed(self._recording["held"].pop(tid, ())):
                    self._recording["events"].append((time.monotonic(), "up", item))
            return True
        if owner != "pads":
            return False
        self._touch_owner.pop(tid)
        self.player.up(tid)
        held = self._pad_fingers.pop(tid, None)
        if held:
            tile, x, y, began, x0, y0 = held
            if tile["kind"] == "stick":
                self.gamepad.place(tile["side"], 0, 0)
            elif tile["kind"] == "pad":
                if time.monotonic() - began < 0.22 and math.hypot(x - x0, y - y0) < 12:
                    self.bridge.tap_button(core.BTN_LEFT)
            elif self._pad_finger():
                self._pad_finger().lift()
        drag = self._tile_drag
        if drag and drag[0] == tid:
            self._tile_drag = None
            if drag[6]:
                self.pads.reshape(self._layout()["tiles"], drag[1], **{k: drag[5][k] for k in ("x", "y", "w", "h")})
        return True

    def _steps_glide(self) -> bool:
        moving = self._steps.step(0.016)
        self.drawing_area.queue_draw()
        return moving

    def _sheet_touch_down(self, tid: int, x: float, y: float) -> bool:
        if self._sheet == "zone" and self._picker and self._picker.down(tid, x, y):
            self._touch_owner[tid] = "pads_zone"
            return True
        if self._sheet == "macro" and self._steps.has(x, y) and self._steps_tid not in self._touch_owner:
            self._touch_owner[tid], self._steps_tid, self._steps_at = "pads_steps", tid, (x, y)
            self._steps.down(x, y, time.monotonic())
            return True
        if self._sheet == "name" and 450 <= y < U.NAV_Y:
            key = self.kb_layout.hit_test(x, y)
            if key:
                self._haptic()
                self._type_name(key.code)
            self._touch_owner[tid] = "none"
            return True
        if self._sheet == "items" and y >= 246 and not any(w.has(x, y) for w in self._sheet_items()) and y < U.NAV_Y:
            items = self._items_at(x, y)
            self._touch_owner[tid] = "none"
            if items:
                self._haptic()
                if self._recording is not None:
                    self._touch_owner[tid] = "pads_rec"
                    self._recording["held"][tid] = items
                    self._recording["events"] += [(time.monotonic(), "down", item) for item in items]
                else:
                    self._toggle_items(items)
            return True
        return False

    # -- dessin -------------------------------------------------------------------------------------------
    def _draw_pads(self, cr) -> None:
        self._take_back()
        self._watch_map()
        self._watch_tiles()
        if self._sheet:
            getattr(self, "_draw_sheet_" + self._sheet, lambda cr: None)(cr)
            return
        layout, drag = self._layout(), self._tile_drag
        self._draw_back(cr, layout["back"])
        if self._pads_edit:
            cw, ch = AREA[2] / pads.COLS, AREA[3] / pads.ROWS
            cr.set_source_rgba(*U.SUB, 0.35)
            for i in range(0, pads.COLS + 1, 2):
                for j in range(0, pads.ROWS + 1, 2):
                    cr.rectangle(AREA[0] + i * cw - 1.5, AREA[1] + j * ch - 1.5, 3, 3)
            cr.fill()
        if not layout["tiles"] and not layout["back"] or self._pads_edit and not layout["tiles"]:
            lines = (("Touche l'endroit où tu veux ta première case.",) if self._pads_edit else
                     ("Place ici tes propres cases : touches, boutons de manette, macros, carte…", "Touche « Modifier » pour commencer."))
            for i, line in enumerate(lines):
                U.text(cr, line, U.W / 2, 440 + i * 52, 28, U.SUB, bold=False, max_w=U.W - 120)
        left, top, right, bottom = cr.clip_extents()
        for tile in sorted(layout["tiles"], key=lambda t: t is self._tile):  # la case choisie par-dessus : sa poignée dépasse
            shown = drag[5] if drag and drag[1] is tile and drag[6] else tile
            x, y, w, h = self._tile_box(shown)
            if x > right + 24 or y > bottom + 24 or x + w < left - 24 or y + h < top - 24:
                continue  # une autre case est seule redessinée
            self._draw_tile(cr, tile, shown, layout)

    def _draw_back(self, cr, name: str) -> None:
        if name != self._back_image[0]:
            image = None
            if name:
                try:
                    image = game_art.load_fit(os.path.join(BACKS, name), (int(AREA[2]), int(AREA[3])))
                except Exception:  # fichier effacé ou abîmé
                    pass
            self._back_image = (name, image)
        image = self._back_image[1]
        if image:
            cr.set_source_surface(image, AREA[0] + (AREA[2] - image.get_width()) / 2, AREA[1] + (AREA[3] - image.get_height()) / 2)
            cr.paint()

    def _draw_tile(self, cr, tile: dict, shown: dict, layout: dict) -> None:
        x, y, w, h = self._tile_box(shown)
        on, style, editing = self.player.on(tile), layout["style"], self._pads_edit
        chosen = editing and tile is self._tile
        live = self._tile_mirrors.get(id(tile))
        picture = live.picture() if live else None
        U.rrect(cr, x, y, w, h, 18)
        if tile["kind"] == "map":
            cr.set_source_rgba(0, 0, 0, 0.35 if layout["back"] else 0.0)
            cr.fill()
            if picture:
                self._draw_live(cr, picture, x, y, w, h, self._tile_zone(tile)[1])
            else:
                U.text(cr, (live.message if live else "") or ("Écran du haut" if tile["own"] else "Carte"), x + w / 2, y + h / 2, 22, U.SUB, bold=False, max_w=w - 16)
        elif on or style in ("solid", "glass"):
            glass = style == "glass" and not on
            cr.set_source_rgba(*(self.accent if on else (1.0, 1.0, 1.0) if glass else U.CARD), 0.15 if glass else 0.6 if on and layout["back"] else 1.0)
            cr.fill()
        cr.new_path()
        bad = shown is not tile and not pads.Pads.free(layout["tiles"], shown, tile)
        if editing or style in ("solid", "line", "glass") and tile["kind"] != "map":
            U.rrect(cr, x, y, w, h, 18)
            cr.set_source_rgb(*(U.RED if bad else self.accent if chosen or editing and style == "bare" else U.LINE if style == "solid" else U.SUB))
            cr.set_line_width(4 if chosen else 2)
            cr.stroke()
        ink = (0.01, 0.10, 0.13) if on and style in ("solid", "glass", "line") else U.TXT
        if tile["kind"] == "stick":
            self._draw_stick(cr, tile, x, y, w, h)
        if tile["kind"] == "info":
            self._draw_info(cr, tile, x, y, w, h, ink, bool(layout["back"] and style != "solid"), editing)
            title = ""
        else:
            title = self._tile_title(tile)
        if title and not (tile["kind"] == "stick" and not tile["name"]):
            at = y + h - 20 if tile["kind"] in ("map", "stick") else y + h / 2
            size = 20 if tile["kind"] in ("map", "stick") else max(17, min(34, h * 0.36))
            if layout["back"] and style != "solid" or tile["kind"] == "map":  # lisible sur n'importe quelle image
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                    U.text(cr, title, x + w / 2 + dx, at + dy, size, (0, 0, 0), max_w=w - 14)
            U.text(cr, title, x + w / 2, at, size, ink, max_w=w - 14)
        note = {"toggle": "Verrouillée"}.get(tile.get("how")) if tile["kind"] == "act" else dict(REPEAT_NAMES).get(tile.get("repeat")) if tile["kind"] == "macro" else None
        if note and h > 110:
            U.text(cr, note, x + w / 2, y + h - 18, 16, ink if on else U.SUB, bold=False, max_w=w - 14)
        if chosen:  # la poignée : tirer pour changer la taille
            cr.arc(x + w - 4, y + h - 4, 19, 0, 2 * math.pi)
            cr.set_source_rgb(*self.accent)
            cr.fill()
            cr.set_source_rgb(0.01, 0.10, 0.13)
            cr.set_line_width(3)
            for d in (-7, 1):
                cr.move_to(x + w - 4 + d + 6, y + h - 4 - 7)
                cr.line_to(x + w - 4 - 7, y + h - 4 + d + 6)
            cr.stroke()

    def _draw_info(self, cr, tile, x, y, w, h, ink, outlined: bool, editing: bool) -> None:
        """Les mesures, aussi grandes que la case le permet. Trop petite, elle montre les premières, lisibles."""
        def write(s, at, line, size, color, align="c", bold=True):
            if outlined:
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                    U.text(cr, s, at + dx, line + dy, size, (0, 0, 0), align, bold)
            U.text(cr, s, at, line, size, color, align, bold)

        if tile["name"] and h > 120:
            size = max(16, min(26, h * 0.12))
            if outlined:
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                    U.text(cr, tile["name"], x + w / 2 + dx, y + 8 + size / 2 + dy, size, (0, 0, 0), max_w=w - 20)
            U.text(cr, tile["name"], x + w / 2, y + 8 + size / 2, size, U.SUB, max_w=w - 20)
            y, h = y + size + 8, h - size - 8
        found = measures.read(tile["show"], self._measures_now())
        asked = (w, h, i18n.current, *((s.value, s.unit, s.label) for s in found))
        plan = self._info_plans.get(asked)
        if plan is None:
            if len(self._info_plans) > 200:
                self._info_plans.clear()
            plan = self._info_plans[asked] = info_layout.plan(w - 12, h - 8, asked[3:], lambda s, bold: self._wide(cr, s, bold))
        for shown, cell in zip(found, plan.cells):
            color = ink
            if shown.tint and shown.value != measures.NONE:
                number = int(shown.value.rstrip(" %°"))
                color = U.heat(number) if shown.tint == "heat" else U.RED if number <= 20 else ink
            if color == U.TXT:
                color = ink
            cx, cy = x + 6 + cell.x + cell.w / 2, y + 4 + cell.y + cell.h / 2
            unit = shown.unit if cell.unit else ""
            value_w = self._wide(cr, shown.value, True) * plan.size
            unit_w = (self._wide(cr, unit, False) * cell.unit + plan.size * 0.18) if unit else 0.0
            if plan.beside:
                left = cx - cell.w / 2 + 8
                write(shown.label, left, cy, plan.label, U.SUB, "l", False)
                right = cx + cell.w / 2 - 8
                write(shown.value, right - unit_w, cy, plan.size, color, "r")
            else:
                write(shown.label, cx, cy - plan.size * 0.42 - 2, plan.label, U.SUB, "c", False)
                right, cy = cx + (value_w + unit_w) / 2, cy + plan.label * 0.5 + 2
                write(shown.value, right - unit_w, cy, plan.size, color, "r")
            if unit:
                write(unit, right, cy + plan.size * 0.36 - cell.unit * 0.36, cell.unit, U.SUB, "r", False)
        if editing and len(plan.cells) < len(found):
            U.text(cr, f"+{len(found) - len(plan.cells)}", x + 10, y + h - 12, 18, self.accent, "l")

    def _wide(self, cr, s: str, bold: bool) -> float:
        """Largeur d'un texte, pour une taille de 1. Gardée : les mêmes nombres reviennent sans cesse."""
        s = i18n.tr(s)
        known = self._info_widths.get((s, bold))
        if known is not None:
            return known
        if len(self._info_widths) > 1000:
            self._info_widths.clear()
        cr.select_font_face("Sans", U.cairo.FONT_SLANT_NORMAL, U.cairo.FONT_WEIGHT_BOLD if bold else U.cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(100)
        return self._info_widths.setdefault((s, bold), cr.text_extents(s).x_advance / 100)

    def _draw_stick(self, cr, tile, x, y, w, h) -> None:
        reach, cx, cy = min(w, h) * 0.38, x + w / 2, y + h / 2
        cr.arc(cx, cy, reach * 1.12, 0, 2 * math.pi)
        cr.set_source_rgba(*U.SUB, 0.6)
        cr.set_line_width(3)
        cr.stroke()
        held = next((f for f in self._pad_fingers.values() if f[0] is tile), None)
        dx, dy = self.gamepad.free.get(tile["side"], (0, 0)) if held else (0, 0)
        cr.arc(cx + dx * reach, cy + dy * reach, reach * 0.48, 0, 2 * math.pi)
        cr.set_source_rgb(*(self.accent if held else U.CARD_HI))
        cr.fill()
        U.text(cr, "G" if tile["side"] == "L" else "D", cx + dx * reach, cy + dy * reach, reach * 0.4, U.TXT)

    def _draw_sheet_items(self, cr) -> None:
        U.card(cr, U.M, 92, U.W - 2 * U.M, 70)
        if self._recording is not None:
            count = sum(e[1] == "down" for e in self._recording["events"])
            cr.arc(U.M + 40, 127, 13, 0, 2 * math.pi)
            cr.set_source_rgb(*U.RED)
            cr.fill()
            last = next((e[2] for e in reversed(self._recording["events"]) if e[1] == "down"), None)
            link = self.gamepad.bus
            if self._recording["pad"] and not link.heard:
                U.text(cr, link.deaf or "Recherche de la manette…", U.M + 70, 127, 26, U.AMBER, "l", max_w=820)
            else:
                U.text(cr, i18n.tf("Appuie dans l'ordre · {} touches", count) + (f" · {self._item_name(last)}" if last else ""), U.M + 70, 127, 26, U.TXT, "l", max_w=820)
        elif not self._combo:
            U.text(cr, "Touche une ou plusieurs touches : elles seront appuyées ensemble.", U.W / 2, 127, 25, U.SUB, bold=False, max_w=U.W - 80)
        else:
            wide = min(230.0, (U.W - 2 * U.M - 12) / len(self._combo) - 34)
            for i in range(1, len(self._combo)):
                U.text(cr, "+", U.M + 12 + i * (wide + 34) - 17, 127, 28, U.SUB)
        chosen = {i for held in self._recording["held"].values() for i in held} if self._recording is not None else set(self._combo)
        for items, name, x, y, w, h, round_ in _boxes(self._category):
            on = all(i in chosen for i in items)
            if round_:
                cr.arc(x + w / 2, y + h / 2, min(w, h) / 2, 0, 2 * math.pi)
            else:
                U.rrect(cr, x, y, w, h, 16)
            cr.set_source_rgb(*(self.accent if on else U.CARD_HI))
            cr.fill()
            ink = (0.01, 0.10, 0.13) if on else U.TXT
            if name.startswith("arrow"):
                U.arrow(cr, int(name[5:]), x + w / 2, y + h / 2, ink, 17)
            else:
                U.text(cr, name or self._item_name(items[0]), x + w / 2, y + h / 2, 30 if round_ else 26, ink, max_w=w - 14)
        if self._category == "keyboard":
            self._lit_keys = {int(i[2:]) for i in chosen if i.startswith("k:")}
            self._draw_keys(cr)
            self._lit_keys = set()
        elif self._category == "pad":
            for label, x in (("Stick gauche", 390), ("Stick droit", 822)):
                U.text(cr, label, 14 + x, 252 + 410, 20, U.SUB, bold=False)
            self.gamepad.ready()
            link = self.gamepad.bus
            line, ink = ("Manette de la Thor : prête", U.GREEN) if link.up else ("Manette de la Thor : pas de réponse" if link.error else "Recherche de la manette…", U.AMBER)
            U.text(cr, line, U.W / 2, 252 + 176, 20, ink, bold=False, max_w=500)
            if link.error:
                U.text(cr, link.error, U.W / 2, 252 + 202, 16, U.SUB, bold=False, max_w=500)
        elif self._category == "other":
            for label, y in (("RACCOURCIS", 18), ("SON ET MUSIQUE", 294), ("OMNITHOR", 456)):
                U.text(cr, label, U.M + 8, 252 + y, 20, U.SUB, "l")

    def _draw_sheet_macro(self, cr) -> None:
        steps, x = self._draft["tile"]["steps"], 672.0
        U.card(cr, U.M, 92, 640, 784, "")
        U.text(cr, i18n.tf("Étapes : {}", len(steps)) if steps else "ÉTAPES", U.M + 22, 130, 22, U.SUB, "l")
        total = sum(w for do, w in steps if do == "wait")
        if steps:
            U.text(cr, f"{total / 1000:.2f} s", U.M + 618, 130, 22, U.SUB, "r")
        else:
            for i, line in enumerate(("Enregistre à l'écran ou avec les vrais boutons :", "appuie dans l'ordre voulu.")):
                U.text(cr, line, U.M + 320, 440 + i * 44, 25, U.SUB, bold=False, max_w=590)
        self._steps.setup("list", len(steps))
        cr.save()
        cr.rectangle(self._steps.x, self._steps.y, self._steps.w, self._steps.h)
        cr.clip()
        for i in self._steps.seen():
            do, what = steps[i]
            sx, sy, sw, sh = self._steps.place(i)
            sx, sw = sx + 16, sw - 22
            U.rrect(cr, sx, sy, sw, sh, 14)
            cr.set_source_rgb(*(U.CARD_HI if i == self._step else U.FIELD))
            cr.fill()
            if i == self._step:
                U.rrect(cr, sx, sy + 10, 7, sh - 20, 3)
                cr.set_source_rgb(*self.accent)
                cr.fill()
            middle = sy + sh / 2
            if do == "wait":
                U.text(cr, i18n.tr("Attendre"), sx + 74, middle, 24, U.SUB, "l", False)
                U.text(cr, f"{what} ms", sx + sw - 22, middle, 25, U.SUB, "r")
            else:
                U.arrow(cr, 108 if do == "down" else 103, sx + 40, middle, self.accent if do == "down" else U.SUB, 12)
                U.text(cr, self._item_name(what), sx + 74, middle, 26, U.TXT, "l", max_w=sw - 250)
                U.text(cr, "appuyer" if do == "down" else "relâcher", sx + sw - 22, middle, 20, U.SUB, "r", False)
        cr.restore()
        if self._steps.limit > 0:
            part = max(60.0, self._steps.h ** 2 / (self._steps.h + self._steps.limit))
            U.rrect(cr, U.M + 630, self._steps.y + (self._steps.h - part) * self._steps.offset / self._steps.limit, 6, part, 3)
            cr.set_source_rgb(*U.SUB)
            cr.fill()
        U.text(cr, "Quand je touche la case", x + 4, 376, 22, U.SUB, "l", False)
        chosen = 0 <= self._step < len(steps)
        U.text(cr, "Étape choisie" if chosen else "Touche une étape pour la modifier.", x + 4, 512, 22, U.SUB, "l", False)

    def _draw_sheet_zone(self, cr) -> None:
        self._picker.draw(cr, self.mirror.picture(), self.mirror.box, self.accent, self.mirror.message or "En attente de l'image du jeu…")

    def _draw_sheet_name(self, cr) -> None:
        U.card(cr, U.M, 150, U.W - 2 * U.M, 150, "NOM DE LA CASE")
        name = self._draft["tile"]["name"]
        U.text(cr, name + "|" if name else self._tile_title(self._draft["tile"]) or "…", U.W / 2, 238, 44, self.accent if name else U.SUB, max_w=U.W - 100)
        self._draw_keys(cr)

    def _draw_sheet_back(self, cr) -> None:
        U.text(cr, "ASPECT DES CASES", U.M + 8, 110, 20, U.SUB, "l")
        U.text(cr, "IMAGE DE FOND", U.M + 8, 222, 20, U.SUB, "l")
        note = ("Image en cours…" if self._back_wait else "Tes captures Steam et les images de Téléchargements/OmniThor" if self._backs else
                "Aucune image : envoie-en une depuis la page web, ou prends l'écran du haut.")
        U.text(cr, note, U.M + 8, 346, 20, U.SUB, "l", False, max_w=U.W - 60)

    def _draw_pad_widget(self, cr, w) -> bool:
        """Les éléments propres à cette page."""
        down, cx = w.wid in self._pressed.values(), w.x + w.w / 2
        if w.kind == "tile":  # un grand choix : icône, nom, une ligne d'explication
            name, _, note = w.label.partition("\n")
            U.rrect(cr, w.x, w.y, w.w, w.h, 22)
            cr.set_source_rgb(*(U.CARD_HI if down else U.CARD))
            cr.fill()
            if w.w > 600:
                U.icon(cr, w.icon, w.x + 90, w.y + w.h / 2, self.accent, 72)
                U.text(cr, name, w.x + 180, w.y + w.h / 2 - 24, 34, U.TXT, "l", max_w=w.w - 200)
                U.text(cr, note, w.x + 180, w.y + w.h / 2 + 28, 24, U.SUB, "l", False, max_w=w.w - 200)
            else:
                U.icon(cr, w.icon, cx, w.y + w.h / 2 - 46, self.accent, 62)
                U.text(cr, name, cx, w.y + w.h / 2 + 24, 32, U.TXT, max_w=w.w - 24)
                U.text(cr, note, cx, w.y + w.h / 2 + 66, 21, U.SUB, bold=False, max_w=w.w - 24)
        elif w.kind == "chip":
            U.rrect(cr, w.x, w.y, w.w, w.h, 29)
            cr.set_source_rgb(*self.accent)
            cr.fill()
            U.text(cr, w.label, cx - 10, w.y + w.h / 2, 25, (0.01, 0.10, 0.13), max_w=w.w - 52)
            U.icon(cr, "close", w.x + w.w - 24, w.y + w.h / 2, (0.01, 0.10, 0.13), 20)
        elif w.kind == "thumb":
            image = self._thumbs.get(w.wid[6:], (int(w.w), int(w.h)))
            U.rrect(cr, w.x, w.y, w.w, w.h, 14)
            back = self._layout()["back"]
            chosen = back and back in (w.label, self._copy_name(w.wid[6:]))
            cr.set_source_rgb(*U.FIELD)
            cr.fill()
            if image:
                cr.set_source_surface(image, w.x + (w.w - image.get_width()) / 2, w.y + (w.h - image.get_height()) / 2)
                cr.paint()
            if chosen or down:
                U.rrect(cr, w.x + 2, w.y + 2, w.w - 4, w.h - 4, 14)
                cr.set_source_rgb(*self.accent)
                cr.set_line_width(5)
                cr.stroke()
        else:
            return False
        return True
