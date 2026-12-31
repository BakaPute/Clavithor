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


def test_removing_the_plugin_gives_armada_its_fan_back(tmp_path):
    config, saved = tmp_path / "power.conf", tmp_path / "saved.json"
    config.write_text("[profile.balanced]\ngpu_max = 0.50\n")
    calls = []
    run = lambda cmd, **kw: calls.append(cmd[1:]) or subprocess.CompletedProcess(cmd, 0)  # noqa: E731
    tuning.apply({"fan": [30] * 6, "custom": {"cpu": "large", "gpu": 60}}, str(config), str(saved), run=run)
    tuning.give_back(str(config), str(saved), run=run)
    assert "omnithor" not in config.read_text() and "0.50" in config.read_text() and not saved.exists()
    calls.clear()
    tuning.give_back(str(config), str(saved), run=run)                         # rien n'avait été changé : ne toucher à rien
    assert calls == []


def test_the_uninstaller_carries_what_gives_the_fan_back(tmp_path, monkeypatch):
    import asyncio
    from test_driver_sync import build_plugin, load
    home, plugin = tmp_path / "home", tmp_path / "plugins/omnithor"
    home.mkdir()
    build_plugin(plugin)
    for name in ("tuning.py", "atomic_json.py"):
        (plugin / "driver/bin" / name).write_text((ROOT / "bin" / name).read_text())
    module, ran = load(home, plugin), []
    monkeypatch.setattr(module, "_run", lambda cmd, timeout=0: ran.append(cmd))
    one = module.Plugin()
    import shutil
    shutil.rmtree(plugin)                                                      # la boutique efface le dossier avant de prévenir
    asyncio.run(one._uninstall())
    folder = Path(ran[0][3]).parent
    assert (folder / "tuning.py").read_text() == (ROOT / "bin/tuning.py").read_text() and (folder / "atomic_json.py").is_file()
    assert folder.stat().st_mode & 0o777 == 0o700
    done = subprocess.Popen(["python3", "-I", "-B", "-c", module.GIVE_BACK.replace("tuning.give_back()", "print(tuning.SAVED)"), str(folder)],
                            stdout=subprocess.PIPE, text=True).communicate(timeout=20)[0]
    assert done.strip() == tuning.SAVED and "give_back" in module.CLEANUP and "give_back" in (ROOT / "uninstall.sh").read_text()
