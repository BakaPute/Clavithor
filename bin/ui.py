"""Nouvelle interface de l'écran du bas : pages, accès rapides et réglages, en français.

ModernApp reprend le moteur de ThorApp (tactile, gestes, clavier virtuel, IPC) et remplace le dessin et le
routage des touches. Une seule liste de widgets sert au dessin et au toucher, pour qu'ils ne divergent jamais.
"""
from __future__ import annotations

import json
import math
import os
import socket
import time
from dataclasses import dataclass
from typing import Callable

import cairo

import atomic_json
import charge
import dash_stats
import finger
import framegen
import game_art
import game_info
import i18n
import keyboard_layout
import kvm_gamescope
import measures
import history
import kvm_control
import page_aod
import page_map
import page_pads
import page_share
import per_game
import pen_mode as pm
import thor_app as core
import rgb
import shelf
import tuning
from thor_app import GLib

W, H = core.SCREEN_WIDTH, core.SCREEN_HEIGHT
TOP_H, NAV_Y = 84.0, 968.0
M = 14.0

core.MODES = tuple(core.MODES) + ("dash", "game", "quick", "map", "pads", "kvm")  # before ThorApp() loads the saved mode

ACCENTS = {"Cyan": (0.20, 0.80, 0.90), "Bleu": (0.38, 0.62, 1.00), "Violet": (0.66, 0.52, 0.98),
           "Rose": (0.98, 0.45, 0.62), "Rouge": (1.00, 0.38, 0.36), "Orange": (1.00, 0.55, 0.20),
           "Ambre": (0.98, 0.70, 0.25), "Jaune": (0.96, 0.90, 0.30), "Vert": (0.30, 0.85, 0.55),
           "Blanc": (0.92, 0.93, 0.96)}
# Couleur des menus : (cartes, touches et surbrillance, lignes de réglage, traits, pavé tactile). Le fond reste noir.
THEMES = {
    "Noir": ((0.075, 0.085, 0.11), (0.13, 0.15, 0.19), (0.10, 0.115, 0.15), (0.17, 0.19, 0.25), (0.035, 0.040, 0.052)),
    "Nuit": ((0.050, 0.080, 0.155), (0.105, 0.165, 0.290), (0.075, 0.118, 0.215), (0.16, 0.24, 0.40), (0.028, 0.045, 0.095)),
    "Graphite": ((0.115, 0.115, 0.120), (0.200, 0.200, 0.210), (0.155, 0.155, 0.163), (0.28, 0.28, 0.30), (0.060, 0.060, 0.064)),
    "Prune": ((0.115, 0.058, 0.135), (0.215, 0.115, 0.250), (0.160, 0.085, 0.188), (0.30, 0.18, 0.35), (0.062, 0.030, 0.075)),
    "Forêt": ((0.045, 0.105, 0.080), (0.095, 0.200, 0.150), (0.068, 0.150, 0.113), (0.14, 0.28, 0.21), (0.025, 0.060, 0.045)),
    "Brique": ((0.135, 0.062, 0.052), (0.250, 0.120, 0.098), (0.188, 0.088, 0.073), (0.35, 0.18, 0.15), (0.075, 0.032, 0.027)),
    "Contour": ((0.000, 0.000, 0.000), (0.160, 0.165, 0.185), (0.065, 0.068, 0.078), (0.32, 0.34, 0.40), (0.000, 0.000, 0.000)),
}
CARD, CARD_HI, FIELD, LINE, PAD = THEMES["Noir"]
OUTLINE = False
CORNERS = {"square": ("Carrés", 0.25), "normal": ("Normaux", 1.0), "round": ("Très ronds", 1.7)}
ROUND = 1.0
TXT, SUB = (0.90, 0.92, 0.96), (0.52, 0.56, 0.64)
BLANK_CHOICES, HIDE_CHOICES = (0, 15, 30, 60, 120, 300), (0, 5, 10, 30)
REPEAT = {"Lente": (500, 110), "Normale": (350, 60), "Rapide": (250, 35)}
PREFS_PATH = os.path.join(os.path.dirname(core.CONFIG_PATH), "ui.json")
REPORT_PATH = os.path.join(os.path.dirname(core.CONFIG_PATH), "last_session.json")
HISTORY_PATH = os.path.join(os.path.dirname(core.CONFIG_PATH), "history.json")
PER_GAME_PATH = os.path.join(os.path.dirname(core.CONFIG_PATH), "per-game.json")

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
CHIPS = ("Menu Steam", "Menu rapide", "Échap", "Alt + Tab", "Entrée")  # au-dessus du pavé, à défaut de choix
TABS = (("dash", "Infos", "dash"), ("game", "Jeu", "game"), ("input", "Saisie", "keyboard"),
        ("quick", "Accès", "quick"), ("settings", "Réglages", "settings"))
GROUPS = {"input": ("trackpad", "keyboard", "split"), "quick": ("quick", "pads", "map", "kvm")}
INPUT_PAGES = (("trackpad", "Pavé"), ("keyboard", "Clavier"), ("split", "Mixte"))
QUICK_PAGES = (("quick", "Raccourcis"), ("pads", "Touches"), ("map", "Carte"), ("kvm", "IPKVM"))
GAME_PAGES = (("profiles", "Profils"), ("fan", "Ventilo"), ("lsfg", "LSFG"), ("charge", "Batterie"), ("history", "Parties"))
SHELF = (M + 22, 134.0, W - 2 * M - 44, 398.0)  # la liste des jeux de la page LSFG
# Réglages : les catégories à gauche, leurs réglages dans une colonne qui défile à droite.
SETTINGS_PAGES = (("pointer", "Pointeur", "trackpad"), ("keyboard", "Clavier", "keyboard"), ("screen", "Écran", "bottom"),
                  ("look", "Apparence", "layers"), ("lights", "Lumières", "light"), ("share", "Partage", "copy"))
CAT_W = 300.0
PANE_X = M * 2 + CAT_W
PANE_W = W - PANE_X - M
PANE_TOP, PANE_BOTTOM = 102.0, 948.0
FADE_S, FADE_MS = 0.5, 33  # l'écran du bas s'éteint en fondu
DRAG_PX = 16.0  # en deçà, c'est un toucher ; au-delà, un glissement
WAKE_PAGES = (("dash", "Infos"), ("game", "Jeu"), ("trackpad", "Pavé"), ("keyboard", "Clavier"), ("quick", "Raccourcis"),
              ("pads", "Touches"), ("map", "Carte"), ("last", "La dernière utilisée"))
SWATCHES = ("FF0000", "FF5000", "FFB000", "FFF000", "00FF30", "00FFC0", "00C8FF", "0040FF", "8000FF", "FF2D6F", "FFFFFF")
EFFECT_NAMES = {"static": "Fixe", "zones": "Zone par zone", "duo": "Deux couleurs", "gradient": "Dégradé",
                "breathe": "Respiration", "fade": "Fondu", "rotate": "Rotation", "rainbow": "Arc-en-ciel",
                "spectrum": "Cycle de couleurs", "heartbeat": "Battement de cœur", "blink": "Clignotant",
                "sparkle": "Étincelles", "fire": "Flamme", "temperature": "Selon la température",
                "battery": "Selon la batterie", "gauge": "Jauge de batterie"}
EFFECT_NOTES = {"blink": "Les deux sticks clignotent en alternance. Le noir éteint.",
                "sparkle": "La première couleur en fond, des éclats de la deuxième.",
                "fire": "Pour une vraie flamme : rouge et orange.",
                "gauge": "Les zones s'allument selon la charge restante."}
OFF_COLOR = "000000"
MENU_SOCKET = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000"), "omnithor-menu.sock")
RGB_PATH = os.path.join(os.path.dirname(core.CONFIG_PATH), "rgb.json")


def read_prefs(path: str, usual: dict) -> dict:
    """Les choix enregistrés. Une valeur d'un autre genre que celle d'origine (fichier abîmé) est ignorée."""
    saved = i18n.preferences(path)
    return {key: saved[key] if type(saved.get(key)) is type(value) else value for key, value in usual.items()}


def apply_theme(theme: str, corners: str) -> None:
    global CARD, CARD_HI, FIELD, LINE, PAD, OUTLINE, ROUND
    CARD, CARD_HI, FIELD, LINE, PAD = THEMES.get(theme, THEMES["Noir"])
    OUTLINE = theme == "Contour"
    ROUND = CORNERS.get(corners, CORNERS["normal"])[1]
FAN_X, FAN_Y, FAN_W, FAN_H = M + 100, 280.0, W - 2 * M - 140, 470.0
DASH_CHOICES = (60, 300, 900, 0)
ICONS = {"Menu Steam": "steam", "Menu rapide": "dots", "Overlay": "layers", "Capture": "camera", "Échap": "esc",
         "Alt + Tab": "windows", "Plein écran": "full", "Fermer": "close", "Copier": "copy", "Coller": "paste",
         "Tout choisir": "select", "Annuler": "undo", "Précédent": "prev", "Lecture": "play", "Suivant": "next", "Entrée": "enter"}
RED, AMBER, GREEN = (0.95, 0.42, 0.40), (0.95, 0.68, 0.30), (0.33, 0.83, 0.55)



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
    icon: str = ""
    shown: Callable | None = None   # slider: the text to show instead of the percentage
    clip: bool = False              # inside the scrolling settings pane: only touchable where it is visible

    def has(self, px, py):
        if self.clip and not PANE_TOP <= py <= PANE_BOTTOM:
            return False
        return self.x <= px <= self.x + self.w and self.y <= py <= self.y + self.h


def rrect(cr, x, y, w, h, r=18.0):
    r = min(r * ROUND, w / 2, h / 2)
    cr.new_sub_path()
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        cr.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
    cr.close_path()


def text(cr, s, x, y, size, color=TXT, align="c", bold=True, max_w=0.0):
    s = i18n.tr(s)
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


def icon(cr, name, cx, cy, color, size=30.0):
    """Icônes au trait, dessinées : la police de la Thor n'a pas de pictogrammes."""
    if name.startswith("arrow"):
        arrow(cr, int(name[5:]), cx, cy, color, size * 0.45)
        return
    u = size / 24.0
    cr.save()
    cr.translate(cx - 12 * u, cy - 12 * u)
    cr.scale(u, u)
    cr.set_source_rgb(*color)
    cr.set_line_width(1.9)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)

    def path(*points, close=False):
        cr.new_sub_path()
        cr.move_to(*points[0])
        for point in points[1:]:
            cr.line_to(*point)
        if close:
            cr.close_path()

    def box(x, y, w, h, r=2.0):
        rrect(cr, x, y, w, h, r)

    def circle(x, y, r):
        cr.new_sub_path()
        cr.arc(x, y, r, 0, 2 * math.pi)

    if name == "dash":
        for x, y, h in ((3, 3, 10), (14, 3, 6), (3, 16, 5), (14, 12, 9)):
            box(x, y, 7, h)
    elif name == "trackpad":
        box(3, 4, 18, 16, 3)
        path((3, 15), (21, 15))
        path((12, 15), (12, 20))
    elif name == "keyboard":
        box(2, 6, 20, 12, 3)
        for x in (6, 10, 14, 18):
            path((x, 10), (x + 0.1, 10))
        path((7, 14), (17, 14))
    elif name == "split":
        box(3, 3, 18, 8)
        box(3, 14, 18, 7)
        path((7, 17.5), (17, 17.5))
    elif name == "quick":
        path((13, 2), (4, 14), (11, 14), (10, 22), (20, 9), (13, 9), close=True)
    elif name == "kvm":
        box(2, 4, 20, 13)
        path((8, 21), (16, 21))
        path((12, 17), (12, 21))
    elif name == "settings":
        for y, x in ((7, 15), (17, 8)):
            path((3, y), (x - 3, y))
            path((x + 3, y), (21, y))
            circle(x, y, 2.6)
    elif name == "power":
        cr.new_sub_path()
        cr.arc(12, 13, 8, math.radians(-55), math.radians(235))
        path((12, 3), (12, 11))
    elif name == "game":
        box(2.5, 7, 19, 11, 5)
        path((7, 10.5), (7, 14.5))
        path((5, 12.5), (9, 12.5))
        circle(16, 11, 1.2)
        circle(18, 14, 1.2)
    elif name == "hide":
        path((3, 12), (7, 7), (12, 5.5), (17, 7), (21, 12), (17, 17), (12, 18.5), (7, 17), close=True)
        path((4, 21), (20, 3))
    elif name == "awake":  # un soleil
        circle(12, 12, 4.2)
        for i in range(8):
            a = i * math.pi / 4
            path((12 + 7.6 * math.cos(a), 12 + 7.6 * math.sin(a)), (12 + 10 * math.cos(a), 12 + 10 * math.sin(a)))
    elif name == "steam":
        circle(12, 12, 9)
        circle(15, 9, 3)
        path((3.5, 14), (9, 16), (13, 11))
    elif name == "dots":
        for x in (5, 12, 19):
            circle(x, 12, 1.4)
    elif name == "light":
        circle(12, 10, 5)
        path((9.5, 16.5), (14.5, 16.5))
        path((10.5, 20), (13.5, 20))
        for a, b in (((12, 1), (12, 2.5)), ((3.5, 10), (5, 10)), ((19, 10), (20.5, 10)), ((5.5, 3.5), (6.8, 4.8)), ((18.5, 3.5), (17.2, 4.8))):
            path(a, b)
    elif name == "layers":
        path((12, 3), (21, 8), (12, 13), (3, 8), close=True)
        path((3, 13), (12, 18), (21, 13))
    elif name == "camera":
        box(3, 7, 18, 13, 3)
        circle(12, 13.5, 3.5)
        path((8, 7), (10, 4), (14, 4), (16, 7))
    elif name == "esc":
        path((10, 4), (4, 4), (4, 20), (10, 20))
        path((9, 12), (21, 12))
        path((13, 8), (9, 12), (13, 16))
    elif name == "windows":
        box(3, 3, 13, 11)
        box(8, 10, 13, 11)
    elif name == "full":
        for a, b, c in (((4, 9), (4, 4), (9, 4)), ((15, 4), (20, 4), (20, 9)), ((20, 15), (20, 20), (15, 20)), ((9, 20), (4, 20), (4, 15))):
            path(a, b, c)
    elif name == "close":
        path((6, 6), (18, 18))
        path((18, 6), (6, 18))
    elif name == "copy":
        box(8, 8, 12, 13)
        path((16, 4), (4, 4), (4, 16))
    elif name == "paste":
        box(5, 5, 14, 16)
        box(9, 3, 6, 4, 1)
        path((9, 13), (15, 13))
    elif name == "select":
        cr.set_dash([3, 3])
        box(3, 3, 18, 18, 3)
        cr.stroke()
        cr.set_dash([])
        path((8, 12), (11, 15), (16, 9))
    elif name == "undo":
        path((8, 5), (4, 9), (8, 13))
        cr.move_to(4, 9)
        cr.line_to(14, 9)
        cr.curve_to(22, 9, 22, 19, 14, 19)
        cr.line_to(10, 19)
    elif name == "play":
        path((7, 4), (19, 12), (7, 20), close=True)
    elif name == "prev":
        path((19, 5), (9, 12), (19, 19), close=True)
        path((5, 5), (5, 19))
    elif name == "next":
        path((5, 5), (15, 12), (5, 19), close=True)
        path((19, 5), (19, 19))
    elif name == "enter":
        path((20, 5), (20, 14), (5, 14))
        path((9, 10), (5, 14), (9, 18))
    elif name == "volume":
        path((3, 9), (7, 9), (12, 5), (12, 19), (7, 15), (3, 15), close=True)
        cr.new_sub_path()
        cr.arc(13, 12, 5, -0.9, 0.9)
        cr.new_sub_path()
        cr.arc(13, 12, 9, -0.9, 0.9)
    elif name in ("top", "bottom"):
        box(3, 3, 18, 8)
        box(6, 14, 12, 7)
        cr.stroke()
        rrect(cr, *((3, 3, 18, 8) if name == "top" else (6, 14, 12, 7)), 2)
        cr.fill()
    cr.stroke()
    cr.restore()


