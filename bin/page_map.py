"""Accès → Carte : un morceau de l'écran du haut recopié en bas. Partie de l'écran du bas (voir ui.ModernApp)."""
from __future__ import annotations

import json
import math
import os
import threading

import atomic_json
import mirror
import thor_app as core
import ui as U  # utilisé seulement une fois ui chargé en entier
import zonepick


class MapPage:
    def _map_init(self) -> None:
        self._map_path = os.path.join(os.path.dirname(core.CONFIG_PATH), "maps.json")
        self.zones: dict[str, dict] = {}
        try:
            with open(self._map_path, encoding="utf-8") as f:
                self.zones = {str(k): {"box": mirror.clean_box(v.get("box")), "round": v.get("round") is True}
                              for k, v in json.load(f).items() if isinstance(v, dict)}
        except OSError:
            pass
        except (ValueError, AttributeError):
            atomic_json.aside(self._map_path)
        mirror.Mirror.log = staticmethod(lambda text: self.logger.log(core.DebugCode.DISPLAY_OK, text))
        mirror.sweep()
        self.mirror = mirror.Mirror(lambda: U.GLib.idle_add(self._map_redraw))
        self._captures = threading.RLock()  # l'affichage et le toucher démarrent et arrêtent les captures
        self._map_pick: zonepick.ZonePicker | None = None  # la zone en cours de choix
        self._map_full = False

    # -- état ---------------------------------------------------------------------------------------------
    def _map_zone(self) -> dict | None:
        return self.zones.get(self._pads_appid() or "")  # pendant qu'on modifie des cases : celle de leur jeu

    def _map_area(self) -> tuple[float, float, float, float]:
        return (0.0, 0.0, U.W, U.H) if self._map_full else (U.M, 92.0, U.W - 2 * U.M, 784.0)

    def _map_on(self) -> bool:
        return self.mode == "map" and not self.screen_off and not self.ui_hidden and not self.desktop

    def _watch_map(self) -> None:
        """La capture ne tourne que lorsque la page est à l'écran."""
        with self._captures:
            pick, zone = self._map_pick, self._map_zone()
            if self._map_on() and pick:
                self.mirror.want(pick.view, pick.size)
            elif self._map_on() and zone:
                self.mirror.want(zone["box"], mirror.fit(zone["box"], *self._map_area()[2:]))
            elif not self._pads_borrow():  # la page Touches s'en sert pour choisir une zone
                self.mirror.want(None)

    def _map_awake(self) -> bool:
        """Pendant une partie, la carte reste allumée tant que des images arrivent."""
        return (self.mode == "map" and self._map_pick is None and bool(self.game.data["appid"]) and self.mirror.live) or self._pads_awake()

    def _map_leave(self) -> None:
        self._map_pick, self._map_full = None, False

    def _map_redraw(self) -> bool:
        x, y, w, h = self._map_area()
        self.drawing_area.queue_draw_area(int(x), int(y) - 4, int(w) + 8, int(h) + 8)
        return False

    # -- widgets ------------------------------------------------------------------------------------------
    def _map_widgets(self) -> list:
        Widget, pick = U.Widget, self._map_pick
        if self.desktop or self._map_full:
            return []
        if pick is None:
            if self._map_zone() is None:
                return [Widget("map_choose", 320, 560, 600, 100, "primary", "Choisir la zone", self._map_begin)]
            return [Widget("map_choose", U.M, 888, 599, 70, "button", "Choisir la zone", self._map_begin),
                    Widget("map_full", U.M + 613, 888, 599, 70, "button", "Plein écran", lambda: setattr(self, "_map_full", True))]
        return pick.tools() + [
            Widget("map_round", U.M, 878, 500, 76, "switch", "Carte ronde", lambda: setattr(pick, "round", not pick.round), lambda: pick.round),
            Widget("map_cancel", 528, 878, 342, 76, "button", "Retour", self._map_leave),
            Widget("map_ok", 884, 878, 342, 76, "primary", "Valider", self._map_accept)]

    def _map_begin(self) -> None:
        zone = self._map_zone()
        self._map_pick = zonepick.ZonePicker(zone["box"], round_=zone["round"]) if zone else zonepick.ZonePicker()

    def _map_accept(self) -> None:
        self._keep_zone(self._map_pick.box, self._map_pick.round)
        self._map_leave()

    def _keep_zone(self, box, round_: bool) -> None:
        self.zones[self._pads_appid() or ""] = {"box": mirror.clean_box(box), "round": round_}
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
        if self._map_pick and self._map_pick.down(tid, x, y):
            self._touch_owner[tid] = "map"
            return True
        return False

    def _map_touch_move(self, tid: int, x: float, y: float) -> bool:
        if self._touch_owner.get(tid) != "map":
            return False
        if self._map_pick:
            self._map_pick.move(tid, x, y)
        return True

    def _map_touch_up(self, tid: int) -> bool:
        if self._touch_owner.get(tid) != "map":
            return False
        self._touch_owner.pop(tid)
        if self._map_pick:
            self._map_pick.up(tid)
        return True

    # -- dessin -------------------------------------------------------------------------------------------
    def _draw_live(self, cr, picture, x: float, y: float, w: float, h: float, round_: bool) -> tuple[float, float, float, float]:
        """Une image en direct, centrée dans un rectangle. Rend la place qu'elle occupe."""
        pw, ph = picture.get_width(), picture.get_height()
        scale = min(w / pw, h / ph)
        dw, dh = pw * scale, ph * scale
        left, top = x + (w - dw) / 2, y + (h - dh) / 2
        cr.save()
        if round_:
            cr.save()
            cr.translate(left + dw / 2, top + dh / 2)
            cr.scale(dw / 2, dh / 2)
            cr.arc(0, 0, 1, 0, 2 * math.pi)
            cr.restore()
            cr.clip()
        cr.translate(left, top)
        if abs(scale - 1) > 0.004:
            cr.scale(scale, scale)
        cr.set_source_surface(picture, 0, 0)
        cr.paint()
        cr.restore()
        return left, top, dw, dh

    def _draw_map(self, cr) -> None:
        self._watch_map()
        waiting = self.mirror.message or "En attente de l'image du jeu…"
        if self.desktop:
            U.text(cr, "La carte marche en mode jeu, pas sur le bureau.", U.W / 2, 500, 28, U.SUB, bold=False)
            return
        if self._map_pick:
            self._map_pick.draw(cr, self.mirror.picture(), self.mirror.box, self.accent, waiting)
            return
        zone, (ax, ay, aw, ah) = self._map_zone(), self._map_area()
        if zone is None:
            for i, line in enumerate(("Recopie ici un morceau de l'écran du haut : la mini-carte, l'inventaire, la vie…",
                                      "La zone est retenue pour chaque jeu.")):
                U.text(cr, line, U.W / 2, 400 + i * 52, 28, U.SUB, bold=False, max_w=U.W - 100)
            return
        picture = self.mirror.picture()
        if picture:
            self._draw_live(cr, picture, ax, ay, aw, ah, zone["round"])
        else:
            U.text(cr, waiting, U.W / 2, ay + ah / 2, 26, U.SUB, bold=False, max_w=U.W - 100)
