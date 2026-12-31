"""La liste des jeux qu'on fait glisser, et leurs images."""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import game_art  # noqa: E402
import shelf  # noqa: E402


def make(view, count):
    s = shelf.Shelf(36, 134, 1168, 398)
    s.setup(view, count)
    return s


def settle(s):
    for _ in range(600):
        if not s.step(0.016):
            return
    raise AssertionError("ne s'arrête jamais")


def swipe(s, dx, dy, steps=10, x=600, y=300, hold=False):
    s.down(x, y, 0.0)
    for i in range(1, steps + 1):
        s.move(x + dx * i / steps, y + dy * i / steps, i * 0.016)
    return s.up(steps * 0.016 + (0.5 if hold else 0.001))


@pytest.mark.parametrize("view", list(shelf.VIEWS))
@pytest.mark.parametrize("count", [0, 1, 2, 5, 40])
def test_every_game_can_be_reached_and_touched(view, count):
    s = make(view, count)
    for i in range(count):
        s.reveal(i, False)
        x, y, w, h = s.place(i)
        assert s.at(x + w / 2, y + h / 2) == i
        assert s.x - 0.5 <= x + w / 2 <= s.x + s.w and s.y <= y + h / 2 <= s.y + s.h
        assert 0 <= s.offset <= s.limit
        if view == "carousel":
            assert s.middle == i
    if count == 0:
        assert s.at(600, 300) is None and s.seen() == []


@pytest.mark.parametrize("view", list(shelf.VIEWS))
def test_a_touch_picks_and_a_slide_does_not(view):
    s = make(view, 40)
    s.down(600, 300, 0)
    s.move(606, 304, 0.01)
    assert s.up(0.05) and s.offset == 0
    vertical = view == "list"
    assert not swipe(s, 0 if vertical else -300, -300 if vertical else 0)
    settle(s)
    assert s.offset > 200


@pytest.mark.parametrize("view", list(shelf.VIEWS))
def test_the_ends_hold(view):
    s = make(view, 40)
    for d in (4000, -4000, -4000, -4000, -4000, -4000, -4000):
        swipe(s, d, d)
        settle(s)
        assert 0 <= s.offset <= s.limit
    assert s.offset == s.limit


@pytest.mark.parametrize("view", ["carousel", "grid2", "grid3"])
def test_sideways_views_stop_on_a_game(view):
    s = make(view, 40)
    swipe(s, -333, 0)
    settle(s)
    assert s.offset in (pytest.approx(round(s.offset / s.pitch) * s.pitch), s.limit)


def test_a_finger_stops_a_running_list_without_picking():
    s = make("list", 60)
    swipe(s, 0, -400)
    s.step(0.016)
    s.down(600, 300, 1.0)
    before = s.offset
    assert not s.up(1.05) and not s.step(0.016) and s.offset == before


def test_grids_show_the_rows_they_promise():
    for view, rows in (("grid2", 2), ("grid3", 3)):
        s = make(view, 30)
        assert len({round(s.place(i)[1]) for i in range(30)}) == rows
        assert max(s.place(i)[1] + s.place(i)[3] for i in range(30)) <= s.y + s.h - 14


def test_art_is_found_in_every_steam_layout(tmp_path):
    cache = tmp_path / ".local/share/Steam/appcache/librarycache"
    names = {"1": "1_library_600x900.jpg", "2": "2/library_600x900.jpg", "3": f"3/{'a' * 40}/library_600x900_french.jpg",
             "4": f"4/{'b' * 40}/library_header.jpg", "5": f"5/{'c' * 40}.jpg", "6": "6_icon.jpg", "7": "7/library_hero_blur.jpg"}
    for name in names.values():
        (cache / name).parent.mkdir(parents=True, exist_ok=True)
        (cache / name).write_bytes(b"x")
    for appid, name in names.items():
        assert game_art.find(appid, str(tmp_path)) == (None if appid == "7" else str(cache / name))
    (cache / "3" / ("a" * 40) / "library_600x900.jpg").write_bytes(b"x")
    assert game_art.find("3", str(tmp_path)).endswith("library_600x900.jpg")
    grid = tmp_path / ".local/share/Steam/userdata/9/config/grid"
    grid.mkdir(parents=True)
    (grid / "1p.png").write_bytes(b"x")
    assert game_art.find("1", str(tmp_path)) == str(grid / "1p.png")
    assert game_art.find("12", str(tmp_path)) is None


def test_art_never_blocks_and_survives_a_broken_picture(tmp_path):
    cache = tmp_path / ".local/share/Steam/appcache/librarycache"
    cache.mkdir(parents=True)
    (cache / "1_header.jpg").write_bytes(b"pas une image")
    calls = []
    art = game_art.Art(lambda: calls.append(1), str(tmp_path))
    assert art.get("1", 56) is None and art.get("404", 56) is None
    end = time.monotonic() + 5
    while len(calls) < 2 and time.monotonic() < end:
        time.sleep(0.01)
    assert len(calls) == 2 and art.get("1", 56) is None


def test_a_picture_keeps_its_colours(tmp_path):
    gi = pytest.importorskip("gi")
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    image = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 60, 90)
    image.fill(0xFF8000FF)
    image.savev(str(tmp_path / "a.png"), "png", [], [])
    surface = game_art.load_square(str(tmp_path / "a.png"), 32)
    assert surface.get_width() == surface.get_height() == 32 and bytes(surface.get_data()[:4]) == bytes((0x00, 0x80, 0xFF, 0xFF))


def test_initials():
    assert game_art.initials("Grand Theft Auto V") == "GT" and game_art.initials("Terraria") == "Te" and game_art.initials("") == "?"
