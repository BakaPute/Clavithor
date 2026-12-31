"""What runs as administrator: files it writes for the user, the fan settings it gives back, the tests it must not lose."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "bin")]
import tuning  # noqa: E402


def test_the_original_fan_settings_survive_a_power_cut(tmp_path, monkeypatch):
    """Cut between the two files: the values from before must still be known, whichever was written last."""
    config, saved = tmp_path / "power.conf", tmp_path / "saved.json"
    original = "[profile.balanced]\ngpu_max = 0.50\nfan_curve = moderate\n"
    config.write_text(original)
    run = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0)  # noqa: E731
    curve = {"fan": [30] * 6, "custom": None}
    nothing = {"fan": None, "custom": None}
    real = tuning._write

    def cut(path, text, *more):
        if path == str(config):
            raise KeyboardInterrupt
        real(path, text, *more)
    for before, asked in ((nothing, curve), (curve, nothing)):
        tuning.apply(before, str(config), str(saved), run=run)
        monkeypatch.setattr(tuning, "_write", cut)
        with pytest.raises(KeyboardInterrupt):
            tuning.apply(asked, str(config), str(saved), run=run)
        monkeypatch.setattr(tuning, "_write", real)
        tuning.apply(nothing, str(config), str(saved), run=run)
        assert "omnithor" not in config.read_text() and "moderate" in config.read_text()
        assert json.loads(saved.read_text()) == {}
