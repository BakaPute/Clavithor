"""Où écrire les mesures d'une case, et à quelle taille : la plus grande qui tient. Sans dessin."""
from __future__ import annotations

from typing import Callable, NamedTuple

READABLE, LABEL_MIN, UNIT_MIN = 19.0, 14.0, 14.0  # en dessous, on montre moins de mesures plutôt que plus petit
BIGGEST = 120.0


class Cell(NamedTuple):
    x: float
    y: float
    w: float
    h: float
    unit: float  # taille de l'unité, 0 si elle n'a pas la place


class Plan(NamedTuple):
    size: float    # des nombres, la même partout
    label: float   # des noms
    beside: bool   # le nom à côté du nombre, sinon au-dessus
    cells: list[Cell]


def _fit(w: float, h: float, items, wide, beside: bool, units: bool, label_min: float) -> tuple[float, float]:
    """(taille des nombres, des noms) qui tient dans une cellule pour toutes les mesures. units : avec leur unité."""
    edge = min(16.0, w * 0.08)

    def number(room: float, size: float) -> float:
        for value, unit, _ in items:
            if units and unit:  # l'unité fait la moitié du nombre, sans devenir illisible
                half = room / max(0.1, wide(value, True) + 0.18 + 0.5 * wide(unit, False))
                size = min(size, half if half * 0.5 >= UNIT_MIN else (room - UNIT_MIN * wide(unit, False)) / max(0.1, wide(value, True) + 0.18))
            else:
                size = min(size, room / max(0.1, wide(value, True)))
        return size

    if beside:
        size = min(BIGGEST / 2, h * 0.62)
        label = max(label_min, size * 0.72)
        named = max(wide(name, False) for _, _, name in items)
        return number(w - 16 - label * (0.8 + named), size), label
    label = max(label_min, min(30.0, h * 0.2))
    for _, _, name in items:
        label = min(label, (w - edge) / max(0.1, wide(name, False)))
    return (number(w - edge, min(BIGGEST, (h - label) * 0.72)), label) if label >= label_min else (0.0, label)


def _best(w: float, h: float, items, wide, units: bool, label_min: float) -> Plan:
    best = Plan(0.0, label_min, False, [])
    for columns in range(1, len(items) + 1):
        cw, ch = w / columns, h / -(-len(items) // columns)
        for beside in (False, True):
            size, label = _fit(cw, ch, items, wide, beside, units, label_min)
            if size <= best.size:
                continue
            cells = []
            for i, (_, unit, _) in enumerate(items):
                in_row = columns if beside else min(columns, len(items) - i // columns * columns)  # une rangée incomplète est centrée
                left = (w - in_row * cw) / 2 + i % columns * cw
                cells.append(Cell(left, i // columns * ch, cw, ch, max(UNIT_MIN, size * 0.5) if units and unit else 0.0))
            best = Plan(size, label, beside, cells)
    return best


def plan(w: float, h: float, items: list[tuple[str, str, str]], wide: Callable[[str, bool], float]) -> Plan:
    """items : (nombre, unité, nom). wide(texte, gras) : sa largeur pour une taille de 1."""
    for count in range(len(items), 0, -1):
        for units in (True, False):
            found = _best(w, h, items[:count], wide, units, LABEL_MIN)
            if found.size >= READABLE:
                return found
    return _best(w, h, items[:1], wide, False, 8.0) if items else Plan(0.0, LABEL_MIN, False, [])
