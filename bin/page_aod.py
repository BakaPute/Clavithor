"""Écran toujours allumé : quelques informations sur fond noir quand OmniThor a éteint l'écran du bas. Partie de l'écran
du bas (voir ui.ModernApp).

Pour la dalle OLED : un trait fin, peu de points allumés, et l'ensemble change nettement de place chaque minute. Sa
luminosité est celle de l'encre : Armada remettrait le rétroéclairage."""
from __future__ import annotations

import os
import time

import i18n
import measures
import ui as U  # utilisé seulement une fois ui chargé en entier

# (clé, nom, mesures). Les lignes suivent cet ordre ; celles d'un même groupe se partagent une ligne.
ITEMS = (("time", "Heure", ("time",)), ("date", "Date", ("date",)),
         ("battery", "Batterie", ("battery",)), ("left", "Temps de batterie restant", ("left",)), ("watts", "Consommation en watts", ("watts",)),
         ("temps", "Températures", ("cpu_temp", "gpu_temp")), ("loads", "Charge processeur et graphique", ("cpu_load", "gpu_load")),
         ("fan", "Ventilateur", ("fan_rpm", "fan_pct")), ("ram", "Mémoire", ("ram_gb",)), ("fps", "Images par seconde", ("fps",)),
         ("game", "Jeu en cours", ()), ("played", "Temps de jeu", ("played",)))
LINES = (("time",), ("date",), ("battery", "left", "watts"), ("temps",), ("loads",), ("fan",), ("ram", "fps"), ("game", "played"))
USUAL = ["time", "date", "battery"]
EVERY_S = 5.0
SLEEPING = "/run/armada/fake-suspend.active"  # Armada : la console dort, écrans coupés
FONT, BIG, SMALL = "Noto Sans Light", 120.0, 32.0
WIDEST, EDGE = 820.0, 24.0


def lines(shown, data: dict) -> list[tuple[str, float]]:
    """[(texte, taille)] : ce qui n'est pas connu n'est pas écrit."""
    def said(key: str) -> str:
        keys = next(m for k, _, m in ITEMS if k == key)
        found = [s for s in measures.read(keys, data) if s.value != measures.NONE]
        if key == "game":
            return data.get("game") or ""
        if not found:
            return ""
        words = [f"{s.value} {i18n.tr(s.unit)}".strip() for s in found]
        if key == "date":
            return f"{i18n.tr(found[0].label)} {words[0]}"
        if key in ("temps", "loads", "ram"):
            return "  ".join(f"{s.label} {w}" for s, w in zip(found, words))
        if key == "fan":
            return f"{i18n.tr('Ventilo')} " + " · ".join(words)
        if key == "battery":
            return f"{i18n.tr('Batterie')} {words[0]}" + (f" · {i18n.tr('En charge')}" if data.get("bat_status") == "Charging" else "")
        return f"{words[0]} FPS" if key == "fps" else words[0]

    out = []
    for group in LINES:
        words = [w for w in (said(k) for k in group if k in shown) if w]
        if words:
            out.append((" · ".join(words), BIG if group == ("time",) else SMALL))
    return out


def place(minute: int, width: float, height: float) -> tuple[float, float]:
    """Le coin du bloc pour cette minute. D'une minute à l'autre, au moins 43 % de la largeur libre et 24 % de la hauteur ;
    avec le temps, tout l'écran sert également."""
    return (EDGE + (minute * 0.5698402910) % 1.0 * max(0.0, U.W - 2 * EDGE - width),
            EDGE + (minute * 0.7548776662) % 1.0 * max(0.0, U.H - 2 * EDGE - height))


