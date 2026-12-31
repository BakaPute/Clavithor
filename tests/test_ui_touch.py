"""What fingers hold on the bottom screen must always be let go: buttons, tiles, the virtual finger, modifiers."""
import os
import sys
import time

import pytest

pytest.importorskip("gi")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modern_app as M  # noqa: E402

LEFT, RIGHT, CTRL = 0x110, 0x111, 29


def test_both_mouse_buttons_can_be_held_and_are_both_released(tmp_path):
    app = M.make(tmp_path, "trackpad")
    app._handle_touch_down(1, *M.widget(app, "left"), 0)
    app._handle_touch_down(2, *M.widget(app, "right"), 0)
    assert app.bridge.down == {LEFT, RIGHT}
    app._handle_touch_up(1, 1)
    assert app.bridge.down == {RIGHT}
    app._handle_touch_up(2, 1)
    assert app.bridge.down == set()


def test_two_fingers_on_the_same_mouse_button_release_it_with_the_last_one(tmp_path):
    app = M.make(tmp_path, "trackpad")
    for tid in (1, 2):
        app._handle_touch_down(tid, *M.widget(app, "left"), 0)
    app._handle_touch_up(1, 1)
    assert app.bridge.down == {LEFT}
    app._handle_touch_up(2, 1)
    assert app.bridge.down == set()


@pytest.mark.parametrize("what", [dict(kind="area", box=[0, 0, 1, 1]), dict(kind="map", box=[0, 0, 1, 1], touch=True)])
@pytest.mark.parametrize("how", ["page", "off"])
def test_the_virtual_finger_lifts_when_the_page_goes(tmp_path, what, how):
    app = M.make(tmp_path)
    app._handle_touch_down(1, *M.middle(app, M.tile(app, **what)), 0)
    assert app.finger_drag.finger.down
    if how == "page":
        app._pads_leave()
    else:
        app.blank_now()
        app._watch_dash()
    assert not app.finger_drag.finger.down
    app._handle_touch_up(1, 1)
    assert not app.finger_drag.finger.down


def _changes_game(app, appid):
    import types
    app.own = getattr(app, "own", None) or types.SimpleNamespace(active=None, games={}, switch=lambda *a: None)
    app._now_set = lambda: {}
    app.game.data.update(appid=appid, name=f"Jeu {appid}" if appid else None)
    app._game_changed(appid)
    app.own.active = appid


def test_a_locked_tile_and_a_looping_macro_stop_with_the_game(tmp_path):
    app = M.make(tmp_path)
    _changes_game(app, "42")
    locked = M.tile(app, items=["k:42", "g:South"], how="toggle")
    loop = M.tile(app, x=8, kind="macro", repeat="toggle", steps=[["down", "k:30"], ["wait", 20], ["up", "k:30"], ["wait", 20]])
    for tid, tile in ((1, locked), (2, loop)):
        app._handle_touch_down(tid, *M.middle(app, tile), 0)
        app._handle_touch_up(tid, 0)
    assert 42 in app.bridge.down and app.player.macros
    _changes_game(app, None)
    end = time.time() + 2
    while app.player.macros and time.time() < end:
        time.sleep(0.01)
    assert app.bridge.down == set() and not app.player.macros
    assert app.gamepad.bus.last["Gamepad:Button:South"] is False


def test_the_same_game_announced_again_changes_nothing(tmp_path):
    app = M.make(tmp_path)
    _changes_game(app, "42")
    tile = M.tile(app, items=["k:42"], how="toggle")
    app._handle_touch_down(1, *M.middle(app, tile), 0)
    app._handle_touch_up(1, 0)
    _changes_game(app, "42")
    assert app.bridge.down == {42}
