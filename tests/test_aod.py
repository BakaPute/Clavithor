"""L'écran toujours allumé : discret pour la dalle, économe, et jamais un obstacle au premier toucher."""
import sys
import types
from pathlib import Path

import cairo
import pytest

pytest.importorskip("gi")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import modern_app as M  # noqa: E402

import i18n  # noqa: E402
import page_aod  # noqa: E402

KNOWN = {"cpu_temp": 58, "gpu_temp": 61, "cpu_load": 34, "gpu_load": 72, "fan_rpm": 3240, "fan_pct": 41, "fps": 58.9, "ram_used_gb": 7.44, "bat_cap": 85,
         "bat_watts": -9.7, "bat_status": "Discharging", "bat_hours": 3.4, "played_s": 4980, "game": "Un jeu", "now": 1798790400}
ALL = [k for k, _, _ in page_aod.ITEMS]


@pytest.fixture
def app(tmp_path, monkeypatch):
    app = M.make(tmp_path, "trackpad")
    app.prefs.update(aod=True, aod_show=["time", "battery", "fan"], accent="Cyan", natural_scroll=False, dash_s=300)
    app.known, app.now, app.wall, app.draws, app.timers = dict(KNOWN), 1000.0, 1798790400.0, [], []
    app._measures_now = lambda: app.known
    app.drawing_area = types.SimpleNamespace(queue_draw=lambda: app.draws.append("tout"), queue_draw_area=lambda *a: app.draws.append(a))
    monkeypatch.setattr(M.ui.GLib, "timeout_add", lambda ms, f, *a: app.timers.append(f) or 1)
    monkeypatch.setattr(M.ui.GLib, "idle_add", lambda f, *a: f(*a) and None)
    monkeypatch.setattr(M.ui.time, "monotonic", lambda: app.now)
    monkeypatch.setattr(page_aod.time, "time", lambda: app.wall)
    monkeypatch.setattr(page_aod, "SLEEPING", str(tmp_path / "dort"))
    monkeypatch.setattr(i18n, "current", "fr")
    app._watch_dash = lambda: None
    app._draw_page = lambda cr: None
    return app


def pixels(app):
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, 1240, 1080)
    app._paint(cairo.Context(surface))
    return bytes(surface.get_data())[0::4]  # gris : une seule des trois couleurs suffit


def off(app):
    app.blank_now()
    app.now += 0.6
    while app.timers:
        app.timers.pop()()


# -- ce qui est écrit ---------------------------------------------------------------------------------------
def test_every_piece_of_information_has_its_words(monkeypatch):
    monkeypatch.setattr(i18n, "current", "fr")
    words = [w for w, _ in page_aod.lines(ALL, KNOWN)]
    assert words[1:] == ["ven. 01/01", "Batterie 85 % · 3 h 24 · 9.7 W", "CPU 58°  GPU 61°", "CPU 34 %  GPU 72 %", "Ventilo 3240 tr/min · 41 %",
                         "RAM 7.4 Go · 59 FPS", "Un jeu · 1 h 23"]
    charging = page_aod.lines(["battery"], {**KNOWN, "bat_status": "Charging"})
    assert charging[0][0] == "Batterie 85 % · En charge"
    assert page_aod.lines([k for k in ALL if k not in ("time", "date")], {}) == []  # rien d'inventé
    assert page_aod.lines(["fan"], {"fan_rpm": 3240})[0][0] == "Ventilo 3240 tr/min"


def test_the_names_are_translated():
    assert all(name in i18n.T for _, name, _ in page_aod.ITEMS)


# -- la dalle -----------------------------------------------------------------------------------------------
def test_it_moves_clearly_each_minute_and_wears_the_screen_evenly():
    width, height = 420.0, 390.0
    spots = [page_aod.place(m, width, height) for m in range(29_000_000, 29_000_000 + 1440)]
    free_w, free_h = 1240 - 48 - width, 1080 - 48 - height
    for (ax, ay), (bx, by) in zip(spots, spots[1:]):
        assert abs(ax - bx) > 0.4 * free_w and abs(ay - by) > 0.2 * free_h
    assert all(24 <= x <= 1240 - 24 - width and 24 <= y <= 1080 - 24 - height for x, y in spots)
    for quarter in range(4):  # chaque quart de la place sert autant
        assert 340 < sum(quarter * free_w / 4 <= x - 24 < (quarter + 1) * free_w / 4 for x, _ in spots) < 380


def test_few_dim_points_are_lit(app):
    app.prefs.update(aod_show=ALL, aod_light=40)
    off(app)
    shown = pixels(app)
    lit = sum(1 for point in shown if point > 4)
    assert 0 < lit < 0.03 * 1240 * 1080 and max(shown) <= 103  # 40 % de 255
    app.prefs["aod_light"] = 100
    assert max(pixels(app)) == 255


