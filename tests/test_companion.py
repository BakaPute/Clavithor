"""Mini-carte, touches perso, réglages par jeu et historique."""
import json
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import history  # noqa: E402
import mirror  # noqa: E402
import per_game  # noqa: E402


# -- carte --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("raw", [None, "x", [1, 2], [float("nan")] * 4, [0.9, 0.9, 0.5, 0.5], [-3, -3, 0, 0], [0, 0, 8, 8]])
def test_a_zone_always_stays_on_the_screen(raw):
    x, y, w, h = mirror.clean_box(raw)
    assert 0 <= x and 0 <= y and x + w <= 1.0001 and y + h <= 1.0001 and w >= mirror.MIN_PART and h >= mirror.MIN_PART


def test_the_picture_keeps_its_shape_and_the_crop_is_exact():
    assert mirror.fit([0, 0, 1, 1], 1212, 784) == (1212, 680)
    w, h = mirror.fit([0.7, 0, 0.3, 0.4], 1212, 784)
    assert abs(w / h - (0.3 * 1920) / (0.4 * 1080)) < 0.01 and w <= 1212 and h <= 784
    cut = mirror.margins([0.7, 0, 0.3, 0.4], 1920, 1080)
    assert 1920 - cut["left"] - cut["right"] == 576 and 1080 - cut["top"] - cut["bottom"] == 432 and cut["top"] == 0
    assert min(mirror.margins([0.95, 0.95, 0.05, 0.05], 1280, 720).values()) >= 0


def test_a_capture_that_dies_leaves_the_screen_alive(tmp_path, monkeypatch):
    pytest.importorskip("cairo")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    script = tmp_path / "faux.py"
    script.write_text('import json,sys\nopen(sys.argv[1],"r+b").write(b"\\x07"*16)\nprint(json.dumps({"frame":0}),flush=True)\nsys.stdin.read()\n')
    seen = mirror.Mirror(command=[sys.executable, str(script)])
    seen.want([0, 0, 1, 1], (2, 2))
    end = time.monotonic() + 10
    while not seen.picture() and time.monotonic() < end:
        time.sleep(0.01)
    assert bytes(seen.picture().get_data())[:4] == b"\x07" * 4 and seen.live
    seen.proc.kill()
    while seen.proc and time.monotonic() < end:
        time.sleep(0.01)
    assert seen.proc is None and seen.picture()          # la dernière image reste, un nouvel essai attend
    seen.want([0, 0, 1, 1], (2, 2))
    assert seen.proc is None
    seen.want(None)
    assert not seen.picture() and not Path(seen.path).exists()


# -- réglages par jeu ---------------------------------------------------------------------------------------
def test_a_game_brings_its_settings_and_gives_the_usual_ones_back(tmp_path):
    path = str(tmp_path / "per-game.json")
    own, usual, loud = per_game.PerGame(path), {"power": "eco", "fan": None, "page": "dash"}, {"power": "performance", "fan": 1, "page": "map"}
    assert own.switch("42", usual, 0) is None and own.switch(None, usual, 0) is None
    own.keep("42", usual)                                 # activé pendant la partie
    own.notice(loud, 1)                                   # puis on change tout
    assert own.switch(None, loud, 2) == usual             # fermé : les réglages habituels
    assert own.switch("42", usual, 100) == loud           # relancé : les siens
    own.notice(usual, 101)                                # la console n'a pas encore tout appliqué : ne rien retenir
    assert own.games["42"] == loud
    own.notice({"power": None, "fan": None, "page": None}, 200)
    assert own.games["42"] == {"power": "performance", "fan": None, "page": "map"}
    again = per_game.PerGame(path)                        # coupure en pleine partie
    assert again.active == "42" and again.switch(None, loud, 0) == usual and again.active is None


def test_from_one_game_to_another_the_usual_settings_are_not_lost(tmp_path):
    own = per_game.PerGame(str(tmp_path / "p.json"))
    own.games = {"1": {"fan": 1}, "2": {"fan": 2}}
    assert own.switch("1", {"fan": 0}, 0) == {"fan": 1}
    assert own.switch("2", {"fan": 1}, 0) == {"fan": 2} and own.usual == {"fan": 0}
    assert own.switch("3", {"fan": 2}, 0) == {"fan": 0}
    own.switch("1", {"fan": 0}, 0)
    assert own.forget("1", 0) == {"fan": 0} and own.active is None and own.forget("2", 0) is None


