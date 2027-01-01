"""Tout ce qu'une case de l'écran du bas peut faire, rangé par type. Une action est un court texte :

  k:30         touche du clavier (code Linux)         m:left, m:up…   bouton ou molette de la souris
  v:left…      bouger la souris                       g:South…        bouton de la manette
  s:L:up       stick dans une direction               y:left…         gyroscope, de la 1.4.0 : sans effet
  p:0.51,0.32  toucher un point de l'écran du haut    a:page:map      action d'OmniThor
"""
from __future__ import annotations

import re

MOUSE = {"left": "Clic gauche", "right": "Clic droit", "middle": "Clic milieu", "up": "Molette haut", "down": "Molette bas",
         "wleft": "Molette gauche", "wright": "Molette droite"}
MOVES = {"up": "Souris haut", "down": "Souris bas", "left": "Souris gauche", "right": "Souris droite"}
BUTTONS = {"South": "A", "East": "B", "West": "X", "North": "Y", "LeftBumper": "L1", "RightBumper": "R1", "LeftTrigger": "L2",
           "RightTrigger": "R2", "LeftStick": "L3", "RightStick": "R3", "LeftPaddle1": "L4", "LeftPaddle2": "L5",
           "RightPaddle1": "R4", "RightPaddle2": "R5", "DPadUp": "Croix haut", "DPadDown": "Croix bas", "DPadLeft": "Croix gauche",
           "DPadRight": "Croix droite", "Start": "Start", "Select": "Select", "Guide": "Steam", "QuickAccess": "Menu rapide"}
STICK = {"up": "haut", "down": "bas", "left": "gauche", "right": "droite"}
TURNS = {"up": "Pencher vers le haut", "down": "Pencher vers le bas", "left": "Tourner à gauche", "right": "Tourner à droite",
         "rollleft": "Rouler à gauche", "rollright": "Rouler à droite"}
ACTIONS = {"a:steam": "Menu Steam", "a:quick": "Menu rapide", "a:page:trackpad": "Ouvrir le pavé", "a:page:keyboard": "Ouvrir le clavier", "a:page:map": "Ouvrir la carte",
           "a:page:dash": "Ouvrir les infos", "a:page:game": "Ouvrir la page Jeu", "a:off": "Éteindre l'écran du bas"}
KEYPAD = ((("7", 71), ("8", 72), ("9", 73), ("/", 98)), (("4", 75), ("5", 76), ("6", 77), ("*", 55)),
          (("1", 79), ("2", 80), ("3", 81), ("-", 74)), (("0", 82), (".", 83), ("Entrée", 96), ("+", 78)))
KEYPAD_NAMES = {code: name for row in KEYPAD for name, code in row}
EXTRA_KEYS = (*((f"F{i}", 58 + i) for i in range(1, 11)), ("F11", 87), ("F12", 88), ("Inser", 110), ("Suppr", 111), ("Début", 102),
              ("Fin", 107), ("Page haut", 104), ("Page bas", 109))
MEDIA = (("Volume +", 115), ("Volume -", 114), ("Muet", 113), ("Lecture", 164), ("Précédent", 165), ("Suivant", 163))
READY = (("Menu Steam", ("a:steam",)), ("Menu rapide", ("a:quick",)), ("Capture", ("k:88",)), ("Alt + Tab", ("k:56", "k:15")),
         ("Copier", ("k:29", "k:46")), ("Coller", ("k:29", "k:47")), ("Fermer", ("k:56", "k:62")), ("Plein écran", ("k:87",)))
NAMES = {**dict((c, n) for n, c in EXTRA_KEYS), **dict((c, n) for n, c in MEDIA), 103: "Haut", 108: "Bas", 105: "Gauche", 106: "Droite"}

TYPES = (("keyboard", "Clavier", "Lettres, chiffres, F1 à F12, Ctrl, Alt…", "keyboard"),
         ("keypad", "Pavé numérique", "Les chiffres et les opérations", "select"),
         ("mouse", "Souris", "Clics, molette, mouvements", "trackpad"),
         ("pad", "Manette", "Boutons, croix, sticks et gâchettes", "game"),
         ("touch", "Tactile", "Pavé tactile, point ou zone du haut", "top"),
         ("map", "Carte", "La mini-carte du jeu", "windows"),
         ("view", "Écran du haut", "N'importe quel morceau du jeu, en direct", "camera"),
         ("info", "Infos", "Températures, FPS, batterie, heure…", "dash"),
         ("macro", "Macro", "Une suite d'appuis, enregistrée ou montée", "play"),
         ("other", "Autre", "Raccourcis, son, pages d'OmniThor", "quick"))
MIXED = ("keyboard", "keypad", "mouse", "pad", "other")  # ceux qui se combinent


def ready_name(items) -> str:
    """Le nom d'un raccourci tout prêt, s'il s'agit de l'un d'eux."""
    return next((name for name, ready in READY if tuple(items) == ready), "")


def valid(item) -> bool:
    if not isinstance(item, str):
        return False
    kind, _, rest = item.partition(":")
    if kind == "k":
        return rest.isdigit() and 0 < int(rest) < 248
    if kind == "s":
        side, _, way = rest.partition(":")
        return side in ("L", "R") and way in STICK
    if kind == "p":
        return point(item) is not None
    return item in ACTIONS if kind == "a" else rest in {"m": MOUSE, "v": MOVES, "g": BUTTONS, "y": TURNS}.get(kind, ())


def point(item: str) -> tuple[float, float] | None:
    found = re.fullmatch(r"p:([01]\.\d{1,4}),([01]\.\d{1,4})", item)
    if not found:
        return None
    x, y = float(found[1]), float(found[2])
    return (x, y) if x <= 1 and y <= 1 else None


def label(item: str, key_name=lambda code: str(code), tr=lambda text: text) -> str:
    kind, _, rest = item.partition(":")
    if kind == "k":
        code = int(rest)
        if code in KEYPAD_NAMES:
            return tr("Num") + " " + tr(KEYPAD_NAMES[code])
        return tr(NAMES[code]) if code in NAMES else key_name(code)
    if kind == "s":
        side, _, way = rest.partition(":")
        return tr("Stick gauche" if side == "L" else "Stick droit") + " " + tr(STICK[way])
    if kind == "p":
        return tr("Point du haut")
    return tr({"m": MOUSE, "v": MOVES, "g": BUTTONS, "y": TURNS}[kind][rest] if kind != "a" else ACTIONS[item])
