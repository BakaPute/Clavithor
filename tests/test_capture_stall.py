"""L'image de l'écran du haut bloquée : reconnue, et débloquée sans gêner un écran immobile."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import capture_stall  # noqa: E402


class World:
    def __init__(self, answers=True):
        self.now, self.pokes, self.meetings, self.due, self.answers = 100.0, 0, 0, [], answers
        self.watch = capture_stall.Watch(self.poke, lambda: self.now, lambda: self.meetings, self.ask)

    def poke(self):
        self.pokes += 1
        if self.answers:
            self.due.append(self.now + 0.05)

    def ask(self):
        self.meetings += 1

    def run(self, seconds, every=None):
        """Le temps passe ; every : l'écart entre deux images du jeu. Rend les moments où il faut lâcher."""
        end, left, frame, step = self.now + seconds, [], self.now, self.now
        while self.now < end:
            self.now += 0.01
            if every and self.now >= frame:
                frame += every
                self.watch.saw()
            while self.due and self.due[0] <= self.now:
                self.due.pop(0)
                self.watch.saw()
            if self.now >= step:
                step += 0.25
                if self.watch.step():
                    left.append(round(self.now - end + seconds, 2))
        return left


def test_a_game_that_runs_is_left_alone():
    for every in (1 / 60, 1 / 20, 0.12):
        world = World()
        assert world.run(20, every) == [] and world.pokes == 0


def test_a_still_screen_is_not_a_blocked_one_and_is_asked_less_and_less():
    world = World()
    world.run(2, 0.02)
    assert world.run(60) == [] and world.pokes < 12


def test_a_blocked_picture_is_released_quickly_then_without_insisting():
    world = World(answers=False)
    world.run(2, 0.02)
    first = world.run(3)
    assert len(first) == 1 and first[0] < 1.8 and world.meetings == 1
    assert len(world.run(120)) < 8                             # rien n'y fait : de plus en plus rarement


def test_one_picture_a_second_is_also_blocked():
    world = World(answers=False)
    world.run(2, 0.02)
    left = world.run(6, 1.0)
    assert left and left[0] < 3


def test_everyone_leaves_together():
    a, b = World(), World()
    a.run(1, 0.02)
    a.meetings = b.meetings = 1                                # l'autre programme donne rendez-vous
    assert len(a.run(0.5, 0.02)) == 1 and a.run(2, 0.02) == []
