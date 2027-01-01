"""L'image de l'écran du haut bloquée : reconnue, et débloquée sans gêner un écran immobile."""
import subprocess
import sys
from pathlib import Path

import pytest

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


DUMP = """[{"id": 102, "type": "PipeWire:Interface:Node", "info": {"state": "running", "props": {"node.name": "gamescope", "media.class": "Video/Source"}}},
 {"id": 88, "type": "PipeWire:Interface:Node", "info": {"state": "running", "props": {"node.name": "gamescope", "media.class": "Video/Source"},
  "params": {"EnumFormat": [{"size": {"width": 1240, "height": 1080}}]}}},
 {"id": 73, "type": "PipeWire:Interface:Node", "info": {"state": "suspended", "props": {"node.name": "gamescope", "media.class": "Video/Source"}}},
 {"id": 60, "type": "PipeWire:Interface:Node", "info": {"state": "running", "props": {"node.name": "haut-parleur", "media.class": "Audio/Sink"}}},
 {"id": 9, "type": "PipeWire:Interface:Client", "info": null}]"""


def fake_pipewire(tmp_path, monkeypatch, dump=DUMP):
    """Les commandes de PipeWire, sans jamais lancer les vraies. dump=None : elles n'existent pas."""
    told = []

    def run(cmd, **_):
        if dump is None:
            raise FileNotFoundError(cmd[0])
        if cmd[0] == "pw-dump":
            return subprocess.CompletedProcess(cmd, 0, dump, "")
        told.append(cmd)
    monkeypatch.setattr(capture_stall.subprocess, "run", run)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    return told


class Frozen:
    def __init__(self, told):
        self.told, self.killed = told, None

    def kill(self):
        self.killed = list(self.told)


@pytest.mark.parametrize("bottom", [True, False])
def test_gamescope_is_paused_before_a_frozen_capture_is_killed(tmp_path, monkeypatch, bottom):
    """Killed while gamescope draws for it, a capture can take gamescope down, and the game with it."""
    told = fake_pipewire(tmp_path, monkeypatch)
    proc = Frozen(told)
    capture_stall.kill(proc, bottom)                                          # une case ne filme que l'écran du haut
    wanted = ["102", "88"] if bottom else ["102"]
    assert proc.killed == [["pw-cli", "send-command", i, "Pause", "{}"] for i in wanted]   # avant, et seulement ce qui filme
    assert capture_stall.asked_at()                                             # puis tout le monde repart


def test_a_frozen_capture_is_killed_even_without_pipewire(tmp_path, monkeypatch):
    for dump in (None, "", "pas du json", '{"a": 1}', "[1, null]"):
        proc = Frozen(fake_pipewire(tmp_path, monkeypatch, dump))
        capture_stall.kill(proc)
        assert proc.killed == []


def test_every_frozen_capture_is_killed_that_way():
    import pathlib
    import re
    code = pathlib.Path(capture_stall.__file__).parent
    for name in ("mirror.py", "kvm_control.py"):
        assert not re.search(r"proc\.kill\(\)", (code / name).read_text()), name
    server = (code / "kvm_server.py").read_text()
    assert server.count("os._exit(") == server.count("capture_stall.hold()") == 2
    assert (code / "mirror.py").read_text().count("capture_stall.kill, args=(self.proc, False)") == 1
    assert (code / "mirror.py").read_text().count("capture_stall.kill(proc, False)") == 1
