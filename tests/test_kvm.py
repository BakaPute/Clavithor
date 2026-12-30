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


def test_game_settings_from_the_page_are_bounded():
    clean = kvm_media.clean_game
    assert clean(None) is None and clean("x") is None
    assert clean({"height": 1080, "fps": 120, "bitrate": 25e6, "fast": False}) == \
        {"height": 1080, "fps": 120, "bitrate": 25_000_000, "fast": False}
    assert clean({"height": 9999, "fps": -1, "bitrate": 1e12}) == {"height": 720, "fps": 60, "bitrate": kvm_media.RATE_MAX, "fast": True}
    assert clean({"height": "a ! filesink", "bitrate": float("inf")}) == {"height": 720, "fps": 60, "bitrate": 10_000_000, "fast": True}


def test_game_mode_falls_back_to_what_the_encoder_accepts():
    kvm_media._checked.clear()
    wanted = kvm_media.clean_game({"height": 1080, "fps": 120})
    assert kvm_media.fit_game(wanted, "vp8", works=None) == wanted
    got = kvm_media.fit_game(wanted, "h264", works=lambda w, h, level: level != "5.1")
    assert (got["height"], got["fps"]) == (1080, 60)
    kvm_media._checked.clear()
    got = kvm_media.fit_game(wanted, "h264", works=lambda w, h, level: h == 720)
    assert (got["height"], got["fps"]) == (720, 60)
    kvm_media._checked.clear()


@pytest.mark.parametrize("fast,color", [(True, "NV12"), (False, "BGRx")])
def test_game_mode_sends_only_the_top_screen(fast, color):
    kvm_media.Gst.init(None)
    game = kvm_media.clean_game({"height": 1080, "fps": 60, "bitrate": 20e6, "fast": fast})
    text, tracks = kvm_media.pipeline_description({"top": {"path": "83"}}, "h264", game)
    assert tracks == ["top", "audio"] and "path=83" in text
    assert f"keepalive-time=100 ! video/x-raw,format={color} !" in text and "level=(string)4.2" in text
    assert "video_bitrate=20000000" in text and "videorate" not in text  # videorate retiendrait une image
    if "capssetter" in text:  # placé avant les conversions, sinon il leur cache le format demandé
        assert text.index("capssetter") < text.index("videoconvert")


def test_sound_is_never_in_the_picture_chain():
    text, tracks = kvm_media.pipeline_description({"top": {"path": "83"}, "bottom": {"path": "85"}}, "vp8")
    assert tracks == ["top", "bottom", "audio"] and "pulsesrc" not in text and "name=in_audio" in text


def test_side_mouse_buttons_reach_the_console():
    sent = []

    class Devices:
        kb, mouse, tablet = 1, 2, 3

        def emit(self, fd, *events):
            sent.append((fd, events))

    inp = kvm_input.Input(devices=Devices())
    for button in (3, 4, 5, -1):
        inp.handle({"t": "b", "b": button, "d": 1})
    assert [events[0][1] for _, events in sent] == [0x113, 0x114]


def test_game_mode_can_keep_the_bottom_screen():
    kvm_media.Gst.init(None)
    game = kvm_media.clean_game({"height": 720, "fps": 60})
    text, tracks = kvm_media.pipeline_description({"top": {"path": "83"}, "bottom": {"path": "85"}}, "vp8", game)
    assert tracks == ["top", "bottom", "audio"]
    assert "path=83" in text and "path=85" in text and "videorate" not in text
    assert text.count("pt=96") == 1 and text.count("pt=97") == 1


def test_steam_never_counts_as_a_hidden_cursor():
    import kvm_gamescope

    class Size:
        x = True

        def _open(self, name):
            return 1

        def steam_focused(self):
            return True

    watch = kvm_gamescope.CursorWatch.__new__(kvm_gamescope.CursorWatch)
    watch.size, watch.fixes, watch._known = Size(), object(), {}
    assert watch.hidden() is False
    watch.fixes = None
    assert watch.hidden() is None  # bibliothèque absente : la page garde le curseur visible


