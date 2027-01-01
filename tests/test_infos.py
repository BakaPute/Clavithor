"""Les cases « Infos » : ce qu'elles montrent, à quelle taille, et ce qu'elles coûtent."""
import sys
import types
from pathlib import Path

import cairo
import pytest

pytest.importorskip("gi")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import modern_app as M  # noqa: E402

import dash_stats  # noqa: E402
import i18n  # noqa: E402
import info_layout  # noqa: E402
import measures  # noqa: E402
import pads  # noqa: E402

KNOWN = {"cpu_temp": 58, "gpu_temp": 61, "cpu_load": 34, "gpu_load": 72, "cpu_ghz": 2.13, "gpu_mhz": 540, "fan_rpm": 3240, "fan_pct": 41, "fps": 58.9,
         "ram_used_gb": 7.44, "ram_pct": 49, "bat_cap": 85, "bat_watts": -9.7, "bat_status": "Discharging", "bat_hours": 3.4, "now": 1798790400,
         "played_s": 4980, "disk_free": 312e9, "vol_pct": 40, "top_bright_pct": 64, "bot_bright_pct": 50, "ip": "192.0.2.10", "uptime_s": 9000.0}


@pytest.fixture
def app(tmp_path):
    app = M.make(tmp_path)
    app.known = dict(KNOWN)
    app.stats = types.SimpleNamespace(get_stats=lambda: app.known)
    app.prefs["accent"] = "Cyan"
    app.areas = []
    app.drawing_area = types.SimpleNamespace(queue_draw=lambda: app.areas.append("tout"), queue_draw_area=lambda *a: app.areas.append(a))
    return app


def canvas():
    return cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 1240, 1080))


# -- les mesures --------------------------------------------------------------------------------------------
def test_every_measure_is_written_and_a_missing_one_is_a_dash():
    shown = dict(zip(measures.ALL, measures.read(measures.ALL, KNOWN)))
    assert (shown["cpu_temp"].value, shown["fan_rpm"].value, shown["fan_pct"].value, shown["fps"].value) == ("58°", "3240", "41 %", "59")
    assert (shown["left"].value, shown["played"].value, shown["watts"].value, shown["disk"].value) == ("3 h 24", "1 h 23", "9.7", "312")
    assert all(s.label for s in shown.values())
    nothing = measures.read([k for k in measures.ALL if k not in ("time", "date")], {})
    assert {s.value for s in nothing} == {measures.NONE}  # jamais un zéro inventé


def test_a_charging_battery_says_so():
    left, watts = measures.read(["left", "watts"], {**KNOWN, "bat_status": "Charging"})
    assert left.label == "Pleine dans" and watts.label == "Charge"


def test_the_names_are_translated():
    for m in measures.ALL.values():
        assert m.name in i18n.T, m.name
        assert m.short in i18n.T or m.short in ("CPU", "GPU", "FPS", "RAM", "IP"), m.short
    for word in (*measures.DAYS, "Pleine dans", "Charge", "Conso", "Muet", "Go", "tr/min"):
        assert word in i18n.T, word


def test_only_what_is_shown_is_measured(monkeypatch):
    assert measures.parts(["cpu_temp", "time", "battery"]) == frozenset()
    assert measures.parts(["fps", "fan_pct", "fan_rpm"]) == {"fps", "fan"}
    stats, asked = dash_stats.DashStats(), []
    monkeypatch.setattr(stats.gpu, "read", lambda now: asked.append("gpu"))
    monkeypatch.setattr(stats, "cores", lambda: asked.append("cores"))
    monkeypatch.setattr(dash_stats, "fan", lambda: (3240, 41))
    stats.sample({}, frozenset({"fan"}))
    assert stats.data == {"fan_rpm": 3240, "fan_pct": 41} and asked == []
    assert not any(stats.history.values())  # les courbes de la page Infos n'ont pas de trous
    for key in measures.ALL.values():
        stats.sample(KNOWN, key.parts)  # chaque demande est connue
    stats.sample({})
    assert "gpu" in asked and "cores" in asked


# -- la place dans la case ----------------------------------------------------------------------------------
def wide(s, bold):
    return len(s) * (0.64 if bold else 0.56)


