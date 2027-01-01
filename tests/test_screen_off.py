"""L'écran du bas qui s'éteint : en fondu, sans rien laisser enfoncé, et jamais tout seul quand on le garde allumé."""
import sys
import time
import types
from pathlib import Path

import cairo
import pytest

pytest.importorskip("gi")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import modern_app as M  # noqa: E402

CTRL = 29


@pytest.fixture
def app(tmp_path, monkeypatch):
    app = M.make(tmp_path, "trackpad")
    app.prefs["natural_scroll"] = False
    app.timers, app.pages, app.draws = [], [], []
    monkeypatch.setattr(M.ui.GLib, "timeout_add", lambda ms, f, *a: app.timers.append((ms, f)) or 1)
    monkeypatch.setattr(M.ui.GLib, "idle_add", lambda f, *a: f(*a) and None)
    monkeypatch.setattr(M.ui.time, "monotonic", lambda: app.clock)
    app.clock = 1000.0

    def page(cr):
        app.pages.append(app.screen_off)
        cr.set_source_rgb(1, 1, 1)
        cr.paint()
    app._draw_page, app._watch_dash = page, lambda: None
    app.drawing_area.queue_draw = lambda: app.draws.append(1)
    return app


def light(app):
    """Ce que l'écran montre, de 0 (noir) à 255."""
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, 8, 8)
    app._paint(cairo.Context(surface))
    return surface.get_data()[0]


def test_the_screen_fades_then_nothing_is_drawn_any_more(app):
    app.blank_now()
    (_, step), = app.timers
    seen = []
    for after in (0.0, 0.1, 0.25, 0.4):
        app.clock = 1000.0 + after
        seen.append(light(app))
        assert step() is True
    assert seen[0] == 255 and seen == sorted(seen, reverse=True) and 100 < seen[2] < 155
    assert app.pages == [False]  # la page n'est dessinée qu'une fois, telle qu'on la voyait
    app.clock = 1000.51
    assert step() is False and light(app) == 0
    app.draws.clear()
    app._redraw_if_on()
    assert app.draws == [] and step() is False and app.screen_off


def test_held_keys_are_released_before_the_fade(app):
    app._send_keys(app.mods.press("ctrl", 0, 1.0, 0.3))
    app._handle_touch_down(1, *M.widget(app, "left"), 0)
    tile = M.pads.clean_tile({"x": 0, "y": 0, "w": 4, "h": 4, "kind": "act", "items": ["k:30"], "how": "toggle"})
    app.player.down(5, tile)
    app.player.up(5)
    assert {CTRL, 30} <= app.bridge.down
    app.blank_now()
    assert not {CTRL, 30} & app.bridge.down and app._fade


def test_a_touch_during_the_fade_only_cancels_it(app):
    app.blank_now()
    app.clock += 0.2
    app.bridge.ev.clear()
    app._handle_touch_down(3, *M.widget(app, "left"), 0)
    assert not app.screen_off and app._fade is None
    app._handle_touch_move(3, 300, 400, 0.1)
    app._handle_touch_up(3, 0.2)
    assert app.bridge.ev == [] and app.mode == "trackpad"
    assert app.timers[0][1]() is False and not app.screen_off  # la minuterie du fondu s'arrête sans l'éteindre
    assert light(app) == 255


def test_a_page_that_cannot_be_drawn_still_goes_black(app):
    app._draw_page = lambda cr: 1 / 0
    app.blank_now()
    assert app.screen_off and app._fade is None and light(app) == 0


def test_pressing_off_twice_does_not_light_the_screen_again(app):
    app.blank_now()
    app.clock += 1
    app.timers[0][1]()
    app.blank_now()
    assert len(app.timers) == 1 and light(app) == 0


# -- « Garder allumé » --------------------------------------------------------------------------------------
@pytest.mark.parametrize("page,hidden", [("trackpad", False), ("dash", False), ("trackpad", True), ("settings", False)])
def test_kept_on_the_screen_never_goes_off_by_itself(app, page, hidden):
    app.mode, app.ui_hidden = page, hidden
    app.prefs.update(blank_s=30, dash_s=30, hide_s=30, stay_on=True)
    app._update_screen_off(time.time() + 9999)
    assert not app.screen_off
    app.blank_now()  # le bouton marche toujours
    assert app.screen_off
    app._wake_screen()
    app.last_event_time = 0
    app.prefs["stay_on"] = False
    app._update_screen_off(time.time())
    assert app.screen_off


def test_the_button_is_on_every_page_and_its_choice_is_kept(app, tmp_path, monkeypatch):
    monkeypatch.setattr(M.ui, "PREFS_PATH", str(tmp_path / "ui.json"))
    app.stats = types.SimpleNamespace(get_stats=dict, toggle_mute=None)
    for mode in ("trackpad", "keyboard", "split", "ps", "pads", "kvm", "quick"):
        app.mode = mode
        top = sorted((w for w in app.widgets() if w.y < M.ui.TOP_H), key=lambda w: w.x)
        assert "stay" in [w.wid for w in top] and all(a.x + a.w <= b.x for a, b in zip(top, top[1:]))
    app._handle_touch_down(1, *M.widget(app, "stay"), 0)
    assert app.prefs["stay_on"] is True and next(w for w in app.widgets() if w.wid == "stay").value()
    usual = {"stay_on": False, "accent": "Cyan"}
    assert M.ui.read_prefs(str(tmp_path / "ui.json"), usual)["stay_on"] is True


def test_a_page_left_alone_is_dimmed_to_spare_the_panel(app):
    app.prefs.update(blank_s=60, stay_on=True)
    app.burn_in.record_touch(1000.0)
    app.clock = 1059.0
    app._update_veil()
    assert light(app) == 255
    app.clock = 1070.0
    app.draws.clear()
    app._update_veil()
    assert app.draws and 95 < light(app) < 110  # l'atténuation de burn_in.py : 40 %
    app.draws.clear()
    app._update_veil()
    assert app.draws == []  # rien ne change : rien n'est redessiné
    app._handle_touch_down(1, *M.widget(app, "left"), 0)
    assert light(app) == 255 and app.bridge.down  # la page est visible : ce toucher agit


def test_nothing_is_dimmed_when_the_screen_goes_off_by_itself(app):
    app.burn_in.record_touch(0.0)
    app._update_veil()
    assert light(app) == 255


def test_a_map_or_tiles_used_in_a_game_are_not_dimmed(app):
    app.prefs["stay_on"] = True
    app._map_awake = lambda: True
    app.burn_in.record_touch(0.0)
    app._update_veil()
    assert light(app) == 255


def test_an_alert_is_not_shown_under_the_veil(app):
    app.prefs.update(blank_s=60, stay_on=True)
    app.burn_in.record_touch(0.0)
    app._update_veil()
    assert light(app) < 110
    app.set_ui_hidden = lambda hidden: None
    app._alert("Batterie faible")
    app._update_veil()
    assert light(app) == 255
