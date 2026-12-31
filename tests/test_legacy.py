"""Reprise des fichiers des versions 1.1.0 et antérieures. À retirer avec bin/legacy.py."""
import asyncio
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bin"))
sys.path.insert(0, str(ROOT / "tests"))
import legacy  # noqa: E402
from test_driver_sync import build_plugin, load  # noqa: E402

OLD = ("clavithor", "ratatoskr", "thor-input", "touch-master", "touch_master")


def put(path: Path, text: str = "x", when: int | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if when:
        os.utime(path, (when, when))
    return path


def old_console(tmp_path):
    home, runtime, etc = tmp_path / "home", tmp_path / "run", tmp_path / "etc"
    for name in ("config.json", "ui.json", "tuning.json", "kvm/cert.pem", "lsfg/conf.toml"):
        put(home / ".config/thor-input" / name, name)
    put(home / ".config/thor-input/rgb.json", json.dumps({"owner": "clavithor", "left": {"color": "FF0000"}}))
    put(home / ".config/thor-input/lsfg/games/49520.env",
        "export CLAVITHOR_LSFG=1\nexport LSFGVK_CONFIG=/var/home/armada/.config/thor-input/lsfg/conf.toml\n", 1000)
    put(home / ".local/share/clavithor-lsfg/lib/liblsfg-vk-layer.so", "moteur")
    put(home / ".local/share/clavithor/gst/1/lib.so", "module")
    put(home / ".local/share/vulkan/implicit_layer.d/VkLayer_CLAVITHOR_frame_generation.json",
        json.dumps({"layer": {"library_path": f"{home}/.local/share/clavithor-lsfg/lib/liblsfg-vk-layer.so", "enable_environment": {"CLAVITHOR_LSFG": "1"}}}))
    put(home / ".local/share/thor-input/bin/thor_app.py")
    put(home / ".config/systemd/user/touch-master.service")
    put(home / ".config/systemd/user/touch-master.service.d/reveil.conf")
    wants = home / ".config/systemd/user/default.target.wants"
    wants.mkdir()
    (wants / "touch-master.service").symlink_to(home / ".config/systemd/user/touch-master.service")
    put(home / ".config/autostart/ratatoskr-bureau.desktop")
    put(home / ".config/environment.d/50-ratatoskr-cursor.conf", "# Written by Ratatoskr\nHIDE_CURSOR_DELAY_MS=3600000\n")
    put(home / ".local/share/applications/touch-master.desktop")
    put(home / ".local/share/icons/hicolor/scalable/apps/touch-master.svg")
    put(home / ".clavithor-lsfg", "#!/bin/sh\nancien relais\n")
    put(home / "homebrew/logs/thor-input/x.log")
    put(home / "Downloads/Clavithor/photo.png")
    put(runtime / "clavithor-awake")
    put(runtime / "clavithor-kvm.json", "{}")
    put(etc / "armada/power-profiles.clavithor.json", '{"profile.eco\\nfan_curve": "relaxed"}')
    put(etc / "armada/power-profiles.conf", "[profile.eco]\nfan_curve = clavithor\n[fan_curve.clavithor]\nlabel = OmniThor\n")
    (tmp_path / "tmp").mkdir()
    return home, runtime, etc


def migrate(tmp_path, home, runtime, etc):
    asked = []
    errors = legacy.migrate(home, runtime, lambda *a: asked.append(a), etc=etc, tmp=tmp_path / "tmp", run=lambda cmd: asked.append(tuple(cmd)))
    return errors, asked


def old_names(*roots):
    found = []
    for root in roots:
        for path in root.rglob("*"):
            text = path.read_text(errors="replace") if path.is_file() else ""
            if any(o in (str(path.relative_to(root)) + text).lower() for o in OLD):
                found.append(str(path))
    return found


def test_nothing_with_an_old_name_is_left_and_nothing_is_lost(tmp_path):
    home, runtime, etc = old_console(tmp_path)
    errors, asked = migrate(tmp_path, home, runtime, etc)
    assert errors == [] and old_names(home, runtime, etc) == []
    assert asked[0] == ("disable", "--now", "touch-master.service")          # arrêté avant de déplacer quoi que ce soit
    settings = home / ".config/omnithor"
    assert (settings / "ui.json").read_text() == "ui.json" and (settings / "kvm/cert.pem").exists()
    assert json.loads((settings / "rgb.json").read_text())["owner"] == "omnithor"
    env = settings / "lsfg/games/49520.env"
    assert "OMNITHOR_LSFG=1" in env.read_text() and "/.config/omnithor/lsfg/conf.toml" in env.read_text()
    assert env.stat().st_mtime == 1000                                       # sinon l'écran demanderait de relancer le jeu
    layer = json.loads((home / ".local/share/vulkan/implicit_layer.d/VkLayer_OMNITHOR_frame_generation.json").read_text())["layer"]
    assert Path(layer["library_path"]).read_text() == "moteur" and layer["enable_environment"] == {"OMNITHOR_LSFG": "1"}
    assert (home / "Downloads/OmniThor/photo.png").exists() and (runtime / "omnithor-awake").exists()
    assert "fan_curve = omnithor" in (etc / "armada/power-profiles.conf").read_text()
    assert ("/usr/bin/armada-power", "reload") in asked
    assert migrate(tmp_path, home, runtime, etc) == ([], [])                 # la fois suivante : plus rien à faire


def test_a_new_console_is_left_alone(tmp_path):
    home, etc = tmp_path / "home", tmp_path / "etc"
    put(home / ".config/omnithor/ui.json")
    put(etc / "armada/power-profiles.conf", "[profile.eco]\nfan_curve = relaxed\n", 1000)
    before = sorted((str(p), p.stat().st_mtime) for p in tmp_path.rglob("*"))
    assert migrate(tmp_path, home, tmp_path / "run", etc) == ([], [])
    assert sorted((str(p), p.stat().st_mtime) for p in tmp_path.rglob("*")) == before


def test_an_interrupted_migration_finishes_and_keeps_the_latest_settings(tmp_path):
    home, runtime, etc = old_console(tmp_path)
    put(home / ".config/thor-input/ui.json", "récent", 5000)
    put(home / ".config/omnithor/ui.json", "vieux", 100)
    put(home / ".config/thor-input/config.json", "vieux", 100)
    put(home / ".config/omnithor/config.json", "récent", 5000)
    assert migrate(tmp_path, home, runtime, etc)[0] == []
    assert {(home / ".config/omnithor" / n).read_text() for n in ("ui.json", "config.json")} == {"récent"}
    assert not (home / ".config/thor-input").exists()


def test_the_old_relay_stays_only_while_a_game_still_names_it(tmp_path):
    home, runtime, etc = old_console(tmp_path)
    options = put(home / ".local/share/Steam/userdata/7/config/localconfig.vdf", '"LaunchOptions" "~/.clavithor-lsfg %command%"')
    migrate(tmp_path, home, runtime, etc)
    relay = home / ".clavithor-lsfg"
    assert relay.read_text() == legacy.PASS_THROUGH and os.access(relay, os.X_OK)
    assert os.spawnv(os.P_WAIT, str(relay), [str(relay), "sh", "-c", 'exit "$1"', "x", "7"]) == 7
    options.write_text('"LaunchOptions" "%command%"')
    migrate(tmp_path, home, runtime, etc)
    assert not relay.exists()


def test_a_removal_scheduled_by_the_old_version_is_defused(tmp_path):
    pending, mine = put(tmp_path / "omnithor-ab12/retrait.sh"), put(tmp_path / "omnithor-cd34/cleanup.sh")
    legacy.defuse(str(tmp_path))
    assert not pending.exists() and mine.exists()


@pytest.fixture
def plugin(tmp_path, monkeypatch):
    def make(folder):
        home, where = tmp_path / "home", tmp_path / "plugins" / folder
        home.mkdir(exist_ok=True)
        build_plugin(where)
        (where / "plugin.json").write_text('{"name": "OmniThor"}')
        module = load(home, where)
        ran = []
        monkeypatch.setattr(module, "_run", lambda cmd, timeout=0: ran.append(cmd))
        return module, where, ran
    return make


def test_the_old_plugin_folder_takes_its_new_name_once(plugin, tmp_path):
    module, where, ran = plugin("thor-input")
    assert module._settle_folder() and not where.exists() and (tmp_path / "plugins/omnithor/main.py").exists() is False
    assert (tmp_path / "plugins/omnithor/plugin.json").exists() and ran[0][0] == "systemd-run"
    module.PLUGIN_DIR = tmp_path / "plugins/omnithor"
    assert not module._settle_folder() and len(ran) == 1


def test_the_folder_goes_back_if_decky_cannot_restart(plugin, monkeypatch):
    module, where, _ = plugin("thor-input")

    def refuse(*a, **k):
        raise OSError("pas de systemd")
    monkeypatch.setattr(module, "_run", refuse)
    assert not module._settle_folder() and (where / "plugin.json").exists()


def test_two_copies_become_one(plugin, tmp_path):
    module, where, ran = plugin("omnithor")
    old = put(tmp_path / "plugins/thor-input/plugin.json", '{"name": "Ratatoskr"}')
    assert not module._settle_folder() and old.exists() and module._old_plugin() == "other"  # pas à nous
    put(old, '{"name": "Clavithor"}')
    assert module._settle_folder() and not old.parent.exists() and len(ran) == 1


def test_a_game_naming_the_old_relay_is_cleaned_by_the_panel(plugin, tmp_path):
    module, _, _ = plugin("omnithor")
    put(tmp_path / "home/.config/omnithor/lsfg/games/42.env")
    put(tmp_path / "home/.clavithor-lsfg")
    assert "~/.clavithor-lsfg" in asyncio.run(module.Plugin().get_dead_lsfg())["dead"]


def test_the_source_has_no_old_name_outside_the_migration():
    """Le jour où bin/legacy.py part, retirer aussi les fichiers nommés ici."""
    allowed = {"bin/legacy.py", "tests/test_legacy.py", "scripts/build-release.py", "main.py", "install.sh", "uninstall.sh",
               "CREDITS.md", "README.md", "README.en.md", "CHANGELOG.md", "LICENSE"}  # l'origine du projet et son histoire
    found = []
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT).as_posix()
        if path.is_dir() or rel.startswith((".git/", "release/")) or "__pycache__" in rel or rel in allowed or path.suffix in (".png", ".jpg", ".gif", ".pyc"):
            continue
        if any(o in (rel + path.read_text(encoding="utf-8", errors="replace")).lower() for o in OLD):
            found.append(rel)
    assert found == []
