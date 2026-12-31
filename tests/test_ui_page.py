"""What the bottom screen does by itself: its clock, its files, its pictures. The real app, without a window."""
import json
import os
import sys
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