class AodPage:
    def _aod_init(self) -> None:
        self._aod: tuple | None = None  # (lignes, minute, x, y, largeur, hauteur) affiché en ce moment
        self._aod_at = 0.0              # prochaine mise à jour

    def _aod_shown(self) -> list[str]:
        return [k for k, _, _ in ITEMS if k in self.prefs["aod_show"]]

    def _aod_on(self) -> bool:
        return bool(self.prefs["aod"] and self.screen_off and not self._fade and not os.path.exists(SLEEPING))

    def _aod_previewed(self) -> bool:
        return bool(self.prefs["aod"] and self.mode == "settings" and self.prefs["settings_page"] == "screen" and not self.screen_off and not self.ui_hidden)

    def _aod_parts(self) -> frozenset:
        """Ce que DashStats doit mesurer : rien quand rien n'est montré."""
        if not (self._aod_on() or self._aod_previewed()):
            return frozenset()
        return measures.parts([m for k, _, ms in ITEMS if k in self.prefs["aod_show"] for m in ms])

    def _tick_aod(self, now: float) -> None:
        """Chaque seconde ; une mise à jour toutes les cinq secondes, et un dessin seulement si quelque chose a changé."""
        if not self._aod_on():
            if self._aod:  # la console s'endort, ou le réglage vient d'être coupé
                self._aod = None
                self._aod_at = 0.0
                self.drawing_area.queue_draw()
            return
        if now < self._aod_at:
            return
        self._aod_at = now + (2.0 if self._aod is None else EVERY_S)  # une charge se calcule entre deux mesures
        said, minute = lines(self._aod_shown(), self._measures_now()), int(time.time() // 60)
        if self._aod and (said, minute) == self._aod[:2]:
            return
        old, (width, height) = self._aod, self._aod_size(said)
        self._aod = (said, minute, *place(minute, width, height), width, height)
        for block in filter(None, (old, self._aod)):
            x, y, w, h = block[2:]
            self.drawing_area.queue_draw_area(int(x) - 4, int(y) - 4, int(w) + 9, int(h) + 9)

    @staticmethod
    def _aod_font(cr, size: float) -> None:
        cr.select_font_face(FONT, U.cairo.FONT_SLANT_NORMAL, U.cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(size)

    def _aod_line(self, cr, words: str, size: float) -> tuple[float, float, float]:
        """(taille, largeur, hauteur) de cette ligne ; un nom de jeu trop long est écrit plus petit."""
        self._aod_font(cr, size)
        wide = cr.text_extents(words).x_advance
        size = min(size, size * WIDEST / wide) if wide else size
        return size, min(wide, WIDEST), size * (0.95 if size > SMALL else 1.45)

    def _aod_size(self, said: list) -> tuple[float, float]:
        cr = U.cairo.Context(U.cairo.ImageSurface(U.cairo.FORMAT_A8, 1, 1))
        found = [self._aod_line(cr, *line) for line in said]
        return max((w for _, w, _ in found), default=0.0), sum(h for _, _, h in found)

    def _draw_aod(self, cr, said: list, x: float, y: float, width: float) -> None:
        light = min(100, max(10, self.prefs["aod_light"])) / 100
        cr.set_source_rgb(light, light, light)
        for words, size in said:
            size, wide, high = self._aod_line(cr, words, size)
            self._aod_font(cr, size)
            cr.move_to(x + (width - wide) / 2, y + high * 0.78)
            cr.show_text(words)
            y += high

    # -- Réglages → Écran ---------------------------------------------------------------------------------
    def _aod_rows(self) -> list:
        rows = self._r_note("aod_title", "Écran toujours allumé (Always On Display)", 64)
        rows += self._r_switch("aod", "Infos quand l'écran du bas est éteint", lambda: self.prefs["aod"], lambda: self.pref("aod", not self.prefs["aod"]))
        if not self.prefs["aod"]:
            return rows
        rows.append([U.Widget("aod_preview", 0, 0, 0, 330, "aod", "", lambda: None)])
        rows += self._r_slider("aod_light", "Luminosité des infos", self._set_aod_light, lambda: self.prefs["aod_light"] / 100)
        for key, name, _ in ITEMS:
            rows += self._r_switch("aod_" + key, name, lambda key=key: key in self.prefs["aod_show"], lambda key=key: self._flip_aod(key))
        return rows + self._r_note("aod_note", "Le premier toucher rallume l'écran, sans rien appuyer.")

    def _set_aod_light(self, fraction: float) -> None:
        self.prefs["aod_light"] = max(10, round(fraction * 100))  # enregistré au lâcher

    def _flip_aod(self, key: str) -> None:
        shown = self._aod_shown()
        self.pref("aod_show", [k for k in shown if k != key] if key in shown else [*shown, key])

    def _draw_aod_preview(self, cr, w) -> None:
        said = lines(self._aod_shown(), self._measures_now())
        width, height = self._aod_size(said)
        cr.save()
        U.rrect(cr, w.x, w.y, w.w, w.h, 18)
        cr.set_source_rgb(0, 0, 0)
        cr.fill_preserve()
        cr.set_source_rgb(*U.LINE)
        cr.set_line_width(2)
        cr.stroke()
        scale = min(1.0, (w.h - 30) / max(1.0, height), (w.w - 30) / max(1.0, width))
        cr.translate(w.x + w.w / 2, w.y + w.h / 2)
        cr.scale(scale, scale)
        if said:
            self._draw_aod(cr, said, -width / 2, -height / 2, width)
        cr.restore()
        if not said:
            U.text(cr, "Choisis au moins une mesure", w.x + w.w / 2, w.y + w.h / 2, 24, U.SUB, bold=False)
