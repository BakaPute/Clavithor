"""IPKVM : le code d'accès, les refus, les noms de fichiers, la saisie de texte et le choix des écrans."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
pytest.importorskip("gi")
import kvm_input  # noqa: E402

kvm_server = pytest.importorskip("kvm_server", exc_type=(ImportError, ValueError))
import kvm_media  # noqa: E402


def test_code_locks_after_five_errors_and_stops_after_twenty():
    auth = kvm_server.Auth()
    wrong = "000000" if auth.code != "000000" else "111111"
    for _ in range(5):
        assert auth.login(wrong, 0)[0] is None
    assert auth.login(auth.code, 1)[0] is None          # bloqué, même avec le bon code
    token = auth.login(auth.code, 61)[0]
    assert token and auth.check(token, 62)
    assert not auth.check("autre", 62)
    assert not auth.check(token, 62 + kvm_server.SESSION_IDLE_S + 1)
    for i in range(15):
        auth.login(wrong, 100 + i * 61)
    assert auth.burned


@pytest.mark.parametrize("address,ok", [("192.168.1.20", True), ("10.170.0.5", True), ("::ffff:192.168.1.2", True),
                                        ("8.8.8.8", False), ("::ffff:8.8.8.8", False)])
def test_only_local_clients(address, ok):
    assert kvm_server.local_client(address) is ok


def test_domain_names_are_refused():
    assert kvm_server.host_allowed("192.168.1.2:8443") and kvm_server.host_allowed("thor.local:8443")
    assert not kvm_server.host_allowed("piege.example.com:8443")


@pytest.mark.parametrize("name", ["../../etc/passwd", "..\\..\\x", "/abs/olu", ".bashrc", ""])
def test_file_names_cannot_leave_the_folder(name):
    safe = kvm_server.safe_name(name)
    assert safe and "/" not in safe and "\\" not in safe and not safe.startswith(".")


def test_text_becomes_azerty_keystrokes():
    strokes, missed = kvm_input.keystrokes("aé1@€É")
    assert strokes == [(16, 0), (3, 0), (2, 42), (11, 100), (18, 100)] and missed == 1


def test_the_wider_gamescope_stream_is_the_top_screen():
    def node(i, width):
        return {"id": i, "info": {"props": {"media.class": "Video/Source", "node.name": "gamescope"},
                                  "params": {"EnumFormat": [{"size": {"width": width, "height": 1080}}]}}}
    found = kvm_media.gamescope_sources(json.dumps([node(85, 1240), node(83, 1920)]))
    assert found == {"top": {"path": "83"}, "bottom": {"path": "85"}}


REPORT = """\x1b[01;32mOutput: \x1b[0;0m1 DSI-1 abc
\tenabled
\tGeometry: 226,720 827x720
\x1b[01;32mOutput: \x1b[0;0m2 DSI-2 def
\tGeometry: 0,0 1280x720
"""


def test_a_single_image_of_the_whole_desktop_is_cut_into_two_screens():
    outputs = kvm_media.desktop_outputs(REPORT)
    assert outputs == [("DSI-1", 226, 720, 827, 720), ("DSI-2", 0, 0, 1280, 720)]
    split = kvm_media.split_workspace((1280, 1440), outputs)
    assert split == {"size": (1280, 1440), "crops": {"top": (0, 0, 0, 720), "bottom": (226, 720, 227, 0)}}
    assert kvm_media.split_workspace((1280, 720), outputs) is None      # un seul écran partagé


def test_the_code_and_session_survive_a_mode_switch(tmp_path):
    path = tmp_path / "flag"
    path.touch()
    first = kvm_server.Auth()
    token = first.login(first.code, 0)[0]
    first.save(str(path))
    second = kvm_server.Auth()
    second.restore(str(path))
    assert second.code == first.code and second.check(token, kvm_server.time.monotonic())


def test_small_window_under_the_pointer_is_not_the_screen():
    import kvm_gamescope
    assert kvm_gamescope.surface_size((500, 400), (1920, 1080)) == (1920, 1080)
    assert kvm_gamescope.surface_size((1280, 720), (1920, 1080)) == (1280, 720)
    assert kvm_gamescope.surface_size((0, 0), (1280, 800)) == (1280, 800)


def test_only_the_watched_screen_is_captured():
    import kvm_server
    both = {"top": 1, "bottom": 2, "audio": "a"}
    assert kvm_server.only(both, "top") == {"top": 1, "audio": "a"}
    assert kvm_server.only(both, "bottom") == {"bottom": 2, "audio": "a"}
    assert kvm_server.only(both, "both") == both
    assert kvm_server.only({"top": 1, "audio": "a"}, "bottom") == {"top": 1, "audio": "a"}  # pas de bas : rien à retirer
    split = {**both, "workspace": (1280, 1440)}
    assert kvm_server.only(split, "bottom") == split  # l'image unique se découpe à partir du haut
