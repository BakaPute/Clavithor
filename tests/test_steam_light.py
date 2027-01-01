"""La luminosité tient : le haut est demandé à Steam, le bas suit le réglage « Sync Brightness » d'Armada. Rien ici ne
touche au vrai matériel."""
import asyncio
import os
import socket
import sys
import threading
import time
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modern_app import make, widget  # noqa: E402

import main  # noqa: E402
import root_service  # noqa: E402
import steam_light  # noqa: E402
import system_stats as ss  # noqa: E402


@pytest.fixture
def console(tmp_path, monkeypatch):
    """Les fichiers d'une Thor : deux écrans, le niveau gardé par Armada, et la synchronisation active (fichier absent)."""
    monkeypatch.delenv("OMNITHOR_DESKTOP", raising=False)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    for name, now, most in (("top", 1750, 4096), ("bottom", 128, 255)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "brightness").write_text(str(now))
        (tmp_path / name / "max_brightness").write_text(str(most))
    saved = tmp_path / "bottom-screen-brightness"
    saved.write_text("1")
    writes = []

    def write(path, value):
        writes.append((os.path.basename(path) if "screen" in path else Path(path).parent.name, value))
        Path(path).write_text(value)
        return True
    monkeypatch.setattr(ss, "TOP_BACKLIGHT_PATH", str(tmp_path / "top"))
    monkeypatch.setattr(ss, "BOTTOM_BACKLIGHT_PATH", str(tmp_path / "bottom"))
    monkeypatch.setattr(ss, "ARMADA_BOTTOM_BRIGHTNESS_FILE", str(saved))
    monkeypatch.setattr(ss, "ARMADA_SYNC_FILE", str(saved) + "-sync")
    helper = tmp_path / "steamos-priv-write"
    helper.write_text("cat /etc/armada/bottom-screen-brightness-sync")
    monkeypatch.setattr(ss.device, "STEAM_HELPER", str(helper))
    monkeypatch.setattr(ss, "_write_str", write)
    monkeypatch.setattr(ss, "LEND_S", 0.01)
    replayed = []
    monkeypatch.setattr(ss.subprocess, "run", lambda cmd, **k: replayed.append(cmd))
    stats = ss.HardwareStats()
    stats._sample = lambda: {"top_bright_pct": 43, "bot_bright_pct": 50, "bot_sync": ss.read_sync()}
    stats.steam = steam_light.SteamLight(str(tmp_path / "light.sock"), answer_s=0.4)
    return types.SimpleNamespace(stats=stats, writes=writes, replayed=replayed, dir=tmp_path, sync=Path(str(saved) + "-sync"), saved=saved)


class Steam:
    """Le panneau Decky et Steam, de l'autre côté du canal."""

    def __init__(self, console, answers=True):
        self.asked = []
        box = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        box.bind(console.stats.steam.path)
        box.settimeout(3)

        def serve():
            while True:
                try:
                    asked = box.recv(64).decode()
                except OSError:
                    return
                self.asked.append(asked)
                if answers and asked != "?":
                    console.stats.steam.heard(int(asked))
        threading.Thread(target=serve, daemon=True).start()


# -- l'écran du haut ----------------------------------------------------------------------------------------
def test_the_top_brightness_goes_through_steam(console):
    steam = Steam(console)
    console.stats.request_top_brightness(30)
    assert console.stats.wait_for_writes()
    assert steam.asked == ["30"] and console.writes == []  # Steam la garde ; l'écrire à côté serait perdu à la veille
    console.stats._optimistic.clear()
    assert console.stats.get_stats()["top_bright_pct"] == 30  # le nombre de Steam, pas celui de l'écran (43)


def test_a_change_made_in_steam_is_shown(console):
    assert console.stats.get_stats()["top_bright_pct"] == 43
    assert console.stats.steam.heard(63.9) == 64
    assert console.stats.get_stats()["top_bright_pct"] == 64
    for wrong in (None, "x", -3, 140, float("nan"), float("inf")):
        assert console.stats.steam.heard(wrong) is None
    assert console.stats.get_stats()["top_bright_pct"] == 64


