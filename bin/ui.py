"""Nouvelle interface de l'écran du bas : pages, accès rapides et réglages, en français.

ModernApp reprend le moteur de ThorApp (tactile, gestes, clavier virtuel, IPC) et remplace le dessin et le
routage des touches. Une seule liste de widgets sert au dessin et au toucher, pour qu'ils ne divergent jamais.
"""
from __future__ import annotations

import json
import math
import os
import time
from dataclasses import dataclass
from typing import Callable

import cairo

import atomic_json
import kvm_control
import pen_mode as pm
import thor_app as core
from thor_app import GLib

W, H = core.SCREEN_WIDTH, core.SCREEN_HEIGHT
TOP_H, NAV_Y = 84.0, 968.0
M = 14.0

core.MODES = tuple(core.MODES) + ("quick", "kvm")  # before ThorApp() loads the saved mode

ACCENTS = {"Cyan": (0.20, 0.80, 0.90), "Violet": (0.66, 0.52, 0.98), "Vert": (0.30, 0.85, 0.55),
           "Ambre": (0.98, 0.70, 0.25), "Rose": (0.98, 0.45, 0.62)}
CARD, CARD_HI, LINE = (0.075, 0.085, 0.11), (0.13, 0.15, 0.19), (0.17, 0.19, 0.25)
TXT, SUB = (0.90, 0.92, 0.96), (0.52, 0.56, 0.64)
BLANK_CHOICES, HIDE_CHOICES = (0, 15, 30, 60, 120, 300), (0, 5, 10, 30)
REPEAT = {"Lente": (500, 110), "Normale": (350, 60), "Rapide": (250, 35)}
PREFS_PATH = os.path.join(os.path.dirname(core.CONFIG_PATH), "ui.json")

# Linux key codes. Letters are physical positions on the French layout.
ESC, TAB, ENTER, CTRL, SHIFT, ALT, META = 1, 15, 28, 29, 42, 56, 125
K1, K2, KA_FR, KZ_FR, KC, KV, F4, F11, F12 = 2, 3, 16, 17, 46, 47, 62, 87, 88
NEXT, PLAY, PREV = 163, 164, 165

# Pointer speed slider: exponential, so the low half is fine-grained. 0 % = 0.15, 50 % = 0.49, 80 % = 1.0, 100 % = 1.6.
SENS_MIN, SENS_MAX = 0.15, 1.6

QUICK = (
    ("Menu Steam", (CTRL, K1)), ("Menu rapide", (CTRL, K2)), ("Overlay", (SHIFT, TAB)), ("Capture", (F12,)),
    ("Échap", (ESC,)), ("Alt + Tab", (ALT, TAB)), ("Plein écran", (F11,)), ("Fermer", (ALT, F4)),
    ("Copier", (CTRL, KC)), ("Coller", (CTRL, KV)), ("Tout choisir", (CTRL, KA_FR)), ("Annuler", (CTRL, KZ_FR)),
    ("Précédent", (PREV,)), ("Lecture", (PLAY,)), ("Suivant", (NEXT,)), ("Entrée", (ENTER,)),
)
CHIPS = ("Menu Steam", "Menu rapide", "Échap", "Alt + Tab", "Entrée")
TABS = (("trackpad", "Pavé"), ("keyboard", "Clavier"), ("split", "Mixte"), ("quick", "Accès rapide"), ("settings", "Réglages"))


def duration(s: int) -> str:
    return "Jamais" if not s else f"{s // 60} min" if s >= 60 else f"{s} s"


def after(choices, value):
    return choices[(choices.index(value) + 1) % len(choices)] if value in choices else choices[0]


@dataclass
class Widget:
    wid: str
    x: float
    y: float
    w: float
    h: float
    kind: str                      # button | tab | toggle | choice | slider | hold
    label: str = ""
    action: Callable | None = None  # button/toggle/choice: (); slider: (fraction); hold: "left" | "right"
    value: object = None            # callable giving the fraction, the on/off state or the text to show

    def has(self, px, py):
        return self.x <= px <= self.x + self.w and self.y <= py <= self.y + self.h


