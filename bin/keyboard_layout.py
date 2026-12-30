"""Keyboard layout, geometry, and keycode mappings for Thor on-screen keyboard."""
from __future__ import annotations

import os

# Linux event keycodes from <linux/input-event-codes.h>
KEY_ESC = 1
KEY_1 = 2
KEY_2 = 3
KEY_3 = 4
KEY_4 = 5
KEY_5 = 6
KEY_6 = 7
KEY_7 = 8
KEY_8 = 9
KEY_9 = 10
KEY_0 = 11
KEY_MINUS = 12
KEY_EQUAL = 13
KEY_BACKSPACE = 14
KEY_TAB = 15
KEY_Q = 16
KEY_W = 17
KEY_E = 18
KEY_R = 19
KEY_T = 20
KEY_Y = 21
KEY_U = 22
KEY_I = 23
KEY_O = 24
KEY_P = 25
KEY_LEFTBRACE = 26
KEY_RIGHTBRACE = 27
KEY_ENTER = 28
KEY_LEFTCTRL = 29
KEY_A = 30
KEY_S = 31
KEY_D = 32
KEY_F = 33
KEY_G = 34
KEY_H = 35
KEY_J = 36
KEY_K = 37
KEY_L = 38
KEY_SEMICOLON = 39
KEY_APOSTROPHE = 40
KEY_GRAVE = 41
KEY_LEFTSHIFT = 42
KEY_BACKSLASH = 43
KEY_Z = 44
KEY_X = 45
KEY_C = 46
KEY_V = 47
KEY_B = 48
KEY_N = 49
KEY_M = 50
KEY_COMMA = 51
KEY_DOT = 52
KEY_SLASH = 53
KEY_RIGHTSHIFT = 54
KEY_LEFTALT = 56
KEY_SPACE = 57
KEY_CAPSLOCK = 58
KEY_UP = 103
KEY_LEFT = 105
KEY_RIGHT = 106
KEY_DOWN = 108
KEY_LEFTMETA = 125
KEY_DELETE = 111
KEY_102ND = 86
KEY_RIGHTALT = 100

# Key preview bubble: shows the character a held key typed, above the finger
PREVIEW_MIN_W, PREVIEW_W_RATIO, PREVIEW_H = 104.0, 1.5, 116.0
PREVIEW_GAP, PREVIEW_MARGIN = 10.0, 8.0


class Key:
    def __init__(
        self,
        label: str,
        code: int,
        rel_width: float = 1.0,
        shift_label: str | None = None,
        is_modifier: bool = False,
        special: str | None = None,
        alt_label: str | None = None,
    ) -> None:
        self.label = label
        self.code = code
        self.rel_width = rel_width
        self.shift_label = shift_label if shift_label is not None else label.upper()
        self.is_modifier = is_modifier
        self.special = special
        self.alt_label = alt_label
        self.is_letter = len(label) == 1 and label.isalpha() and self.shift_label == label.upper()
        self.has_sub_symbol = shift_label is not None and shift_label != label.upper()
        self.x = 0.0
        self.y = 0.0
        self.w = 0.0
        self.h = 0.0

    @property
    def is_character(self) -> bool:
        """Types one character (letters, digits, symbols): only these get a preview bubble, as on Gboard and iOS."""
        return len(self.label) == 1


def preview_rect(key: Key, screen_w: float, screen_h: float) -> tuple[float, float, float, float]:
    """(x, y, w, h) of the preview bubble: centred above the key and kept on screen. Without room above, it goes
    beside the key (right, else left); with no room there either, over the key's top."""
    m, gap = PREVIEW_MARGIN, PREVIEW_GAP
    w, h = min(max(key.w * PREVIEW_W_RATIO, PREVIEW_MIN_W), screen_w - 2 * m), PREVIEW_H
    x = min(max(key.x + key.w / 2.0 - w / 2.0, m), screen_w - m - w)
    if key.y - gap - h >= m:
        return x, key.y - gap - h, w, h
    y = min(max(key.y, m), screen_h - m - h)
    if key.x + key.w + gap + w <= screen_w - m:
        return key.x + key.w + gap, y, w, h
    if key.x - gap - w >= m:
        return key.x - gap - w, y, w, h
    return x, y, w, h