def test_an_idle_screen_does_not_date_the_next_pictures_in_the_past():
    """pipewiresrc date les images répétées de l'heure de l'horloge : le temps écoulé doit se compter de la même façon."""
    kvm_media.Gst.init(None)
    fake = {"top": {"desc": "videotestsrc is-live=true"}, "audio": "audiotestsrc is-live=true"}
    session = kvm_media.Session(fake, "vp8", lambda text: None, lambda: None)
    assert session.pipe.get_base_time() == 0 and session.pipe.get_start_time() == kvm_media.Gst.CLOCK_TIME_NONE
    assert "videorate" not in kvm_media.pipeline_description({"top": {"path": "83"}}, "vp8")[0]
    session.close(wait=True)
    assert session.pipe.get_state(0)[1] == kvm_media.Gst.State.NULL  # vraiment arrêtée avant la suivante


def test_the_object_list_can_come_in_several_parts():
    def node(i, width):
        return {"id": i, "info": {"props": {"media.class": "Video/Source", "node.name": "gamescope"},
                                  "params": {"EnumFormat": [{"size": {"width": width}}]}}}
    dump = json.dumps([node(83, 1920), node(85, 1240), node(90, 640)]) + "\n" + json.dumps([{"id": 90, "info": None}])
    assert kvm_media.gamescope_sources(dump) == {"top": {"path": "83"}, "bottom": {"path": "85"}}


def test_a_point_of_the_screen_in_window_pixels():
    from kvm_gamescope import place
    assert place(0.5, 0.25, (1280, 720), (1920, 1080)) == (640, 180)
    assert place(0.5, 0.5, (1280, 800), (1920, 1080)) == pytest.approx((640, 400))
    x, y = place(0.05, 0.0, (1280, 800), (1920, 1080))   # 16:10 sur 16:9 : bandes noires à gauche et à droite
    assert x == pytest.approx(0) and y == 0


class FakeGamescope:
    """Le comportement de gamescope : la position est en pixels de la fenêtre, bloquée à ses bords."""

    def __init__(self, window, guessed, steam=True, answers=True):
        self.window, self.guessed, self.steam, self.answers = window, guessed, steam, answers
        self.at, self.sent, self.key = (0, 0), 0, 1

    def layout(self):
        return {"window": self.guessed, "screen": (1920, 1080), "origin": (0, 0), "steam": self.steam, "key": self.key}

    def pointer(self):
        return (*self.at, 1920, 1080) if self.answers else (5, 5, 1920, 1080)

    def send(self, x, y):
        self.sent += 1
        self.at = tuple(int(min(size - 1, max(0, v))) for v, size in zip((x, y), self.window))


def warp_to(fake):
    import threading

    import kvm_gamescope
    warp = kvm_gamescope.Warp.__new__(kvm_gamescope.Warp)
    warp.surface, warp.lock, warp.device, warp.path = fake, threading.Lock(), object(), "gamescope-0-ei"
    warp._layout, warp._seen_at, warp._measured = None, 0.0, None
    warp._pump, warp._send = lambda: None, fake.send
    return warp


def test_the_arrow_lands_right_even_when_the_window_size_is_guessed_wrong():
    fake = FakeGamescope(window=(1280, 720), guessed=(1920, 1080))
    warp = warp_to(fake)
    warp.move(0.5, 0.5)
    assert fake.at == (640, 360) and "mesurée 1280x720" in warp.describe()
    sent = fake.sent
    warp.move(0.25, 0.5)
    assert fake.at == (320, 360) and fake.sent == sent + 1   # mesurée une seule fois
    fake.window, fake.key, warp._seen_at = (1920, 1080), 2, 0.0   # une autre fenêtre passe devant
    warp.move(0.5, 0.5)
    assert fake.at == (960, 540)


def test_a_game_is_never_disturbed_by_the_measure():
    fake = FakeGamescope(window=(1280, 720), guessed=(1280, 720), steam=False)
    warp_to(fake).move(0.5, 0.5)
    assert fake.at == (640, 360) and fake.sent == 1


def test_an_unreadable_pointer_keeps_the_guess():
    fake = FakeGamescope(window=(1920, 1080), guessed=(1920, 1080), answers=False)
    warp = warp_to(fake)
    warp.move(0.5, 0.5)
    assert fake.at == (960, 540) and warp._measured is None