@pytest.mark.parametrize("cols", (2, 3, 4, 8, 24))
@pytest.mark.parametrize("rows", (2, 3, 4, 16))
@pytest.mark.parametrize("count", (1, 2, 5, 12))
def test_it_is_readable_at_every_size(cols, rows, count):
    w, h = cols * M.ui.page_pads.AREA[2] / pads.COLS - 18, rows * M.ui.page_pads.AREA[3] / pads.ROWS - 14
    items = [(s.value, s.unit, s.label) for s in measures.read(list(measures.ALL)[:count], KNOWN)]
    plan = info_layout.plan(w, h, items, wide)
    assert plan.cells and plan.size >= info_layout.READABLE and plan.label >= 13
    for (value, unit, name), cell in zip(items, plan.cells):
        assert cell.x >= -0.01 and cell.y >= -0.01 and cell.x + cell.w <= w + 0.01 and cell.y + cell.h <= h + 0.01
        needed = wide(value, True) * plan.size + (wide(unit, False) * cell.unit if cell.unit else 0)
        assert needed + (wide(name, False) * plan.label if plan.beside else 0) <= cell.w


@pytest.mark.parametrize("key", list(measures.ALL))
@pytest.mark.parametrize("lang", ("fr", "en", "es", "de", "it"))
def test_the_smallest_tile_shows_any_single_measure(app, key, lang, monkeypatch):
    monkeypatch.setattr(i18n, "current", lang)
    written = []
    monkeypatch.setattr(M.ui, "text", lambda cr, s, x, y, size, *a, **k: written.append((s, size)))
    tile = M.tile(app, kind="info", show=[key], w=2, h=2)
    app._draw_tile(canvas(), tile, tile, app._layout())
    value = measures.read([key], app._measures_now())[0].value
    assert [size for s, size in written if s == value][0] >= 11  # même une adresse entière


def test_a_hot_processor_and_a_low_battery_stand_out(app, monkeypatch):
    colors = {}
    monkeypatch.setattr(M.ui, "text", lambda cr, s, x, y, size, color=None, *a, **k: colors.update({s: color}))
    app.known.update(cpu_temp=95, bat_cap=12)
    tile = M.tile(app, kind="info", show=["cpu_temp", "battery", "fps"], w=8, h=8)
    app.dash.data = {"fps": 60}
    app._draw_tile(canvas(), tile, tile, app._layout())
    assert colors["95°"] == M.ui.heat(95) != M.ui.TXT and colors["12 %"] == M.ui.RED and colors["60"] == M.ui.TXT


# -- une case comme les autres ------------------------------------------------------------------------------
def test_it_is_kept_copied_and_borrowed_like_the_others(tmp_path):
    book = pads.Pads(str(tmp_path / "pads.json"))
    tile = pads.clean_tile({"x": 1, "y": 2, "w": 5, "h": 3, "kind": "info", "name": "Chaleur", "show": ["cpu_temp", "fps", "cpu_temp", "inconnue", 4]})
    assert tile["show"] == ["cpu_temp", "fps"] and tile["name"] == "Chaleur"
    book.shown("5")["tiles"].append(tile)
    assert book.duplicate(book.shown("5")["tiles"], tile)["show"] == ["cpu_temp", "fps"]
    book.borrow("6", "5")
    again = pads.Pads(str(tmp_path / "pads.json"))
    assert again.shown("6") == again.shown("5") and again.shown("5")["tiles"][0] == tile


def test_a_damaged_list_is_ignored():
    for raw in (None, "fps", {"fps": 1}, [None, []]):
        assert pads.clean_tile({"x": 0, "y": 0, "w": 2, "h": 2, "kind": "info", "show": raw})["show"] == []


def test_making_one_from_the_page(app):
    app._flip_pads_edit()
    app._handle_touch_down(1, 300, 300, 0)
    app._handle_touch_up(1, 0)
    assert app._sheet == "types"
    for wid in ("type_info", "info_ok"):
        app._handle_touch_down(1, *M.widget(app, wid), 0)
        app._handle_touch_up(1, 0)
    assert app._sheet == "info"  # rien de choisi : on reste
    for wid in ("info_fps", "info_cpu_temp", "info_time", "info_cpu_temp", "info_ok"):
        app._handle_touch_down(1, *M.widget(app, wid), 0)
        app._handle_touch_up(1, 0)
    (tile,) = app._layout()["tiles"]
    assert tile["kind"] == "info" and tile["show"] == ["fps", "time"] and not app._sheet
    app._tile_edit()
    app._flip_measure("battery")
    assert tile["show"] == ["fps", "time"]  # rien n'est changé avant « Valider »
    app._keep_info()
    assert tile["show"] == ["fps", "time", "battery"]


def test_going_back_leaves_a_new_tile_to_choose(app):
    app._flip_pads_edit()
    app._handle_touch_down(1, 300, 300, 0)
    app._pick_type("info")
    app._info_back()
    app._pick_type("keyboard")
    app._combo = ["k:30"]
    app._keep_items()
    assert app._layout()["tiles"][0]["kind"] == "act"


def test_touching_it_does_nothing(app):
    tile = M.tile(app, kind="info", show=["fps"])
    app._handle_touch_down(1, *M.middle(app, tile), 0)
    assert app.bridge.ev == [] and not app.player.on(tile)
    app._handle_touch_up(1, 0)