def test_a_long_game_name_stays_on_the_screen(app):
    app.known["game"] = "Un titre vraiment interminable " * 6
    app.prefs["aod_show"] = ["game", "played"]
    off(app)
    _, _, x, _, width, _ = app._aod
    assert x + width <= 1240 - 24


# -- quand ---------------------------------------------------------------------------------------------------
def test_it_comes_after_the_fade_and_goes_at_the_first_touch(app):
    app.blank_now()
    app._tick_aod(app.now)
    assert app._aod is None  # pas pendant le fondu
    app.now += 0.6
    app.timers[0]()
    assert app._aod and any(pixels(app)) and app.screen_off
    app.bridge.ev.clear()
    app._handle_touch_down(1, *M.widget(app, "left"), 0)
    app._handle_touch_up(1, 0)
    assert app._aod is None and not app.screen_off and app.bridge.ev == []


def test_it_is_off_unless_asked(app):
    app.prefs["aod"] = False
    off(app)
    app._tick_aod(app.now + 60)
    assert app._aod is None and not any(pixels(app))
    import ui
    source = Path(ui.__file__).read_text(encoding="utf-8")
    assert '"aod": False' in source


def test_never_while_the_console_sleeps(app, tmp_path):
    off(app)
    (tmp_path / "dort").touch()
    app.draws.clear()
    app._tick_aod(app.now + 1)
    assert app._aod is None and app.draws == ["tout"] and not any(pixels(app)) and app._aod_parts() == frozenset()
    app._tick_aod(app.now + 20)
    assert app._aod is None and app.draws == ["tout"]
    (tmp_path / "dort").unlink()
    app._tick_aod(app.now + 30)
    assert app._aod


# -- ce que cela coûte --------------------------------------------------------------------------------------
def test_it_is_drawn_only_when_something_changed(app):
    off(app)
    app._tick_aod(app.now + 3)
    app.draws.clear()
    looked = []
    app._measures_now = lambda: looked.append(1) or app.known
    for second in range(4, 34):
        app._tick_aod(app.now + second)
    assert 5 <= len(looked) <= 7 and app.draws == []  # trente secondes : six lectures, aucun dessin
    app.known["bat_cap"] = 84
    app._tick_aod(app.now + 40)
    before, after = app.draws
    assert before[2] * before[3] < 0.3 * 1240 * 1080  # seulement son emplacement
    app.draws.clear()
    app.wall += 60
    app._tick_aod(app.now + 46)
    assert len(app.draws) == 2 and app.draws[0][:2] != app.draws[1][:2]  # l'ancienne place et la nouvelle


def test_only_the_chosen_measures_run(tmp_path, monkeypatch):
    app, asked = M.make(tmp_path, "trackpad"), []
    monkeypatch.setattr(page_aod, "SLEEPING", str(tmp_path / "dort"))
    app.dash = types.SimpleNamespace(set_active=lambda *a: asked.append(a), data={})
    app.game.show, app._watch_tune = lambda on: None, lambda: None
    app.prefs.update(aod=True, aod_show=["time", "fan"])
    app._watch_dash()
    app.screen_off = True
    app._watch_dash()
    app.prefs["aod_show"] = ["time", "battery"]
    app._watch_dash()
    assert asked == [(False,), (True, frozenset({"fan"}), 5.0), (False,)]


# -- les réglages -------------------------------------------------------------------------------------------
def test_the_menu_has_a_switch_for_each_piece(app, tmp_path, monkeypatch):
    monkeypatch.setattr(M.ui, "PREFS_PATH", str(tmp_path / "ui.json"))
    app.prefs["aod"] = False
    assert [r[0].wid for r in app._aod_rows()] == ["aod_title", "aod"]
    app._aod_rows()[1][0].action()
    rows = {r[0].wid: r[0] for r in app._aod_rows()}
    assert app.prefs["aod"] and {"aod_" + k for k in ALL} | {"aod_preview", "aod_light"} <= rows.keys()
    rows["aod_fps"].action()
    rows["aod_battery"].action()
    assert app.prefs["aod_show"] == ["time", "fan", "fps"]
    rows["aod_light"].action(0.0)
    assert app.prefs["aod_light"] == 10
    kept = M.ui.read_prefs(str(tmp_path / "ui.json"), {"aod": False, "aod_show": []})
    assert kept == {"aod": True, "aod_show": ["time", "fan", "fps"]}


def test_damaged_settings_are_harmless(app):
    app.prefs["aod_show"] = [None, 4, "inconnue", "time", ["x"]]
    off(app)
    assert [size for _, size in app._aod[0]] == [page_aod.BIG]
    app._draw_aod_preview(cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 1240, 1080)), M.ui.Widget("p", 0, 0, 800, 330, "aod"))


def test_on_the_desktop_the_whole_picture_is_drawn_again(app):
    app.desktop = True
    off(app)
    app.draws.clear()
    app.wall += 60
    app._tick_aod(app.now + 10)
    assert set(app.draws) == {"tout"}
