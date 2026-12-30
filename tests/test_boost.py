"""Priorité du contrôle à distance : seulement pour le vrai serveur, et tout est rendu à la fin."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import boost  # noqa: E402


@pytest.fixture
def machine(tmp_path):
    proc, net = tmp_path / "proc", tmp_path / "net"
    for thread in ("70", "71"):
        (proc / "70/task" / thread).mkdir(parents=True)
    (proc / "70/cmdline").write_bytes(b"/usr/bin/python3\0/home/x/bin/kvm_server.py\0")
    (net / "wlan0/phy80211").mkdir(parents=True)
    (net / "eth0").mkdir()
    state = SimpleNamespace(saving="on", nice={}, file=tmp_path / "direct", proc=proc)

    def run(cmd, **kwargs):
        if cmd[3] == "set":
            state.saving = cmd[-1]
        return SimpleNamespace(stdout=f"Power save: {state.saving}\n")

    state.boost = boost.Boost(os.getuid(), str(state.file), str(proc), str(net), run,
                              lambda which, ident, nice: state.nice.__setitem__(ident, nice))
    return state


def test_priority_then_wifi_while_playing_then_everything_back(machine):
    machine.boost.step()
    assert not machine.nice and machine.saving == "on"
    machine.file.write_text("70 0")
    machine.boost.step()
    assert machine.nice == {70: boost.NICE, 71: boost.NICE} and machine.saving == "on"
    machine.file.write_text("70 1")
    machine.boost.step()
    assert machine.saving == "off"
    machine.file.unlink()
    machine.boost.step()
    assert machine.saving == "on"


def test_wifi_already_awake_is_left_alone(machine):
    machine.saving = "off"
    machine.file.write_text("70 1")
    machine.boost.step()
    machine.boost.stop()
    assert machine.saving == "off"


@pytest.mark.parametrize("asked", ["1 1", "70", "x y", "70 1 2", "-1 1"])
def test_another_program_gets_nothing(machine, asked):
    machine.file.write_text(asked)
    machine.boost.step()
    assert not machine.nice and machine.saving == "on"


def test_a_lookalike_or_a_link_gets_nothing(machine, tmp_path):
    (machine.proc / "70/cmdline").write_bytes(b"/usr/bin/python3\0autre.py\0")
    machine.file.write_text("70 1")
    machine.boost.step()
    (tmp_path / "vrai").write_text("70 1")
    machine.file.unlink()
    machine.file.symlink_to(tmp_path / "vrai")
    machine.boost.step()
    assert not machine.nice and machine.saving == "on"


def test_the_server_names_itself(tmp_path):
    path = str(tmp_path / "direct")
    boost.tell(True, path)
    assert Path(path).read_text() == f"{os.getpid()} 1"
    boost.quiet(path)
    boost.quiet(path)
    assert not os.path.exists(path)