# -- ce que cela coûte --------------------------------------------------------------------------------------
def test_measures_run_only_while_a_tile_shows_them(app):
    asked = []
    app.dash = types.SimpleNamespace(set_active=lambda *a: asked.append(a), data={})
    app.game.show = lambda on: None
    app._watch_tune = lambda: None
    M.tile(app, kind="info", show=["fps", "cpu_temp"])
    app._watch_dash()
    app.screen_off = True
    app._watch_dash()
    app.screen_off, app.mode = False, "trackpad"
    app._watch_dash()
    app.mode = "dash"
    app._watch_dash()
    assert asked == [(True, frozenset({"fps"})), (False,), (False,), (True,)]


def test_a_second_redraws_only_the_tile_that_changed(app, monkeypatch):
    clock = types.SimpleNamespace(now=1000.0)
    monkeypatch.setattr(M.ui.page_pads.time, "monotonic", lambda: clock.now)
    cpu, gpu = M.tile(app, kind="info", show=["cpu_temp"]), M.tile(app, kind="info", show=["gpu_temp"], x=8)
    app._redraw_tick()
    assert app.areas == ["tout"]
    clock.now += 1
    app._redraw_tick()
    app.areas.clear()
    clock.now += 1
    app.known["cpu_temp"] = 59
    app._redraw_tick()
    x, y, w, h = app._tile_box(cpu)
    header, *rest = app.areas
    assert header == (0, 0, 1240, 84) and rest == [(int(x) - 4, int(y) - 4, int(w) + 9, int(h) + 9)]
    drawn = []
    app._draw_tile = lambda cr, tile, *a: drawn.append(tile)
    app._watch_tiles = app._watch_map = app._take_back = lambda: None
    cr = canvas()
    cr.rectangle(*rest[0])
    cr.clip()
    app._draw_pads(cr)
    assert drawn == [cpu] and gpu not in drawn
    app.areas.clear()
    clock.now += 10
    app._redraw_tick()
    assert app.areas == ["tout"]  # de temps en temps, tout : l'image se déplace un peu pour la dalle


def test_a_message_is_wiped_when_it_ends(app, monkeypatch):
    clock = types.SimpleNamespace(now=1000.0)
    monkeypatch.setattr(M.ui.page_pads.time, "monotonic", lambda: clock.now)
    monkeypatch.setattr(M.ui.time, "monotonic", lambda: clock.now)
    app._redraw_tick()
    app.say("Bonjour", 2.5)
    app.areas.clear()
    for _ in range(5):
        clock.now += 1
        app._redraw_tick()
    assert app.areas[:3] == ["tout"] * 3 and "tout" not in app.areas[3:]


def test_a_macro_tile_goes_out_as_soon_as_its_macro_ends(app, monkeypatch):
    monkeypatch.setattr(M.ui.GLib, "idle_add", lambda f, *a: f(*a) and None)
    tile = M.tile(app, kind="macro", steps=[["down", "k:30"], ["wait", 10], ["up", "k:30"]])
    app.player.play(tile)
    deadline = M.ui.time.monotonic() + 2
    while app.player.macros and M.ui.time.monotonic() < deadline:
        M.ui.time.sleep(0.005)
    M.ui.time.sleep(0.05)
    x, y, w, h = app._tile_box(tile)
    assert (int(x) - 4, int(y) - 4, int(w) + 9, int(h) + 9) in app.areas


def test_on_the_desktop_the_right_place_is_drawn_again(app):
    """Plasma peut agrandir l'image : une zone en points de la dalle tomberait à côté."""
    app.desktop = True
    app._redraw_tile(M.tile(app, kind="info", show=["fps"]))
    assert app.areas == ["tout"]


def test_the_same_words_are_measured_once(app):
    """Vu sur la console : remesurer les textes prenait l'essentiel du dessin, et retardait les boutons voisins."""
    class Counted(cairo.Context):
        asked = 0

        def text_extents(self, s):
            Counted.asked += 1
            return super().text_extents(s)
    tile = M.tile(app, kind="info", w=8, h=8, show=["cpu_temp", "gpu_temp", "fan_rpm", "battery", "time", "fps"])
    cr = Counted(cairo.ImageSurface(cairo.FORMAT_RGB24, 1240, 1080))
    app._draw_info(cr, tile, 0, 0, 400, 400, M.ui.TXT, False, False)
    Counted.asked = 0
    app._draw_info(cr, tile, 0, 0, 400, 400, M.ui.TXT, False, False)
    written = 6 * 2 + 1  # un nombre et un nom par mesure, et une unité
    assert Counted.asked <= 2 * written
