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


def _overflow(app, still):
    """The kernel's touch buffer overflowed; `still` is what its slot table says is down: {tid: (x, y)}."""
    import touch_frames
    app._parser = touch_frames.TouchFrameParser(lambda x, y: (float(x), float(y)))
    app.touch_fd = 99
    app._read_mt_slots = lambda: {i: (tid, int(x), int(y)) for i, (tid, (x, y)) in enumerate(still.items())}
    app._dispatch_frame(touch_frames.Frame(ts=time.time(), dropped=True))


@pytest.mark.parametrize("still_down", [True, False])
def test_a_tile_held_through_an_overflow_is_released(tmp_path, still_down):
    app = M.make(tmp_path)
    at = M.middle(app, M.tile(app, items=["k:17", "g:South"]))
    app._handle_touch_down(5, *at, 0)
    _overflow(app, {5: at} if still_down else {})
    assert app.bridge.down == ({17} if still_down else set())
    app._handle_touch_up(5, 1)
    assert app.bridge.down == set() and app.gamepad.bus.last["Gamepad:Button:South"] is False
    assert not any(app.player.count.values())


def test_a_locked_tile_stays_locked_through_an_overflow(tmp_path):
    app = M.make(tmp_path)
    at = M.middle(app, M.tile(app, items=["k:17"], how="toggle"))
    app._handle_touch_down(5, *at, 0)
    app._handle_touch_up(5, 0)
    _overflow(app, {})
    assert app.bridge.down == {17}


def test_a_modifier_held_through_an_overflow_is_released(tmp_path):
    app = M.make(tmp_path, "keyboard")
    key = next(k for row in app.kb_layout.rows for k in row if k.special == "ctrl")
    app._handle_touch_down(5, key.x + 5, key.y + 5, 0)
    assert app.bridge.down == {key.code}
    _overflow(app, {})
    assert app.bridge.down == set()


def test_what_the_page_remembers_of_a_lost_finger_is_forgotten(tmp_path):
    app = M.make(tmp_path)
    app._pads_edit = True
    app._handle_touch_down(5, *M.middle(app, M.tile(app, items=["k:17"])), 0)
    assert app._tile_drag
    _overflow(app, {})
    assert app._tile_drag is None and not app._pressed and not app._touch_owner


def test_the_same_finger_never_counts_twice(tmp_path):
    app = M.make(tmp_path)
    tile = M.tile(app, items=["k:17"])
    app.player.down(5, tile)
    app.player.down(5, tile)
    app.player.up(5)
    assert app.bridge.down == set()


def test_frames_older_than_the_slot_table_are_not_played_after_an_overflow(tmp_path):
    import touch_frames
    app = M.make(tmp_path)
    at = M.middle(app, M.tile(app, items=["k:17"]))
    app._parser = touch_frames.TouchFrameParser(lambda x, y: (float(x), float(y)))
    app.touch_fd, app._read_mt_slots = 99, lambda: {0: (5, int(at[0]), int(at[1]))}
    now = time.time()
    app._dispatch_frames([touch_frames.Frame(ts=now, dropped=True), touch_frames.Frame(ts=now, downs=[(5, *at)], live=1)])
    app._handle_touch_up(5, now)
    assert app.bridge.ev == [(17, True), (17, False)]


def test_a_remote_click_on_the_trackpad_survives_the_idle_tick(tmp_path):
    app = M.make(tmp_path, "trackpad")
    app.kvm_touch("down", .5, .5)
    app.gesture.expire_stale(time.time())  # what the touch reader does ten times a second
    app.kvm_touch("up", .5, .5)
    assert (LEFT, True) in app.bridge.ev


def test_two_remote_fingers_leave_nothing_pressed(tmp_path):
    app = M.make(tmp_path)
    for x, key in ((0, 17), (8, 18)):
        at = M.middle(app, M.tile(app, x=x, items=[f"k:{key}"]))
        app.kvm_touch("down", at[0] / 1240, at[1] / 1080)
    app.kvm_touch("up", 0, 0)
    assert app.bridge.down == set()


def test_remote_touches_wait_for_the_real_ones(tmp_path):
    import threading
    app = M.make(tmp_path)
    with app.input_lock:
        other = threading.Thread(target=app.kvm_touch, args=("down", .5, .5))
        other.start()
        other.join(0.2)
        assert other.is_alive() and not app._touch_owner
    other.join(2)
    assert app._touch_owner