def test_without_the_decky_panel_the_screen_is_written_directly(console):
    console.stats.steam.heard(64)
    started = time.monotonic()
    console.stats.set_top_brightness(50)
    assert time.monotonic() - started < 0.2  # personne au bout du canal : aucune attente
    assert console.writes == [("top", "2048")]
    console.stats._optimistic.clear()
    assert console.stats.get_stats()["top_bright_pct"] == 43  # ce que Steam disait ne vaut plus


def test_a_silent_steam_is_waited_for_once(console):
    Steam(console, answers=False)
    started = time.monotonic()
    for pct in (50, 51, 52, 53):
        console.stats.set_top_brightness(pct)
    assert time.monotonic() - started < 0.8 and len(console.writes) == 4


def test_a_drag_asks_steam_a_few_times_only(console):
    steam = Steam(console)
    for pct in range(20, 80):
        console.stats.request_top_brightness(pct)
        time.sleep(0.005)
    assert console.stats.wait_for_writes()
    assert steam.asked[-1] == "79" and len(steam.asked) < 10


def test_the_desktop_is_left_to_plasma(console, monkeypatch):
    monkeypatch.setenv("OMNITHOR_DESKTOP", "1")
    assert ss.HardwareStats().steam is None and ss.read_sync() is None


# -- l'écran du bas -----------------------------------------------------------------------------------------
def test_moving_the_bottom_slider_ends_the_sync_once_the_level_is_saved(console):
    said = []
    console.stats.on_unsync = lambda: said.append(1)
    for pct in (30, 31, 32):
        console.stats.request_bottom_brightness(pct)
    assert console.stats.wait_for_writes()
    assert said == [1]  # un seul message par glissement
    assert console.sync.read_text() == "0" and console.saved.read_text() == "32"
    names = [name for name, _ in console.writes]
    # Armada remet le niveau gardé dès que la synchronisation est coupée : il doit déjà être le bon
    assert names.index("bottom-screen-brightness") < names.index("bottom-screen-brightness-sync")


def test_the_automatic_dimming_does_not_end_the_sync(console):
    console.stats.on_unsync = lambda: pytest.fail("dimming is not a choice of the user")
    console.stats.set_bottom_brightness(10, persist=True, minimum=1)
    assert not console.sync.exists() and ss.read_sync() is True


def test_the_switch_follows_armada_both_ways(console):
    assert console.stats.get_stats()["bot_sync"] is True
    console.stats.request_bottom_sync(False)
    assert console.stats.get_stats()["bot_sync"] is False  # montré tout de suite
    assert console.stats.wait_for_writes()
    assert console.sync.read_text() == "0" and console.saved.read_text() == "50"  # le bas garde ce qu'il montrait
    (console.dir / "armada-backlight-request").write_text("ae94000.dsi.0 109\n")
    console.stats.request_bottom_sync(True)
    assert console.stats.wait_for_writes()
    assert console.sync.read_text() == "1"
    assert console.replayed == [[ss.device.STEAM_HELPER, "/sys/class/backlight/ae94000.dsi.0/brightness", "109"]]
    console.sync.write_text("0\n")  # changé dans Armada Control
    console.stats._optimistic.clear()
    console.stats._last_sample_time = 0.0
    assert console.stats.get_stats()["bot_sync"] is False


def test_a_strange_steam_request_is_not_replayed(console):
    for text in ("", "a b", "../x 5", "x -1", "x"):
        (console.dir / "armada-backlight-request").write_text(text)
        ss._replay_steam_request()
    assert console.replayed == []


