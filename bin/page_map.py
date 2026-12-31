"""Accès → Carte : un morceau de l'écran du haut recopié en bas. Partie de l'écran du bas (voir ui.ModernApp)."""
from __future__ import annotations

import json
import math
import os

import atomic_json
import mirror
import thor_app as core
import ui as U  # utilisé seulement une fois ui chargé en entier

CORNERS = (("tl", "Haut gauche", (0.0, 0.0)), ("tr", "Haut droite", (0.74, 0.0)),
           ("bl", "Bas gauche", (0.0, 0.64)), ("br", "Bas droite", (0.74, 0.64)))
START = [0.74, 0.0, 0.26, 0.36]
GRIP = 80.0


class MapPage:
    def _map_init(self) -> None:
        self._map_path = os.path.join(os.path.dirname(core.CONFIG_PATH), "maps.json")
        self.zones: dict[str, dict] = {}
        try:
            with open(self._map_path, encoding="utf-8") as f:
                self.zones = {str(k): {"box": mirror.clean_box(v.get("box")), "round": v.get("round") is True}
                              for k, v in json.load(f).items() if isinstance(v, dict)}
        except (OSError, ValueError, AttributeError):
            pass
        self.mirror = mirror.Mirror(lambda: U.GLib.idle_add(self._map_redraw))
        self._map_edit: dict | None = None     # la zone en cours de choix
        self._map_full = False
        self._map_grab: tuple | None = None    # (doigt, ce qu'il tient, zone de départ, x, y)

    # -- état ---------------------------------------------------------------------------------------------
    def _map_zone(self) -> dict | None:
        appid = self.game.data["appid"]
        return self.zones.get(appid or "")

    def _map_area(self) -> tuple[float, float, float, float]:
        if self._map_edit is not None:
            return U.M, 92.0, U.W - 2 * U.M, 682.0
        return (0.0, 0.0, U.W, U.H) if self._map_full else (U.M, 92.0, U.W - 2 * U.M, 784.0)

    def _map_box(self) -> list[float] | None:
        """Ce qu'il faut capturer."""
        if self._map_edit is not None:
            return [0.0, 0.0, 1.0, 1.0]
        zone = self._map_zone()
        return zone["box"] if zone else None

    def _map_on(self) -> bool:
        return self.mode == "map" and not self.screen_off and not self.ui_hidden and not self.desktop

    def _watch_map(self) -> None:
        """La capture ne tourne que lorsque la page est à l'écran."""
        box = self._map_box() if self._map_on() else None
        _, _, w, h = self._map_area()
        self.mirror.want(box, mirror.fit(box, w, h) if box else None)

    def _map_awake(self) -> bool:
        """Pendant une partie, la carte reste allumée tant que des images arrivent."""
        return self.mode == "map" and self._map_edit is None and bool(self.game.data["appid"]) and self.mirror.live

    def _map_leave(self) -> None:
        self._map_edit, self._map_full, self._map_grab = None, False, None

    def _map_redraw(self) -> bool:
        x, y, w, h = self._map_area()
        self.drawing_area.queue_draw_area(int(x), int(y) - 4, int(w) + 8, int(h) + 8)
        return False

    # -- widgets ------------------------------------------------------------------------------------------
    def _map_widgets(self) -> list:
        Widget = U.Widget
        if self.desktop or self._map_full:
            return []
        if self._map_edit is None:
            if self._map_zone() is None:
                return [Widget("map_choose", 320, 560, 600, 100, "primary", "Choisir la zone", self._map_begin)]
            return [Widget("map_choose", U.M, 888, 599, 70, "button", "Choisir la zone", self._map_begin),
                    Widget("map_full", U.M + 613, 888, 599, 70, "button", "Plein écran", lambda: setattr(self, "_map_full", True))]
        out = self._row("mc", U.M, 788, U.W - 2 * U.M, 76, [
            (key, name, lambda at=at: self._map_edit.update(box=[*at, 0.26, 0.36]),
             lambda at=at: self._map_edit is not None and self._map_edit["box"][:2] == list(at)) for key, name, at in CORNERS], 10)
        out.append(Widget("map_round", U.M, 878, 500, 76, "switch", "Carte ronde",
                          lambda: self._map_edit.update(round=not self._map_edit["round"]), lambda: self._map_edit["round"]))
        out.append(Widget("map_cancel", 528, 878, 342, 76, "button", "Retour", self._map_leave))
        out.append(Widget("map_ok", 884, 878, 342, 76, "primary", "Valider", self._map_accept))
        return out

    def _map_begin(self) -> None:
        zone = self._map_zone() or {"box": list(START), "round": False}
        self._map_edit = {"box": list(zone["box"]), "round": zone["round"]}

    def _map_accept(self) -> None:
        self.zones[self.game.data["appid"] or ""] = {"box": mirror.clean_box(self._map_edit["box"]), "round": self._map_edit["round"]}
        self._map_leave()
        try:
            os.makedirs(os.path.dirname(self._map_path), exist_ok=True)
            atomic_json.write_json_atomic(self._map_path, self.zones)
        except OSError:
            self.say("Réglage non enregistré")

    # -- toucher ------------------------------------------------------------------------------------------
    def _map_touch_down(self, tid: int, x: float, y: float) -> bool:
        if not self._map_on():
            return False
        if self._map_full:
            self._map_full = False
            self._touch_owner[tid] = "none"
            return True
        ax, ay, aw, ah = self._map_area()
        if self._map_edit is None or self._map_grab or not (ax <= x <= ax + aw and ay <= y <= ay + ah):
            return False
        bx, by, bw, bh = self._map_edit["box"]
        left, top, right, bottom = ax + bx * aw, ay + by * ah, ax + (bx + bw) * aw, ay + (by + bh) * ah
        near = min(((math.hypot(x - cx, y - cy), hold) for hold, cx, cy in
                    (("tl", left, top), ("tr", right, top), ("bl", left, bottom), ("br", right, bottom))), key=lambda c: c[0])
        hold = near[1] if near[0] < GRIP else "move" if left < x < right and top < y < bottom else "br"
        if near[0] >= GRIP and hold == "br":  # à côté : une nouvelle zone part de là
            self._map_edit["box"] = mirror.clean_box([(x - ax) / aw, (y - ay) / ah, mirror.MIN_PART, mirror.MIN_PART])
        self._map_grab = (tid, hold, list(self._map_edit["box"]), x, y)
        self._touch_owner[tid] = "map"
        return True

    def _map_touch_move(self, tid: int, x: float, y: float) -> bool:
        if self._touch_owner.get(tid) != "map":
            return False
        if self._map_grab and self._map_grab[0] == tid and self._map_edit is not None:
            _, hold, (bx, by, bw, bh), x0, y0 = self._map_grab
            _, _, aw, ah = self._map_area()
            dx, dy = (x - x0) / aw, (y - y0) / ah
            if hold == "move":
                box = [bx + dx, by + dy, bw, bh]
            else:
                sides = [bx, by, bx + bw, by + bh]
                i, j = (0 if "l" in hold else 2), (1 if "t" in hold else 3)
                sides[i], sides[j] = min(1.0, max(0.0, sides[i] + dx)), min(1.0, max(0.0, sides[j] + dy))
                box = [min(sides[0], sides[2]), min(sides[1], sides[3]), abs(sides[2] - sides[0]), abs(sides[3] - sides[1])]
            self._map_edit["box"] = mirror.clean_box(box)
        return True

    def _map_touch_up(self, tid: int) -> bool:
        if self._touch_owner.get(tid) != "map":
            return False
        self._touch_owner.pop(tid)
        self._map_grab = None
        return True

    # -- dessin -------------------------------------------------------------------------------------------
    def _draw_map(self, cr) -> None:
        self._watch_map()
        ax, ay, aw, ah = self._map_area()
        zone = self._map_edit if self._map_edit is not None else self._map_zone()
        if self.desktop:
            U.text(cr, "La carte marche en mode jeu, pas sur le bureau.", U.W / 2, 500, 28, U.SUB, bold=False)
            return
        if zone is None:
            for i, line in enumerate(("Recopie ici un morceau de l'écran du haut : la mini-carte, l'inventaire, la vie…",
                                      "La zone est retenue pour chaque jeu.")):
                U.text(cr, line, U.W / 2, 400 + i * 52, 28, U.SUB, bold=False, max_w=U.W - 100)
            return
        picture = self.mirror.picture()
        if picture:
            w, h = picture.get_width(), picture.get_height()
            x, y = ax + (aw - w) / 2, ay + (ah - h) / 2
            cr.save()
            if zone["round"] and self._map_edit is None:
                cr.translate(x + w / 2, y + h / 2)
                cr.scale(w / 2, h / 2)
                cr.arc(0, 0, 1, 0, 2 * math.pi)
                cr.scale(2 / w, 2 / h)
                cr.translate(-x - w / 2, -y - h / 2)
                cr.clip()
            cr.set_source_surface(picture, x, y)
            cr.paint()
            cr.restore()
        else:
            U.text(cr, self.mirror.message or "En attente de l'image du jeu…", U.W / 2, ay + ah / 2, 26, U.SUB, bold=False, max_w=U.W - 100)
        if self._map_edit is None:
            return
        bx, by, bw, bh = zone["box"]
        x, y, w, h = ax + bx * aw, ay + by * ah, bw * aw, bh * ah
        cr.rectangle(ax, ay, aw, ah)
        cr.rectangle(x + w, y, -w, h)  # en sens inverse : un trou
        cr.set_source_rgba(0, 0, 0, 0.6)
        cr.fill()
        cr.set_source_rgb(*self.accent)
        cr.set_line_width(4)
        cr.rectangle(x, y, w, h)
        cr.stroke()
        if zone["round"]:
            cr.save()
            cr.translate(x + w / 2, y + h / 2)
            cr.scale(w / 2, h / 2)
            cr.arc(0, 0, 1, 0, 2 * math.pi)
            cr.restore()
            cr.stroke()
        for cx, cy in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)):
            cr.arc(cx, cy, 15, 0, 2 * math.pi)
            cr.fill()
