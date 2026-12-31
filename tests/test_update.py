"""Bouton de mise à jour : GitHub est remplacé par une archive de ce dépôt."""
import asyncio
import subprocess
import tarfile
from pathlib import Path

import pytest

import main

ROOT = Path(__file__).resolve().parents[1]
SHA = "a" * 40


def fake_github(monkeypatch, tmp_path, broken=False):
    archive = tmp_path / "repo.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for path in ROOT.rglob("*"):
            rel = path.relative_to(ROOT)
            if path.is_file() and not {".git", "__pycache__"} & set(rel.parts):
                if broken and rel.as_posix() == "main.py":
                    path = tmp_path / "bad.py"
                    path.write_text("def (:\n")
                tar.add(path, f"OmniThor-{SHA}/{rel.as_posix()}")
    calls = []

    def local(cmd):
        # test_system_stats bloque subprocess.run pour tout le processus : tar et python passent par Popen
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
            out, err = proc.communicate(timeout=60)
        if proc.returncode:
            raise subprocess.CalledProcessError(proc.returncode, cmd, out, err)
        return out

    def run(cmd, timeout=120):
        calls.append(cmd)
        if cmd[0] == "curl":
            if "api.github.com" in cmd[-1]:
                return SHA + "\n"
            Path(cmd[-1]).write_bytes(archive.read_bytes())
            return ""
        return "" if cmd[0] == "systemd-run" else local(cmd)

    monkeypatch.setattr(main, "_run", run)
    plugin = tmp_path / "omnithor"
    (plugin / "driver").mkdir(parents=True)
    (plugin / "driver" / "old.py").write_text("x")
    (plugin / "main.py").write_text("# ancien\n")
    monkeypatch.setattr(main, "PLUGIN_DIR", plugin)
    monkeypatch.setattr(main, "VERSION_FILE", plugin / "VERSION")
    return plugin, calls


def test_update_installs_the_latest_version(monkeypatch, tmp_path):
    plugin, calls = fake_github(monkeypatch, tmp_path)
    api = main.Plugin()
    assert asyncio.run(api.check_update())["available"]
    result = asyncio.run(api.apply_update())
    assert result.get("updated"), result
    assert (plugin / "main.py").read_bytes() == (ROOT / "main.py").read_bytes()
    assert (plugin / "driver" / "bin" / "kvm_server.py").is_file()
    assert not (plugin / "driver" / "old.py").exists()
    assert (plugin / "VERSION").read_text().strip() == SHA
    assert calls[-1][0] == "systemd-run"
    assert not asyncio.run(api.check_update())["available"]


def test_unreadable_version_is_not_installed(monkeypatch, tmp_path):
    plugin, calls = fake_github(monkeypatch, tmp_path, broken=True)
    result = asyncio.run(main.Plugin().apply_update())
    assert "error" in result
    assert (plugin / "main.py").read_text() == "# ancien\n"
    assert not (plugin / "VERSION").exists()
    assert not any(c[0] == "systemd-run" for c in calls)


def test_a_failing_systemctl_is_logged_not_raised(monkeypatch):
    def refuse(*a, **k):
        raise OSError("pas de systemd")

    monkeypatch.setattr(main.subprocess, "run", refuse)
    api = main.Plugin()
    assert api._run_systemctl("start") is False
    assert api._run_systemctl("stop") is False


def test_github_unreachable(monkeypatch):
    def run(cmd, timeout=120):
        raise subprocess.CalledProcessError(22, cmd)

    monkeypatch.setattr(main, "_run", run)
    assert "error" in asyncio.run(main.Plugin().check_update())


def test_decky_runs_the_plugin_as_root():
    # Decky Loader ne reconnaît que "root" (sandboxed_plugin.py) : sans lui, le module ne peut pas s'écrire
    import json
    assert "root" in json.loads((ROOT / "plugin.json").read_text())["flags"]


@pytest.mark.parametrize("step", ["copy", "swap"])
def test_a_failed_update_leaves_the_plugin_as_it_was(monkeypatch, tmp_path, step):
    """A full disk or a power cut in the middle must never leave half a plugin."""
    plugin, calls = fake_github(monkeypatch, tmp_path)
    real_copy, real_rename = main.shutil.copy2, main.os.rename

    def full(src, dst, *a, **k):
        if Path(dst).name == "main.py":
            raise OSError(28, "No space left on device")
        return real_copy(src, dst, *a, **k)

    def refused(src, dst, *a, **k):
        if Path(dst) == plugin and (Path(src) / "driver/bin/kvm_server.py").exists():
            raise OSError(5, "Input/output error")
        return real_rename(src, dst, *a, **k)
    if step == "copy":
        copytree = main.shutil.copytree
        monkeypatch.setattr(main.shutil, "copytree", lambda src, dst, **k: copytree(src, dst, copy_function=full, **k))
    else:
        monkeypatch.setattr(main.os, "rename", refused)
    result = asyncio.run(main.Plugin().apply_update())
    assert "error" in result and not any(c[0] == "systemd-run" for c in calls)
    assert {str(p.relative_to(plugin)): p.read_text() for p in plugin.rglob("*") if p.is_file()} == {"main.py": "# ancien\n", "driver/old.py": "x"}
    assert not [p for p in tmp_path.parent.glob(".omnithor-*")] and not list(tmp_path.glob(".omnithor-*"))