def test_a_file_armada_has_just_taken_back_is_tried_again(console, monkeypatch):
    write, refused = ss._write_str, {"bottom-screen-brightness": 1, "bottom-screen-brightness-sync": 1}

    def sometimes(path, value):
        name = os.path.basename(path)
        if refused.get(name):
            refused[name] -= 1
            return False
        return write(path, value)
    monkeypatch.setattr(ss, "_write_str", sometimes)
    console.stats._bottom_by_hand(40)
    assert console.stats.bottom_saved and console.saved.read_text() == "40" and console.sync.read_text() == "0"


def test_the_sync_setting_is_lent_like_the_level(tmp_path, monkeypatch):
    monkeypatch.setattr(root_service.device, "has_sync", lambda: True)
    (tmp_path / "brightness").write_text("102\n")
    (tmp_path / "max_brightness").write_text("255\n")
    saved, sync = tmp_path / "saved", tmp_path / "saved-sync"
    root_service.lend_brightness(os.getuid(), str(saved), str(tmp_path))
    assert sync.read_text() == "1\n"  # absent veut dire actif : le créer ne change rien
    sync.unlink()
    monkeypatch.setattr(root_service.device, "has_sync", lambda: False)  # un Armada qui ne connaît pas ce réglage
    root_service.lend_brightness(os.getuid(), str(saved), str(tmp_path))
    assert not sync.exists()
    sync.write_text("0\n")
    root_service.lend_brightness(os.getuid(), str(saved), str(tmp_path))
    assert sync.read_text() == "0\n"


def test_sync_put_back_right_after_the_slider_wins(console, monkeypatch):
    """Les deux réglages passent par la même file : le dernier demandé est le bon."""
    write = ss._write_str

    def slow(path, value):
        time.sleep(0.1)
        return write(path, value)
    monkeypatch.setattr(ss, "_write_str", slow)
    console.stats.request_bottom_brightness(40)
    time.sleep(0.03)
    console.stats.request_bottom_sync(True)
    assert console.stats.wait_for_writes(5)
    assert ss.read_sync() is True


def test_an_armada_without_the_setting_keeps_the_dimming(console):
    Path(ss.device.STEAM_HELPER).write_text("autre chose")
    assert ss.read_sync() is None  # dim_mirror.py continue donc à suivre le haut
    console.stats.request_bottom_brightness(40)
    assert console.stats.wait_for_writes() and not console.sync.exists()


def test_a_level_dimmed_by_steam_is_not_kept(console, monkeypatch):
    clock = types.SimpleNamespace(now=5000.0)
    monkeypatch.setattr(ss.time, "monotonic", lambda: clock.now)
    console.stats.steam.heard(64)
    console.stats._note_bottom(90)  # l'écran n'a pas encore suivi le nouveau niveau de Steam
    clock.now += 10
    console.stats._note_bottom(50)
    (console.dir / "bottom/brightness").write_text("8")  # personne ne touche la console : Steam atténue les deux écrans
    console.stats._note_bottom(3)
    console.stats.set_bottom_sync(False)
    assert console.saved.read_text() == "50" and console.sync.read_text() == "0"


def test_the_level_set_before_the_sync_is_not_kept(console, monkeypatch):
    """Vu sur la console : la synchronisation à peine remise, l'écran montrait encore 55 %, et la couper rendait 55 au lieu de 17."""
    clock = types.SimpleNamespace(now=5000.0)
    monkeypatch.setattr(ss.time, "monotonic", lambda: clock.now)
    console.stats.steam.heard(40)
    console.stats._note_bottom(17)
    clock.now += 60
    console.stats._note_bottom(None)  # réglé à part pendant une minute
    console.stats._note_bottom(55)    # synchronisé de nouveau, l'écran n'a pas encore bougé
    clock.now += 10
    console.stats._note_bottom(17)
    (console.dir / "bottom/brightness").write_text("43")
    assert console.stats._bottom_kept() == 17