# -- historique ---------------------------------------------------------------------------------------------
def test_history_adds_up(tmp_path):
    path = str(tmp_path / "h.json")
    for session in ({"appid": "1", "name": "A", "seconds": 3600, "ended": 10, "fps_avg": 60, "cpu_max": 70, "gpu_max": 60, "battery_used": 20, "watts_avg": 8.0},
                    {"appid": "1", "name": "A", "seconds": 1800, "ended": 30, "fps_avg": 30, "cpu_max": 75, "gpu_max": 61, "battery_used": 0, "watts_avg": None},
                    {"appid": "2", "name": "B", "seconds": 90, "ended": 20, "fps_avg": None, "cpu_max": 50, "gpu_max": 50, "battery_used": 0, "watts_avg": None}):
        sessions = history.add(path, session)
    found = history.by_game(sessions)
    assert list(found) == ["1", "2"]                       # le dernier joué d'abord
    a = found["1"]
    assert (a["seconds"], a["count"], a["fps_avg"], a["cpu_max"], a["battery_hour"], a["watts_avg"]) == (5400, 2, 50, 75, 20, 8.0)
    assert found["2"]["fps_avg"] is None and found["2"]["battery_hour"] is None
    assert history.length(5400) == "1 h 30" and history.length(90) == "1 min"
    Path(path).write_text('[{"x": 1}, 3, {"appid": "1", "seconds": "a", "ended": 1}]')
    assert history.load(path) == [] and history.by_game([]) == {}