# Ce qu'affiche chaque disposition. Chaque touche : « bas », ou (bas, haut), ou (bas, haut, AltGr).
# Les codes sont des positions physiques : la console doit utiliser la même disposition (réglage « Clavier »).
LAYOUTS = {"fr": "AZERTY", "us": "QWERTY US", "es": "QWERTY ES", "de": "QWERTZ DE", "it": "QWERTY IT"}
current = "fr"
XKB_FILE = os.path.expanduser("~/.config/environment.d/90-clavier-fr.conf")  # nom gardé de l'installateur


def system_layout(path: str | None = None) -> str:
    """La disposition que la session de la console charge à son démarrage."""
    try:
        with open(path or XKB_FILE, encoding="utf-8") as f:
            name = f.read().partition("XKB_DEFAULT_LAYOUT=")[2].split()[0]
    except (OSError, IndexError):
        return "fr"
    return name if name in LAYOUTS else "fr"


NUMBER_CODES = (KEY_GRAVE, KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8, KEY_9, KEY_0, KEY_MINUS, KEY_EQUAL)
TOP_CODES = (KEY_Q, KEY_W, KEY_E, KEY_R, KEY_T, KEY_Y, KEY_U, KEY_I, KEY_O, KEY_P, KEY_LEFTBRACE, KEY_RIGHTBRACE)
HOME_CODES = (KEY_A, KEY_S, KEY_D, KEY_F, KEY_G, KEY_H, KEY_J, KEY_K, KEY_L, KEY_SEMICOLON, KEY_APOSTROPHE, KEY_BACKSLASH)
LOW_CODES = (KEY_102ND, KEY_Z, KEY_X, KEY_C, KEY_V, KEY_B, KEY_N, KEY_M, KEY_COMMA, KEY_DOT, KEY_SLASH)


def _letters(text: str) -> list:
    return list(text)


_DATA = {
    "fr": (
        [("²", "²"), ("&", "1"), ("é", "2", "~"), ('"', "3", "#"), ("'", "4", "{"), ("(", "5", "["), ("-", "6", "|"),
         ("è", "7", "`"), ("_", "8", "\\"), ("ç", "9", "^"), ("à", "0", "@"), (")", "°", "]"), ("=", "+", "}")],
        ["a", "z", ("e", None, "€"), *_letters("rtyuiop"), ("^", "¨"), ("$", "£", "¤")],
        [*_letters("qsdfghjklm"), ("ù", "%"), ("*", "µ")],
        [("<", ">"), *_letters("wxcvbn"), (",", "?"), (";", "."), (":", "/"), ("!", "§")],
    ),
    "us": (
        [("`", "~"), ("1", "!"), ("2", "@"), ("3", "#"), ("4", "$"), ("5", "%"), ("6", "^"), ("7", "&"), ("8", "*"),
         ("9", "("), ("0", ")"), ("-", "_"), ("=", "+")],
        [*_letters("qwertyuiop"), ("[", "{"), ("]", "}")],
        [*_letters("asdfghjkl"), (";", ":"), ("'", '"'), ("\\", "|")],
        [None, *_letters("zxcvbnm"), (",", "<"), (".", ">"), ("/", "?")],
    ),
    "es": (
        [("º", "ª", "\\"), ("1", "!", "|"), ("2", '"', "@"), ("3", "·", "#"), ("4", "$", "~"), ("5", "%"), ("6", "&", "¬"),
         ("7", "/"), ("8", "("), ("9", ")"), ("0", "="), ("'", "?"), ("¡", "¿")],
        ["q", "w", ("e", None, "€"), *_letters("rtyuiop"), ("`", "^", "["), ("+", "*", "]")],
        [*_letters("asdfghjklñ"), ("´", "¨", "{"), ("ç", "Ç", "}")],
        [("<", ">"), *_letters("zxcvbnm"), (",", ";"), (".", ":"), ("-", "_")],
    ),
    "de": (
        [("^", "°"), ("1", "!"), ("2", '"', "²"), ("3", "§", "³"), ("4", "$"), ("5", "%"), ("6", "&"), ("7", "/", "{"),
         ("8", "(", "["), ("9", ")", "]"), ("0", "=", "}"), ("ß", "?", "\\"), ("´", "`")],
        [("q", None, "@"), "w", ("e", None, "€"), *_letters("rtzuiop"), "ü", ("+", "*", "~")],
        [*_letters("asdfghjklöä"), ("#", "'")],
        [("<", ">", "|"), *_letters("yxcvbn"), ("m", None, "µ"), (",", ";"), (".", ":"), ("-", "_")],
    ),
    "it": (
        [("\\", "|"), ("1", "!"), ("2", '"'), ("3", "£"), ("4", "$"), ("5", "%"), ("6", "&"), ("7", "/"), ("8", "("),
         ("9", ")"), ("0", "="), ("'", "?"), ("ì", "^")],
        ["q", "w", ("e", None, "€"), *_letters("rtyuiop"), ("è", "é", "["), ("+", "*", "]")],
        [*_letters("asdfghjkl"), ("ò", "ç", "@"), ("à", "°", "#"), ("ù", "§")],
        [("<", ">"), *_letters("zxcvbnm"), (",", ";"), (".", ":"), ("-", "_")],
    ),
}


