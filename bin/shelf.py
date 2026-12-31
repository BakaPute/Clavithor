"""La liste des jeux qu'on fait glisser : une liste, un carrousel ou une grille. Que de la géométrie, sans dessin."""
from __future__ import annotations

VIEWS = {"list": "Liste", "carousel": "Carrousel", "grid2": "Grille, 2 lignes", "grid3": "Grille, 3 lignes"}
DRAG_PX = 16.0      # en deçà, c'est un toucher
FRICTION = 3.2      # par seconde : l'élan s'éteint en une seconde environ
STOP_PX_S = 40.0
PULL = 11.0         # par seconde : vitesse à laquelle la liste rejoint sa place


class Shelf:
    def __init__(self, x: float, y: float, w: float, h: float) -> None:
        self.x, self.y, self.w, self.h = x, y, w, h
        self.view, self.count = "list", 0
        self.offset, self.speed = 0.0, 0.0
        self.goal: float | None = None
        self.finger: list | None = None  # [x, y, décalage de départ, a glissé, dernière position, son heure]

    # -- géométrie ----------------------------------------------------------------------------------------
    @property
    def upright(self) -> bool:
        return self.view == "list"

    @property
    def lines(self) -> int:
        return {"grid2": 2, "grid3": 3}.get(self.view, 1)

    @property
    def pitch(self) -> float:
        """D'un élément au suivant, dans le sens du glissement."""
        return {"list": 80.0, "carousel": 236.0}.get(self.view) or (self.h - 16 + 14) / self.lines

    @property
    def limit(self) -> float:
        if self.view == "carousel":
            return max(0.0, (self.count - 1) * self.pitch)
        columns = -(-self.count // self.lines)
        return max(0.0, columns * self.pitch - (8.0 if self.upright else 14.0) - (self.h if self.upright else self.w))

    def place(self, i: int) -> tuple[float, float, float, float]:
        """Le rectangle de l'élément i à l'écran."""
        if self.view == "list":
            return self.x, self.y + i * self.pitch - self.offset, self.w - 18, self.pitch - 8
        if self.view == "carousel":
            away = i * self.pitch - self.offset
            near = max(0.0, 1.0 - abs(away) / self.pitch)
            size = 176.0 + 94.0 * near
            shift = 26.0 * max(-1.0, min(1.0, away / self.pitch))  # le jeu du milieu, plus grand, écarte ses voisins
            return self.x + self.w / 2 + away + shift - size / 2, self.y + 146 - size / 2, size, size
        size = self.pitch - 14
        return self.x + (i // self.lines) * self.pitch - self.offset, self.y + (i % self.lines) * self.pitch, size, size

    def seen(self) -> list[int]:
        return [i for i in range(self.count) if self._visible(*self.place(i))]

    def _visible(self, x, y, w, h) -> bool:
        return x + w > self.x and x < self.x + self.w and y + h > self.y and y < self.y + self.h

    def has(self, x: float, y: float) -> bool:
        return self.count > 0 and self.x <= x <= self.x + self.w and self.y <= y <= self.y + self.h

    def at(self, x: float, y: float) -> int | None:
        if not self.has(x, y):
            return None
        for i in self.seen():
            px, py, pw, ph = self.place(i)
            if px <= x <= px + pw and py <= y <= py + ph + (self.h if self.view == "carousel" else 0):
                return i
        return None

    @property
    def middle(self) -> int:
        """Carrousel : l'élément au centre."""
        return min(max(0, round(self.offset / self.pitch)), max(0, self.count - 1))

    # -- mouvement ----------------------------------------------------------------------------------------
    def setup(self, view: str, count: int) -> bool:
        changed = (view, count) != (self.view, self.count)
        if view != self.view:
            self.offset, self.speed, self.goal, self.finger = 0.0, 0.0, None, None
        self.view, self.count = view if view in VIEWS else "list", count
        if not self.finger:
            self.offset = min(max(0.0, self.offset), self.limit)
        return changed

    def reveal(self, i: int, smooth: bool) -> None:
        """Amener l'élément i sous les yeux ; au centre pour le carrousel."""
        if self.view == "carousel":
            goal = i * self.pitch
        else:
            start, room = (i // self.lines) * self.pitch, self.h if self.upright else self.w
            goal = min(max(self.offset, start + self.pitch - room), start)
        goal = min(max(0.0, goal), self.limit)
        self.speed = 0.0
        if smooth:
            self.goal = goal
        else:
            self.offset, self.goal = goal, None

    def down(self, x: float, y: float, now: float) -> None:
        moving = self.moving and abs(self.speed) > 200
        self.speed, self.goal = 0.0, None
        # un doigt posé sur une liste lancée l'arrête, sans choisir ce qui passait dessous
        self.finger = [x, y, self.offset, moving, y if self.upright else x, now]

    def move(self, x: float, y: float, now: float) -> None:
        if not self.finger:
            return
        x0, y0, start, dragged, last, then = self.finger
        along, across = (y - y0, x - x0) if self.upright else (x - x0, y - y0)
        if not dragged:
            if max(abs(along), abs(across)) < DRAG_PX:
                return
            self.finger[3] = True
        at = start - along
        over = min(0.0, at) or max(0.0, at - self.limit)
        self.offset = at - over + over * 0.35  # au bout, la liste résiste
        here = y if self.upright else x
        if now > then:
            self.speed = 0.6 * -(here - last) / (now - then) + 0.4 * self.speed
            self.finger[4], self.finger[5] = here, now

    def up(self, now: float) -> bool:
        """Vrai si c'était un simple toucher."""
        if not self.finger:
            return False
        dragged, then = self.finger[3], self.finger[5]
        self.finger = None
        if not dragged:
            return True
        if now - then > 0.08:  # le doigt s'est arrêté avant de se lever
            self.speed = 0.0
        self.speed = min(6000.0, max(-6000.0, self.speed))
        if not self.upright or not 0 <= self.offset <= self.limit:  # s'arrêter pile sur un élément
            stop = min(max(0.0, self.offset + self.speed / FRICTION), self.limit)
            near = round(stop / self.pitch) * self.pitch
            self.goal, self.speed = self.limit if self.limit - stop < abs(stop - near) else min(near, self.limit), 0.0
        return False

    @property
    def moving(self) -> bool:
        return self.goal is not None or abs(self.speed) > 0

    def step(self, dt: float) -> bool:
        """Avance le mouvement. Faux quand tout est arrêté."""
        if self.finger:
            return False
        if self.goal is not None:
            gap = self.goal - self.offset
            self.offset += gap * min(1.0, PULL * dt)
            if abs(self.goal - self.offset) < 0.6:
                self.offset, self.goal = self.goal, None
        elif self.speed:
            self.offset += self.speed * dt
            self.speed *= max(0.0, 1.0 - FRICTION * dt)
            if not 0 <= self.offset <= self.limit:
                self.offset, self.speed = min(max(0.0, self.offset), self.limit), 0.0
            elif abs(self.speed) < STOP_PX_S:
                self.speed = 0.0
        return self.moving
