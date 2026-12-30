"""IPKVM : trouver le module de capture, même quand Armada reconstruit PipeWire."""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
pytest.importorskip("gi")
kvm_media = pytest.importorskip("kvm_media", exc_type=(ImportError, ValueError))


@pytest.mark.parametrize("installed,stock", [
    ("1.6.12-1.fc45.armada", "1.6.12-1.fc45"), ("1.6.12-1.fc45", "1.6.12-1.fc45"),
    ("1.6.13-2.fc45.armada.3", "1.6.13-2.fc45"), ("1.6.12-1", "1.6.12-1")])
def test_an_armada_build_uses_the_fedora_module(installed, stock):
    assert kvm_media.stock_version(installed) == stock


@pytest.fixture
def console(monkeypatch, tmp_path):
    """Une console sans le module ; « available » : ce que les serveurs de Fedora proposent."""
    state = {"available": set(), "asked": [], "loaded": None, "said": []}

    def fetch(package, folder):
        state["asked"].append(package)
        if package not in state["available"]:
            raise subprocess.CalledProcessError(1, "dnf", stderr="No package matched\n")
        file = Path(folder) / kvm_media.PLUGIN_FILE
        file.parent.mkdir(parents=True)
        file.touch()

    def load(folder):
        if (Path(folder) / kvm_media.PLUGIN_FILE).exists():
            state["loaded"] = Path(folder).name
            return True
        return False

    monkeypatch.setattr(kvm_media, "PLUGIN_ROOT", str(tmp_path))
    monkeypatch.setattr(kvm_media, "_run", lambda cmd, **kw: "1.6.12-1.fc45.armada")
    monkeypatch.setattr(kvm_media, "_fetch_plugin", fetch)
    monkeypatch.setattr(kvm_media, "_load_plugin", load)
    monkeypatch.setattr(kvm_media.Gst.ElementFactory, "find", staticmethod(lambda name: None))
    return state


def test_the_matching_fedora_version_is_fetched_once(console):
    console["available"] = {"pipewire-gstreamer-1.6.12-1.fc45"}
    kvm_media.ensure_pipewiresrc(console["said"].append)
    kvm_media.ensure_pipewiresrc(console["said"].append)
    assert console["asked"] == ["pipewire-gstreamer-1.6.12-1.fc45"] and console["loaded"] == "1.6.12-1.fc45"
    assert len(console["said"]) == 1


def test_a_version_gone_from_fedora_falls_back_to_the_latest(console):
    console["available"] = {"pipewire-gstreamer"}
    kvm_media.ensure_pipewiresrc()
    kvm_media.ensure_pipewiresrc()  # pas de nouveau téléchargement à chaque démarrage
    assert console["loaded"] == "1.6.12-1.fc45-proche" and len(console["asked"]) == 2


def test_without_internet_an_older_module_still_serves(console, tmp_path):
    file = tmp_path / "1.6.11-1.fc45" / kvm_media.PLUGIN_FILE
    file.parent.mkdir(parents=True)
    file.touch()
    kvm_media.ensure_pipewiresrc()
    assert console["loaded"] == "1.6.11-1.fc45"


def test_the_error_says_what_is_missing(console):
    with pytest.raises(RuntimeError, match="PipeWire 1.6.12-1.fc45.*No package matched"):
        kvm_media.ensure_pipewiresrc()
