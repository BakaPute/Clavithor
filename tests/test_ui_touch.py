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