@pytest.mark.parametrize("how", ["button", "idle"])
def test_a_modifier_does_not_stay_down_behind_a_black_screen(tmp_path, how):
    app = M.make(tmp_path, "keyboard")
    key = next(k for row in app.kb_layout.rows for k in row if k.special == "ctrl")
    app._handle_touch_down(5, key.x + 5, key.y + 5, 0)
    app._handle_touch_up(5, 0)
    assert app.bridge.down == {CTRL}
    if how == "button":
        app.blank_now()
    else:
        app._update_screen_off(time.time() + 60)
    assert app.screen_off and app.bridge.down == set()


def test_recording_hears_the_controller_again_after_the_screen_was_off(tmp_path):
    app = M.make(tmp_path)
    app._draft = {"tile": dict(M.tile(app, kind="macro"), steps=[]), "to": None}
    app._recording, app._sheet = {"events": [], "held": {}, "pad": True}, "items"
    heard = app.gamepad.bus.listened
    assert app._keep_hearing() and heard == ["alone"]
    app.screen_off = True
    assert app._keep_hearing() and heard == ["alone"]   # the timer stays, the controller goes back to the game
    app.screen_off = False
    assert app._keep_hearing() and heard == ["alone", "alone"]
    app._recording = None
    assert not app._keep_hearing()


def test_tiles_being_edited_stay_those_of_the_same_game(tmp_path):
    """A game that starts or closes in the middle must not send the changes to someone else's tiles."""
    app = M.make(tmp_path)
    app.game.data["appid"] = "42"
    mine = M.tile(app, kind="map", box=[0, 0, 1, 1])
    app._flip_pads_edit()
    app.game.data["appid"] = None                                             # le jeu se ferme
    app._pads_game = "42"
    app.own = type("Own", (), {"active": None, "switch": lambda *a: None})()
    app._game_changed(None)
    assert app._layout()["tiles"] == [mine] and app._pads_edit
    app._flip_pads_edit()
    assert app._layout()["tiles"] == [] and app.pads.layouts["42"]["tiles"] == [mine]
    app._flip_pads_edit()
    app.game.data["appid"] = "42"
    app._pads_leave()                                                         # la page change : fini aussi
    assert app._layout()["tiles"] == [mine]


def test_a_zone_chosen_while_editing_goes_to_the_game_being_edited(tmp_path):
    from types import SimpleNamespace
    app = M.make(tmp_path)
    app._map_path, app.zones = str(tmp_path / "maps.json"), {"": {"box": [0, 0, 0.5, 0.5], "round": False}}
    app.game.data["appid"] = "42"
    app._flip_pads_edit()
    app._draft = {"to": None, "tile": {"kind": "map", "x": 0, "y": 0, "name": ""}}
    app._picker, app._picker_for = SimpleNamespace(box=[0.5, 0.5, 0.25, 0.25], round=True), "map"
    app.game.data["appid"] = None                                             # le jeu se ferme pendant qu'on choisit
    app._zone_keep()
    assert app.zones == {"": {"box": [0, 0, 0.5, 0.5], "round": False}, "42": {"box": [0.5, 0.5, 0.25, 0.25], "round": True}}
    assert app._tile_zone(app._layout()["tiles"][0]) == ([0.5, 0.5, 0.25, 0.25], True)
    app._pads_leave()
    assert app._map_zone()["round"] is False                                  # la page Carte, elle, suit le jeu en cours


def test_a_tile_s_new_picture_redraws_only_that_tile(tmp_path, monkeypatch):
    """Twenty pictures a second: drawing the whole page each time costs the processor for nothing."""
    app = M.make(tmp_path)
    mine, drawn, made = M.tile(app, kind="map", x=4, y=2, w=8, h=6, own=True, box=[0, 0, 1, 1]), [], []
    monkeypatch.setattr("page_pads.mirror.Mirror", lambda on_frame: made.append(on_frame) or type("Live", (), {"want": lambda *a: None})())
    monkeypatch.setattr("page_pads.U.GLib.idle_add", lambda do, *what: do(*what))
    app.drawing_area.queue_draw = lambda: drawn.append("tout")
    app.drawing_area.queue_draw_area = lambda *area: drawn.append(area)
    app._start_tiles()
    made[0]()
    x, y, w, h = app._tile_box(mine)
    (left, top, wide, high), = drawn
    assert left <= x - 2 and top <= y - 2 and left + wide >= x + w + 2 and top + high >= y + h + 2 and wide * high < 1.2 * w * h
    drawn.clear()
    app._flip_pads_edit()                                                     # la case peut être ailleurs, sous le doigt
    drawn.clear()
    made[0]()
    assert drawn == ["tout"]
