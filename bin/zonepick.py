"""Choisir une zone, ou un point, sur l'image de l'écran du haut, avec un zoom. Partagé par la carte et les touches perso."""
from __future__ import annotations

import math

import mirror
import ui as U  # utilisé seulement une fois ui chargé en entier

AREA_H = 681.75  # 16:9 sur la largeur de l'écran du bas
ZOOM_MAX = 8.0
GRIP = 70.0
SHAPE = (1920, 1080)
CORNERS = (("tl", "Haut gauche", (0.0, 0.0)), ("tr", "Haut droite", (0.76, 0.0)), ("bl", "Bas gauche", (0.0, 0.6)), ("br", "Bas droite", (0.76, 0.6)))


class ZonePicker:
    def __init__(self, box=None, point: bool = False, round_: bool = False) -> None:
        self.point = point
        self.box = mirror.clean_box(box) if box else [0.76, 0.0, 0.24, 0.4]
        if point:  # le point est le coin haut gauche de box
            self.box = [box[0], box[1], 0.0, 0.0] if box else [0.5, 0.5, 0.0, 0.0]
        self.round, self.resize = round_, False
        self.view = [0.0, 0.0, 1.0, 1.0]     # la partie de l'écran du haut qu'on voit
        self.fingers: dict[int, tuple[float, float]] = {}
        self._grab: tuple | None = None      # (ce qui est tenu, zone au départ, vue au départ, x, y)
        self._pinch: tuple | None = None     # (écart, centre dans l'image, vue au départ)
        if box:
            self.frame()

    @property
    def area(self) -> tuple[float, float, float, float]:
        return U.M, 92.0, U.W - 2 * U.M, AREA_H

    @property
    def size(self) -> tuple[int, int]:
        return mirror.fit([0, 0, 1, 1], self.area[2], self.area[3])

    @property
    def zoom(self) -> float:
        return 1 / self.view[2]

    # -- vue ----------------------------------------------------------------------------------------------
    def _look(self, x: float, y: float, side: float) -> None:
        side = min(1.0, max(1 / ZOOM_MAX, side))
        self.view = [min(1 - side, max(0.0, x)), min(1 - side, max(0.0, y)), side, side]

    def scale(self, factor: float) -> None:
        """Zoome autour de la zone choisie."""
        x, y, w, h = self.box
        side = min(1.0, max(1 / ZOOM_MAX, self.view[2] / factor))
        self._look(x + w / 2 - side / 2, y + h / 2 - side / 2, side)

    def frame(self) -> None:
        x, y, w, h = self.box
        side = 0.3 if self.point else min(1.0, max(w, h) / 0.62)
        self._look(x + w / 2 - side / 2, y + h / 2 - side / 2, side)

    def to_screen(self, x: float, y: float) -> tuple[float, float]:
        ax, ay, aw, ah = self.area
        return ax + (x - self.view[0]) / self.view[2] * aw, ay + (y - self.view[1]) / self.view[3] * ah

    def to_image(self, x: float, y: float) -> tuple[float, float]:
        ax, ay, aw, ah = self.area
        return self.view[0] + (x - ax) / aw * self.view[2], self.view[1] + (y - ay) / ah * self.view[3]

    def _set(self, box) -> None:
        self.box = [min(1.0, max(0.0, round(box[0], 4))), min(1.0, max(0.0, round(box[1], 4))), 0.0, 0.0] if self.point else mirror.clean_box(box)

    def nudge(self, way: str) -> None:
        """Un pas fin : un pixel de l'écran du haut au plus fort zoom."""
        dx, dy = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}[way]
        dx, dy = (d * max(1 / total, self.view[2] / 260) for d, total in zip((dx, dy), SHAPE))
        x, y, w, h = self.box
        self._set([x, y, w + dx, h + dy] if self.resize and not self.point else [x + dx, y + dy, w, h])

    # -- doigts -------------------------------------------------------------------------------------------
    def down(self, tid: int, x: float, y: float) -> bool:
        ax, ay, aw, ah = self.area
        if not (ax <= x <= ax + aw and ay <= y <= ay + ah) or len(self.fingers) >= 2:
            return False
        self.fingers[tid] = (x, y)
        if len(self.fingers) == 2:  # deux doigts : zoom et déplacement de l'image
            self._grab = None
            self._start_pinch()
            return True
        if self.point:
            self._set([*self.to_image(x, y), 0, 0])
            self._grab = ("point", list(self.box), list(self.view), x, y)
            return True
        bx, by, bw, bh = self.box
        (left, top), (right, bottom) = self.to_screen(bx, by), self.to_screen(bx + bw, by + bh)
        grip = min(GRIP, max(34.0, min(right - left, bottom - top) * 0.42))
        near = min(((math.hypot(x - cx, y - cy), hold) for hold, cx, cy in
                    (("tl", left, top), ("tr", right, top), ("bl", left, bottom), ("br", right, bottom))), key=lambda c: c[0])
        hold = near[1] if near[0] < grip else "move" if left < x < right and top < y < bottom else "look"
        self._grab = (hold, list(self.box), list(self.view), x, y)
        return True

    def _start_pinch(self) -> None:
        (x1, y1), (x2, y2) = self.fingers.values()
        self._pinch = (max(30.0, math.hypot(x2 - x1, y2 - y1)), self.to_image((x1 + x2) / 2, (y1 + y2) / 2), self.view[2])

    def move(self, tid: int, x: float, y: float) -> None:
        if tid not in self.fingers:
            return
        self.fingers[tid] = (x, y)
        ax, ay, aw, ah = self.area
        if len(self.fingers) == 2 and self._pinch:
            (x1, y1), (x2, y2) = self.fingers.values()
            gap, (ix, iy), side0 = self._pinch
            side = min(1.0, max(1 / ZOOM_MAX, side0 * gap / max(30.0, math.hypot(x2 - x1, y2 - y1))))
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            self._look(ix - (cx - ax) / aw * side, iy - (cy - ay) / ah * side, side)  # le point pincé reste sous les doigts
            return
        if not self._grab:
            return
        hold, (bx, by, bw, bh), view, x0, y0 = self._grab
        dx, dy = (x - x0) / aw * view[2], (y - y0) / ah * view[3]
        if hold == "point":
            self._set([*self.to_image(x, y), 0, 0])
        elif hold == "look":  # à côté du cadre : on déplace l'image
            self._look(view[0] - dx, view[1] - dy, view[2])
        elif hold == "move":
            self._set([bx + dx, by + dy, bw, bh])
        else:
            sides = [bx, by, bx + bw, by + bh]
            i, j = (0 if "l" in hold else 2), (1 if "t" in hold else 3)
            sides[i], sides[j] = min(1.0, max(0.0, sides[i] + dx)), min(1.0, max(0.0, sides[j] + dy))
            self._set([min(sides[0], sides[2]), min(sides[1], sides[3]), abs(sides[2] - sides[0]), abs(sides[3] - sides[1])])

    def up(self, tid: int) -> None:
        self.fingers.pop(tid, None)
        self._pinch = self._grab = None  # le doigt restant ne reprend rien : pas de saut

    # -- outils et dessin ---------------------------------------------------------------------------------
    def tools(self, y: float = 788.0) -> list:
        """La rangée sous l'image : les coins au départ, le réglage fin une fois zoomé."""
        width = U.W - 2 * U.M
        if self.zoom < 1.02 and not self.point:
            step = (width + 10) / 5

            def corner(at) -> None:
                self._set([*at, 0.24, 0.4])
                self.frame()
            out = [U.Widget("zc_" + key, U.M + i * step, y, step - 10, 76, "button", name, lambda at=at: corner(at))
                   for i, (key, name, at) in enumerate(CORNERS)]
            return out + [U.Widget("z_in", U.M + 4 * step, y, step - 10, 76, "button", "Zoom +", lambda: self.scale(1.6))]
        out, x = [], U.M
        cells = [("z_out", 118, "Zoom -", lambda: self.scale(1 / 1.6), ""), ("z_in", 118, "Zoom +", lambda: self.scale(1.6), ""),
                 ("z_frame", 150, "Recentrer", self.frame, "")]
        cells += [("z_" + way, 118, "", lambda way=way: self.nudge(way), icon) for way, icon in
                  (("left", "arrow105"), ("up", "arrow103"), ("down", "arrow108"), ("right", "arrow106"))]
        for wid, w, name, act, icon in cells:
            out.append(U.Widget(wid, x, y, w, 76, "button", name, act, icon=icon))
            x += w + 10
        if not self.point:
            out.append(U.Widget("z_mode", x, y, U.W - U.M - x, 76, "button", "Flèches : taille" if self.resize else "Flèches : place",
                                lambda: setattr(self, "resize", not self.resize)))
        return out

    def draw(self, cr, picture, shown_box, accent, waiting: str) -> None:
        ax, ay, aw, ah = self.area
        cr.save()
        cr.rectangle(ax, ay, aw, ah)
        cr.clip()
        if picture and shown_box:
            # l'image suit le doigt tout de suite ; la capture nette de la nouvelle vue arrive juste après
            (left, top), (right, bottom) = (self.to_screen(shown_box[0], shown_box[1]),
                                            self.to_screen(shown_box[0] + shown_box[2], shown_box[1] + shown_box[3]))
            cr.save()
            cr.translate(left, top)
            cr.scale((right - left) / picture.get_width(), (bottom - top) / picture.get_height())
            cr.set_source_surface(picture, 0, 0)
            cr.paint()
            cr.restore()
        else:
            U.text(cr, waiting, U.W / 2, ay + ah / 2, 26, U.SUB, bold=False, max_w=aw - 60)
        bx, by, bw, bh = self.box
        (x, y), (x2, y2) = self.to_screen(bx, by), self.to_screen(bx + bw, by + bh)
        cr.set_source_rgb(*accent)
        if self.point:
            cr.set_line_width(4)
            cr.arc(x, y, 26, 0, 2 * math.pi)
            cr.stroke()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                cr.move_to(x + dx * 12, y + dy * 12)
                cr.line_to(x + dx * 44, y + dy * 44)
            cr.stroke()
        else:
            cr.rectangle(ax, ay, aw, ah)
            cr.rectangle(x2, y, x - x2, y2 - y)  # en sens inverse : un trou
            cr.set_source_rgba(0, 0, 0, 0.6)
            cr.fill()
            cr.set_source_rgb(*accent)
            cr.set_line_width(4)
            cr.rectangle(x, y, x2 - x, y2 - y)
            cr.stroke()
            if self.round:
                cr.save()
                cr.translate((x + x2) / 2, (y + y2) / 2)
                cr.scale(max(1, (x2 - x) / 2), max(1, (y2 - y) / 2))
                cr.arc(0, 0, 1, 0, 2 * math.pi)
                cr.restore()
                cr.stroke()
            for cx, cy in ((x, y), (x2, y), (x, y2), (x2, y2)):
                cr.arc(cx, cy, 15, 0, 2 * math.pi)
                cr.fill()
        cr.restore()
        if self.zoom > 1.02:
            U.rrect(cr, ax + aw - 104, ay + 12, 92, 42, 21)
            cr.set_source_rgba(0, 0, 0, 0.72)
            cr.fill()
            U.text(cr, f"× {self.zoom:.1f}", ax + aw - 58, ay + 33, 22, U.TXT)
