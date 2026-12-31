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
