"""IPKVM : quelle sortie audio écouter, et quoi essayer quand rien n'arrive."""
import json
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
pytest.importorskip("gi")
kvm_audio = pytest.importorskip("kvm_audio", exc_type=(ImportError, ValueError))

TONE = "audiotestsrc is-live=true volume=0.5"
SILENCE = "audiotestsrc is-live=true wave=silence"


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    kvm_audio.Gst.init(None)
    for name, value in (("NO_DATA_S", 0.4), ("QUIET_S", 0.4), ("LOOK_EVERY_S", 0.1)):
        monkeypatch.setattr(kvm_audio, name, value)


def wait(condition, seconds=6.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.03)
    return False


def test_default_and_playing_outputs():
    info = json.dumps({"default_sink_name": "haut-parleur"})
    sinks = json.dumps([{"name": "haut-parleur", "state": "IDLE"}, {"name": "casque", "state": "RUNNING"}])
    assert kvm_audio.outputs(info, sinks) == ("haut-parleur", ["casque"])
    assert kvm_audio.outputs(json.dumps({"default_sink_name": "@DEFAULT_SINK@"}), "[]") == ("", [])


def test_a_failing_way_is_replaced(monkeypatch):
    monkeypatch.setattr(kvm_audio, "ways", lambda name: [("absente", "nexistepas"), ("vide", "appsrc is-live=true"), ("bonne", TONE)])
    got = []
    sound = kvm_audio.Sound(got.append, look=lambda: ("a", ["a"]))
    sound.start()
    sound.wanted(True)
    assert wait(lambda: got and sound.way == "bonne")
    assert wait(lambda: (sound.describe()["level"] or -99) > -20)
    sound.stop()


def test_a_new_default_output_is_followed(monkeypatch):
    monkeypatch.setattr(kvm_audio, "ways", lambda name: [("x", TONE)])
    now = {"default": "haut-parleur"}
    sound = kvm_audio.Sound(lambda data: None, look=lambda: (now["default"], []))
    sound.start()
    sound.wanted(True)
    assert wait(lambda: sound.output == "haut-parleur" and sound.heard)
    now["default"] = "casque"
    assert wait(lambda: sound.output == "casque")
    sound.stop()


def test_a_silent_default_gives_way_to_the_output_that_plays(monkeypatch):
    monkeypatch.setattr(kvm_audio, "ways", lambda name: [("x", TONE if name == "jeu" else SILENCE)])
    sound = kvm_audio.Sound(lambda data: None, look=lambda: ("muet", ["jeu"]))
    sound.start()
    sound.wanted(True)
    assert wait(lambda: sound.output == "jeu" and sound.loud)
    time.sleep(0.8)
    assert sound.output == "jeu"  # et on y reste
    sound.stop()


def test_nothing_is_captured_until_someone_listens(monkeypatch):
    monkeypatch.setattr(kvm_audio, "ways", lambda name: [("x", TONE)])
    got = []
    sound = kvm_audio.Sound(got.append, look=lambda: ("a", ["a"]))
    sound.start()
    time.sleep(0.5)
    assert not got and not sound.describe()["on"]
    sound.wanted(True)
    assert wait(lambda: len(got) > 5)
    sound.wanted(False)
    time.sleep(0.5)
    count = len(got)
    time.sleep(0.4)
    assert len(got) == count
    sound.stop()
