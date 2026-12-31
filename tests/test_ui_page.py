"""What the bottom screen does by itself: its clock, its files, its pictures. The real app, without a window."""
import json
import os
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "bin")]
pytest.importorskip("gi")
import modern_app  # noqa: E402
from modern_app import core, ui  # noqa: E402


def test_one_error_does_not_stop_the_clock_of_the_screen(tmp_path, monkeypatch):
    """This timer also turns the screen off and starts the tiles: once lost, nothing brought it back."""
    app = modern_app.make(tmp_path)
    monkeypatch.setattr(core.ThorApp, "_on_stats_tick", lambda self: True)

    def broken(*_):
        raise ValueError("fichier abîmé")
    app.own = SimpleNamespace(notice=broken)
    assert app._on_stats_tick() is True and app.log
    app.touch_stop.set()
    assert app._on_stats_tick() is False


def test_sliding_a_light_does_not_write_the_file_at_every_move(tmp_path, monkeypatch):
    app, wrote, timers = modern_app.make(tmp_path), [], []
    app.lights = ui.rgb.clean({})
    monkeypatch.setattr(ui, "RGB_PATH", str(tmp_path / "rgb.json"))
    monkeypatch.setattr(ui.atomic_json, "write_json_atomic", lambda path, data: wrote.append(json.loads(json.dumps(data))))
    monkeypatch.setattr(ui.GLib, "timeout_add", lambda ms, action: timers.append((ms, action)))
    for i in range(50):
        app._set_light("brightness", i)
    assert len(wrote) == 1 and len(timers) == 1 and 0 < timers[0][0] <= 200
    assert timers[0][1]() is False
    assert len(wrote) == 2 and ui.rgb.clean(wrote[-1]) == app.lights                         # la dernière valeur est toujours enregistrée
    app._set_light("brightness", 77)
    app._save_lights_now()                                                     # l'écran du bas s'arrête
    assert ui.rgb.clean(wrote[-1]) == app.lights


def test_a_damaged_settings_file_never_stops_the_screen_from_starting(tmp_path):
    usual = {"accent": "Cyan", "blank_s": 30, "alerts": True, "chips": ["a"]}
    path = tmp_path / "ui.json"
    path.write_text(json.dumps({"accent": ["x"], "blank_s": "30", "alerts": False, "chips": None, "autre": 1}))
    assert ui.read_prefs(str(path), usual) == {"accent": "Cyan", "blank_s": 30, "alerts": False, "chips": ["a"]}
    path.write_text(json.dumps({"blank_s": True, "accent": "Vert"}))
    assert ui.read_prefs(str(path), usual) == {**usual, "accent": "Vert"}
    path.write_text("[1]")
    assert ui.read_prefs(str(path), usual) == usual
    assert ui.read_prefs(str(tmp_path / "absent"), usual) == usual


def test_the_sharing_page_never_reads_the_disk_while_drawing(tmp_path, monkeypatch):
    import threading
    share, files = ui.page_share, ui.page_share.kvm_files
    shots = tmp_path / "shots"
    shots.mkdir()
    (shots / "perdu.jpg").symlink_to(tmp_path / "absent")                      # un lien cassé arrêtait le dessin de la page
    (shots / "bon.jpg").write_bytes(b"x")
    main, seen = threading.current_thread(), []

    def note(answer):
        def ask(*_):
            seen.append(threading.current_thread() is main)
            return answer
        return ask
    monkeypatch.setattr(files, "screenshot_dirs", note([str(shots)]))
    monkeypatch.setattr(files, "listing", note({"entries": [{"path": "/x/a.zip", "name": "a.zip", "dir": False}]}))
    monkeypatch.setattr(files, "download_dir", note(str(tmp_path)))
    monkeypatch.setattr(share.settings_backup, "listing", lambda folder: [])
    app = modern_app.make(tmp_path, "settings")
    app._share_init()
    app._others, app._other = [{"address": "a", "name": "b"}], "a"
    app._page_share()
    end = time.monotonic() + 3
    while len(app._parcels()) < 4 and time.monotonic() < end:
        time.sleep(0.01)
    app._page_share()
    assert [p[0] for p in app._parcels()] == ["settings", "text", str(shots / "bon.jpg"), "/x/a.zip"]
    assert seen and not any(seen)


def test_a_lost_touch_screen_is_looked_for_again(tmp_path, monkeypatch):
    """On the desktop nothing restarts the bottom screen: leaving would lose it until the next session."""
    app, quits, timers = modern_app.make(tmp_path), [], []
    monkeypatch.setattr(core.Gtk, "main_quit", lambda: quits.append(True))
    monkeypatch.setattr(core.GLib, "timeout_add_seconds", lambda s, action: timers.append(action))
    app.exit_code, app.desktop = 0, True
    app.touch_fd = os.open("/dev/null", os.O_RDONLY)
    dropped = []
    app._drop_touches = lambda: dropped.append(True)
    app._device_lost()
    assert not quits and app.exit_code == 0 and app.touch_fd == -1 and dropped and timers == [app._retry_touch_reader]
    app.desktop = False                                                        # en mode jeu, le système relance tout
    app._device_lost()
    assert quits and app.exit_code == 1


def test_a_transparent_picture_is_prepared_quickly():
    """Prepared while the page is drawn: point by point, the touch screen froze for a good second on the console."""
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    import game_art
    pixbuf = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, 1240, 1080)
    pixbuf.fill(0x80402080)
    began = time.process_time()
    surface = game_art._surface(pixbuf)
    assert time.process_time() - began < 0.15
    assert bytes(surface.get_data()[:4]) == b"\x10\x20\x40\x80" and (surface.get_width(), surface.get_height()) == (1240, 1080)
    pixbuf = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 3, 2)
    pixbuf.fill(0x80402000)
    assert bytes(game_art._surface(pixbuf).get_data()[:4]) == b"\x20\x40\x80\xff"


def test_one_failure_while_stopping_does_not_skip_the_rest(tmp_path, monkeypatch):
    """The captures, remote control and held buttons must be let go whatever fails before them."""
    app, done = modern_app.make(tmp_path), []

    def broken(*_, **__):
        raise RuntimeError("cassé")
    app._captures, app._lights_due = threading.RLock(), False
    app.receiver = SimpleNamespace(stop=broken)
    app._pads_release = broken
    app._tile_mirrors = {1: SimpleNamespace(stop=broken), 2: SimpleNamespace(stop=lambda: done.append("case"))}
    app.mirror = SimpleNamespace(stop=lambda: done.append("carte"))
    app.dash, app.game = SimpleNamespace(set_active=broken), SimpleNamespace(stop=broken)
    app.finger_drag = SimpleNamespace(finger=SimpleNamespace(close=broken))
    app.kvm = SimpleNamespace(stop=lambda forget: done.append("ipkvm"))
    monkeypatch.setattr(core.ThorApp, "cleanup", lambda self: done.append("base"))
    app.cleanup()
    assert done == ["case", "carte", "ipkvm", "base"] and len(app.log) == 6