def rrect(cr, x, y, w, h, r=18.0):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        cr.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
    cr.close_path()


def text(cr, s, x, y, size, color=TXT, align="c", bold=True, max_w=0.0):
    cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    adv = cr.text_extents(s).x_advance
    if max_w and adv > max_w:
        cr.set_font_size(size * max_w / adv)
        adv = cr.text_extents(s).x_advance
    cr.set_source_rgb(*color)
    cr.move_to(x - (adv / 2 if align == "c" else adv if align == "r" else 0), y + cr.text_extents("H").height / 2)
    cr.show_text(s)


def arrow(cr, code, cx, cy, color, size=15.0):
    dx, dy = {103: (0, -1), 105: (-1, 0), 106: (1, 0), 108: (0, 1)}[code]
    cr.set_source_rgb(*color)
    cr.move_to(cx + dx * size, cy + dy * size)
    cr.line_to(cx - dx * size * 0.7 + dy * size, cy - dy * size * 0.7 + dx * size)
    cr.line_to(cx - dx * size * 0.7 - dy * size, cy - dy * size * 0.7 - dx * size)
    cr.close_path()
    cr.fill()


# Créé au premier réveil de l'écran. En mémoire vive : au démarrage de la console il n'existe pas.
AWAKE_FLAG = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000"), "clavithor-awake")


