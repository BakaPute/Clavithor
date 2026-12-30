"""Installé depuis Decky, sans la ligne de commande : le module prépare tout seul, et se retire proprement."""
import asyncio
import os
import subprocess
import sys
import tarfile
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


def run_installer(tmp_path, model="AYN Thor", active=True, decky=True, archive=True):
    """install.sh, avec de faux sudo, systemctl, curl et id."""
    root = Path(__file__).resolve().parents[1]
    home, tools, log = tmp_path / "home", tmp_path / "tools", tmp_path / "log"
    (home / "homebrew/plugins").mkdir(parents=True) if decky else home.mkdir()
    tools.mkdir()
    for name, text in {"sudo": '[ "$1" = -v ] && exit 0; echo "sudo $*" >> LOG; exec "$@"', "id": "echo 1000",
                       "systemctl": f'echo "systemctl $*" >> LOG; case "$*" in *is-active*) exit {0 if active else 3} ;; esac',
                       "curl": 'case "$*" in *commits*) echo 0123456789012345678901234567890123456789 ;; *) exit 22 ;; esac',
                       "sleep": "exit 0"}.items():
        (tools / name).write_text("#!/bin/bash\n" + text.replace("LOG", str(log)) + "\n")
        (tools / name).chmod(0o755)
    (tmp_path / "model").write_bytes(model.encode() + b"\0")
    env = dict(os.environ, HOME=str(home), PATH=f"{tools}:{os.environ['PATH']}", CLAVITHOR_MODEL=str(tmp_path / "model"))
    if archive:
        listing = subprocess.Popen(["git", "ls-files", "-co", "--exclude-standard"], cwd=root, text=True, stdout=subprocess.PIPE)
        files = listing.communicate()[0].split("\n")
        with tarfile.open(tmp_path / "src.tar.gz", "w:gz") as tar:
            for name in files:
                if name and (root / name).is_file() and not name.startswith(("docs/", "tests/")):
                    tar.add(root / name, "OmniThor-main/" + name)
        env["CLAVITHOR_ARCHIVE"] = str(tmp_path / "src.tar.gz")
    out = tmp_path / "out"
    with open(out, "w") as f:
        code = subprocess.call(["setsid", "bash", str(root / "install.sh")], env=env, stdin=subprocess.DEVNULL, stdout=f, stderr=f)
    return code, out.read_text(encoding="utf-8"), log.read_text() if log.exists() else "", home / "homebrew/plugins/thor-input"


def test_the_installer_puts_the_plugin_in_place(tmp_path):
    code, said, log, plugin = run_installer(tmp_path)
    assert code == 0, said
    assert "installé et tourne" in said and "installed and running" in said
    assert (plugin / "main.py").is_file() and (plugin / "driver/bin/thor_app.py").is_file()
    assert (plugin / "VERSION").read_text().startswith("0123456789")
    assert "systemctl restart plugin_loader.service" in log


def test_the_installer_explains_what_is_wrong(tmp_path):
    for name, options, words in (("autre", {"model": "Raspberry Pi 4"}, "n'est pas une AYN Thor (Raspberry Pi 4)"),
                                 ("sans-decky", {"decky": False}, "Decky est introuvable"),
                                 ("hors-ligne", {"archive": False}, "connectée à Internet")):
        folder = tmp_path / name
        folder.mkdir()
        code, said, log, plugin = run_installer(folder, **options)
        assert code == 1 and words in said and not plugin.exists() and "sudo" not in log
    (tmp_path / "lite").mkdir()
    code, said, _, plugin = run_installer(tmp_path / "lite", model="AYN Thor Lite", active=False)
    assert code == 0 and "démarrera avec la Thor" in said and plugin.exists()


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
    settings.parent.mkdir(parents=True, exist_ok=True)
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
