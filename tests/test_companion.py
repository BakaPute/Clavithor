"""Mini-carte, touches perso, réglages par jeu et historique."""
import json
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import history  # noqa: E402
import mirror  # noqa: E402
import pads  # noqa: E402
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


# -- touches ------------------------------------------------------------------------------------------------
def button(**kw):
    return {"x": 0, "y": 0, "w": 1, "h": 1, "keys": [30], "how": "hold", "name": "", **kw}


def test_nothing_stays_pressed():
    log = []
    player = pads.Player(lambda code, down: log.append((code, down)), sleep=lambda s: None)
    combo, lock, same = button(keys=[29, 31]), button(keys=[42], how="toggle"), button(keys=[29])
    player.down(1, combo)
    player.down(2, same)
    player.up(1)
    assert log == [(29, True), (31, True), (31, False)]   # Ctrl est encore tenu par l'autre bouton
    player.up(2)
    assert log[-1] == (29, False)
    player.down(3, lock)
    player.up(3)
    assert log[-1] == (42, True) and player.on(lock)
    player.down(3, lock)
    player.up(3)
    assert log[-1] == (42, False) and not player.on(lock)
    player.down(4, lock)
    player.down(5, combo)
    player.release()
    down = {}
    for code, pressed in log:
        down[code] = pressed
    assert not any(down.values()) and not player.on(lock)
    player.up(5)                                          # le doigt se lève après : rien de plus
    assert log[-1][1] is False


def test_a_sequence_presses_each_key_in_turn():
    log = []
    player = pads.Player(lambda code, down: log.append((code, down)), sleep=lambda s: None)
    player.down(1, button(keys=[2, 2, 3], how="steps"))
    end = time.monotonic() + 5
    while len(log) < 6 and time.monotonic() < end:
        time.sleep(0.005)
    assert log == [(2, True), (2, False), (2, True), (2, False), (3, True), (3, False)]


def test_buttons_never_overlap_and_survive_a_bad_file(tmp_path):
    path = tmp_path / "pads.json"
    path.write_text(json.dumps({"": [button(), button(), button(x=5, w=2), button(x=1, keys=["a"]), button(x=2, keys=[999]),
                                     button(x=3, how="?", name="n" * 99), "non"], "42": [button(x=4)]}))
    store = pads.Pads(str(path))
    assert [(b["x"], b["how"], len(b["name"])) for b in store.layouts[""]] == [(0, "hold", 0), (3, "hold", pads.MAX_NAME)]
    mine = store.shown("42")
    assert store.own("42") and mine[0]["x"] == 4 and store.shown("7") is store.layouts[""] and store.shown(None) is store.layouts[""]
    shared = store.layouts[""]
    assert not store.reshape(shared, shared[0], x=3) and store.reshape(shared, shared[0], w=2, h=2)
    assert not store.reshape(shared, shared[0], w=2, x=5)
    store.set_own("7", True)
    store.shown("7")[0]["keys"].append(5)
    assert shared[0]["keys"] == [30]                      # une copie, pas les mêmes boutons
    store.set_own("7", False)
    assert pads.Pads(str(path)).layouts.keys() == {"", "42"}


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