class ModernApp(core.ThorApp):
    def __init__(self) -> None:
        self.prefs = {"accent": "Cyan", "blank_s": 30, "hide_s": 10, "natural_scroll": False}
        self.notice, self.notice_until = "", 0.0
        self._confirm: tuple[str, float] = ("", 0.0)
        self._pressed: dict[int, str] = {}
        self._sliding: dict[int, Widget] = {}
        try:
            with open(PREFS_PATH, encoding="utf-8") as f:
                self.prefs.update({k: v for k, v in json.load(f).items() if k in self.prefs})
        except (OSError, ValueError, AttributeError):
            pass
        self.kvm = kvm_control.KvmControl(self._kvm_changed)
        self._started = False
        asleep = not os.path.exists(AWAKE_FLAG)
        super().__init__()
        self.gesture.natural_scroll = bool(self.prefs["natural_scroll"])
        if kvm_control.wanted():  # activé avant le changement de mode
            self.kvm.start()
        self.screen_off = asleep  # console tout juste allumée : écran noir jusqu'au premier toucher
        self._started = True

    def _wake_screen(self) -> None:
        super()._wake_screen()
        if self._started:
            try:
                open(AWAKE_FLAG, "a").close()
            except OSError:
                pass

    # -- settings ---------------------------------------------------------------------------------------
    def pref(self, key, value) -> None:
        self.prefs[key] = value
        self.gesture.natural_scroll = bool(self.prefs["natural_scroll"])
        try:
            os.makedirs(os.path.dirname(PREFS_PATH), exist_ok=True)
            atomic_json.write_json_atomic(PREFS_PATH, self.prefs)
        except OSError:
            self.say("Réglage non enregistré")

    def setting(self, **kw) -> None:
        self.gesture.set_settings(**kw)
        self.save_config()

    def say(self, message: str, seconds: float = 3.0) -> None:
        self.notice, self.notice_until = message, time.monotonic() + seconds

    @property
    def accent(self):
        return ACCENTS.get(self.prefs["accent"], ACCENTS["Cyan"])

    def _update_screen_off(self, now: float) -> None:
        limit = self.prefs["hide_s"] if self.ui_hidden else self.prefs["blank_s"]
        if not self._update_screen_off_allowed():
            return  # le code doit rester lisible pendant qu'on le tape sur le PC
        if limit and not self.screen_off and not self._touch_owner and now - self.last_event_time >= limit:
            self.screen_off = True
            GLib.idle_add(self.drawing_area.queue_draw)

    def blank_now(self) -> None:
        self.screen_off = True

    def update_mode_bounds(self) -> None:
        if self.mode == "split":
            self.kb_layout.update_bounds(0, 450.0, W, NAV_Y - 450.0)
        else:
            self.kb_layout.update_bounds(0, TOP_H + 4, W, NAV_Y - TOP_H - 4)

    def _kvm_changed(self) -> None:
        GLib.idle_add(self.drawing_area.queue_draw)

    def _toggle_kvm(self) -> None:
        if self.kvm.running:
            self.kvm.stop()
        else:
            self.kvm.start()

    def _update_screen_off_allowed(self) -> bool:
        return not (self.mode == "kvm" and self.kvm.running and not self.kvm.info.get("connected"))

    def cleanup(self) -> None:
        self.kvm.stop(forget=False)
        super().cleanup()

    # -- actions ----------------------------------------------------------------------------------------
    def combo(self, codes) -> None:
        for c in codes[:-1]:
            self.bridge.key(c, True)
        self.bridge.tap_key(codes[-1])
        for c in reversed(codes[:-1]):
            self.bridge.key(c, False)

    def shortcut(self, name: str) -> None:
        if name == "Fermer" and (self._confirm[0] != name or time.monotonic() > self._confirm[1]):
            self._confirm = (name, time.monotonic() + 3.0)
            self.say("Touche encore « Fermer » pour confirmer")
            return
        self._confirm = ("", 0.0)
        self.combo(dict(QUICK)[name])

    def set_level(self, which: str, f: float) -> None:
        pct = round(f * 100)
        if which == "vol":
            self.stats.request_volume(pct)
        elif which == "top":
            self.stats.request_top_brightness(max(1, pct))
        else:
            self.stats.request_bottom_brightness(max(1, pct))

    # -- widgets ----------------------------------------------------------------------------------------
    def widgets(self) -> list[Widget]:
        if self.ui_hidden:
            return [Widget("show", *core.OPEN_BUTTON, "button", "Afficher", lambda: self.set_ui_hidden(False))]
        out = [Widget("off", 884, 12, 160, 60, "button", "Éteindre", self.blank_now),
               Widget("hide", 1056, 12, 170, 60, "button", "Masquer", lambda: self.set_ui_hidden(True))]
        if self.mode == "ps":
            return out + [Widget("leave_ps", 700, 12, 172, 60, "button", "Quitter PS", lambda: self.set_mode("trackpad"))]
        if self.kvm.running and self.mode != "kvm":
            label = "● Distant" if self.kvm.info.get("connected") else "Distant"
            out.append(Widget("kvm_flag", 742, 12, 130, 60, "button", label, lambda: self.set_mode("kvm", restart_hint=False)))
        tw = (W - M * 6) / 5
        for i, (mode, label) in enumerate(TABS):
            out.append(Widget("tab_" + mode, M + i * (tw + M), NAV_Y + 8, tw, 96, "tab", label,
                              lambda m=mode: self.set_mode(m, restart_hint=False), lambda m=mode: self.mode == m))
        if self.mode == "trackpad":
            cw = (W - M * 6) / 5
            out += [Widget("chip_" + n, M + i * (cw + M), 94, cw, 72, "button", n, lambda n=n: self.shortcut(n))
                    for i, n in enumerate(CHIPS)]
            half = (W - M * 3) / 2
            out += [Widget("left", M, 858, half, 100, "hold", "Clic gauche", "left"),
                    Widget("right", M * 2 + half, 858, half, 100, "hold", "Clic droit", "right")]
        elif self.mode == "quick":
            qw, qh = (W - M * 5) / 4, 112.0
            out += [Widget("q_" + n, M + (i % 4) * (qw + M), 96 + (i // 4) * (qh + M), qw, qh, "button", n,
                           lambda n=n: self.shortcut(n)) for i, (n, _) in enumerate(QUICK)]
            for i, (which, label, key) in enumerate((("vol", "Volume", "vol_pct"), ("top", "Luminosité haut", "top_bright_pct"),
                                                     ("bot", "Luminosité bas", "bot_bright_pct"))):
                out.append(Widget("sl_" + which, M, 612 + i * 118, 1016, 104, "slider", label,
                                  lambda f, which=which: self.set_level(which, f),
                                  lambda key=key: self.stats.get_stats().get(key, 0) / 100))
            out.append(Widget("mute", 1044, 612, 182, 104, "toggle", "Muet", self.stats.toggle_mute,
                              lambda: bool(self.stats.get_stats().get("vol_muted"))))
        elif self.mode == "settings":
            out += self._settings_widgets()
            out.append(Widget("open_kvm", M, 850, W - 2 * M, 104, "button", "Contrôle à distance (IPKVM)  ›",
                              lambda: self.set_mode("kvm", restart_hint=False)))
        elif self.mode == "kvm":
            out.append(Widget("kvm_toggle", M, 730, W - 2 * M, 130, "button",
                              "Désactiver" if self.kvm.running else "Activer le contrôle à distance", self._toggle_kvm))
            out.append(Widget("kvm_back", M, 874, W - 2 * M, 80, "button", "Retour aux réglages",
                              lambda: self.set_mode("settings", restart_hint=False)))
        return out

    def _settings_widgets(self) -> list[Widget]:
        g = self.gesture
        out = [
            Widget("sens", M, 96, W - 2 * M, 100, "slider", "Vitesse du pointeur",
                   lambda f: g.set_settings(sensitivity=SENS_MIN * (SENS_MAX / SENS_MIN) ** f),
                   lambda: math.log(g.sensitivity / SENS_MIN) / math.log(SENS_MAX / SENS_MIN)),
            Widget("scroll", M, 208, W - 2 * M, 100, "slider", "Vitesse du défilement",
                   lambda f: g.set_settings(scroll_speed=1 + round(f * 4)), lambda: (g.scroll_speed - 1) / 4),
        ]
        cw, ch = (W - M * 4) / 3, 118.0
        toggles = (
            ("Toucher = clic", lambda: g.tap_to_click, lambda: self.setting(tap_to_click=not g.tap_to_click)),
            ("Défilement naturel", lambda: self.prefs["natural_scroll"], lambda: self.pref("natural_scroll", not self.prefs["natural_scroll"])),
            ("Inertie", lambda: g.glide_enabled, lambda: self.setting(glide=not g.glide_enabled)),
            ("Vibrations", lambda: self.haptics.enabled, self._flip_haptics),
            ("Clic droit 2 doigts", lambda: g.two_finger_right_click, lambda: self.setting(two_finger_right_click=not g.two_finger_right_click)),
            ("Clic milieu 3 doigts", lambda: g.three_finger_middle_click, lambda: self.setting(three_finger_middle_click=not g.three_finger_middle_click)),
        )
        for i, (label, state, flip) in enumerate(toggles):
            out.append(Widget(f"t{i}", M + (i % 3) * (cw + M), 322 + (i // 3) * (ch + M), cw, ch, "toggle", label, flip, state))
        choices = (
            ("Extinction auto", lambda: duration(self.prefs["blank_s"]), lambda: self.pref("blank_s", after(BLANK_CHOICES, self.prefs["blank_s"]))),
            ("Extinction si masqué", lambda: duration(self.prefs["hide_s"]), lambda: self.pref("hide_s", after(HIDE_CHOICES, self.prefs["hide_s"]))),
            ("Couleur", lambda: self.prefs["accent"], lambda: self.pref("accent", after(tuple(ACCENTS), self.prefs["accent"]))),
            ("Répétition touches", self._repeat_name, self._next_repeat),
            ("Mode stylet", lambda: {"off": "Non", "pen": "Oui", "pen_plus": "Oui +"}[self.pen_mode], lambda: self.set_pen_mode(pm.cycle(self.pen_mode))),
            ("Suivre l'atténuation", lambda: "Oui" if self.mirror_cfg["mirror_dim"] else "Non", self._flip_mirror),
        )
        for i, (label, shown, step) in enumerate(choices):
            out.append(Widget(f"c{i}", M + (i % 3) * (cw + M), 586 + (i // 3) * (ch + M), cw, ch, "choice", label, step, shown))
        return out

    def _flip_haptics(self) -> None:
        self.haptics.enabled = not self.haptics.enabled
        self.save_config()

    def _flip_mirror(self) -> None:
        self.mirror_cfg["mirror_dim"] = not self.mirror_cfg["mirror_dim"]
        self.save_config()

    def _repeat_name(self) -> str:
        pair = (self.keyboard_cfg["keyboard_repeat_delay_ms"], self.keyboard_cfg["keyboard_repeat_interval_ms"])
        return next((n for n, v in REPEAT.items() if v == pair), "Perso")

    def _next_repeat(self) -> None:
        delay, every = REPEAT[after(tuple(REPEAT), self._repeat_name())]
        self.keyboard_cfg.update(keyboard_repeat_delay_ms=delay, keyboard_repeat_interval_ms=every)
        self.save_config()

    # -- touch ------------------------------------------------------------------------------------------
    def _owner_at(self, x: float, y: float) -> str:
        if any(w.has(x, y) for w in self.widgets()):
            return "ui"
        if self.ui_hidden or y < TOP_H or y >= NAV_Y:
            return "none"
        if self.mode == "ps":
            return "ps"
        if self.mode == "keyboard" or (self.mode == "split" and y >= 450.0):
            return "keyboard"
        if self.mode == "split" or (self.mode == "trackpad" and 176 <= y < 850):
            return "trackpad"
        return "none"

    def _handle_touch_down(self, tid: int, x: float, y: float, now: float) -> None:
        if self.screen_off or self._owner_at(x, y) != "ui":
            super()._handle_touch_down(tid, x, y, now)
            return
        self.last_event_time = time.time()
        self._touch_owner[tid] = "ui"
        w = next(w for w in self.widgets() if w.has(x, y))
        self._pressed[tid] = w.wid
        self._haptic()
        if w.kind == "slider":
            self._sliding[tid] = w
            self._slide(w, x)
        elif w.kind == "hold":
            self.held_ui_button, self.held_ui_button_tid = w.action, tid
            self.bridge.mouse_button(core.BTN_LEFT if w.action == "left" else core.BTN_RIGHT, True)
        else:
            w.action()
        GLib.idle_add(self.drawing_area.queue_draw)

    def _slide(self, w: Widget, x: float) -> None:
        w.action(min(1.0, max(0.0, (x - w.x - 24) / (w.w - 48))))

    def _handle_touch_move(self, tid: int, x: float, y: float, now: float) -> None:
        if self._touch_owner.get(tid) == "ui":
            self.last_event_time = time.time()
            if tid in self._sliding:
                self._slide(self._sliding[tid], x)
                GLib.idle_add(self.drawing_area.queue_draw)
            return
        super()._handle_touch_move(tid, x, y, now)

    def _handle_touch_up(self, tid: int, now: float) -> None:
        self._pressed.pop(tid, None)
        slid = self._sliding.pop(tid, None)
        if slid and slid.wid in ("sens", "scroll"):
            self.save_config()  # once per drag, not once per touch event
        super()._handle_touch_up(tid, now)
        GLib.idle_add(self.drawing_area.queue_draw)

    # -- drawing ----------------------------------------------------------------------------------------
    def _paint(self, cr: cairo.Context) -> bool:
        cr.set_source_rgb(0, 0, 0)
        cr.paint()
        if self.screen_off:
            return True
        now = time.monotonic()
        dx, dy = self.burn_in.get_orbital_offset(now)
        cr.save()
        cr.translate(dx, dy)
        widgets = self.widgets()
        if not self.ui_hidden:
            self._draw_top(cr)
            if self.mode == "trackpad":
                self._draw_pad(cr, 176, 848)
            elif self.mode == "split":
                self._draw_pad(cr, 92, 442)
                self._draw_keys(cr)
            elif self.mode == "keyboard":
                self._draw_keys(cr)
            elif self.mode == "ps":
                self._draw_ps(cr)
            elif self.mode == "kvm":
                self._draw_kvm(cr)
        for w in widgets:
            self._draw_widget(cr, w)
        if not self.ui_hidden and now < self.notice_until:
            rrect(cr, 240, 88, 760, 56)
            cr.set_source_rgb(*CARD_HI)
            cr.fill()
            text(cr, self.notice, W / 2, 116, 26, self.accent, max_w=720)
        if not self.ui_hidden:
            self._draw_key_preview(cr)
        cr.restore()
        return True

    def _draw_top(self, cr) -> None:
        st = self.stats.get_stats()
        text(cr, time.strftime("%H:%M"), 24, 42, 44, TXT, "l")
        bat = st.get("bat_cap", 0)
        text(cr, f"Batterie {bat} %", 190, 28, 24, (0.95, 0.45, 0.40) if bat <= 20 else TXT, "l")
        watts = st.get("bat_watts")
        text(cr, f"{st.get('bat_status', '')}" if watts is None else f"{abs(watts):.1f} W", 190, 58, 20, SUB, "l", False)
        for i, (label, key) in enumerate((("CPU", "cpu_temp"), ("GPU", "gpu_temp"))):
            v = st.get(key) or 0
            text(cr, f"{label} {v:.0f} °C", 430 + i * 170, 42, 24, (0.95, 0.55, 0.35) if v >= 80 else SUB, "l")
        if not self.stats.last_write_ok:
            self.say("Écriture refusée : " + (self.stats.last_error or "luminosité"), 1.0)
        elif not self.stats.bottom_saved:
            self.say("Luminosité bas non mémorisée : Armada va la remettre", 1.0)

    def _draw_kvm(self, cr) -> None:
        info, mid = self.kvm.info, W / 2
        rrect(cr, M, 100, W - 2 * M, 610, 24)
        cr.set_source_rgb(*CARD)
        cr.fill()
        if not self.kvm.running:
            text(cr, "Contrôle à distance désactivé", mid, 260, 40, TXT)
            text(cr, "Vois les deux écrans et pilote la Thor depuis le navigateur de ton PC.", mid, 350, 27, SUB, bold=False, max_w=W - 100)
            text(cr, "Même réseau Wi-Fi uniquement, protégé par un code.", mid, 400, 27, SUB, bold=False)
            if info.get("error"):
                text(cr, info["error"], mid, 500, 27, (0.95, 0.55, 0.35), max_w=W - 100)
        elif not info.get("url"):
            text(cr, info.get("progress") or "Démarrage…", mid, 390, 36, TXT, max_w=W - 100)
        else:
            text(cr, "Sur ton PC, ouvre", mid, 170, 28, SUB, bold=False)
            text(cr, info["url"], mid, 240, 58, self.accent, max_w=W - 100)
            text(cr, "Code", mid, 350, 28, SUB, bold=False)
            text(cr, f"{info['code'][:3]} {info['code'][3:]}", mid, 450, 120, TXT)
            state = "Quelqu'un est connecté" if info.get("connected") else "En attente de connexion"
            text(cr, state, mid, 570, 32, self.accent if info.get("connected") else SUB)
            text(cr, "Le navigateur signale un certificat inconnu : c'est normal, continue.", mid, 635, 23, SUB, bold=False, max_w=W - 100)
            if info.get("error"):
                text(cr, info["error"], mid, 680, 23, (0.95, 0.55, 0.35), max_w=W - 100)

    def _draw_pad(self, cr, top, bottom) -> None:
        rrect(cr, M, top, W - 2 * M, bottom - top, 24)
        cr.set_source_rgb(0.035, 0.040, 0.052)
        cr.fill_preserve()
        cr.set_source_rgb(*LINE)
        cr.set_line_width(1.5)
        cr.stroke()
        alpha = self.burn_in.get_hint_alpha()
        if alpha > 0.05:
            text(cr, "Toucher : clic  ·  Deux doigts : défiler  ·  Toucher puis glisser : déplacer", W / 2, (top + bottom) / 2,
                 24, tuple(c * alpha for c in SUB), bold=False, max_w=W - 80)

    def _draw_keys(self, cr) -> None:
        kb, mods = self.kb_layout, self.mods
        shift = kb.shift_active or kb.caps_lock
        for row in kb.rows:
            for k in row:
                on = self.active_key_press == k.code or bool(k.special and mods.active(k.special))
                rrect(cr, k.x, k.y, k.w, k.h, 14)
                cr.set_source_rgb(*(self.accent if on else CARD_HI if k.special or len(k.label) > 1 else CARD))
                cr.fill()
                ink = (0, 0, 0) if on else TXT
                cx, cy = k.x + k.w / 2, k.y + k.h / 2
                if k.code in (103, 105, 106, 108):
                    arrow(cr, k.code, cx, cy, ink)  # drawn: the Thor's font has no arrow glyphs
                    continue
                label = k.label
                if shift and (k.is_letter or k.has_sub_symbol):
                    label = k.shift_label
                if k.special == "shift" and kb.caps_lock:
                    label = "MAJ"
                size = min(36, k.h * 0.40) if len(label) == 1 else 24
                text(cr, label, cx, cy, size, ink, max_w=k.w - 10)
                if k.has_sub_symbol:
                    text(cr, k.label if shift else k.shift_label, k.x + k.w - 8, k.y + 18, 19, ink if on else SUB, "r")
                if k.alt_label:
                    lit = self.accent if mods.active("altgr") and not on else ink if on else SUB
                    text(cr, k.alt_label, k.x + k.w - 8, k.y + k.h - 18, 19, lit, "r")

    def _draw_widget(self, cr, w: Widget) -> None:
        down = w.wid in self._pressed.values()
        on = w.kind in ("tab", "toggle") and bool(w.value())
        rrect(cr, w.x, w.y, w.w, w.h)
        cr.set_source_rgb(*(CARD_HI if down or on else CARD))
        cr.fill_preserve()
        cr.set_source_rgb(*(self.accent if on or down else LINE))
        cr.set_line_width(2.0 if on or down else 1.0)
        cr.stroke()
        cx, cy = w.x + w.w / 2, w.y + w.h / 2
        if w.kind == "slider":
            f = min(1.0, max(0.0, w.value()))
            text(cr, w.label, w.x + 24, w.y + 30, 26, TXT, "l")
            text(cr, f"{f * 100:.0f} %", w.x + w.w - 24, w.y + 30, 26, self.accent, "r")
            track_y = w.y + w.h - 34
            for width, color in ((w.w - 48, LINE), (max(12.0, (w.w - 48) * f), self.accent)):
                rrect(cr, w.x + 24, track_y, width, 14, 7)
                cr.set_source_rgb(*color)
                cr.fill()
        elif w.kind == "toggle":
            text(cr, w.label, cx, cy - 18, 27, TXT, max_w=w.w - 24)
            text(cr, "Activé" if on else "Désactivé", cx, cy + 24, 22, self.accent if on else SUB)
        elif w.kind == "choice":
            text(cr, w.label, cx, cy - 22, 23, SUB, max_w=w.w - 24)
            text(cr, w.value(), cx, cy + 18, 34, self.accent, max_w=w.w - 24)
        elif w.kind == "tab":
            text(cr, w.label, cx, cy, 27, self.accent if on else SUB, max_w=w.w - 16)
        else:
            text(cr, w.label, cx, cy, 28 if w.h >= 90 else 25, TXT, max_w=w.w - 16)