def card(cr, x, y, w, h, title="", r=22.0):
    rrect(cr, x, y, w, h, r)
    cr.set_source_rgb(*CARD)
    if OUTLINE:
        cr.fill_preserve()
        cr.set_source_rgb(*LINE)
        cr.set_line_width(2)
        cr.stroke()
    else:
        cr.fill()
    if title:
        text(cr, title, x + 22, y + 30, 21, SUB, "l")


def bar(cr, x, y, w, h, fraction, color):
    for width, ink in ((w, LINE), (max(h, w * min(1.0, max(0.0, fraction))) if fraction > 0 else 0, color)):
        if width:
            rrect(cr, x, y, width, h, h / 2)
            cr.set_source_rgb(*ink)
            cr.fill()


def graph(cr, x, y, w, h, values, top, color, fill=True):
    """Courbe des dernières secondes ; les trous (mesure absente) restent des trous."""
    step = w / (dash_stats.HISTORY - 1)
    start = x + w - step * (len(values) - 1)
    runs, run = [], []
    for i, v in enumerate(values):
        if v is None:
            run = []
            continue
        if not run:
            runs.append(run)
        run.append((start + i * step, y + h - h * min(1.0, max(0.0, v / top))))
    for points in runs:
        if fill and len(points) > 1:
            cr.move_to(points[0][0], y + h)
            for point in points:
                cr.line_to(*point)
            cr.line_to(points[-1][0], y + h)
            cr.close_path()
            cr.set_source_rgba(*color, 0.14)
            cr.fill()
        cr.move_to(*points[0])
        for point in points:
            cr.line_to(*point)
        cr.set_source_rgb(*color)
        cr.set_line_width(2.5)
        cr.stroke()


def heat(temp):
    return RED if temp >= 80 else AMBER if temp >= 70 else TXT


# Créé au premier réveil de l'écran. En mémoire vive : au démarrage de la console il n'existe pas.
AWAKE_FLAG = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000"), "omnithor-awake")


