"""Installé depuis Decky, sans la ligne de commande : le module prépare tout seul, et se retire proprement."""
import asyncio
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_driver_sync import build_plugin, load  # noqa: E402


@pytest.fixture
def console(tmp_path):
    home, plugin = tmp_path / "home", tmp_path / "plugins/thor-input"
    home.mkdir()
    build_plugin(plugin)
    module = load(home, plugin)
    module.BOTTOM_BRIGHTNESS = tmp_path / "brightness"
    module.BOTTOM_BRIGHTNESS.write_text("50")
    return module, home, plugin


def test_start_files_are_created_once_and_never_replaced(console):
    module, home, _ = console
    assert module._first_setup() == {"unit": True, "errors": []}
    wake = home / ".config/systemd/user/touch-master.service.d/reveil.conf"
    desktop = home / ".config/autostart/ratatoskr-bureau.desktop"
    assert "drm_sleep_internal_screen 0" in wake.read_text()
    assert f"Exec=/usr/bin/python3 {home}/.local/share/thor-input/bin/desktop_start.py" in desktop.read_text()
    desktop.write_text("à moi")
    assert module._first_setup() == {"unit": False, "errors": []} and desktop.read_text() == "à moi"


def test_same_files_as_the_command_line(console):
    module, home, _ = console
    script = (Path(module.__file__).resolve().parent / "install.sh").read_text(encoding="utf-8")
    assert module.WAKE_UNIT.strip() in script
    assert module.DESKTOP_START.format(home="$HOME").strip() in script


def test_removal_waits_and_goes_through_systemd(console, monkeypatch):
    module, home, plugin = console
    ran = []
    monkeypatch.setattr(module, "_run", lambda cmd, timeout=0: ran.append(cmd))
    asyncio.run(module.Plugin()._uninstall())
    assert ran[0][:3] == ["systemd-run", "--on-active=30", "/bin/bash"] and ran[0][-2:] == [str(home), str(plugin.parent)]
    assert Path(ran[0][3]).read_text(encoding="utf-8") == module.CLEANUP


def run_cleanup(module, home, plugins, tmp_path):
    tools = tmp_path / "tools"
    tools.mkdir()
    log = tmp_path / "log"
    for name in ("systemctl", "chown"):
        (tools / name).write_text(f'#!/bin/bash\necho "{name} $*" >> {log}\n')
        (tools / name).chmod(0o755)
    script = tmp_path / "retrait.sh"
    script.write_text(module.CLEANUP, encoding="utf-8")
    subprocess.check_call(["/bin/bash", str(script), str(home), str(plugins)], env=dict(os.environ, PATH=f"{tools}:{os.environ['PATH']}"))
    return log.read_text() if log.exists() else ""


def test_a_reinstall_removes_nothing(console, tmp_path):
    module, home, plugin = console
    module._sync_driver()
    assert run_cleanup(module, home, plugin.parent, tmp_path) == ""
    assert (home / ".local/share/thor-input/bin/thor_app.py").exists()


def test_a_removal_gives_the_bottom_screen_back_and_keeps_settings(console, tmp_path):
    import shutil
    module, home, plugin = console
    module._sync_driver()
    module._first_setup()
    settings = home / ".config/thor-input/ui.json"
    settings.parent.mkdir(parents=True)
    settings.write_text("{}")
    shutil.rmtree(plugin)
    log = run_cleanup(module, home, plugin.parent, tmp_path)
    assert "disable --now touch-master.service" in log and "enable --now armada-bottom-screen.service" in log
    left = sorted(str(p.relative_to(home)) for p in home.rglob("*") if p.is_file())
    assert left == [".config/thor-input/ui.json"]


def test_a_folder_removed_behind_deckys_back_is_noticed(console, monkeypatch):
    import shutil
    module, home, plugin = console
    (plugin / "plugin.json").write_text("{}")
    ran = []
    monkeypatch.setattr(module, "_run", lambda cmd, timeout=0: ran.append(cmd))

    async def scenario():
        watch = asyncio.create_task(module.Plugin()._watch_removal(0.02))
        await asyncio.sleep(0.15)
        assert not watch.done() and not ran                 # le module est là : rien
        (plugin / "plugin.json").unlink()                   # une mise à jour : absent un instant
        await asyncio.sleep(0.03)
        (plugin / "plugin.json").write_text("{}")
        await asyncio.sleep(0.15)
        assert not watch.done() and not ran
        shutil.rmtree(plugin)
        await asyncio.wait_for(watch, 2)

    asyncio.run(scenario())
    assert len(ran) == 1 and ran[0][0] == "systemd-run"