def _keys(specs, codes) -> list[Key]:
    out = []
    for spec, code in zip(specs, codes):
        if spec is None:
            continue  # cette disposition n'a pas cette touche
        label, shift, alt = (spec, None, None) if isinstance(spec, str) else (*spec, None)[:3]
        out.append(Key(label, code, 1.0, shift, alt_label=alt))
    return out


def create_qwerty_rows(name: str | None = None) -> list[list[Key]]:
    numbers, top, home, low = _DATA.get(name or current, _DATA["fr"])
    return [
        [*_keys(numbers, NUMBER_CODES), Key('Effacer', KEY_BACKSPACE, 1.5)],
        [Key('Tab', KEY_TAB, 1.3), *_keys(top, TOP_CODES), Key('Entrée', KEY_ENTER, 1.4)],
        [Key('Échap', KEY_ESC, 1.5), *_keys(home, HOME_CODES)],
        [
            Key('Maj', KEY_LEFTSHIFT, 1.3, is_modifier=True, special='shift'),
            *_keys(low, LOW_CODES),
            Key('Maj', KEY_RIGHTSHIFT, 1.6, is_modifier=True, special='shift'),
        ],
        [
            Key('Ctrl', KEY_LEFTCTRL, 1.2, is_modifier=True, special='ctrl'),
            Key('Win', KEY_LEFTMETA, 1.1, is_modifier=True, special='super'),
            Key('Alt', KEY_LEFTALT, 1.1, is_modifier=True, special='alt'),
            Key('Espace', KEY_SPACE, 4.0),
            Key('AltGr', KEY_RIGHTALT, 1.3, is_modifier=True, special='altgr'),
            Key('Left', KEY_LEFT, 1.0),
            Key('Up', KEY_UP, 1.0),
            Key('Down', KEY_DOWN, 1.0),
            Key('Right', KEY_RIGHT, 1.0),
        ],
    ]


class KeyboardLayout:
    """Calculates key positions and handles hit testing."""

    def __init__(self, x: float, y: float, width: float, height: float) -> None:
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.rows = create_qwerty_rows()
        self.shift_active = False
        self.caps_lock = False
        self.last_shift_time = 0.0
        self.ctrl_active = False
        self.alt_active = False
        self.altgr_active = False
        self.layout_keys()

    def set_layout(self, name: str) -> None:
        global current
        current = name if name in LAYOUTS else "fr"
        self.rows = create_qwerty_rows()
        self.layout_keys()

    def update_bounds(self, x: float, y: float, width: float, height: float) -> None:
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.layout_keys()

    def layout_keys(self) -> None:
        margin_x = 12.0
        margin_y = 10.0
        gap = 8.0
        avail_w = self.width - 2 * margin_x
        avail_h = self.height - 2 * margin_y

        num_rows = len(self.rows)
        row_h = (avail_h - (num_rows - 1) * gap) / num_rows

        cur_y = self.y + margin_y
        for row in self.rows:
            total_rel = sum(k.rel_width for k in row)
            num_keys = len(row)
            row_avail_w = avail_w - (num_keys - 1) * gap
            unit_w = row_avail_w / total_rel

            cur_x = self.x + margin_x
            for k in row:
                k.x = cur_x
                k.y = cur_y
                k.w = k.rel_width * unit_w
                k.h = row_h
                cur_x += k.w + gap

            cur_y += row_h + gap

    def hit_test(self, px: float, py: float) -> Key | None:
        if not (self.x <= px <= self.x + self.width and self.y <= py <= self.y + self.height):
            return None
        for row in self.rows:
            for k in row:
                if k.x <= px <= k.x + k.w and k.y <= py <= k.y + k.h:
                    return k
        return None
