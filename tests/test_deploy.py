"""scripts/deploy.sh against a pretend Thor: ssh, scp, sudo and systemctl are replaced, the archive is the real one."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(not (ROOT / ".git").exists(), reason="the archive is built from git")
TOOLS = {
    "ssh": '[ "$1" = -t ] && shift; shift; HOME="$THOR" exec bash -c "$*"',
    "scp": 'shift; exec cp "$1" "${2#*:}"',
    "sudo": 'echo "sudo" >> "$LOG"; exec "$@"',
    # Decky qui redémarre : le module copie ses fichiers chez l'utilisateur
    "systemctl": 'echo "systemctl $*" >> "$LOG"; case "$*" in *restart*plugin_loader*) p="$THOR/homebrew/plugins/omnithor"; '
                 'mkdir -p "$THOR/.local/share/omnithor/bin"; cp "$p"/driver/bin/*.py "$THOR/.local/share/omnithor/bin/";; esac; exit 0',
}


@pytest.fixture
def thor(tmp_path):
    tools, home = tmp_path / "tools", tmp_path / "thor"
    tools.mkdir()
    for name, text in TOOLS.items():
        (tools / name).write_text(f"#!/bin/bash\n{text}\n")
        (tools / name).chmod(0o755)
    plugin = home / "homebrew/plugins/omnithor"
    (plugin / "driver/bin").mkdir(parents=True)
    (plugin / "driver/bin/gone.py").write_text("x = 1\n")
    (plugin / "main.py").write_text("# ancien\n")
    script = tmp_path / "scripts/thor-install.sh"                              # les modules de la fausse Thor, pas /var/home
    script.parent.mkdir()
    env = dict(os.environ, PATH=f"{tools}:{os.environ['PATH']}", THOR=str(home), LOG=str(tmp_path / "log"), TMPDIR=str(tmp_path))
    env.pop("THOR_SUDO", None)
    (tmp_path / "log").touch()
    return home, plugin, env, tmp_path


def deploy(env, home, **more):
    copy = Path(env["TMPDIR"]) / "scripts"
    for name in ("deploy.sh", "thor-install.sh", "build-zip.py"):
        text = (ROOT / "scripts" / name).read_text().replace("/var/home/armada/homebrew/plugins", f"{home}/homebrew/plugins")
        (copy / name).write_text(text.replace('root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"', f'root="{copy.parent}"'))
    with subprocess.Popen(["bash", str(copy / "deploy.sh"), "thor"], env=dict(env, **more), stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True) as process:
        out, err = process.communicate(timeout=90)
    return process.returncode, out, err


def archive(folder):
    path = folder / "OmniThor.zip"
    with subprocess.Popen([sys.executable, str(ROOT / "scripts/build-zip.py"), str(path)], stdout=subprocess.DEVNULL) as build:
        assert build.wait(60) == 0
    return path


def test_deploying_replaces_the_whole_plugin(thor):
    home, plugin, env, folder = thor
    code, out, err = deploy(env, home, OMNITHOR_ZIP=str(archive(folder)))
    assert code == 0, out + err
    assert not (plugin / "driver/bin/gone.py").exists() and (plugin / "gleipnir/gleipnir").is_file()
    assert (plugin / "VERSION").is_file() and (plugin / "driver/bin/ui.py").is_file()
    log = Path(env["LOG"]).read_text()
    assert log.startswith("sudo") and "restart plugin_loader.service" in log
    assert [p.name for p in (home / "homebrew").iterdir()] == ["plugins"]      # rien ne traîne


def test_deploying_through_ones_own_administrator_tool(thor):
    home, _, env, folder = thor
    tool = folder / "admin"
    tool.write_text('#!/bin/bash\necho "admin" >> "$LOG"\nexec bash -c "$1"\n')
    tool.chmod(0o755)
    code, out, err = deploy(env, home, OMNITHOR_ZIP=str(archive(folder)), THOR_SUDO=str(tool))
    assert code == 0, out + err
    assert "admin" in Path(env["LOG"]).read_text() and "sudo" not in Path(env["LOG"]).read_text()


def test_a_broken_archive_changes_nothing(thor):
    import zipfile
    home, plugin, env, folder = thor
    bad = folder / "bad.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("omnithor/main.py", "def (:\n")
        z.writestr("omnithor/debug_codes.py", "")
        z.writestr("omnithor/plugin.json", "{}")
    code, _, _ = deploy(env, home, OMNITHOR_ZIP=str(bad))
    assert code and (plugin / "main.py").read_text() == "# ancien\n" and (plugin / "driver/bin/gone.py").exists()
    assert "restart" not in Path(env["LOG"]).read_text() and [p.name for p in (home / "homebrew").iterdir()] == ["plugins"]