def test_steam_s_number_is_shown_before_steam_answers(console, monkeypatch):
    """Vu sur la console : au retour du bureau, 38 % (l'écran) pendant quelques secondes au lieu des 60 % de Steam."""
    clock, kept = types.SimpleNamespace(now=5000.0), str(console.dir / "etat/steam-light.json")
    monkeypatch.setattr(ss.time, "monotonic", lambda: clock.now)

    def started():
        console.stats.steam = steam_light.SteamLight(str(console.dir / "light.sock"), 0.4, kept)
        console.stats._last_data = {}
        return console.stats

    def shown(raw):
        (console.dir / "top/brightness").write_text(str(raw))
        console.stats._refresh()
        return console.stats.get_stats()["top_bright_pct"]
    started().steam.heard(60)
    assert shown(1750) == 60  # l'écran n'a pas encore suivi : ce couple-là ne vaut rien
    clock.now += 10
    shown(1574)
    shown(112)                # Steam atténue une console laissée seule
    started()
    assert shown(1574) == 60  # le même réglage de l'écran : le même nombre que Steam
    assert shown(1750) == 43  # un autre : ce que montre l'écran, comme avant
    Path(kept).write_text("[abîmé")
    started()
    assert shown(1574) == 43


# -- le canal du panneau Decky ------------------------------------------------------------------------------
def test_the_panel_gets_the_last_brightness_asked(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "SOCKET_PATH", str(tmp_path / "omnithor.sock"))
    monkeypatch.setattr(main, "HOME", tmp_path)
    plugin = main.Plugin()
    path = str(tmp_path / "omnithor-light.sock")

    async def ask(*texts):
        waiting = asyncio.create_task(plugin.next_brightness())
        await asyncio.sleep(0.05)
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            for text in texts:
                s.sendto(text, path)
        return await asyncio.wait_for(waiting, 2)
    assert asyncio.run(ask(b"30", b"45", b"61")) == "61"
    assert asyncio.run(ask(b"?")) == "?"
    assert asyncio.run(ask(b"40", b"?")) == "40"  # une question ne fait pas oublier un réglage
    assert [asyncio.run(ask(text)) for text in (b"0", b"101", b"-4", b"4.5", b"x" * 60, b"\xff")] == [""] * 6
    assert os.stat(path).st_mode & 0o777 == 0o600


def test_a_restarted_steam_interface_replaces_the_one_that_waited(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "SOCKET_PATH", str(tmp_path / "omnithor.sock"))
    monkeypatch.setattr(main, "HOME", tmp_path)
    plugin = main.Plugin()

    async def ask():
        old = asyncio.create_task(plugin.next_brightness())
        await asyncio.sleep(0.05)
        new = asyncio.create_task(plugin.next_brightness())
        await asyncio.sleep(0.05)
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            s.sendto(b"30", str(tmp_path / "omnithor-light.sock"))
        return await asyncio.wait_for(old, 2), await asyncio.wait_for(new, 2)
    assert asyncio.run(ask()) == ("", "30")


# -- la page Raccourcis -------------------------------------------------------------------------------------
def page(tmp_path, sync):
    app = make(tmp_path, "quick")
    asked = []
    app.stats = types.SimpleNamespace(get_stats=lambda: {"bot_sync": sync, "bot_bright_pct": 50}, toggle_mute=lambda: None,
                                      request_bottom_sync=lambda on: asked.append(on) or on)
    return app, asked


def test_the_switch_is_next_to_the_bottom_slider(tmp_path):
    app, asked = page(tmp_path, True)
    app._handle_touch_down(0, *widget(app, "sync"), 0.0)
    assert asked == [False] and "sa propre" in app.notice
    slider = next(w for w in app.widgets() if w.wid == "sl_bot")
    switch = next(w for w in app.widgets() if w.wid == "sync")
    assert slider.x + slider.w < switch.x and slider.y == switch.y


def test_no_switch_where_armada_has_no_such_setting(tmp_path):
    app, _ = page(tmp_path, None)
    assert "sync" not in [w.wid for w in app.widgets()]
