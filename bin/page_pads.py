"""Accès → Touches : les boutons placés soi-même. Partie de l'écran du bas (voir ui.ModernApp)."""
from __future__ import annotations

import os

import i18n
import pads
import thor_app as core
import ui as U  # utilisé seulement une fois ui chargé en entier

EXTRA = (*((code, name) for code, name in pads.CLICKS.items()), *((58 + i, f"F{i}") for i in range(1, 11)), (87, "F11"), (88, "F12"))
HOW_NAMES = (("hold", "Maintenue"), ("toggle", "Verrouillée"), ("steps", "À la suite"))
GAP = 12.0


class PadsPage:
    def _pads_init(self) -> None:
        self.pads = pads.Pads(os.path.join(os.path.dirname(core.CONFIG_PATH), "pads.json"))
        self.player = pads.Player(self._pad_press)
        self._pads_edit = False
        self._pad_open: dict | None = None   # le bouton dont on choisit les touches
        self._pad_naming = False
        self._pad_drag: list | None = None   # [doigt, bouton, x, y, a bougé, case visée]

    def _pad_press(self, code: int, down: bool) -> None:
        (self.bridge.mouse_button if code in pads.CLICKS else self.bridge.key)(code, down)

    def _pads_leave(self) -> None:
        self.player.release()
        self._pads_edit, self._pad_open, self._pad_drag = False, None, None

    def _pad_buttons(self) -> list[dict]:
        return self.pads.shown(self.game.data["appid"])

    def _pad_cell(self) -> tuple[float, float]:
        return (U.W - 2 * U.M + GAP) / pads.COLS, 784.0 / pads.ROWS

    def _pad_box(self, b: dict) -> tuple[float, float, float, float]:
        cw, ch = self._pad_cell()
        return U.M + b["x"] * cw, 92 + b["y"] * ch, b["w"] * cw - GAP, b["h"] * ch - GAP

    def _pad_label(self, code: int) -> str:
        known = dict(EXTRA)
        if code in known:
            return known[code]
        return next((k.label.upper() if len(k.label) == 1 else k.label for row in self.kb_layout.rows for k in row
                     if k.code == code), str(code))

    def _pad_title(self, b: dict) -> str:
        arrows = {103: "Haut", 105: "Gauche", 106: "Droite", 108: "Bas"}
        names = [i18n.tr(arrows.get(c) or self._pad_label(c)) for c in b["keys"]]
        return b["name"] or ("  " if b["how"] == "steps" else " + ").join(names)

    # -- widgets ------------------------------------------------------------------------------------------
    def _pads_widgets(self) -> list:
        Widget = U.Widget
        if self._pad_open is not None:
            return self._pad_sheet()
        appid, y = self.game.data["appid"], 888
        out = [Widget("pads_edit", U.W - U.M - 260, y, 260, 70, "primary" if self._pads_edit else "button",
                      "Terminé" if self._pads_edit else "Modifier", self._flip_pads_edit)]
        if self._pads_edit and appid:
            out.append(Widget("pads_own", U.M, y, 560, 70, "switch", "Boutons propres à ce jeu", self._flip_pads_own,
                              lambda: self.pads.own(self.game.data["appid"])))
        return out

    def _flip_pads_edit(self) -> None:
        self.player.release()
        self._pads_edit = not self._pads_edit

    def _flip_pads_own(self) -> None:
        appid = self.game.data["appid"]
        if not appid:
            return
        own = self.pads.own(appid)
        if own and not self._sure("pads", "Touche encore : les boutons de ce jeu seront effacés"):
            return
        self.pads.set_own(appid, not own)

    def _pad_sheet(self) -> list:
        Widget, b, inner = U.Widget, self._pad_open, U.W - 2 * U.M

        def set_how(value):
            b["how"] = value
            self.pads.save()

        def set_size(w, h):
            x, y = min(b["x"], pads.COLS - w), min(b["y"], pads.ROWS - h)
            if not self.pads.reshape(self._pad_buttons(), b, x=x, y=y, w=w, h=h):
                self.say("Pas assez de place autour de ce bouton")

        def clear():
            if self._pad_naming:
                b["name"] = ""
            else:
                b["keys"] = []
            self.pads.save()

        def drop():
            buttons = self._pad_buttons()
            buttons[:] = [one for one in buttons if one is not b]
            self.pads.save()
            self._pad_close()

        def aim(naming):
            self._pad_naming = naming

        out = self._row("pt", U.M, 172, 560, 60, [
            ("keys", "Touches", lambda: aim(False), lambda: not self._pad_naming),
            ("name", "Nom", lambda: aim(True), lambda: self._pad_naming)], 10)
        out += self._row("ph", U.M + 580, 172, inner - 580, 60, [
            (k, name, lambda k=k: set_how(k), lambda k=k: b["how"] == k) for k, name in HOW_NAMES], 10)
        out += self._row("ps", U.M, 244, 560, 60, [
            (f"{w}x{h}", f"{w} × {h}", lambda w=w, h=h: set_size(w, h), lambda w=w, h=h: (b["w"], b["h"]) == (w, h))
            for w, h in pads.SIZES], 10)
        third = (inner - 580 - 20) / 3
        for i, (wid, kind, label, act) in enumerate((("pad_clear", "button", "Effacer", clear), ("pad_drop", "danger", "Supprimer", drop),
                                                     ("pad_done", "primary", "Terminé", self._pad_close))):
            out.append(Widget(wid, U.M + 580 + i * (third + 10), 244, third, 60, kind, label, act))
        step = (inner + 8) / 8
        for i, (code, name) in enumerate(EXTRA[:16]):
            out.append(Widget(f"px_{code}", U.M + (i % 8) * step, 316 + (i // 8) * 64, step - 8, 56, "button", name,
                              lambda c=code: self._pad_type(c)))
        return out

    def _pad_close(self) -> None:
        b, self._pad_open, self._pad_naming = self._pad_open, None, False
        if b is not None and not b["keys"] and not b["name"]:  # rien choisi : pas de bouton vide
            buttons = self._pad_buttons()
            buttons[:] = [one for one in buttons if one is not b]
            self.pads.save()
        self.update_mode_bounds()

    def _pad_type(self, code: int) -> None:
        b = self._pad_open
        if b is None:
            return
        if self._pad_naming:
            key = next((k for row in self.kb_layout.rows for k in row if k.code == code), None)
            if code == 14:
                b["name"] = b["name"][:-1]
            elif code == 57:
                b["name"] = (b["name"] + " ")[:pads.MAX_NAME]
            elif key and len(key.label) == 1:
                b["name"] = (b["name"] + (key.label.upper() if not b["name"] else key.label))[:pads.MAX_NAME]
        elif len(b["keys"]) < pads.MAX_KEYS and (b["how"] == "steps" or code not in b["keys"]):
            b["keys"].append(code)
        self.pads.save()

    # -- toucher ------------------------------------------------------------------------------------------
    def _pads_touch_down(self, tid: int, x: float, y: float) -> bool:
        if self.mode != "pads" or self.ui_hidden or self.screen_off:
            return False
        if self._pad_open is not None:
            if 450 <= y < U.NAV_Y:
                key = self.kb_layout.hit_test(x, y)
                if key:
                    self._haptic()
                    self._pad_type(key.code)
                self._touch_owner[tid] = "none"
                return True
            return False
        cw, ch = self._pad_cell()
        cx, cy = int((x - U.M) // cw), int((y - 92) // ch)
        if not (92 <= y < 876 and 0 <= cx < pads.COLS and 0 <= cy < pads.ROWS):
            return False
        buttons = self._pad_buttons()
        button = pads.Pads.at(buttons, cx, cy)
        self._touch_owner[tid] = "pads"
        if self._pads_edit:
            if self._pad_drag is None:
                if button is None:
                    button = self.pads.add(buttons, cx, cy)
                    self._pad_open = button
                    self.update_mode_bounds()
                else:
                    self._pad_drag = [tid, button, x, y, False, (button["x"], button["y"])]
                self._haptic()
        elif button is not None:
            self._haptic()
            self.player.down(tid, button)
        return True

    def _pads_touch_move(self, tid: int, x: float, y: float) -> bool:
        if self._touch_owner.get(tid) != "pads":
            return False
        drag = self._pad_drag
        if drag and drag[0] == tid:
            cw, ch = self._pad_cell()
            drag[4] = drag[4] or abs(x - drag[2]) + abs(y - drag[3]) > U.DRAG_PX
            b = drag[1]
            drag[5] = (min(pads.COLS - b["w"], max(0, b["x"] + round((x - drag[2]) / cw))),
                       min(pads.ROWS - b["h"], max(0, b["y"] + round((y - drag[3]) / ch))))
        return True

    def _pads_touch_up(self, tid: int) -> bool:
        if self._touch_owner.get(tid) != "pads":
            return False
        self._touch_owner.pop(tid)
        self.player.up(tid)
        drag, self._pad_drag = self._pad_drag, None if self._pad_drag and self._pad_drag[0] == tid else self._pad_drag
        if drag and drag[0] == tid:
            if drag[4]:
                self.pads.reshape(self._pad_buttons(), drag[1], x=drag[5][0], y=drag[5][1])
            else:
                self._pad_open = drag[1]
                self.update_mode_bounds()
        return True

    # -- dessin -------------------------------------------------------------------------------------------
    def _draw_pads(self, cr) -> None:
        if self._pad_open is not None:
            b = self._pad_open
            U.card(cr, U.M, 92, U.W - 2 * U.M, 68)
            title = self._pad_title(b)
            hint = "Écris un nom avec le clavier." if self._pad_naming else "Choisis les touches de ce bouton."
            U.text(cr, title or hint, U.W / 2, 126, 30 if title else 25, self.accent if title else U.SUB, bold=bool(title), max_w=U.W - 100)
            self._draw_keys(cr)
            return
        buttons, drag = self._pad_buttons(), self._pad_drag
        if self._pads_edit:
            for x in range(pads.COLS):
                for y in range(pads.ROWS):
                    if pads.Pads.at(buttons, x, y) is None:
                        bx, by, bw, bh = self._pad_box({"x": x, "y": y, "w": 1, "h": 1})
                        U.rrect(cr, bx, by, bw, bh, 22)
                        cr.set_source_rgb(*U.LINE)
                        cr.set_line_width(2)
                        cr.set_dash([8, 8])
                        cr.stroke()
                        cr.set_dash([])
                        U.text(cr, "+", bx + bw / 2, by + bh / 2, 44, U.SUB, bold=False)
        elif not buttons:
            U.text(cr, "Place ici tes propres boutons : touches, raccourcis, clics ou suites de touches.", U.W / 2, 440, 27, U.SUB, bold=False, max_w=U.W - 120)
            U.text(cr, "Touche « Modifier », puis une case.", U.W / 2, 490, 27, U.SUB, bold=False)
        for b in buttons:
            shown = dict(b, x=drag[5][0], y=drag[5][1]) if drag and drag[1] is b and drag[4] else b
            x, y, w, h = self._pad_box(shown)
            on = self.player.on(b)
            U.rrect(cr, x, y, w, h, 22)
            cr.set_source_rgb(*(self.accent if on else U.CARD_HI if drag and drag[1] is b else U.CARD))
            cr.fill_preserve()
            bad = shown is not b and not pads.Pads.free(buttons, shown, b)
            cr.set_source_rgb(*(U.RED if bad else self.accent if self._pads_edit else U.LINE))
            cr.set_line_width(2)
            cr.stroke()
            ink = (0.01, 0.10, 0.13) if on else U.TXT
            U.text(cr, self._pad_title(b), x + w / 2, y + h / 2, 34, ink, max_w=w - 24)
            if b["how"] != "hold":
                U.text(cr, dict(HOW_NAMES)[b["how"]], x + w / 2, y + h - 24, 18, ink if on else U.SUB, bold=False, max_w=w - 20)