class ModernApp(page_map.MapPage, page_pads.PadsPage, page_share.SharePage, page_aod.AodPage, core.ThorApp):
    def __init__(self) -> None:
        self.prefs = {"accent": "Cyan", "blank_s": 30, "hide_s": 10, "dash_s": 300, "natural_scroll": False, "drag_finger": True, "alerts": True,
                      "input_page": "trackpad", "game_page": "profiles", "lang": "auto", "keyboard": "auto", "charge_target": 80,
                      "theme": "Noir", "corners": "normal", "wake_page": "dash", "settings_page": "pointer", "game_view": "list", "rec_shared": False, "stay_on": False,
                      "aod": False, "aod_show": list(page_aod.USUAL), "aod_light": 40,
                      "chips": list(CHIPS)}
        self.system_lang = i18n.system_language()
        self.dash = dash_stats.DashStats()
        self.notice, self.notice_until = "", 0.0
        self._confirm: tuple[str, float] = ("", 0.0)
        self._pressed: dict[int, str] = {}
        self._sliding: dict[int, Widget] = {}
        self.prefs = read_prefs(PREFS_PATH, self.prefs)
        self._apply_language()
        apply_theme(self.prefs["theme"], self.prefs["corners"])
        self._fade: tuple | None = None           # (image de la page, début) pendant l'extinction
        self._veil = 0.0                          # part de noir posée sur une page gardée allumée
        self._scroll, self._content_h = 0.0, 0.0  # page Réglages
        self._open: str | None = None             # liste déroulée
        self._reveal = False
        self._list_touch: dict[int, list] = {}    # doigt -> [x, y, défilement, widget, geste]
        self.lights = rgb.load(RGB_PATH)
        self._stick = "both"  # page Lumières : « both », « left » ou « right »
        self._zone = 0        # zone en cours de réglage pour l'effet « zone par zone »
        self.has_lights = rgb.Leds().available()
        self.kvm = kvm_control.KvmControl(self._kvm_changed)
        self.game = game_info.GameWatch(lambda: self.stats.get_stats(), dash_stats.FrameMeter(), REPORT_PATH,
                                        self._kvm_changed, lambda message: GLib.idle_add(self._alert, message),
                                        on_game=lambda appid: GLib.idle_add(self._game_changed, appid),
                                        on_report=lambda report: GLib.idle_add(self._game_over, report))
        self.own = per_game.PerGame(PER_GAME_PATH)
        self.past = history.by_game(history.load(HISTORY_PATH))
        self._past_pick: str | None = None
        self._map_init()
        self._pads_init()
        self._share_init()
        self._aod_init()
        self._flow: float | None = None  # glissière LSFG en cours de réglage
        self.tune = tuning.Store(os.path.dirname(core.CONFIG_PATH))
        self.tune.renew()
        self._tune_asked = 0.0
        self._draft: list[int] | None = None  # courbe en cours de dessin
        self._target: int | None = None  # limite de charge en cours de réglage
        self.shelf = shelf.Shelf(*SHELF)
        self._shelf_tid: int | None = None
        self._shelf_seen: tuple = ()  # (présentation, jeux, jeu choisi) déjà montrés
        self._shelf_clock: float | None = None
        self._lit_keys: set[int] = set()  # touches choisies, sur la page Touches
        self._shelf_down, self._shelf_at = -1, (0.0, 0.0)
        self.art = game_art.Art(lambda: GLib.idle_add(self._redraw))
        self._started = False
        asleep = not os.path.exists(AWAKE_FLAG)
        super().__init__()
        self._apply_keyboard(announce=False)
        self.gesture.natural_scroll = bool(self.prefs["natural_scroll"])
        if kvm_control.wanted():  # activé avant le changement de mode
            self.kvm.start()
        self.screen_off = asleep  # console tout juste allumée : écran noir jusqu'au premier toucher
        wake = self.prefs["wake_page"]
        if asleep and self.mode != "ps" and wake != "last" and wake in dict(WAKE_PAGES):
            self.mode = wake  # et ce premier toucher ouvre la page choisie (le tableau de bord, à défaut)
        self.dash.source = self.stats.get_stats
        self.stats.on_unsync = lambda: GLib.idle_add(self._unsynced)
        self._light_asked = 0.0
        self.finger_drag = None
        if not self.desktop:  # Steam ne défile qu'au doigt : le glissement du pavé en devient un
            try:
                surface = kvm_gamescope.SurfaceSize(quiet=False)
                self.finger_drag = finger.FingerDrag(self.bridge, finger.Finger(), surface.pointer,
                                                     lambda: self.prefs["drag_finger"] and self.mode != "ps"
                                                     and surface.steam_focused())
            except OSError as err:
                self.logger.log(core.DebugCode.ERR_UINPUT_SETUP, f"virtual finger unavailable: {err}")
        self.game.alerting = bool(self.prefs["alerts"])
        self.game.start()
        self._started = True

    def _wake_screen(self) -> None:
        self._fade = self._aod = None  # un fondu en cours s'arrête là
        self._aod_at, self._veil = 0.0, 0.0
        self.burn_in.record_touch()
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

    # -- langue et clavier ------------------------------------------------------------------------------
    def _apply_language(self) -> None:
        i18n.current = i18n.choose(self.prefs["lang"], self.system_lang)

    def _layout_wanted(self) -> str:
        """La disposition choisie, ou celle qui va avec la langue."""
        if self.prefs["keyboard"] in keyboard_layout.LAYOUTS:
            return self.prefs["keyboard"]
        return {"en": "us"}.get(i18n.current, i18n.current)

    def _apply_keyboard(self, announce: bool = True) -> None:
        name = self._layout_wanted()
        self.kb_layout.set_layout(name)
        line = f"XKB_DEFAULT_LAYOUT={name}\n"
        try:
            with open(keyboard_layout.XKB_FILE, encoding="utf-8") as f:
                before = f.read()
        except OSError:
            before = "XKB_DEFAULT_LAYOUT=fr\n" if name != "fr" else ""
        if before == line:
            return
        try:  # lu par la session au démarrage
            os.makedirs(os.path.dirname(keyboard_layout.XKB_FILE), exist_ok=True)
            with open(keyboard_layout.XKB_FILE, "w", encoding="utf-8") as f:
                f.write(line)
        except OSError:
            self.say("Réglage non enregistré")
            return
        if announce:
            self.say("Clavier : redémarre la console pour l'appliquer", 6.0)

    def _set_language(self, value: str) -> None:
        self.pref("lang", value)
        self._apply_language()
        self._apply_keyboard()

    def _set_keyboard(self, value: str) -> None:
        self.pref("keyboard", value)
        self._apply_keyboard()

    def _set_look(self, key: str, value: str) -> None:
        self.pref(key, value)
        apply_theme(self.prefs["theme"], self.prefs["corners"])

    def _chips(self) -> list[str]:
        """Les cinq raccourcis au-dessus du pavé."""
        known, chosen = dict(QUICK), self.prefs["chips"]
        chosen = chosen if isinstance(chosen, list) else []
        return [chosen[i] if i < len(chosen) and chosen[i] in known else name for i, name in enumerate(CHIPS)]

    def _set_chip(self, index: int, name: str) -> None:
        chips = self._chips()
        chips[index] = name
        self.pref("chips", chips)

    def _sticks(self) -> tuple:
        """Les sticks que la page est en train de régler."""
        return tuple(rgb.ZONES) if self._stick == "both" else (self._stick,)

    def _set_light(self, key: str, value) -> None:
        for side in self._sticks():
            self.lights[side] = dict(self.lights[side], **{key: value})
        self._save_lights()

    def _set_zone(self, color: str) -> None:
        for side in self._sticks():
            zones = list(self.lights[side]["zones"])
            zones[self._zone] = color
            self.lights[side] = dict(self.lights[side], zones=tuple(zones))
        self._save_lights()

    def _set_level(self, key: str, value: int) -> None:
        """Déplace un palier ; l'autre est poussé pour rester à au moins GAP de lui."""
        for side in self._sticks():
            stick = dict(self.lights[side], **{key: value})
            for low, high, *_ in rgb.LEVELS:
                if key == low:
                    stick[high] = max(stick[high], value + rgb.GAP)
                elif key == high:
                    stick[low] = min(stick[low], value - rgb.GAP)
            self.lights[side] = stick
        self._save_lights()

    def _set_owner(self, owner: str) -> None:
        self.lights["owner"] = owner
        self._save_lights()

    _lights_at, _lights_due = 0.0, False

    def _save_lights(self) -> None:
        """Pendant un glissement, cinq fois par seconde suffisent : chaque écriture attend le disque."""
        self.lights = rgb.clean(self.lights)
        if self._lights_due:
            return
        wait = self._lights_at + 0.2 - time.monotonic()
        if wait <= 0:
            self._save_lights_now()
        else:
            self._lights_due = True
            GLib.timeout_add(max(1, int(wait * 1000)), self._save_lights_now)

    def _save_lights_now(self) -> bool:
        self._lights_at, self._lights_due = time.monotonic(), False
        try:
            os.makedirs(os.path.dirname(RGB_PATH), exist_ok=True)
            atomic_json.write_json_atomic(RGB_PATH, self.lights)  # la partie administrateur le relit aussitôt
        except OSError:
            self.say("Réglage non enregistré")
        return False

    def setting(self, **kw) -> None:
        self.gesture.set_settings(**kw)
        self.save_config()

    def _alert(self, message: str) -> bool:
        """Réveille l'écran du bas pour le dire."""
        self._wake_screen()
        if self.ui_hidden:
            self.set_ui_hidden(False)
        self.last_event_time = time.time()
        self.say(message, 8.0)
        self.drawing_area.queue_draw()
        return False

    def _flip_alerts(self) -> None:
        self.pref("alerts", not self.prefs["alerts"])
        self.game.alerting = bool(self.prefs["alerts"])

    def say(self, message: str, seconds: float = 3.0) -> None:
        self.notice, self.notice_until = message, time.monotonic() + seconds

    @property
    def accent(self):
        return ACCENTS.get(self.prefs["accent"], ACCENTS["Cyan"])

    def _update_screen_off(self, now: float) -> None:
        limit = self._off_delay()
        if self.prefs["stay_on"] or not self._update_screen_off_allowed():
            return  # le code doit rester lisible pendant qu'on le tape sur le PC
        if limit and not self.screen_off and not self._touch_owner and now - self.last_event_time >= limit:
            self.blank_now()
            GLib.idle_add(self.drawing_area.queue_draw)

    def _off_delay(self) -> int:
        return self.prefs["hide_s" if self.ui_hidden else "dash_s" if self.mode == "dash" else "blank_s"]

    def _redraw_area(self, x: float, y: float, w: float, h: float) -> None:
        """Une partie de l'écran, en points de la dalle. Sur le bureau, Plasma peut agrandir l'image : tout est redessiné."""
        if self.desktop:
            self.drawing_area.queue_draw()
        else:
            self.drawing_area.queue_draw_area(int(x), int(y), int(w) + 1, int(h) + 1)

    def _update_veil(self) -> None:
        """Gardée allumée, une page s'assombrit au moment où elle se serait éteinte : la dalle OLED s'use moins. Jamais la
        carte ni les cases pendant une partie, qui restaient déjà allumées."""
        veil = 0.0
        if self.prefs["stay_on"] and not self.screen_off and not self._touch_owner and self._update_screen_off_allowed():
            late = max(0.0, (self._off_delay() or 300) - self.burn_in.idle_timeout)
            veil = 1.0 - self.burn_in.get_luminance_scale(time.monotonic() - late)
        if veil != self._veil:
            self._veil = veil
            self.drawing_area.queue_draw()

    def _flip_stay(self) -> None:
        self.pref("stay_on", not self.prefs["stay_on"])
        self.say("L'écran du bas reste allumé" if self.prefs["stay_on"] else "L'écran du bas s'éteint tout seul")

    def blank_now(self) -> None:
        with self.input_lock:
            lit, self.screen_off = not self.screen_off, True
            self._end_key_press()
            self._send_keys(self.mods.release_all())  # comme « Masquer » : plus rien ne montrerait un Ctrl resté enfoncé
            self._pads_release()
            if lit:
                self._start_fade()

    def _start_fade(self) -> None:
        """La page est dessinée une seule fois, puis cette image s'assombrit : un doigt posé entre-temps la garde allumée."""
        try:
            page = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
            self.screen_off = False  # la page telle qu'on la voyait
            try:
                self._draw_page(cairo.Context(page))
            finally:
                self.screen_off = True
        except Exception as err:  # s'éteindre compte plus que le fondu
            self.logger.log(core.DebugCode.ERR_TOUCH_READ, f"fade: {type(err).__name__}: {err}")
            self._faded()
            return
        self._fade = (page, time.monotonic())
        GLib.timeout_add(FADE_MS, self._fade_step)

    def _fade_step(self) -> bool:
        if self._fade is None:
            return False
        going = time.monotonic() - self._fade[1] < FADE_S
        if not going:
            self._fade = None
            self._faded()
        self.drawing_area.queue_draw()
        return going

    def _faded(self) -> None:
        """L'écran vient de devenir noir."""
        self._aod, self._aod_at = None, 0.0
        self._watch_dash()
        self._tick_aod(time.monotonic())

    def update_mode_bounds(self) -> None:
        if self.mode == "split" or self.mode == "pads" and self._sheet:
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
        if self._map_awake():
            return False
        return not (self.mode == "kvm" and self.kvm.running and not self.kvm.info.get("connected"))

    def _on_stats_tick(self) -> bool:
        try:
            super()._on_stats_tick()
            self._watch_dash()
            self._update_veil()
            self._tick_aod(time.monotonic())
            self._ask_light(time.monotonic())
            self.own.notice(self._now_set(), time.monotonic())
        except Exception as err:  # une minuterie qui échoue une fois ne revient jamais : l'écran ne s'éteindrait plus
            self.logger.log(core.DebugCode.ERR_TOUCH_READ, f"clock error: {type(err).__name__}: {err}")
        return not self.touch_stop.is_set()

    def _ask_light(self, now: float) -> None:
        """Tant que Steam n'a pas dit sa luminosité (le module Decky démarre parfois après), on la lui redemande."""
        light = self.stats.steam
        if light and light.level is None and not self.screen_off and now - self._light_asked >= 10.0:
            self._light_asked = now
            light.hello()

    def _watch_dash(self) -> None:
        """Les mesures du tableau de bord ne tournent que lorsqu'il est à l'écran."""
        parts = measures.parts(self._info_keys() or ())  # pour les cases « Infos » à l'écran
        spaced = self._aod_parts()  # et pour l'écran toujours allumé, de loin en loin
        if parts:
            self.dash.set_active(True, parts)
        elif spaced:
            self.dash.set_active(True, spaced, page_aod.EVERY_S)
        else:
            self.dash.set_active(self.mode == "dash" and not self.screen_off and not self.ui_hidden)
        self.game.show(self.mode == "game" and not self.screen_off and not self.ui_hidden)
        self._watch_map()
        self._watch_tiles()
        if not self._pads_on():
            self._pads_release()
        self._watch_tune()

    def set_mode(self, mode: str, restart_hint: bool = True) -> None:
        if mode in core.MODES and mode != self.mode:
            self._map_leave()
            self._pads_leave()
        super().set_mode(mode, restart_hint)
        self._watch_map()
        self._watch_tiles()

    # -- réglages propres à un jeu ----------------------------------------------------------------------
    def _now_set(self) -> dict:
        """Ce qui peut être différent d'un jeu à l'autre, tel que c'est maintenant."""
        shown = {"dash", "game", "trackpad", "keyboard", "split", "quick", "map", "pads"}
        return {"power": (self.game.data["power"] or {}).get("profile"), "fan": self.tune.fan, "custom": self.tune.profile,
                "lights": json.loads(json.dumps(self.lights)), "page": self.mode if self.mode in shown else None}

    def _put(self, wanted: dict) -> None:
        now, tune = self._now_set(), self.tune
        fan, custom = wanted.get("fan"), wanted.get("custom")
        fan = fan if isinstance(fan, int) and fan < len(tune.curves) else None
        custom = custom if isinstance(custom, int) and custom < len(tune.profiles) else None
        if (fan, custom) != (tune.fan, tune.profile):
            tune.fan, tune.profile = fan, custom
            self._send_tune()
        if custom is None and wanted.get("power") in game_info.PROFILES and wanted["power"] != now["power"]:
            self.game.set_profile(wanted["power"])
        if isinstance(wanted.get("lights"), dict) and rgb.clean(wanted["lights"]) != rgb.clean(self.lights):
            self.lights = rgb.clean(wanted["lights"])
            self._save_lights()
        if wanted.get("page") and self.mode != "ps":
            self.set_mode(wanted["page"], restart_hint=False)

    def _game_changed(self, appid: str | None) -> bool:
        known = self.own.active
        if appid != self._pads_game:  # ses cases disparaissent de l'écran : rien ne doit rester enfoncé derrière elles
            self._pads_game = appid
            self._pads_release()
        wanted = self.own.switch(appid, self._now_set(), time.monotonic())
        if wanted is not None:
            self._put(wanted)
            self.say(i18n.tf("Réglages de {} repris", self.game.data["name"] or "") if self.own.active else "Réglages habituels remis")
        elif known != appid:
            self._kvm_changed()
        return False

    def _flip_own(self) -> None:
        appid = self.game.data["appid"]
        if not appid:
            return
        if appid not in self.own.games:
            self.own.keep(appid, self._now_set())
            self.say("Ce que tu règles pendant ce jeu est retenu pour lui", 5.0)
        elif self._sure("own", "Touche encore pour oublier les réglages de ce jeu"):
            wanted = self.own.forget(appid, time.monotonic())
            if wanted is not None:
                self._put(dict(wanted, page=None))

    def _sure(self, what: str, question: str) -> bool:
        """Vrai au second toucher ; le premier pose la question."""
        if self._confirm[0] == what and time.monotonic() <= self._confirm[1]:
            self._confirm = ("", 0.0)
            return True
        self._confirm = (what, time.monotonic() + 3.0)
        self.say(question)
        return False

    def _game_over(self, report: dict) -> bool:
        self.past = history.by_game(history.add(HISTORY_PATH, report))
        self.drawing_area.queue_draw()
        return False

    def _watch_tune(self) -> None:
        """Ce que le module Decky a répondu à la dernière demande."""
        if not self.tune.waiting:
            return
        result = self.tune.answer()
        if result:
            if not result.get("ok"):
                self.say(i18n.tf("Refusé : {}", i18n.tr(str(result.get("error", "?")))), 6.0)
            self.game.poke()
        elif time.monotonic() - self._tune_asked > (8 if self.tune.pending() else 240):  # prise en main : certaines durent
            self.tune.waiting.clear()
            self.say("Le module Decky ne répond pas : redémarre la console", 6.0)

    def cleanup(self) -> None:
        """Chaque étape est protégée : une erreur ne doit pas laisser un bouton tenu ou une capture oubliée."""
        def step(name: str, action) -> None:
            try:
                action()
            except Exception as err:
                self.logger.log(core.DebugCode.ERR_SERVICE_STOP, f"cleanup step '{name}' failed: {type(err).__name__}: {err}")

        step("receiver", self.receiver.stop)
        if self._lights_due:
            step("lights", self._save_lights_now)
        step("tiles", self._pads_release)
        with self._captures:
            for live in self._tile_mirrors.values():
                step("tile capture", live.stop)
            step("map capture", self.mirror.stop)
        step("dashboard", lambda: self.dash.set_active(False))
        step("game watch", self.game.stop)
        if self.finger_drag:
            step("finger", self.finger_drag.finger.close)
        step("remote control", lambda: self.kvm.stop(forget=False))
        super().cleanup()

    # -- actions ----------------------------------------------------------------------------------------
    def combo(self, codes) -> None:
        for c in codes[:-1]:
            self.bridge.key(c, True)
        self.bridge.tap_key(codes[-1])
        for c in reversed(codes[:-1]):
            self.bridge.key(c, False)

    def steam_menu(self, which: str) -> None:
        """Ouvre le menu Steam ou le menu rapide sans rien envoyer au jeu : le module Decky le demande à Steam. À défaut, les
        boutons de la manette, et en dernier les raccourcis clavier, que le jeu reçoit aussi."""
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
                s.setblocking(False)
                s.sendto(which.encode(), MENU_SOCKET)
            return
        except OSError:
            pass
        if self.gamepad.ready():
            button = "Guide" if which == "steam" else "QuickAccess"
            self.gamepad.button(button, True)
            GLib.timeout_add(80, lambda: self.gamepad.button(button, False) and False)
            return
        self.combo((CTRL, K1) if which == "steam" else (CTRL, K2))

    def shortcut(self, name: str) -> None:
        if name in ("Menu Steam", "Menu rapide"):
            self.steam_menu("steam" if name == "Menu Steam" else "quick")
            return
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

    def _flip_sync(self) -> None:
        on = self.stats.request_bottom_sync(not self.stats.get_stats().get("bot_sync"))
        self.say("Le bas suit la luminosité du haut" if on else "Le bas garde sa propre luminosité")

    def _unsynced(self) -> bool:
        self.say("Synchronisation coupée : le bas garde ton réglage", 4.0)
        self._redraw_if_on()
        return False

    # -- widgets ----------------------------------------------------------------------------------------
    def _open_tab(self, group: str) -> None:
        mode = self.prefs["input_page"] if group == "input" else group
        self.set_mode(mode, restart_hint=False)

    def _open_input(self, mode: str) -> None:
        self.pref("input_page", mode)
        self.set_mode(mode, restart_hint=False)

    def _open_game(self, page: str) -> None:
        self.pref("game_page", page)
        self.game.poke()

    def _header_widgets(self) -> list[Widget]:
        """Les sous-pages de l'onglet, en haut."""
        if self.mode in GROUPS["input"]:
            pages, go, on = INPUT_PAGES, self._open_input, lambda k: self.mode == k
        elif self.mode in GROUPS["quick"]:
            pages, go, on = QUICK_PAGES, lambda k: self.set_mode(k, restart_hint=False), lambda k: self.mode == k
        elif self.mode == "game":
            pages, go, on = GAME_PAGES, self._open_game, lambda k: self.prefs["game_page"] == k
        else:
            return []
        step = 476.0 / len(pages)
        return [Widget("sub_" + key, 476 + i * step, 12, step - 8, 60, "segment", label,
                       lambda key=key: go(key), lambda key=key: on(key)) for i, (key, label) in enumerate(pages)]

    def widgets(self) -> list[Widget]:
        if self.ui_hidden:
            return [Widget("show", *core.OPEN_BUTTON, "button", "Afficher", lambda: self.set_ui_hidden(False))]
        out = [Widget("stay", 958, 12, 84, 60, "toggle", "", self._flip_stay, lambda: self.prefs["stay_on"], "awake"),
               Widget("off", 1050, 12, 84, 60, "button", "", self.blank_now, icon="power"),
               Widget("hide", 1142, 12, 84, 60, "button", "", lambda: self.set_ui_hidden(True), icon="hide")]
        if self.mode == "ps":
            return out + [Widget("leave_ps", 768, 12, 176, 60, "button", "Quitter PS", lambda: self.set_mode("trackpad"))]
        tw = (W - M * (len(TABS) + 1)) / len(TABS)
        for i, (group, label, pic) in enumerate(TABS):
            out.append(Widget("tab_" + group, M + i * (tw + M), NAV_Y + 8, tw, 96, "tab", label,
                              lambda g=group: self._open_tab(g),
                              lambda g=group: self.mode in GROUPS.get(g, (g,)), pic))
        out += self._header_widgets()
        if self.mode == "trackpad":
            cw = (W - M * 6) / 5
            out += [Widget(f"chip{i}_" + n, M + i * (cw + M), 94, cw, 72, "button", n, lambda n=n: self.shortcut(n))
                    for i, n in enumerate(self._chips())]
            half = (W - M * 3) / 2
            out += [Widget("left", M, 858, half, 100, "hold", "Clic gauche", "left"),
                    Widget("right", M * 2 + half, 858, half, 100, "hold", "Clic droit", "right")]
        elif self.mode == "quick":
            qw, qh = (W - M * 5) / 4, 116.0
            out += [Widget("q_" + n, M + (i % 4) * (qw + M), 96 + (i // 4) * (qh + M), qw, qh, "key", n,
                           lambda n=n: self.shortcut(n), icon=ICONS[n]) for i, (n, _) in enumerate(QUICK)]
            synced = self.stats.get_stats().get("bot_sync")  # le réglage d'Armada ; None en mode bureau
            for i, (which, label, key, pic) in enumerate((("vol", "Volume", "vol_pct", "volume"),
                                                          ("top", "Luminosité haut", "top_bright_pct", "top"),
                                                          ("bot", "Luminosité bas", "bot_bright_pct", "bottom"))):
                short = which == "vol" or which == "bot" and synced is not None
                out.append(Widget("sl_" + which, M, 620 + i * 116, 1030 if short else W - 2 * M, 104, "slider", label,
                                  lambda f, which=which: self.set_level(which, f),
                                  lambda key=key: self.stats.get_stats().get(key, 0) / 100, pic))
            out.append(Widget("mute", 1058, 620, 168, 104, "toggle", "Muet", self.stats.toggle_mute,
                              lambda: bool(self.stats.get_stats().get("vol_muted"))))
            if synced is not None:
                out.append(Widget("sync", 1058, 852, 168, 104, "toggle", "Synchroniser", self._flip_sync,
                                  lambda: bool(self.stats.get_stats().get("bot_sync"))))
        elif self.mode == "game":
            out += self._game_widgets()
        elif self.mode == "settings":
            out += self._settings_widgets()
        elif self.mode == "kvm":
            running = self.kvm.running
            out.append(Widget("kvm_toggle", 320, 830, 600, 118, "danger" if running else "primary",
                              "Désactiver" if running else "Activer le contrôle à distance", self._toggle_kvm,
                              icon="power"))
        elif self.mode == "map":
            if self._map_full:
                return []
            out += self._map_widgets()
        elif self.mode == "pads":
            out += self._pads_widgets()
        elif self.mode == "dash":
            out.append(Widget("dash_kvm", 832, 708, 394, 246, "area", "", lambda: self.set_mode("kvm", restart_hint=False)))
        return out

    @staticmethod
    def _row(prefix: str, x: float, y: float, w: float, h: float, items, gap: float = M) -> list[Widget]:
        """Une rangée de segments : items = [(clé, texte, action, actif)]."""
        step = (w + gap) / max(1, len(items))
        return [Widget(f"{prefix}_{key}", x + i * step, y, step - gap, h, "segment", label, act, on)
                for i, (key, label, act, on) in enumerate(items)]

    def _custom_on(self) -> bool:
        power = self.game.data["power"] or {}
        return self.tune.profile is not None and power.get("profile") == tuning.CUSTOM_SLOT

    def _send_tune(self) -> None:
        self.tune.send()
        self._tune_asked = time.monotonic()

    def _pick_mode(self, name: str) -> None:
        if self.tune.profile is not None:
            self.tune.profile = None
            self._send_tune()
        self.game.set_profile(name)

    def _pick_profile(self, index: int) -> None:
        self.tune.profile = index
        self._send_tune()

    def _new_profile(self) -> None:
        index = self.tune.add_profile()
        if index is not None:
            self._pick_profile(index)

    def _edit_profile(self, key: str, value) -> None:
        self.tune.profiles[self.tune.profile][key] = value
        self._send_tune()

    def _drop_profile(self) -> None:
        index = self.tune.profile
        self.tune.remove_profile(index)
        self.own.removed("custom", index)
        self._tune_asked = time.monotonic()

    def _pick_curve(self, index) -> None:
        self.tune.fan = index
        self._send_tune()

    def _new_curve(self) -> None:
        index = self.tune.add_curve()
        if index is not None:
            self._pick_curve(index)

    def _drop_curve(self) -> None:
        index = self.tune.fan
        self.tune.remove_curve(index)
        self.own.removed("fan", index)
        self._tune_asked = time.monotonic()

    def _draw_point(self, index: int, fraction: float) -> None:
        if self.tune.fan is None:
            return
        draft = list(self._draft or self.tune.curves[self.tune.fan])
        draft[index] = min(100, max(0, round(fraction * 20) * 5))  # chaque point est libre
        self._draft = tuning.check_curve(draft)

    def _commit_curve(self) -> None:
        draft, self._draft = self._draft, None
        if draft is not None and self.tune.fan is not None:
            self.tune.curves[self.tune.fan] = draft
            self._send_tune()
            if tuning.below_recommended(draft):
                self.say("Attention : sous la vitesse conseillée", 3.0)

    def _charge(self, action: str, sleep: bool = False) -> None:
        self.tune.send_charge(action, self._charge_target(), sleep)
        self._tune_asked = time.monotonic()
        self.say("Demande envoyée…", 2.0)

    def _game_widgets(self) -> list[Widget]:
        page = self.prefs["game_page"]
        return {"profiles": self._profile_widgets, "fan": self._fan_widgets, "lsfg": self._lsfg_widgets,
                "history": lambda: [], "charge": self._charge_widgets}.get(page, self._profile_widgets)()

    def _profile_widgets(self) -> list[Widget]:
        data, tune, inner = self.game.data, self.tune, W - 2 * M - 44
        out = [Widget("alerts", W - M - 312, 722, 290, 56, "switch", "Alertes", self._flip_alerts,
                      lambda: self.prefs["alerts"])]
        if data["appid"]:
            out.append(Widget("own", M + 22 + inner - 560, 257, 560, 46, "switch", "Réglages propres à ce jeu", self._flip_own,
                              lambda: self.game.data["appid"] in self.own.games))
        if not data["power"]:
            return out
        out += self._row("p", M + 22, 146, inner, 80, [
            (name, game_info.PROFILE_NAMES[name], lambda name=name: self._pick_mode(name),
             lambda name=name: not self._custom_on() and (self.game.data["power"] or {}).get("profile") == name)
            for name in game_info.PROFILES])
        chips = [(str(i), i18n.tf("Perso {}", i + 1), lambda i=i: self._pick_profile(i),
                  lambda i=i: self.tune.profile == i and self._custom_on()) for i in range(len(tune.profiles))]
        if len(tune.profiles) < tuning.MAX_PROFILES:
            chips.append(("new", "+ Nouveau", self._new_profile, lambda: False))
        chip = (inner - 4 * M) / 5
        out += self._row("u", M + 22, 308, len(chips) * (chip + M) - M, 66, chips)
        if tune.profile is None:
            return out
        now, left, width = tune.profiles[tune.profile], M + 220, W - 2 * M - 242
        out += self._row("cpu", left, 396, width, 66, [
            (k, tuning.CPU_NAMES[k].replace("Bridé ", "").capitalize(), lambda k=k: self._edit_profile("cpu", k),
             lambda k=k: now["cpu"] == k) for k in tuning.CPU_LEVELS], 10)
        out += self._row("gpu", left, 476, width, 66, [
            (str(k), f"{k} %", lambda k=k: self._edit_profile("gpu", k), lambda k=k: now["gpu"] == k)
            for k in tuning.GPU_STEPS], 10)
        curves = [("auto", "Du mode", lambda: self._edit_profile("curve", None), lambda: now.get("curve") is None)]
        curves += [(str(i), i18n.tf("Courbe {}", i + 1), lambda i=i: self._edit_profile("curve", i),
                    lambda i=i: now.get("curve") == i) for i in range(len(tune.curves))]
        out += self._row("cv", left, 556, width, 66, curves, 10)
        out.append(Widget("drop_profile", W - M - 312, 636, 290, 54, "danger", "Supprimer ce profil", self._drop_profile))
        return out

    def _fan_widgets(self) -> list[Widget]:
        tune = self.tune
        items = [("auto", "Selon le mode", lambda: self._pick_curve(None), lambda: self.tune.fan is None)]
        items += [(str(i), i18n.tf("Courbe {}", i + 1), lambda i=i: self._pick_curve(i), lambda i=i: self.tune.fan == i)
                  for i in range(len(tune.curves))]
        if len(tune.curves) < tuning.MAX_CURVES:
            items.append(("new", "+ Nouvelle", self._new_curve, lambda: False))
        out = self._row("f", M + 22, 146, W - 2 * M - 44, 72, items)
        if tune.fan is not None:
            column = FAN_W / len(tuning.TEMPS)
            out += [Widget(f"point{i}", FAN_X + i * column, FAN_Y - 30, column, FAN_H + 60, "vslider", "",
                           lambda f, i=i: self._draw_point(i, (f * (FAN_H + 60) - 30) / FAN_H))
                    for i in range(len(tuning.TEMPS))]
            out.append(Widget("drop_curve", W - M - 312, 890, 290, 56, "danger", "Supprimer la courbe", self._drop_curve))
        return out

    def _lsfg_widgets(self) -> list[Widget]:
        data, out = self.game.data, []
        if not data["lsfg_installed"]:
            if not self.game.installing:
                out.append(Widget("engine", 320, 760, 600, 100, "primary", "Installer le moteur", self.game.install_lsfg))
            return out
        selected = self.game.selected
        remove = Widget("drop_engine", W - M - 312, 888, 290, 56, "danger", "Retirer le moteur", self._remove_engine)
        if data["lossless"] != "ok" or not selected:
            return out + [remove]
        if not data["lsfg"]:
            if selected not in data["profiles"]:
                out.append(Widget("create", 320, 740, 600, 100, "primary", "Activer pour ce jeu", self.game.create_lsfg))
            return out + [remove]
        choose = lambda key, value: (value, lambda: self.game.set_lsfg(key, value),
                                     lambda: (self.game.data["lsfg"] or {}).get(key) == value)
        out += self._row("x", M + 22, 670, W - 2 * M - 44, 70, [
            (str(n), "Désactivé" if n == 1 else f"× {n}", *choose("multiplier", n)[1:]) for n in framegen.MULTIPLIERS])
        out.append(Widget("flow", M + 22, 752, 746, 104, "slider", "Qualité du flux", self._set_flow, self._flow_fraction))
        if data["lsfg"]["model"] != framegen.NO_LIGHT_MODE:
            out.append(Widget("perf", M + 22 + 746 + M, 752, W - 2 * M - 44 - 746 - M, 104, "toggle", "Mode léger",
                              lambda: self.game.set_lsfg("performance_mode", not (self.game.data["lsfg"] or {}).get("performance_mode")),
                              lambda: bool((self.game.data["lsfg"] or {}).get("performance_mode"))))
        out += self._row("m", M + 22, 876, 420, 62, [
            (model, "LSFG " + model[5:].removesuffix(".0"), *choose("model", model)[1:]) for model in framegen.MODELS])
        out.append(Widget("drop_lsfg", W - M - 312, 879, 290, 56, "danger", "Désactiver ce jeu", self.game.delete_lsfg))
        return out

    # -- la liste des jeux qu'on fait glisser -----------------------------------------------------------
    def _redraw(self) -> bool:
        self.drawing_area.queue_draw()
        return False

    def _shelf_on(self) -> bool:
        if self.mode != "game" or self.ui_hidden:
            return False
        return self.prefs["game_page"] == "history" or self.prefs["game_page"] == "lsfg" and bool(self.game.data["lsfg_installed"])

    def _shelf_items(self) -> tuple[list, str | None]:
        """Les jeux montrés, et celui qui est choisi."""
        if self.prefs["game_page"] == "history":
            games = [(appid, g["name"]) for appid, g in self.past.items()]
            return games, self._past_pick if self._past_pick in self.past else next(iter(self.past), None)
        return self.game.data["games"], self.game.selected

    def _sync_shelf(self) -> list:
        """Suit la liste des jeux et le jeu choisi, sans jamais bouger sous le doigt."""
        (games, chosen), s = self._shelf_items(), self.shelf
        s.setup(self.prefs["game_view"], len(games))
        seen = ((s.view, self.prefs["game_page"]), tuple(g[0] for g in games), chosen)
        if seen != self._shelf_seen and not s.finger:
            smooth = self._shelf_seen[:2] == seen[:2]
            self._shelf_seen = seen
            index = next((i for i, g in enumerate(games) if g[0] == chosen), None)
            if index is not None:
                s.reveal(index, smooth)
                if smooth:
                    self._run_shelf()
        return games

    def _run_shelf(self) -> None:
        if self._shelf_clock is None:
            self._shelf_clock = time.monotonic()
            GLib.timeout_add(16, self._shelf_step)

    def _shelf_step(self) -> bool:
        now, before = time.monotonic(), self._shelf_clock or time.monotonic()
        self._shelf_clock = now
        moving = self.shelf.step(min(0.05, now - before))
        if not moving:
            self._shelf_clock = None
            if self.shelf.view == "carousel" and not self.shelf.finger:
                self._pick_game(self.shelf.middle)  # au carrousel, le jeu du milieu est le jeu choisi
        self.drawing_area.queue_draw()
        return moving

    def _pick_game(self, index: int) -> None:
        games, chosen = self._shelf_items()
        if 0 <= index < len(games) and games[index][0] != chosen:
            if self.prefs["game_page"] == "history":
                self._past_pick = games[index][0]
            else:
                self.game.pick(games[index][0])

    def _shelf_touch(self, x: float, y: float, tid: int, now: float) -> None:
        self.last_event_time = time.time()
        if self._shelf_tid in self._touch_owner:  # un seul doigt fait glisser
            self._touch_owner[tid] = "none"
            return
        self._touch_owner[tid] = "shelf"
        self._shelf_tid = tid
        self._sync_shelf()
        self.shelf.down(x, y, now)
        index = None if self.shelf.finger[3] else self.shelf.at(x, y)
        self._shelf_down = -1 if index is None else index
        self._shelf_at = (x, y)
        GLib.idle_add(self.drawing_area.queue_draw)

    def _shelf_move(self, x: float, y: float, now: float) -> None:
        self.last_event_time = time.time()
        middle = self.shelf.middle
        self.shelf.move(x, y, now)
        if self.shelf.finger and self.shelf.finger[3]:
            self._shelf_down = -1
        if self.shelf.view == "carousel" and self.shelf.middle != middle:
            self._haptic()
        GLib.idle_add(self.drawing_area.queue_draw)

    def _shelf_up(self, tid: int, now: float) -> None:
        self._touch_owner.pop(tid, None)
        self._shelf_tid, self._shelf_down = None, -1
        if self.shelf.up(now):
            index = self.shelf.at(*self._shelf_at)
            if index is not None:
                self._haptic()
                self._pick_game(index)
                self.shelf.reveal(index, True)
        GLib.idle_add(self._run_shelf)
        GLib.idle_add(self.drawing_area.queue_draw)

    def _draw_shelf(self, cr) -> None:
        games, s = self._sync_shelf(), self.shelf
        if not games:
            return
        cr.save()
        cr.rectangle(s.x - 6, s.y - 4, s.w + 12, s.h + 8)
        cr.clip()
        chosen = self._shelf_items()[1]
        order = s.seen()
        if s.view == "carousel":
            order.sort(key=lambda i: -abs(i - s.offset / s.pitch))  # celui du milieu par-dessus
        for i in order:
            (self._draw_game_row if s.view == "list" else self._draw_game_tile)(cr, i, *games[i], *s.place(i), games[i][0] == chosen)
        cr.restore()
        if s.view == "carousel":
            text(cr, games[s.middle][1], s.x + s.w / 2, s.y + 326, 34, TXT, max_w=s.w - 80)
        if s.limit > 0:  # où l'on est
            along = s.h if s.upright else s.w
            part = max(60.0, along * along / (along + s.limit))
            at = (along - part) * min(1.0, max(0.0, s.offset / s.limit))
            rrect(cr, *((s.x + s.w - 6, s.y + at, 6, part) if s.upright else (s.x + at, s.y + s.h - 6, part, 6)), 3)
            cr.set_source_rgb(*SUB)
            cr.fill()

    def _draw_art(self, cr, appid: str, name: str, x: float, y: float, size: float, radius: float, kept: int) -> None:
        image = self.art.get(appid, kept)
        rrect(cr, x, y, size, size, radius)
        if image:
            cr.save()
            cr.clip()
            cr.translate(x, y)
            cr.scale(size / kept, size / kept)
            cr.set_source_surface(image, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_BILINEAR)
            cr.paint()
            cr.restore()
        else:
            cr.set_source_rgb(*game_art.color(appid))
            cr.fill()
            text(cr, game_art.initials(name), x + size / 2, y + size / 2, size * 0.38, TXT)

    def _factor(self, appid: str) -> tuple[str, tuple]:
        if self.prefs["game_page"] == "history":
            return history.length(self.past[appid]["seconds"]) if appid in self.past else "", self.accent
        factor = self.game.data["profiles"].get(appid)
        return ("" if factor is None else "Désactivé" if factor == 1 else f"× {factor}",
                self.accent if factor and factor > 1 else SUB)

    def _draw_game_row(self, cr, i, appid, name, x, y, w, h, on) -> None:
        rrect(cr, x, y, w, h, 14)
        cr.set_source_rgb(*(CARD_HI if on or i == self._shelf_down else FIELD))
        cr.fill()
        if on:
            rrect(cr, x, y + 12, 8, h - 24, 4)
            cr.set_source_rgb(*self.accent)
            cr.fill()
        self._draw_art(cr, appid, name, x + 20, y + 8, h - 16, 10, 56)
        text(cr, name, x + h + 22, y + h / 2, 26, TXT, "l", max_w=w - h - 200)
        shown, ink = self._factor(appid)
        text(cr, shown or "—", x + w - 24, y + h / 2, 26, ink, "r")

    def _draw_game_tile(self, cr, i, appid, name, x, y, w, h, on) -> None:
        radius = 26 if self.shelf.lines < 3 else 18
        if i == self._shelf_down:
            x, y, w, h = x + 5, y + 5, w - 10, h - 10
        self._draw_art(cr, appid, name, x, y, w, radius, 270 if self.shelf.lines == 1 else 192 if self.shelf.lines == 2 else 124)
        shown, ink = self._factor(appid)
        if shown:  # le réglage du jeu, dans un coin
            big = 24 if self.shelf.lines < 3 else 19
            shown = "×1" if shown == "Désactivé" else shown.replace("× ", "×")
            wide = big * (1.0 + 0.62 * max(2, len(shown)))
            rrect(cr, x + w - wide - 6, y + 6, wide, big * 1.5, big * 0.75)
            cr.set_source_rgba(0, 0, 0, 0.72)
            cr.fill()
            text(cr, shown, x + w - wide / 2 - 6, y + 6 + big * 0.75, big, ink, max_w=wide - 10)
        if on:
            rrect(cr, x + 2, y + 2, w - 4, h - 4, radius)
            cr.set_source_rgb(*self.accent)
            cr.set_line_width(5)
            cr.stroke()

    def _remove_engine(self) -> None:
        if not self._sure("engine", "Touche encore pour retirer le moteur"):
            return
        self.game.remove_lsfg()

    def _charge_state(self) -> str:
        """absent, testing, untested, on ou off."""
        status = self.game.data["gleipnir"]
        if not status:
            return "absent"
        if charge.verdict() == "running":
            return "testing"
        if not status.get("service_active"):
            return "off"
        return "on" if status.get("verified") else "untested"

    def _charge_target(self) -> int:
        if self._target is not None:
            return self._target
        value = (self.game.data["gleipnir"] or {}).get("target", self.prefs["charge_target"])
        return value if isinstance(value, int) and tuning.TARGET_MIN <= value <= tuning.TARGET_MAX else 80

    def _set_target(self, fraction: float) -> None:
        self._target = round(tuning.TARGET_MIN + fraction * (tuning.TARGET_MAX - tuning.TARGET_MIN))

    def _commit_target(self) -> None:
        value, self._target = self._target, None
        if value is None:
            return
        self.pref("charge_target", value)
        if self.game.data["gleipnir"]:
            self.game.data["gleipnir"]["target"] = value
            self._charge("target")

    def _sleep_charges(self) -> bool:
        return (self.game.data["gleipnir"] or {}).get("sleep_floor", 0) > 100

    def _flip_sleep(self) -> None:
        wanted = not self._sleep_charges()
        self.game.data["gleipnir"]["sleep_floor"] = 101 if wanted else 0
        self._charge("sleep", wanted)

    def _charge_widgets(self) -> list[Widget]:
        state = self._charge_state()
        if state == "testing":
            return []
        span = tuning.TARGET_MAX - tuning.TARGET_MIN
        out = [Widget("target", M + 22, 500, W - 2 * M - 44, 104, "slider", "Arrêter la charge à", self._set_target,
                      lambda: (self._charge_target() - tuning.TARGET_MIN) / span)]
        action, label = {"absent": ("install", "Installer la limite"), "untested": ("test", "Lancer le test (5 min)"),
                         "off": ("enable", "Activer la limite"), "on": ("disable", "Désactiver la limite")}[state]
        out.append(Widget("charge_" + action, 320, 630, 600, 100, "danger" if action == "disable" else "primary", label,
                          lambda: self._charge(action)))
        if state == "untested":
            out.append(Widget("charge_off", 470, 746, 300, 60, "button", "Désactiver", lambda: self._charge("disable")))
        if state != "absent":
            out.append(Widget("charge_sleep", M + 22, 822, W - 2 * M - 44, 60, "switch", "Recharger pendant la veille",
                              self._flip_sleep, self._sleep_charges))
        return out

    def _set_flow(self, f: float) -> None:
        span = framegen.FLOW_MAX - framegen.FLOW_MIN
        self._flow = round((framegen.FLOW_MIN + f * span) * 20) / 20  # par pas de 5 %

    def _flow_fraction(self) -> float:
        value = self._flow if self._flow is not None else (self.game.data["lsfg"] or {}).get("flow_scale", 1.0)
        return (value - framegen.FLOW_MIN) / (framegen.FLOW_MAX - framegen.FLOW_MIN)

    def _draw_game(self, cr) -> None:
        page = self.prefs["game_page"]
        {"fan": self._draw_fan, "lsfg": self._draw_lsfg, "history": self._draw_history, "charge": self._draw_charge}.get(page, self._draw_profiles)(cr)

    def _draw_profiles(self, cr) -> None:
        data, width, power = self.game.data, W - 2 * M, self.game.data["power"]
        card(cr, M, 92, width, 150, "MODE D'ARMADA")
        card(cr, M, 254, width, 446, "MES PROFILS")
        if not power:
            text(cr, "Le service d'énergie d'Armada ne répond pas", W / 2, 180, 26, SUB, bold=False)
        else:
            temp, pwm = power.get("temperature"), power.get("fan_pwm")
            if temp and pwm is not None:
                text(cr, i18n.tf("{} °C · ventilateur {} %", temp, pwm * 100 // 255), W - M - 22, 122, 22, SUB, "r", False)
        if self.tune.profile is None:
            lines = ("Un profil perso règle le processeur, la puce graphique et le ventilateur.",
                     "Touche « + Nouveau » pour en créer un.")
            for i, line in enumerate(lines):
                text(cr, line, W / 2, 470 + i * 46, 25, SUB, bold=False, max_w=width - 60)
        else:
            for label, y in (("Processeur bridé", 429), ("Puce graphique", 509), ("Ventilateur", 589)):
                text(cr, label, M + 22, y, 24, TXT, "l", max_w=190)

        card(cr, M, 712, width, 246, "DERNIÈRE PARTIE")
        report = data["report"]
        if not report:
            text(cr, "Le bilan s'affiche après une partie d'au moins une minute.", W / 2, 866, 24, SUB, bold=False)
            return
        minutes = report["seconds"] // 60
        text(cr, f"{report['name']} · {minutes // 60} h {minutes % 60:02d}", M + 22, 806, 25, TXT, "l", max_w=width - 44)
        shown = lambda key, unit="": "—" if report.get(key) is None else f"{report[key]}{unit}"
        cells = (("FPS moyen", shown("fps_avg")), ("FPS bas", shown("fps_low")),
                 ("Processeur max", shown("cpu_max", " °C")), ("Puce max", shown("gpu_max", " °C")),
                 ("Batterie", shown("battery_used", " %")), ("Puissance", shown("watts_avg", " W")))
        step = (width - 44) / len(cells)
        for i, (label, value) in enumerate(cells):
            cx = M + 22 + step * (i + 0.5)
            text(cr, value, cx, 872, 36, TXT, max_w=step - 8)
            text(cr, label, cx, 918, 20, SUB, bold=False, max_w=step - 8)

    def _draw_fan(self, cr) -> None:
        data, tune, power = self.game.data, self.tune, self.game.data["power"] or {}
        card(cr, M, 92, W - 2 * M, 866, "VENTILATEUR")
        left, top, width, height = FAN_X, FAN_Y, FAN_W, FAN_H
        for pct in (0, 25, 50, 75, 100):
            line = top + height - height * pct / 100
            cr.rectangle(left, line, width, 1)
            cr.set_source_rgb(*LINE)
            cr.fill()
            text(cr, f"{pct} %", left - 14, line, 19, SUB, "r", False)
        column = width / len(tuning.TEMPS)
        for i, temp in enumerate(tuning.TEMPS):
            text(cr, f"{temp} °C", left + column * (i + 0.5), top + height + 34, 22, SUB, bold=False)
        where = lambda i, pct: (left + column * (i + 0.5), top + height - height * pct / 100)
        if tune.fan is not None:
            values = self._draft or tune.curves[tune.fan]
        else:  # la courbe du mode d'Armada en cours, en lecture seule
            curve = data["curves"].get(power.get("profile"), {}).get("curve") or []
            values = []
            for temp in tuning.TEMPS:
                below = [p for t, p in curve if t <= temp]
                values.append(round((below[-1] if below else curve[0][1]) * 100 / 255) if curve else 0)
        for i, value in enumerate(values):
            (cr.move_to if i == 0 else cr.line_to)(*where(i, value))
        cr.set_source_rgb(*self.accent)
        cr.set_line_width(4)
        cr.stroke()
        if tune.fan is not None:
            for i, value in enumerate(values):
                x, y = where(i, value)
                cr.new_sub_path()
                cr.arc(x, y, 20, 0, math.tau)
                low = value < tuning.RECOMMENDED[i]
                cr.set_source_rgb(*(RED if low else self.accent))
                cr.fill()
                text(cr, f"{value} %", x, y - 42, 24, RED if low else TXT)
        temp, pwm = power.get("temperature"), power.get("fan_pwm")
        now = i18n.tf("Maintenant : {} % à {} °C", pwm * 100 // 255, temp) if temp and pwm is not None else ""
        text(cr, now, M + 22, 250, 23, AMBER, "l", False)
        hint = ("Fais glisser les points, sans limite." if tune.fan is not None
                else "Choisis une courbe, ou crées-en une, pour la dessiner.")
        low = tuning.below_recommended(values) if tune.fan is not None else []
        if low:
            hint = i18n.tf("Alerte : sous le conseil à {} °C. La console peut surchauffer.", ", ".join(map(str, low)))
        text(cr, hint, M + 22, 840, 23, RED if low else SUB, "l", False, max_w=W - 2 * M - 44)
        chosen = tune.profiles[tune.profile] if self._custom_on() else None
        if chosen and chosen.get("curve") is not None:
            text(cr, i18n.tf("Le profil Perso {} impose sa propre courbe.", tune.profile + 1), M + 22, 918, 23, AMBER, "l", False, max_w=850)

    def _lsfg_note(self, selected: str) -> tuple[str, tuple]:
        data = self.game.data
        if (data["lsfg"] or {}).get("pending") and selected == data["appid"]:
            if "multiplier" in data["lsfg"]["pending"]:
                return "Réactivée au prochain lancement : en pleine partie, le jeu se figerait.", AMBER
            return "Modèle et mode léger : pris au prochain lancement du jeu.", AMBER
        if selected == data["appid"]:
            if data["loaded"]:
                return "Moteur chargé dans le jeu : les changements s'appliquent en direct.", GREEN
            if data.get("bypassed"):
                return "Parti sans OmniThor : redémarre la console. Si ça continue, vide ses options de lancement.", AMBER
            if data["launched"]:
                return "Réglages transmis, mais le jeu n'a pas chargé le moteur.", AMBER
            return "Ferme puis relance le jeu pour activer le moteur.", AMBER
        if data["launched"]:
            return "Au dernier lancement, le jeu a bien reçu ces réglages.", SUB
        return "Les réglages seront pris au prochain lancement du jeu.", SUB

    def _draw_history(self, cr) -> None:
        width = W - 2 * M
        card(cr, M, 92, width, 446, "PARTIES")
        card(cr, M, 550, width, 408)
        games, chosen = self._shelf_items()
        if not chosen:
            text(cr, "Chaque partie d'au moins une minute s'ajoute ici.", W / 2, 300, 28, SUB, bold=False)
            text(cr, "Temps de jeu, images par seconde, chaleur et batterie, jeu par jeu.", W / 2, 750, 26, SUB, bold=False, max_w=width - 60)
            return
        self._draw_shelf(cr)
        g = self.past[chosen]
        text(cr, g["name"], M + 22, 586, 30, self.accent, "l", max_w=width - 460)
        day = time.strftime("%d/%m/%Y", time.localtime(g["ended"]))
        text(cr, i18n.tf("Dernière partie le {}", day), W - M - 22, 586, 23, SUB, "r", False)
        shown = lambda key, unit="": "—" if g.get(key) is None else f"{g[key]}{unit}"
        cells = (("Temps de jeu", history.length(g["seconds"])), ("Parties", str(g["count"])), ("FPS moyen", shown("fps_avg")),
                 ("Processeur max", shown("cpu_max", " °C")), ("Puce max", shown("gpu_max", " °C")), ("Batterie par heure", shown("battery_hour", " %")))
        step = (width - 44) / len(cells)
        for i, (label, value) in enumerate(cells):
            cx = M + 22 + step * (i + 0.5)
            text(cr, value, cx, 648, 34, TXT, max_w=step - 12)
            text(cr, label, cx, 690, 20, SUB, bold=False, max_w=step - 12)
        # une barre par partie, les plus récentes à droite
        played, base, high = g["sessions"], 926.0, 160.0
        most = max(s["seconds"] for s in played)
        slot = (width - 44) / 20
        text(cr, i18n.tf("Dernières parties, avec les FPS moyens · la plus longue : {}", history.length(most)), M + 22, 736, 20, SUB, "l", False)
        for i, s in enumerate(played):
            tall = max(6.0, high * s["seconds"] / most)
            x = W - M - 22 - (len(played) - i) * slot
            rrect(cr, x + 5, base - tall, slot - 10, tall, 8)
            cr.set_source_rgb(*self.accent)
            cr.fill()
            if s.get("fps_avg"):
                text(cr, str(s["fps_avg"]), x + slot / 2, base + 16, 16, SUB, bold=False, max_w=slot - 4)

    def _draw_lsfg(self, cr) -> None:
        data, width = self.game.data, W - 2 * M
        card(cr, M, 92, width, 446, "JEUX")
        card(cr, M, 550, width, 408)
        if not data["lsfg_installed"]:
            lines = ("La génération d'images ajoute des images entre celles du jeu.",
                     "Il faut posséder Lossless Scaling sur Steam.",
                     "OmniThor télécharge le moteur lsfg-vk 2.1 (0,4 Mo).")
            for i, line in enumerate(lines):
                text(cr, line, W / 2, 240 + i * 60, 26, SUB, bold=False, max_w=width - 60)
            text(cr, "Téléchargement…" if self.game.installing else "Moteur pas encore installé", W / 2, 690, 32, TXT)
            return
        selected = self.game.selected
        if not selected:
            text(cr, "Aucun jeu installé trouvé.", W / 2, 300, 28, SUB, bold=False)
        self._draw_shelf(cr)
        if data["lossless"] != "ok":
            text(cr, "Il manque un fichier de Lossless Scaling.", W / 2, 640, 30, AMBER, max_w=width - 44)
            lines = (("Installe Lossless Scaling depuis Steam, puis choisis sa version « lsfg-vk » :",
                      "Propriétés → Versions du jeu et bêtas → lsfg-vk.") if data["lossless"] == "missing" else
                     ("Dans Steam, ouvre les propriétés de Lossless Scaling :",
                      "Versions du jeu et bêtas → lsfg-vk, puis laisse Steam télécharger."))
            for i, line in enumerate(lines):
                text(cr, line, W / 2, 716 + i * 50, 25, TXT, bold=False, max_w=width - 44)
            return
        if not selected:
            return
        name = dict(data["games"]).get(selected) or data["name"] or selected
        text(cr, name, M + 22, 586, 30, self.accent, "l", max_w=width - 44)
        if data["lsfg"]:
            note, ink = self._lsfg_note(selected)
            text(cr, note, M + 22, 622, 23, ink, "l", False, max_w=width - 44)
            if data["lsfg"]["model"] == framegen.NO_LIGHT_MODE:
                text(cr, "LSFG 4 : pas de mode léger", M + 22 + 746 + M + (width - 44 - 746 - M) / 2, 804, 22, SUB,
                     bold=False, max_w=width - 44 - 746 - M)
            if data["log"]:
                text(cr, i18n.tf("Journal : {}", data["log"]), M + 22, 652, 18, SUB, "l", False, max_w=width - 44)
        elif selected not in data["profiles"]:
            text(cr, "Pas de génération d'images pour ce jeu.", W / 2, 680, 28, SUB, bold=False)

    def _draw_charge(self, cr) -> None:
        st, width = self.stats.get_stats(), W - 2 * M
        card(cr, M, 92, width, 866, "LIMITE DE CHARGE · GLEIPNIR")
        level, target = st.get("bat_cap", 0), self._charge_target()
        text(cr, f"{level} %", W / 2, 210, 104, TXT)
        bar(cr, 220, 290, W - 440, 26, level / 100, RED if level <= 20 else GREEN)
        if target < 100:
            cr.rectangle(220 + (W - 440) * target / 100 - 2, 280, 4, 46)
            cr.set_source_rgb(*TXT)
            cr.fill()
        state, status = self._charge_state(), self.game.data["gleipnir"] or {}
        on = (i18n.tr("Active : aucune limite (100 %)") if target >= 100
              else i18n.tf("Active : la charge s'arrête à {} %", target))
        title, color = {"absent": ("Pas installée", SUB), "off": ("Désactivée", SUB), "testing": ("Test en cours…", AMBER),
                        "untested": ("À vérifier sur ta console", AMBER), "on": (on, GREEN)}[state]
        text(cr, title, W / 2, 370, 38, color, max_w=width - 60)
        resume = "" if target >= 100 else i18n.tf("Elle reprend à {} %.", target - 3)
        lines = {"absent": ("La batterie s'use moins si elle ne reste pas à 100 %.", "Rien ne change avant un test réussi sur ta console."),
                 "off": ("La console charge normalement, jusqu'à 100 %.", ""),
                 "testing": ("Garde le chargeur branché, ne touche à rien pendant 5 minutes.", ""),
                 "untested": ("Branche le chargeur, batterie entre 10 et 90 %, puis lance le test.",
                              "Tant qu'il n'a pas réussi, la charge n'est pas limitée."),
                 "on": (resume, "Après une mise à jour d'Armada, le test est à refaire.")}[state]
        for i, line in enumerate(lines):
            text(cr, line, W / 2, 420 + i * 40, 24, SUB, bold=False, max_w=width - 60)
        if state == "on" and target < 100 and level > target:
            text(cr, "La batterie est au-dessus : elle ne se rechargera pas avant d'être redescendue.", W / 2, 770, 22,
                 AMBER, bold=False, max_w=width - 60)
        last = charge.verdict() if status else None
        if last in ("fail", "aborted", "refused"):
            message = {"fail": "Dernier test : échec, la limite ne marche pas sur ce noyau.",
                       "aborted": "Dernier test interrompu (chargeur débranché ?).",
                       "refused": "Test refusé : vérifie que ça charge, entre 10 et 90 %."}[last]
            text(cr, message, W / 2, 928, 23, AMBER, bold=False, max_w=width - 60)

    def _open_settings(self, page: str) -> None:
        self.pref("settings_page", page)
        self._scroll, self._open = 0.0, None

    def _toggle_list(self, wid: str) -> None:
        self._open = None if self._open == wid else wid
        self._reveal = self._open is not None

    def _choose(self, choose: Callable, value) -> None:
        self._open = None
        choose(value)

    # Chaque ligne de la colonne est une liste de widgets côte à côte.
    def _r_slider(self, wid, label, act, value, shown=None) -> list:
        return [[Widget(wid, 0, 0, 0, 96, "slider", label, act, value, shown=shown)]]

    def _r_switch(self, wid, label, state, flip) -> list:
        return [[Widget(wid, 0, 0, 0, 72, "switch", label, flip, state)]]

    def _r_note(self, wid, label, height=52) -> list:
        return [[Widget(wid, 0, 0, 0, height, "note", label, lambda: None)]]

    def _r_select(self, wid, label, options, current, choose) -> list:
        """Une liste déroulante : options = [(valeur, texte)]."""
        names = dict(options)
        rows = [[Widget(wid, 0, 0, 0, 76, "select", label, lambda: self._toggle_list(wid),
                        lambda: (str(names.get(current(), "—")), self._open == wid))]]
        if self._open == wid:
            rows += [[Widget(f"{wid}={value}", 0, 0, 0, 64, "option", name,
                             lambda value=value: self._choose(choose, value), lambda value=value: current() == value)]
                     for value, name in options]
        return rows

    def _r_swatches(self, prefix, colors, current, choose) -> list:
        """Une rangée de pastilles : colors = [(valeur, couleur affichée)]."""
        return [[Widget(f"{prefix}{value}", 0, 0, 0, 76, "swatch", "", lambda value=value: choose(value),
                        lambda value=value, color=color: (color, current() == value)) for value, color in colors]]

    def _page_pointer(self) -> list:
        g = self.gesture
        rows = self._r_slider("sens", "Vitesse du pointeur",
                              lambda f: g.set_settings(sensitivity=SENS_MIN * (SENS_MAX / SENS_MIN) ** f),
                              lambda: math.log(g.sensitivity / SENS_MIN) / math.log(SENS_MAX / SENS_MIN))
        rows += self._r_slider("scroll", "Vitesse du défilement",
                               lambda f: g.set_settings(scroll_speed=1 + round(f * 4)), lambda: (g.scroll_speed - 1) / 4)
        toggles = (
            ("Glisser = doigt (Steam)", lambda: self.prefs["drag_finger"],
             lambda: self.pref("drag_finger", not self.prefs["drag_finger"])),
            ("Toucher = clic", lambda: g.tap_to_click, lambda: self.setting(tap_to_click=not g.tap_to_click)),
            ("Défilement naturel", lambda: self.prefs["natural_scroll"], lambda: self.pref("natural_scroll", not self.prefs["natural_scroll"])),
            ("Inertie du curseur", lambda: g.glide_enabled, lambda: self.setting(glide=not g.glide_enabled)),
            ("Vibrations", lambda: self.haptics.enabled, self._flip_haptics),
            ("Clic droit à 2 doigts", lambda: g.two_finger_right_click, lambda: self.setting(two_finger_right_click=not g.two_finger_right_click)),
            ("Clic droit par appui long", lambda: g.long_press_right_click, lambda: self.setting(long_press_right_click=not g.long_press_right_click)),
            ("Clic milieu à 3 doigts", lambda: g.three_finger_middle_click, lambda: self.setting(three_finger_middle_click=not g.three_finger_middle_click)),
            ("Balayages à 3 doigts", lambda: g.three_finger_swipe_enabled, lambda: self.setting(three_finger_swipe_enabled=not g.three_finger_swipe_enabled)),
        )
        for i, (label, state, flip) in enumerate(toggles):
            rows += self._r_switch(f"t{i}", label, state, flip)
        rows += self._r_select("pen", "Mode stylet", [("off", "Non"), ("pen", "Oui"), ("pen_plus", "Oui +")],
                               lambda: self.pen_mode, self.set_pen_mode)
        rows += self._r_switch("ps_auto", "Pavé PS avec Chiaki", lambda: self.ps_cfg["ps_mode_auto"], self._flip_ps)
        return rows

    def _page_keyboard(self) -> list:
        rows = self._r_select("lang", "Langue", [("auto", "Auto"), *i18n.LANGS.items()],
                              lambda: self.prefs["lang"], self._set_language)
        rows += self._r_select("layout", "Clavier", [("auto", "Auto"), *((k, keyboard_layout.LAYOUTS[k]) for k in keyboard_layout.LAYOUTS)],
                               lambda: self.prefs["keyboard"], self._set_keyboard)
        rows += self._r_select("repeat", "Répétition des touches", [(n, n) for n in REPEAT], self._repeat_name, self._set_repeat)
        return rows + self._r_note("layout_note", "Après un changement de clavier, redémarre la console.")

    def _page_screen(self) -> list:
        rows = self._r_switch("stay_on", "Garder l'écran du bas allumé", lambda: self.prefs["stay_on"], self._flip_stay)
        for wid, label, key, choices in (("blank", "Extinction auto", "blank_s", BLANK_CHOICES),
                                         ("hide", "Extinction si masqué", "hide_s", HIDE_CHOICES),
                                         ("dashoff", "Extinction des infos", "dash_s", DASH_CHOICES)):
            rows += self._r_select(wid, label, [(c, duration(c)) for c in choices],
                                   lambda key=key: self.prefs[key], lambda v, key=key: self.pref(key, v))
        rows += self._r_switch("mirror", "Suivre l'atténuation du haut", lambda: self.mirror_cfg["mirror_dim"], self._flip_mirror)
        rows += self._r_select("wake", "Page au premier toucher", list(WAKE_PAGES),
                               lambda: self.prefs["wake_page"], lambda v: self.pref("wake_page", v))
        return rows + self._aod_rows()

    def _page_look(self) -> list:
        rows = self._r_note("accent_title", "Couleur principale")
        rows += self._r_swatches("accent_", list(ACCENTS.items()), lambda: self.prefs["accent"],
                                 lambda v: self.pref("accent", v))
        rows += self._r_select("theme", "Couleur des menus", [(n, n) for n in THEMES],
                               lambda: self.prefs["theme"], lambda v: self._set_look("theme", v))
        rows += self._r_select("corners", "Coins", [(k, name) for k, (name, _) in CORNERS.items()],
                               lambda: self.prefs["corners"], lambda v: self._set_look("corners", v))
        rows += self._r_select("game_view", "Liste des jeux (LSFG)", list(shelf.VIEWS.items()),
                               lambda: self.prefs["game_view"], lambda v: self.pref("game_view", v))
        rows += self._r_note("chips_title", "Raccourcis au-dessus du pavé tactile")
        for i in range(len(CHIPS)):
            rows += self._r_select(f"chipset{i}", i18n.tf("Bouton {}", i + 1), [(n, n) for n, _ in QUICK],
                                   lambda i=i: self._chips()[i], lambda v, i=i: self._set_chip(i, v))
        return rows

    def _page_lights(self) -> list:
        if not self.has_lights:
            return self._r_note("no_lights", "Les lumières des sticks sont introuvables sur cette console.")
        rows = self._r_select("owner", "Lumières gérées par", [("armada", "Armada"), ("omnithor", "OmniThor")],
                              lambda: self.lights["owner"], self._set_owner)
        if self.lights["owner"] != "omnithor":
            return rows + self._r_note("armada_note", "La couleur reste celle réglée dans Armada Control.")
        rows += [[Widget(f"stick_{key}", 0, 0, 0, 76, "segment", label, lambda key=key: setattr(self, "_stick", key),
                         lambda key=key: self._stick == key)
                  for key, label in (("both", "Les deux"), ("left", "Stick gauche"), ("right", "Stick droit"))]]
        side = "left" if self._stick == "both" else self._stick  # « les deux » : on montre le gauche
        stick = self.lights[side]
        if self._stick == "both" and any(self.lights["left"][k] != self.lights["right"][k] for k in rgb.STICK):
            rows += self._r_note("differ", "Les sticks diffèrent : un changement ici s'applique aux deux.")
        now = lambda key: (lambda: self.lights[side][key])
        put = lambda key: (lambda value: self._set_light(key, value))
        effect = stick["effect"]
        rows += self._r_select("effect", "Effet", [(e, EFFECT_NAMES[e]) for e in rgb.EFFECTS], now("effect"), put("effect"))
        if effect in EFFECT_NOTES:
            rows += self._r_note("effect_note", EFFECT_NOTES[effect])
        if effect == "zones":
            rows += [[Widget(f"zone_{i}", 0, 0, 0, 76, "segment", i18n.tf("Zone {}", i + 1),
                             lambda i=i: setattr(self, "_zone", i), lambda i=i: self._zone == i) for i in range(4)]]
            rows += self._color_rows("zone", "Couleur de la zone", lambda: self.lights[side]["zones"][self._zone],
                                     self._set_zone, off=True)
        if effect in rgb.COLORED:
            rows += self._color_rows("color", "Couleur", now("color"), put("color"))
        if effect in rgb.SECOND:
            rows += self._color_rows("color2", "Deuxième couleur", now("color2"), put("color2"), off=True)
        if effect in rgb.TURNABLE:
            rows += self._r_switch("spin", "Faire tourner", now("spin"),
                                   lambda: self._set_light("spin", not self.lights[side]["spin"]))
        if effect in ("temperature", "battery", "gauge"):
            rows += self._level_rows(effect, side)
        rows += self._r_slider("light", "Luminosité", lambda f: self._set_light("brightness", round(f * 20) * 5),
                               lambda: self.lights[side]["brightness"] / 100)
        if rgb.moves(stick):
            top = len(rgb.SPEEDS) - 1
            rows += self._r_slider("speed", "Vitesse", lambda f: self._set_light("speed", 1 + round(f * top)),
                                   lambda: (self.lights[side]["speed"] - 1) / top,
                                   lambda: f"{self.lights[side]['speed']} / {top + 1}")
        if effect in ("rotate", "rainbow", "gauge") or (effect in rgb.TURNABLE and stick["spin"]):
            rows += self._r_switch("reverse", "Inverser le sens", now("reverse"),
                                   lambda: self._set_light("reverse", not self.lights[side]["reverse"]))
        return rows

    def _color_rows(self, prefix: str, title: str, current, choose, off: bool = False) -> list:
        """Des pastilles et une teinte libre ; « off » ajoute le noir, c'est-à-dire éteint."""
        colors = [(c, tuple(v / 255 for v in rgb.rgb_of(c))) for c in SWATCHES + ((OFF_COLOR,) if off else ())]
        rows = self._r_note(prefix + "_title", title)
        rows += self._r_swatches(prefix + "_", colors, current, choose)
        return rows + [[Widget(prefix + "_hue", 0, 0, 0, 62, "hue", "",
                               lambda f: choose(rgb.from_hue(f * 0.999)), lambda: rgb.hue_of(current()))]]

    def _level_rows(self, effect: str, side: str) -> list:
        stats = self.stats.get_stats()
        if effect == "temperature":
            now = max(stats.get("cpu_temp") or 0, stats.get("gpu_temp") or 0)
            rows = self._r_note("levels_title", i18n.tf("Paliers · maintenant {} °C", f"{now:.0f}"))
            labels = (("temp_low", "Bleu jusqu'à"), ("temp_high", "Rouge à partir de"))
            unit, step, (_, _, low_range, high_range) = "°C", 1, rgb.LEVELS[0]
        else:
            rows = self._r_note("levels_title", i18n.tf("Paliers · maintenant {} %", stats.get("bat_cap", 0)))
            labels = (("batt_low", "Rouge jusqu'à"), ("batt_high", "Vert au-dessus de"))
            if effect == "gauge":  # la jauge garde ta couleur : seul le palier d'alerte compte
                labels = labels[:1]
            unit, step, (_, _, low_range, high_range) = "%", 5, rgb.LEVELS[1]
        for (key, label), (start, end) in zip(labels, (low_range, high_range)):
            rows += self._r_slider(
                key, label,
                lambda f, key=key, start=start, end=end: self._set_level(key, start + step * round(f * (end - start) / step)),
                lambda key=key, start=start, end=end: (self.lights[side][key] - start) / (end - start),
                lambda key=key, unit=unit: f"{self.lights[side][key]} {unit}")
        if effect == "temperature":
            rows += self._r_switch("gradient", "Dégradé entre les paliers", lambda: self.lights[side]["gradient"],
                                   lambda: self._set_light("gradient", not self.lights[side]["gradient"]))
            return rows + self._r_note("levels_note", "Entre les deux : vert, ou un dégradé du bleu au rouge.")
        if effect == "gauge":
            return rows
        return rows + self._r_note("levels_note", "Entre les deux : orange. En charge, la lumière respire.")

    def _settings_widgets(self) -> list[Widget]:
        page = self.prefs["settings_page"]
        page = page if page in {k for k, _, _ in SETTINGS_PAGES} else "pointer"
        out = [Widget("cat_" + key, M + 10, 102 + i * 108, CAT_W - 20, 98, "category", label,
                      lambda key=key: self._open_settings(key), lambda key=key: page == key, pic)
               for i, (key, label, pic) in enumerate(SETTINGS_PAGES)]
        rows = getattr(self, "_page_" + page)()
        x, width, gap = PANE_X + 12, PANE_W - 30, 8.0
        tops, y = [], 0.0
        for row in rows:
            tops.append(y)
            y += row[0].h + gap
        self._content_h = max(0.0, y - gap)
        view = PANE_BOTTOM - PANE_TOP
        if self._reveal and self._open:  # montrer la liste qu'on vient de dérouler, sans cacher son titre
            self._reveal = False
            inside = [i for i, row in enumerate(rows) if row[0].wid == self._open or row[0].wid.startswith(self._open + "=")]
            if inside:
                bottom = tops[inside[-1]] + rows[inside[-1]][0].h
                self._scroll = min(max(self._scroll, bottom - view), tops[inside[0]])
        self._scroll = min(max(0.0, self._scroll), max(0.0, self._content_h - view))
        for top, row in zip(tops, rows):
            y = PANE_TOP + top - self._scroll
            if y + row[0].h < PANE_TOP or y > PANE_BOTTOM:
                continue
            step = width / len(row)
            for i, w in enumerate(row):
                inset = 34 if w.kind == "option" else 0
                w.x, w.y, w.w, w.clip = x + i * step + inset, y, step - inset - (2 if len(row) > 1 else 0), True
                out.append(w)
        return out

    def _set_repeat(self, name: str) -> None:
        delay, every = REPEAT[name]
        self.keyboard_cfg.update(keyboard_repeat_delay_ms=delay, keyboard_repeat_interval_ms=every)
        self.save_config()

    def _flip_ps(self) -> None:
        self.ps_cfg["ps_mode_auto"] = not self.ps_cfg["ps_mode_auto"]
        self.save_config()

    def _flip_haptics(self) -> None:
        self.haptics.enabled = not self.haptics.enabled
        self.save_config()

    def _flip_mirror(self) -> None:
        self.mirror_cfg["mirror_dim"] = not self.mirror_cfg["mirror_dim"]
        self.save_config()

    def _repeat_name(self) -> str:
        pair = (self.keyboard_cfg["keyboard_repeat_delay_ms"], self.keyboard_cfg["keyboard_repeat_interval_ms"])
        return next((n for n, v in REPEAT.items() if v == pair), "Perso")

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

    def _drop_touches(self) -> None:
        super()._drop_touches()
        self._pressed.clear()
        self._sliding.clear()
        self._list_touch.clear()
        self._flow = self._target = None  # une glissière en cours : rien n'est enregistré
        if isinstance(self._draft, list):  # une courbe ; sur la page Touches, c'est la case en cours de réglage
            self._draft = None
        if self._shelf_tid is not None:
            self._shelf_tid, self._shelf_down, self.shelf.finger = None, -1, None
        self._pads_lose_fingers()
        for tid in list(self._map_pick.fingers) if self._map_pick else ():
            self._map_pick.up(tid)

    def _in_pane(self, x: float, y: float) -> bool:
        return (self.mode == "settings" and not self.ui_hidden and x >= PANE_X and PANE_TOP <= y <= PANE_BOTTOM)

    def _list_down(self, tid: int, x: float, y: float) -> None:
        """Rien n'agit à l'appui : le doigt peut encore glisser pour faire défiler."""
        self.last_event_time = time.time()
        self._touch_owner[tid] = "list"
        w = next((w for w in self.widgets() if w.clip and w.has(x, y)), None)
        self._list_touch[tid] = [x, y, self._scroll, w, None]
        if w and w.kind not in ("note", "aod"):
            self._pressed[tid] = w.wid
        GLib.idle_add(self.drawing_area.queue_draw)

    def _list_move(self, tid: int, x: float, y: float) -> None:
        self.last_event_time = time.time()
        state = self._list_touch[tid]
        x0, y0, scroll0, w, gesture = state
        dx, dy = x - x0, y - y0
        if gesture is None:
            if abs(dy) >= DRAG_PX and abs(dy) >= abs(dx):
                gesture = state[4] = "scroll"
                self._pressed.pop(tid, None)
            elif abs(dx) >= DRAG_PX:
                gesture = state[4] = "slide" if w and w.kind in ("slider", "hue") else "none"
        if gesture == "scroll":
            self._scroll = min(max(0.0, scroll0 - dy), max(0.0, self._content_h - (PANE_BOTTOM - PANE_TOP)))
        elif gesture == "slide":
            self._slide(w, x, y)
        GLib.idle_add(self.drawing_area.queue_draw)

    def _list_up(self, tid: int) -> None:
        x, y, _, w, gesture = self._list_touch.pop(tid)
        self._touch_owner.pop(tid, None)
        self._pressed.pop(tid, None)
        if w and gesture in (None, "slide") and w.kind not in ("note", "aod"):
            if gesture is None:
                self._haptic()
                if w.kind in ("slider", "hue"):
                    self._slide(w, x, y)
                else:
                    w.action()
            if w.wid in ("sens", "scroll"):
                self.save_config()  # once per drag, not once per touch event
            if w.wid == "aod_light":
                self.pref("aod_light", self.prefs["aod_light"])
        GLib.idle_add(self.drawing_area.queue_draw)

    def _handle_touch_down(self, tid: int, x: float, y: float, now: float) -> None:
        self.burn_in.record_touch()
        if self._veil:
            self._veil = 0.0
            GLib.idle_add(self.drawing_area.queue_draw)
        if not self.screen_off and self._shelf_on() and self.shelf.has(x, y):
            self._shelf_touch(x, y, tid, now)
            return
        if self._map_touch_down(tid, x, y) or self._pads_touch_down(tid, x, y):
            self.last_event_time = time.time()
            GLib.idle_add(self.drawing_area.queue_draw)
            return
        if not self.screen_off and self._in_pane(x, y):
            self._list_down(tid, x, y)
            return
        if self.screen_off or self._owner_at(x, y) != "ui":
            super()._handle_touch_down(tid, x, y, now)
            return
        self.last_event_time = time.time()
        self._touch_owner[tid] = "ui"
        w = next(w for w in self.widgets() if w.has(x, y))
        self._pressed[tid] = w.wid
        self._haptic()
        if w.kind in ("slider", "vslider"):
            self._sliding[tid] = w
            self._slide(w, x, y)
        elif w.kind == "hold":
            self._hold_ui_button(tid, w.action)
        else:
            w.action()
        GLib.idle_add(self.drawing_area.queue_draw)

    def _slide(self, w: Widget, x: float, y: float) -> None:
        if w.kind == "vslider":
            w.action(min(1.0, max(0.0, (w.y + w.h - y) / w.h)))
        else:
            w.action(min(1.0, max(0.0, (x - w.x - 24) / (w.w - 48))))

    def _handle_touch_move(self, tid: int, x: float, y: float, now: float) -> None:
        if tid in self._list_touch:
            self._list_move(tid, x, y)
            return
        if tid == self._shelf_tid:
            self._shelf_move(x, y, now)
            return
        if self._map_touch_move(tid, x, y) or self._pads_touch_move(tid, x, y):
            self.last_event_time = time.time()
            GLib.idle_add(self.drawing_area.queue_draw)
            return
        if self._touch_owner.get(tid) == "ui":
            self.last_event_time = time.time()
            if tid in self._sliding:
                self._slide(self._sliding[tid], x, y)
                GLib.idle_add(self.drawing_area.queue_draw)
            return
        super()._handle_touch_move(tid, x, y, now)

    def _handle_touch_up(self, tid: int, now: float) -> None:
        if tid in self._list_touch:
            self._list_up(tid)
            return
        if tid == self._shelf_tid:
            self._shelf_up(tid, now)
            return
        if self._map_touch_up(tid) or self._pads_touch_up(tid):
            GLib.idle_add(self.drawing_area.queue_draw)
            return
        self._pressed.pop(tid, None)
        slid = self._sliding.pop(tid, None)
        if slid and slid.wid == "flow" and self._flow is not None:
            value, self._flow = self._flow, None
            self.game.data["lsfg"] = dict(self.game.data["lsfg"] or {}, flow_scale=value)
            self.game.set_lsfg("flow_scale", value)  # une seule écriture, au lâcher
        if slid and slid.kind == "vslider":
            self._commit_curve()
        if slid and slid.wid == "target":
            self._commit_target()
        super()._handle_touch_up(tid, now)
        GLib.idle_add(self.drawing_area.queue_draw)

    # -- drawing ----------------------------------------------------------------------------------------
    def _paint(self, cr: cairo.Context) -> bool:
        cr.set_source_rgb(0, 0, 0)
        cr.paint()
        self._watch_dash()
        fade = self._fade
        if fade:
            cr.set_source_surface(fade[0], 0, 0)
            cr.paint_with_alpha(max(0.0, 1.0 - (time.monotonic() - fade[1]) / FADE_S))
        elif not self.screen_off:
            self._draw_page(cr)
            if self._veil:
                cr.set_source_rgba(0, 0, 0, self._veil)
                cr.paint()
        elif self._aod:
            said, _, x, y, width, _ = self._aod
            self._draw_aod(cr, said, x, y, width)
        return True

    def _draw_page(self, cr: cairo.Context) -> None:
        now = time.monotonic()
        dx, dy = self.burn_in.get_orbital_offset(now)
        cr.save()
        cr.translate(dx, dy)
        widgets = self.widgets()
        if self.mode == "map" and self._map_full and not self.ui_hidden:
            self._draw_map(cr)
            cr.restore()
            return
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
            elif self.mode == "dash":
                self._draw_dash(cr)
            elif self.mode == "map":
                self._draw_map(cr)
            elif self.mode == "pads":
                self._draw_pads(cr)
            elif self.mode == "game":
                self._draw_game(cr)
            elif self.mode == "settings":
                card(cr, M, 92, CAT_W, 866)
                card(cr, PANE_X, 92, PANE_W, 866)
        for w in widgets:
            if not w.clip:
                self._draw_widget(cr, w)
        if not self.ui_hidden and self.mode == "settings":
            self._draw_pane(cr, [w for w in widgets if w.clip])
        if not self.ui_hidden and now < self.notice_until:
            rrect(cr, 240, 88, 760, 56, 28)
            cr.set_source_rgb(*CARD_HI)
            cr.fill()
            text(cr, self.notice, W / 2, 116, 26, self.accent, max_w=720)
        if not self.ui_hidden:
            self._draw_key_preview(cr)
        cr.restore()

    def _draw_pane(self, cr, widgets: list) -> None:
        cr.save()
        cr.rectangle(PANE_X, PANE_TOP, PANE_W, PANE_BOTTOM - PANE_TOP)
        cr.clip()
        for w in widgets:
            self._draw_widget(cr, w)
        cr.restore()
        view = PANE_BOTTOM - PANE_TOP
        if self._content_h > view:  # où l'on est dans la liste
            height = max(60.0, view * view / self._content_h)
            top = PANE_TOP + (view - height) * self._scroll / (self._content_h - view)
            rrect(cr, PANE_X + PANE_W - 12, top, 6, height, 3)
            cr.set_source_rgb(*SUB)
            cr.fill()

    def _draw_list_widget(self, cr, w: Widget) -> bool:
        """Les éléments propres à la page Réglages."""
        down = w.wid in self._pressed.values()
        cx, cy = w.x + w.w / 2, w.y + w.h / 2
        if w.kind == "category":
            on = w.value()
            if on or down:
                rrect(cr, w.x, w.y, w.w, w.h, 18)
                cr.set_source_rgb(*CARD_HI)
                cr.fill()
            icon(cr, w.icon, w.x + 44, cy, self.accent if on else SUB, 38)
            text(cr, w.label, w.x + 84, cy, 29, TXT if on else SUB, "l", max_w=w.w - 96)
        elif w.kind == "aod":
            self._draw_aod_preview(cr, w)
        elif w.kind == "note":
            text(cr, w.label, w.x + 10, cy + 6, 22, SUB, "l", max_w=w.w - 20)
        elif w.kind in ("select", "option"):
            rrect(cr, w.x, w.y, w.w, w.h, 16)
            cr.set_source_rgb(*(CARD_HI if down else FIELD))
            cr.fill()
            if w.kind == "option":
                chosen = w.value()
                cr.new_sub_path()
                cr.arc(w.x + 34, cy, 13, 0, math.tau)
                cr.set_source_rgb(*(self.accent if chosen else LINE))
                cr.set_line_width(3)
                cr.stroke()
                if chosen:
                    cr.arc(w.x + 34, cy, 7, 0, math.tau)
                    cr.set_source_rgb(*self.accent)
                    cr.fill()
                text(cr, w.label, w.x + 66, cy, 25, TXT if chosen else SUB, "l", max_w=w.w - 90)
                return True
            shown, open_ = w.value()
            text(cr, w.label, w.x + 22, cy, 26, TXT, "l", max_w=w.w * 0.52)
            text(cr, shown, w.x + w.w - 62, cy, 26, self.accent, "r", max_w=w.w * 0.38)
            tip = -1 if open_ else 1
            cr.new_sub_path()
            cr.move_to(w.x + w.w - 42, cy - 5 * tip)
            cr.line_to(w.x + w.w - 30, cy + 7 * tip)
            cr.line_to(w.x + w.w - 18, cy - 5 * tip)
            cr.set_source_rgb(*SUB)
            cr.set_line_width(3)
            cr.stroke()
        elif w.kind == "swatch":
            color, chosen = w.value()
            radius = min(30.0, w.w / 2 - 6)
            cr.new_sub_path()
            cr.arc(cx, cy, radius - (0 if chosen else 4), 0, math.tau)
            cr.set_source_rgb(*color)
            cr.fill()
            if not any(color):  # « éteint » : un rond barré
                cr.set_source_rgb(*SUB)
                cr.set_line_width(3)
                cr.new_sub_path()
                cr.arc(cx, cy, radius - (0 if chosen else 4), 0, math.tau)
                cr.stroke()
                cr.move_to(cx - radius * 0.5, cy + radius * 0.5)
                cr.line_to(cx + radius * 0.5, cy - radius * 0.5)
                cr.stroke()
            if chosen:
                cr.new_sub_path()
                cr.arc(cx, cy, radius + 5, 0, math.tau)
                cr.set_source_rgb(*TXT)
                cr.set_line_width(3)
                cr.stroke()
        elif w.kind == "hue":
            left, width = w.x + 24, w.w - 48
            gradient = cairo.LinearGradient(left, 0, left + width, 0)
            for i in range(7):
                gradient.add_color_stop_rgb(i / 6, *(c / 255 for c in rgb.rgb_of(rgb.from_hue(i / 6 * 0.999))))
            rrect(cr, left, cy - 12, width, 24, 12)
            cr.set_source(gradient)
            cr.fill()
            cr.new_sub_path()
            cr.arc(left + width * w.value(), cy, 17, 0, math.tau)
            cr.set_source_rgb(*TXT)
            cr.set_line_width(5)
            cr.stroke()
        else:
            return False
        return True

    def _draw_top(self, cr) -> None:
        st = self.stats.get_stats()
        text(cr, time.strftime("%H:%M"), 24, 42, 44, TXT, "l")
        bat = st.get("bat_cap", 0)
        level = RED if bat <= 20 else GREEN
        rrect(cr, 190, 28, 58, 28, 7)
        cr.set_source_rgb(*SUB)
        cr.set_line_width(2)
        cr.stroke()
        cr.rectangle(250, 36, 4, 12)
        cr.fill()
        if bat > 0:
            rrect(cr, 194, 32, max(6, 50 * min(100, bat) / 100), 20, 4)
            cr.set_source_rgb(*level)
            cr.fill()
        status, watts = st.get("bat_status"), st.get("bat_watts")
        if status == "Charging":  # un éclair dans la pile
            cr.move_to(223, 30)
            for px, py in ((209, 45), (218, 45), (214, 54), (229, 39), (220, 39)):
                cr.line_to(px, py)
            cr.close_path()
            cr.set_source_rgb(*TXT)
            cr.fill_preserve()
            cr.set_source_rgb(0, 0, 0)
            cr.set_line_width(2)
            cr.stroke()
        text(cr, f"{bat} %", 266, 42, 28, RED if bat <= 20 else TXT, "l")
        flow = {"Charging": (103, GREEN), "Discharging": (108, RED)}.get(status)  # flèche haut ou bas
        if flow:
            arrow(cr, flow[0], 368, 42, flow[1], 10)
        if watts is not None:
            text(cr, f"{abs(watts):.1f} W", 386 if flow else 362, 42, 21, flow[1] if flow else SUB, "l", False)
        if self.mode == "settings":  # ailleurs, la place sert aux sous-pages
            for i, (label, key) in enumerate((("CPU", "cpu_temp"), ("GPU", "gpu_temp"))):
                v = st.get(key) or 0
                text(cr, f"{label} {v:.0f} °C", 480 + i * 150, 42, 23, heat(v) if v >= 70 else SUB, "l")
        if not self.stats.last_write_ok:
            self.say(i18n.tf("Écriture refusée : {}", self.stats.last_error or i18n.tr("luminosité")), 1.0)
        elif not self.stats.bottom_saved:
            self.say("Luminosité bas non mémorisée : Armada va la remettre", 1.0)

    def _draw_dash(self, cr) -> None:
        st, d, past, accent = self.stats.get_stats(), self.dash.data, self.dash.history, self.accent
        cw = (W - M * 4) / 3
        columns = [M + i * (cw + M) for i in range(3)]

        def big(x, y, value, unit, color=TXT):
            text(cr, value, x + 22, y, 76, color, "l")
            cr.set_font_size(76)
            text(cr, unit, x + 30 + cr.text_extents(value).x_advance, y + 16, 26, SUB, "l")

        # processeur
        x, y = columns[0], 92
        card(cr, x, y, cw, 356, "PROCESSEUR")
        temp = st.get("cpu_temp") or 0
        text(cr, f"{temp:.0f} °C", x + cw - 22, y + 30, 26, heat(temp), "r")
        big(x, y + 100, f"{st.get('cpu_load', 0)}", "%")
        text(cr, f"{st.get('cpu_ghz', 0):.1f} GHz", x + cw - 22, y + 116, 22, SUB, "r", False)
        graph(cr, x + 22, y + 150, cw - 44, 90, list(past["cpu_load"]), 100, accent)
        cores = d.get("cores") or []
        if cores:
            step = (cw - 44) / len(cores)
            for i, load in enumerate(cores):
                left = x + 22 + i * step
                for height, ink in ((70, LINE), (max(5, 70 * load / 100), accent)):
                    rrect(cr, left + 3, y + 266 + 70 - height, step - 6, height, 4)
                    cr.set_source_rgb(*ink)
                    cr.fill()

        # puce graphique
        x = columns[1]
        card(cr, x, y, cw, 356, "GRAPHIQUE")
        temp = st.get("gpu_temp") or 0
        text(cr, f"{temp:.0f} °C", x + cw - 22, y + 30, 26, heat(temp), "r")
        load, mhz, top = d.get("gpu_load"), st.get("gpu_mhz", 0), d.get("gpu_max_mhz")
        if load is None:
            big(x, y + 100, f"{mhz}", "MHz")
            share = mhz / top if top else 0.0
        else:
            big(x, y + 100, f"{load}", "%")
            text(cr, f"{mhz} MHz", x + cw - 22, y + 116, 22, SUB, "r", False)
            share = load / 100
        graph(cr, x + 22, y + 150, cw - 44, 140, list(past["gpu_load"]), 100, accent)
        text(cr, i18n.tf("Fréquence (max {} MHz)", top) if top else "Fréquence", x + 22, y + 310, 19, SUB, "l", False)
        bar(cr, x + 22, y + 326, cw - 44, 12, mhz / top if top else share, accent)

        # images par seconde
        x = columns[2]
        card(cr, x, y, cw, 356, "IMAGES PAR SECONDE")
        fps = d.get("fps")
        big(x, y + 100, "—" if fps is None else f"{fps:.0f}", "FPS", TXT if fps is not None else SUB)
        if fps is None:
            text(cr, "Pendant un jeu, en mode jeu", x + 22, y + 160, 21, SUB, "l", False)
        else:
            text(cr, i18n.tf("{} ms par image", f"{1000 / fps:.1f}"), x + 22, y + 152, 21, SUB, "l", False)
        seen = [v for v in past["fps"] if v is not None]
        graph(cr, x + 22, y + 180, cw - 44, 156, list(past["fps"]), max([60] + seen) * 1.1, GREEN)

        # mémoire, batterie, stockage
        y = 462
        for i, title in enumerate(("MÉMOIRE", "BATTERIE", "STOCKAGE")):
            card(cr, columns[i], y, cw, 232, title)
        x = columns[0]
        big(x, y + 100, f"{st.get('ram_used_gb', 0):.1f}", "Go")
        text(cr, i18n.tf("sur {} Go", f"{st.get('ram_total_gb', 0):.1f}"), x + 22, y + 164, 22, SUB, "l", False)
        bar(cr, x + 22, y + 190, cw - 44, 16, st.get("ram_pct", 0) / 100, accent)
        x, bat = columns[1], st.get("bat_cap", 0)
        big(x, y + 100, f"{bat}", "%")
        hours, charging = d.get("bat_hours"), st.get("bat_status") == "Charging"
        if hours is not None:
            left = f"{int(hours)} h {int(hours * 60) % 60:02d}"
            text(cr, i18n.tf("Pleine dans {}" if charging else "Encore {} environ", left), x + 22, y + 164, 22, SUB, "l", False)
        else:
            text(cr, {"Charging": "En charge", "Full": "Chargée"}.get(st.get("bat_status"), "Sur batterie"),
                 x + 22, y + 164, 22, SUB, "l", False)
        bar(cr, x + 22, y + 190, cw - 44, 16, bat / 100, RED if bat <= 20 else GREEN)
        x, free, total = columns[2], d.get("disk_free"), d.get("disk_total")
        big(x, y + 100, "—" if free is None else f"{free / 1e9:.0f}", "Go libres")
        if total:
            text(cr, i18n.tf("sur {} Go", f"{total / 1e9:.0f}"), x + 22, y + 164, 22, SUB, "l", False)
            bar(cr, x + 22, y + 190, cw - 44, 16, 1 - free / total, accent)

        # températures, puis réseau et IPKVM
        y = 708
        card(cr, M, y, cw * 2 + M, 246, "TEMPÉRATURES")
        if d.get("fan_rpm") is not None:
            speed, power = i18n.tf("Ventilateur {} tr/min", d["fan_rpm"]), d.get("fan_pct")
            text(cr, speed if power is None else f"{speed} · {power} %", M + 212, y + 30, 22, TXT, "l", False, max_w=270)
        for label, right, color in (("processeur", M + cw * 2 + M - 160, accent), ("graphique", M + cw * 2 + M - 22, AMBER)):
            text(cr, label, right, y + 30, 20, color, "r", False)  # pastille dessinée : la Thor n'a pas le caractère
            cr.new_sub_path()
            cr.arc(right - cr.text_extents(i18n.tr(label)).x_advance - 14, y + 30, 6, 0, math.tau)
            cr.fill()
        width = cw * 2 + M - 100
        for degrees in (40, 60, 80):
            line = y + 58 + 168 * (1 - (degrees - 30) / 70)
            cr.rectangle(M + 74, line, width, 1)
            cr.set_source_rgb(*LINE)
            cr.fill()
            text(cr, f"{degrees}°", M + 60, line, 19, SUB, "r", False)
        for key, color in (("gpu_temp", AMBER), ("cpu_temp", accent)):
            graph(cr, M + 74, y + 58, width, 168, [None if v is None else v - 30 for v in past[key]], 70, color, fill=False)

    def _draw_dash_link(self, cr, w: Widget) -> None:
        d = self.dash.data
        card(cr, w.x, w.y, w.w, w.h, "RÉSEAU")
        text(cr, d.get("ip") or "Hors ligne", w.x + 22, w.y + 76, 36, TXT, "l", max_w=w.w - 44)
        rows = []
        if d.get("uptime_s") is not None:
            minutes = int(d["uptime_s"] // 60)
            rows.append(i18n.tf("Allumée depuis {} h {}", minutes // 60, f"{minutes % 60:02d}"))
        for i, row in enumerate(rows):
            text(cr, row, w.x + 22, w.y + 118 + i * 30, 21, SUB, "l", False)
        on, seen = self.kvm.running, self.kvm.info.get("connected")
        rrect(cr, w.x + 14, w.y + w.h - 70, w.w - 28, 56, 14)
        cr.set_source_rgb(*CARD_HI)
        cr.fill()
        icon(cr, "kvm", w.x + 48, w.y + w.h - 42, self.accent if on else SUB, 28)
        text(cr, "IPKVM : quelqu'un regarde" if seen else "IPKVM activé" if on else "IPKVM éteint",
             w.x + 76, w.y + w.h - 42, 23, TXT, "l", max_w=w.w - 130)
        text(cr, "›", w.x + w.w - 34, w.y + w.h - 44, 34, SUB, "r")

    def _draw_kvm(self, cr) -> None:
        info, mid, running = self.kvm.info, W / 2, self.kvm.running
        card(cr, M, 92, W - 2 * M, 716, r=28)
        connected, url = info.get("connected"), info.get("url")
        state, color = (("Désactivé", SUB) if not running else ("Démarrage…", AMBER) if not url
                        else ("Quelqu'un est connecté", GREEN) if connected else ("En attente de connexion", AMBER))
        rrect(cr, mid - 220, 118, 440, 58, 29)
        cr.set_source_rgb(*CARD_HI)
        cr.fill()
        cr.arc(mid - 184, 147, 9, 0, 2 * math.pi)
        cr.set_source_rgb(*color)
        cr.fill()
        text(cr, state, mid + 16, 147, 27, TXT, max_w=360)
        if not running:
            icon(cr, "kvm", mid, 290, self.accent, 150)
            text(cr, "Contrôle à distance", mid, 420, 48, TXT)
            for i, line in enumerate(("Les deux écrans dans le navigateur de ton PC", "Clavier, souris, texte et fichiers",
                                      "Même réseau Wi-Fi uniquement, protégé par un code")):
                text(cr, line, mid, 500 + i * 54, 29, SUB, bold=False, max_w=W - 120)
        elif not url:
            icon(cr, "kvm", mid, 330, SUB, 150)
            text(cr, info.get("progress") or "Démarrage…", mid, 500, 34, TXT, max_w=W - 100)
        else:
            text(cr, "1.  Sur ton PC, ouvre cette adresse", mid, 228, 27, SUB, bold=False)
            rrect(cr, 90, 260, W - 180, 112, 18)
            cr.set_source_rgb(*CARD_HI)
            cr.fill()
            text(cr, url, mid, 316, 56, self.accent, max_w=W - 240)
            text(cr, "2.  Tape ce code", mid, 428, 27, SUB, bold=False)
            code = info.get("code", "")
            for i, digit in enumerate(code[:6]):
                left = mid - 399 + i * 128 + (30 if i >= 3 else 0)
                rrect(cr, left, 466, 112, 150, 18)
                cr.set_source_rgb(*CARD_HI)
                cr.fill()
                text(cr, digit, left + 56, 541, 92, TXT)
            text(cr, "Le navigateur signale un certificat inconnu : c'est normal, continue.", mid, 668, 23, SUB, bold=False, max_w=W - 100)
        if info.get("error"):
            text(cr, info["error"], mid, 746, 25, AMBER, max_w=W - 100)

    def _draw_pad(self, cr, top, bottom) -> None:
        rrect(cr, M, top, W - 2 * M, bottom - top, 24)
        cr.set_source_rgb(*PAD)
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
                on = self.active_key_press == k.code or k.code in self._lit_keys or bool(k.special and mods.active(k.special))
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
        if self._draw_list_widget(cr, w) or self._draw_pad_widget(cr, w):
            return
        down = w.wid in self._pressed.values()
        on = w.kind in ("tab", "toggle", "switch", "segment") and bool(w.value())
        cx, cy = w.x + w.w / 2, w.y + w.h / 2
        if w.kind == "vslider":
            return  # dessiné avec le graphique
        if w.wid == "dash_kvm":
            self._draw_dash_link(cr, w)
            return
        if w.kind == "tab":
            if on or down:
                rrect(cr, w.x, w.y, w.w, w.h, 20)
                cr.set_source_rgb(*CARD_HI)
                cr.fill()
            ink = self.accent if on else SUB
            icon(cr, w.icon, cx, w.y + 34, ink, 36)
            text(cr, w.label, cx, w.y + 74, 22, TXT if on else SUB, max_w=w.w - 12)
            if w.wid == "tab_quick" and self.kvm.running:  # pastille : l'IPKVM est actif
                cr.arc(cx + 30, w.y + 18, 8, 0, 2 * math.pi)
                cr.set_source_rgb(*(GREEN if self.kvm.info.get("connected") else AMBER))
                cr.fill()
            return
        fill = CARD_HI if down or (w.kind == "toggle" and on) else CARD
        if w.kind in ("switch", "choice") or (w.kind == "button" and w.clip) or (w.kind == "slider" and self.mode in ("settings", "game")):
            fill = CARD_HI if down else FIELD
        if w.kind == "primary" or ((w.kind == "segment" or w.wid == "stay") and on):
            fill = self.accent
        elif w.kind == "segment":
            fill = CARD_HI if down else FIELD
        rrect(cr, w.x, w.y, w.w, w.h, 18)
        cr.set_source_rgb(*fill)
        cr.fill_preserve()
        edge = self.accent if down or (w.kind == "toggle" and on) else RED if w.kind == "danger" else None
        if edge:
            cr.set_source_rgb(*edge)
            cr.set_line_width(2.0)
            cr.stroke()
        else:
            cr.new_path()
        if w.kind == "slider":
            f = min(1.0, max(0.0, w.value()))
            left = w.x + 24
            if w.icon:
                icon(cr, w.icon, w.x + 40, w.y + 32, SUB, 32)
                left = w.x + 68
            text(cr, w.label, left, w.y + 32, 25, TXT, "l")
            if w.shown:
                shown = w.shown()
            elif w.wid == "target":  # ces deux glissières ne vont pas de 0 à 100
                value = self._charge_target()
                shown = "Pas de limite" if value >= 100 else f"{value} %"
            elif w.wid == "flow":
                shown = f"{(framegen.FLOW_MIN + f * (framegen.FLOW_MAX - framegen.FLOW_MIN)) * 100:.0f} %"
            else:
                shown = f"{f * 100:.0f} %"
            text(cr, shown, w.x + w.w - 24, w.y + 32, 26, self.accent, "r")
            bar(cr, w.x + 24, w.y + w.h - 32, w.w - 48, 14, f, self.accent)
            cr.arc(w.x + 24 + (w.w - 48) * f, w.y + w.h - 25, 13, 0, 2 * math.pi)
            cr.set_source_rgb(*TXT)
            cr.fill()
        elif w.kind == "switch":
            text(cr, w.label, w.x + 22, cy, 26, TXT, "l", max_w=w.w - 130)
            rrect(cr, w.x + w.w - 94, cy - 21, 74, 42, 21)
            cr.set_source_rgb(*(self.accent if on else LINE))
            cr.fill()
            cr.arc(w.x + w.w - (41 if on else 73), cy, 16, 0, 2 * math.pi)
            cr.set_source_rgb(*((1, 1, 1) if on else SUB))
            cr.fill()
        elif w.kind == "choice":
            text(cr, w.label, w.x + 22, cy, 25, TXT, "l", max_w=w.w - 230)
            rrect(cr, w.x + w.w - 196, cy - 27, 176, 54, 27)
            cr.set_source_rgb(*CARD_HI)
            cr.fill()
            text(cr, w.value(), w.x + w.w - 108, cy, 25, self.accent, max_w=150)
        elif w.kind == "segment":
            text(cr, w.label, cx, cy, 30 if w.h >= 72 else 24, (0.01, 0.10, 0.13) if on else TXT, max_w=w.w - 16)
        elif w.wid == "stay":
            icon(cr, w.icon, cx, cy, (0.01, 0.10, 0.13) if on else TXT, 34)
        elif w.kind == "toggle":
            text(cr, w.label, cx, cy - 18, 27, TXT, max_w=w.w - 24)
            text(cr, "Activé" if on else "Désactivé", cx, cy + 24, 22, self.accent if on else SUB)
        elif w.kind == "key":
            icon(cr, w.icon, cx, cy - 18, RED if w.label == "Fermer" else self.accent, 40)
            text(cr, w.label, cx, cy + 32, 24, TXT, max_w=w.w - 16)
        elif w.kind in ("primary", "danger"):
            ink = (0.01, 0.10, 0.13) if w.kind == "primary" else RED
            text(cr, w.label, cx, cy, 31, ink, max_w=w.w - 32)
        elif w.icon and not w.label:
            icon(cr, w.icon, cx, cy, TXT, 32)
        else:
            text(cr, w.label, cx, cy, 28 if w.h >= 90 else 25, TXT, max_w=w.w - 16)