def test_two_threads_never_start_the_same_capture_twice(tmp_path, monkeypatch):
    """The forgotten program would keep gamescope's buffers forever: no more picture for anyone."""
    script = tmp_path / "fake.py"
    script.write_text("import sys\nsys.stdin.read()\n")
    started, real = [], mirror.subprocess.Popen

    def slow(*args, **more):
        time.sleep(0.2)
        started.append(real(*args, **more))
        return started[-1]
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setattr(mirror.subprocess, "Popen", slow)
    seen = mirror.Mirror(command=[sys.executable, str(script)])
    threads = [threading.Thread(target=seen.want, args=([0, 0, 1, 1], (16, 8))) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    seen.stop()
    try:
        assert len(started) == 1
    finally:
        for proc in started:
            proc.kill()


def test_a_capture_that_is_no_longer_followed_is_stopped(tmp_path, monkeypatch):
    script = tmp_path / "fake.py"
    script.write_text("import json, sys, threading, time\n"
                      "threading.Thread(target=lambda: [(print(json.dumps({'tick': True}), flush=True), time.sleep(0.05)) for _ in range(400)],"
                      " daemon=True).start()\nsys.stdin.read()\n")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    seen = mirror.Mirror(command=[sys.executable, str(script)])
    seen.want([0, 0, 1, 1], (16, 8))
    first, seen.proc = seen.proc, None
    try:
        first.wait(timeout=3)
    finally:
        first.kill()


def test_the_tiles_can_be_watched_from_two_threads(tmp_path, monkeypatch):
    import modern_app
    app = modern_app.make(tmp_path)
    del app._watch_tiles

    class Slow:
        def __init__(self, *_):
            pass

        def want(self, *_):
            time.sleep(0.02)
    monkeypatch.setattr(modern_app.ui.page_pads.mirror, "Mirror", Slow)
    for x in (0, 4, 8):
        modern_app.tile(app, kind="map", x=x, own=True, box=[0, 0, 1, 1])
    app._watch_tiles()
    assert len(app._tile_mirrors) == 3
    app.mode, errors = "dash", []

    def watch():
        try:
            app._watch_tiles()
        except KeyError as err:
            errors.append(err)
    threads = [threading.Thread(target=watch) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not errors and not app._tile_mirrors


def test_pictures_left_by_a_program_that_died_are_removed(tmp_path, monkeypatch):
    """Otherwise remote control believes a tile is open, and copies its pictures for nobody."""
    import os
    import subprocess
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    gone = subprocess.Popen(["true"])
    gone.wait()
    names = [f"omnithor-mirror-{gone.pid}-1", f"omnithor-mirror-{os.getppid()}-1", "omnithor-mirror-x", "omnithor-kvm.json"]
    for name in names:
        (tmp_path / name).touch()
    mirror.sweep()
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(names[1:])


def test_a_long_first_download_is_not_mistaken_for_a_frozen_capture(tmp_path, monkeypatch):
    monkeypatch.setattr(mirror.capture_stall, "hold", lambda bottom=True: None)
    script = tmp_path / "fake.py"
    script.write_text("import json, sys\nprint(json.dumps({'progress': 'téléchargement'}), flush=True)\nsys.stdin.read()\n")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    ahead, real = [0.0], time.monotonic
    monkeypatch.setattr(mirror.time, "monotonic", lambda: real() + ahead[0])
    seen = mirror.Mirror(command=[sys.executable, str(script)])
    want = lambda: seen.want([0, 0, 1, 1], (16, 8))  # noqa: E731
    want()
    first, end = seen.proc, real() + 5
    try:
        while not seen.message and real() < end:
            time.sleep(0.02)
        ahead[0] = 600.0                       # dix minutes de Wi-Fi lent
        want()
        time.sleep(0.2)
        assert first.poll() is None
        ahead[0] = 1200.0
        want()
        assert first.wait(timeout=3)
    finally:
        seen.stop()
        first.kill()


def test_a_capture_frozen_before_its_first_word_is_replaced_soon(tmp_path, monkeypatch):
    monkeypatch.setattr(mirror.capture_stall, "hold", lambda bottom=True: None)
    script = tmp_path / "fake.py"
    script.write_text("import sys\nsys.stdin.read()\n")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    ahead, real = [0.0], time.monotonic
    monkeypatch.setattr(mirror.time, "monotonic", lambda: real() + ahead[0])
    seen = mirror.Mirror(command=[sys.executable, str(script)])
    seen.want([0, 0, 1, 1], (16, 8))
    first, ahead[0] = seen.proc, 50.0
    try:
        seen.want([0, 0, 1, 1], (16, 8))
        assert first.wait(timeout=3)
    finally:
        seen.stop()
        first.kill()


def test_every_capture_waits_the_same_time_before_coming_back(tmp_path):
    """Lost buffers only come back when everybody has let go of the screen at the same moment."""
    import os
    import subprocess
    pytest.importorskip("gi")
    (tmp_path / "run").mkdir()
    code = """
import os, sys, threading, time
sys.path.insert(0, sys.argv[1])
import capture_stall, kvm_media, mirror
kvm_media.ensure_pipewiresrc = lambda say: kvm_media.Gst.init(None)
began, stalled = time.monotonic(), []
class Watch(capture_stall.Watch):
    def step(self):
        if not stalled and time.monotonic() - began > 1.5:
            stalled.append(1)
            return True
        return False
    def pause(self):
        return 0.8
capture_stall.Watch, capture_stall.poker = Watch, lambda: lambda: None
mirror.EMPTY_S = (0.7,) * 4
threading.Timer(3.5, lambda: os._exit(0)).start()
mirror.capture(sys.argv[2], [0, 0, 1, 1], (64, 36))
"""
    path = tmp_path / "omnithor-mirror-1-1"
    path.write_bytes(bytes(mirror.SLOTS * 64 * 36 * 4))
    proc = subprocess.Popen([sys.executable, "-c", code, str(Path(mirror.__file__).parent), str(path)], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            env=dict(os.environ, OMNITHOR_KVM_TEST="1", XDG_RUNTIME_DIR=str(tmp_path / "run")))
    out, err = proc.stdout.read(), proc.stderr.read()
    proc.wait(timeout=10)
    said = [json.loads(line) for line in out.splitlines()]
    notes = [s["note"] for s in said if "note" in s]
    assert notes == ["filme l'écran du haut", "image bloquée", "filme l'écran du haut"], (notes, err[-500:])
    assert "frame" in said[-1] or "tick" in said[-1]


def test_a_play_time_of_zero_does_not_break_the_history(tmp_path):
    path = tmp_path / "h.json"
    good = {"appid": "1", "seconds": 60, "ended": 5}
    path.write_text(json.dumps([good, {"appid": "2", "seconds": 0, "ended": 5, "battery_used": 3}, {"appid": "3", "seconds": True, "ended": 5}]))
    assert history.load(str(path)) == [good]
    assert history.by_game([{"appid": "2", "seconds": 0, "ended": 5, "battery_used": 3}])["2"]["battery_hour"] is None


def test_deleting_a_curve_or_a_profile_follows_in_the_settings_of_each_game(tmp_path):
    own = per_game.PerGame(str(tmp_path / "per-game.json"))
    own.games = {"1": {"fan": 0, "custom": 2}, "2": {"fan": 1}, "3": {"fan": 2, "custom": None}, "4": {"page": "dash"}}
    own.usual, own.active = {"fan": 2, "custom": 0}, "1"
    own.removed("fan", 1)
    own.removed("custom", 0)
    assert own.games == {"1": {"fan": 0, "custom": 1}, "2": {"fan": None}, "3": {"fan": 1, "custom": None}, "4": {"page": "dash"}}
    assert own.usual == {"fan": 1, "custom": None}
    assert per_game.PerGame(own.path).games == own.games


def test_the_buttons_that_delete_them_tell_the_games(tmp_path):
    pytest.importorskip("gi")
    import modern_app
    app, told = modern_app.make(tmp_path), []
    app.tune.fan, app.tune.profile = 1, 0
    app.tune.remove_curve = app.tune.remove_profile = lambda index: None
    app.own = type("Own", (), {"removed": lambda self, *what: told.append(what)})()
    app._drop_curve()
    app._drop_profile()
    assert told == [("fan", 1), ("custom", 0)]
