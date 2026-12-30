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


class Listed:
    """Un appareil tel que GStreamer le rend."""

    def __init__(self, ident, width, name="gamescope", kind="Video/Source"):
        self.ident, self.kind = ident, kind
        self.props = kvm_media.Gst.Structure.new_from_string(f"props, node.name=(string){name}")
        self.caps = kvm_media.Gst.Caps.from_string(f"video/x-raw, format=NV12, width={width}, height=1080") if width else None

    def get_properties(self): return self.props
    def get_caps(self): return self.caps
    def get_device_class(self): return self.kind
    def get_property(self, name): return self.ident


def test_screens_are_found_without_pw_dump(monkeypatch):
    kvm_media.Gst.init(None)
    devices = [Listed(51, 1240), Listed(54, 1920), Listed(60, 4000, name="camera"), Listed(61, 4000, kind="Audio/Sink")]
    provider = type("Provider", (), {"get_devices": lambda self: devices})()
    monkeypatch.setattr(kvm_media.Gst.DeviceProviderFactory, "find",
                        staticmethod(lambda name: type("Factory", (), {"get": lambda self: provider})()))
    monkeypatch.setattr(kvm_media.shutil, "which", lambda name: None)
    monkeypatch.setattr(kvm_media, "_run", lambda *a, **k: pytest.fail("pw-dump n'existe pas ici"))
    assert kvm_media.screen_sources() == {"top": {"path": "54"}, "bottom": {"path": "51"}}
    monkeypatch.setattr(kvm_media.Gst.DeviceProviderFactory, "find", staticmethod(lambda name: None))
    assert kvm_media.screen_sources() == {}


def test_a_missing_webrtc_module_is_fetched_from_fedora(monkeypatch, tmp_path):
    present, asked = {"webrtcbin"}, []

    def fetch(package, folder):
        asked.append(package)
        (Path(folder) / kvm_media.PLUGIN_FOLDER).mkdir(parents=True)
        present.add("nicesink")

    monkeypatch.setattr(kvm_media, "PLUGIN_ROOT", str(tmp_path))
    monkeypatch.setattr(kvm_media, "_fetch_plugin", fetch)
    monkeypatch.setattr(kvm_media.Gst.ElementFactory, "find", staticmethod(lambda name: name in present or None))
    kvm_media.ensure_webrtc()
    kvm_media.ensure_webrtc()
    assert asked == ["libnice-gstreamer1"]

    def refuse(package, folder):
        raise subprocess.CalledProcessError(1, "dnf", stderr="No package matched\n")
    present.discard("webrtcbin")
    monkeypatch.setattr(kvm_media, "_fetch_plugin", refuse)
    with pytest.raises(RuntimeError, match="gstreamer1-plugins-bad-free.*No package matched"):
        kvm_media.ensure_webrtc()
