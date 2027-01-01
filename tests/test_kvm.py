"""IPKVM : le code d'accès, les refus, les noms de fichiers, la saisie de texte et le choix des écrans."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
pytest.importorskip("gi")
import kvm_input  # noqa: E402

kvm_server = pytest.importorskip("kvm_server", exc_type=(ImportError, ValueError))
import kvm_files  # noqa: E402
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
    safe = kvm_files.safe_name(name)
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


def test_the_bottom_screen_alone_is_never_taken_for_the_top_one():
    def node(i, width):
        return {"id": i, "info": {"props": {"media.class": "Video/Source", "node.name": "gamescope"},
                                  "params": {"EnumFormat": [{"size": {"width": width, "height": 1080}}]}}}
    assert kvm_media.gamescope_sources(json.dumps([node(85, 1240)])) == {"bottom": {"path": "85"}}   # l'autre redémarre
    assert kvm_media.gamescope_sources(json.dumps([node(83, 1920)])) == {"top": {"path": "83"}}


def test_only_video_streams_count_as_screens():
    props = {"media.class": "Video/Source", "node.name": "gamescope"}
    dump = [{"id": 42, "type": "PipeWire:Interface:Client", "info": {"props": props}},                # le programme lui-même
            {"id": 43, "type": "PipeWire:Interface:Node", "info": {"props": props, "params": {"EnumFormat": [{"size": {"width": 1240}}]}}}]
    assert kvm_media.gamescope_sources(json.dumps(dump)) == {"bottom": {"path": "43"}}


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
    session = connection()
    asked = {}
    for capture in session.captures:
        capture.want = lambda settings, linger=0.0, name=capture.names[0]: asked.__setitem__(name, (settings, linger))
    normal, game = {"game": None, "fast": True}, kvm_media.clean_game({"height": 720, "fps": 60})
    session.show("both", None, True)
    assert asked == {"top": (normal, 0.0), "bottom": (normal, 0.0)}
    session.show("bottom", None, True)  # l'écran quitté attend un peu : le retour est immédiat
    assert asked["top"] == (None, kvm_media.LINGER_S) and asked["bottom"] == (normal, 0.0)
    session.show("top", game, True)  # en jeu, rien d'inutile ne tourne
    assert asked == {"top": ({"game": game, "fast": True}, 0.0), "bottom": (None, 0.0)}
    session.close(wait=True)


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
def test_game_mode_picture_chain(fast, color, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    kvm_media.Gst.init(None)
    game = kvm_media.clean_game({"height": 1080, "fps": 60, "bitrate": 20e6, "fast": fast})
    text = kvm_media.direct_video("top", {"path": "83"}, "h264", 96, game, fast)
    assert "path=83" in text and f"keepalive-time=100 ! video/x-raw,format={color} !" in text and "level=(string)4.2" in text
    assert "video_bitrate=20000000" in text and "videorate" not in text  # videorate retiendrait une image
    if "capssetter" in text:  # placé avant les conversions, sinon il leur cache le format demandé
        assert text.index("capssetter") < text.index("videoconvert")


def test_the_connection_carries_no_capture():
    text = kvm_media.link_description(["top", "bottom"], "vp8", {"top": 11, "bottom": 12})
    assert "pipewiresrc" not in text and "pulsesrc" not in text and "name=in_audio" in text
    assert "ssrc=(uint)11" in text and "payload=(int)96" in text and "payload=(int)97" in text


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


def test_the_desktop_closes_a_valve_for_the_hidden_screen():
    found = {"top": {"path": "5", "fd": 9, "crop": (0, 0, 0, 720)}, "bottom": {"crop": (226, 720, 227, 0)}, "workspace": (1280, 1440)}
    text = kvm_media.desktop_video(found, "vp8", {"top": True, "bottom": False})
    assert "valve name=valve_top drop=false" in text and "valve name=valve_bottom drop=true" in text
    assert text.count("pipewiresrc") == 1 and text.count("name=whole") == 1


def test_steam_never_counts_as_a_hidden_cursor():
    import kvm_gamescope

    class Size:
        x = True

        def _first(self):
            return 1

        def steam_focused(self):
            return True

    watch = kvm_gamescope.CursorWatch.__new__(kvm_gamescope.CursorWatch)
    watch.size, watch.fixes, watch._known = Size(), object(), {}
    assert watch.hidden() is False
    watch.fixes = None
    assert watch.hidden() is None  # bibliothèque absente : la page garde le curseur visible


def connection(view="none", **more):
    kvm_media.Gst.init(None)
    fake = {"top": {"desc": "videotestsrc is-live=true"}, "bottom": {"desc": "videotestsrc is-live=true"}, "audio": "audiotestsrc is-live=true"}
    return kvm_media.Session(fake, "vp8", lambda text: None, lambda: None, view, **more)


def wait_for(done, seconds=8.0):
    import time
    end = time.monotonic() + seconds
    while not done() and time.monotonic() < end:
        time.sleep(0.02)
    return done()


def test_an_idle_screen_does_not_date_the_next_pictures_in_the_past():
    """pipewiresrc date les images répétées de l'heure de l'horloge : le temps écoulé doit se compter de la même façon."""
    session = connection()
    assert session.pipe.get_base_time() == 0 and session.pipe.get_start_time() == kvm_media.Gst.CLOCK_TIME_NONE
    session.show("top", None, True)
    top = session.captures[0]
    assert wait_for(lambda: "envoi_top" in top.counts)
    pipe = top.pipe
    assert pipe.get_base_time() == 0 and pipe.get_start_time() == kvm_media.Gst.CLOCK_TIME_NONE
    assert session.close(wait=True)
    assert pipe.get_state(0)[1] == kvm_media.Gst.State.NULL  # vraiment arrêtée avant la suivante


def test_the_offer_does_not_wait_for_a_picture_and_nothing_stays_open():
    import os
    import time

    def files():
        return len(os.listdir("/proc/self/fd"))

    if not kvm_media.Gst.ElementFactory.find("nicesink"):
        pytest.skip("libnice absente")
    connection().close(wait=True)
    before = None
    for turn in range(6):
        session = connection("none")  # aucun écran filmé : aucune image ne peut venir
        began = time.monotonic()
        sdp = session.offer()
        assert time.monotonic() - began < 3.0
        assert sdp.count("m=video") == 2 and sdp.count("m=audio") == 1 and "VP8/90000" in sdp
        assert session.close(wait=True)
        if turn == 1:
            before = files()
    assert files() <= before + 4  # chaque connexion laissait 28 fichiers ouverts, jusqu'à ne plus pouvoir se connecter


def chain(name="top", source="videotestsrc is-live=true"):
    return (f"{source} ! video/x-raw,width=64,height=64,framerate=30/1 ! identity name=capture_{name} ! videoconvert ! "
            f"vp8enc name=enc_{name} deadline=1 ! rtpvp8pay name=pay_{name} ! {kvm_media.OUT.format(name=name)}")


def test_a_capture_without_pictures_is_restarted_then_given_up(monkeypatch):
    kvm_media.Gst.init(None)
    monkeypatch.setattr(kvm_media, "FIRST_PICTURE_S", 0.2)
    tries = []

    def broken(names, settings, attempt):
        tries.append(attempt)
        return chain(source="filesrc location=/n/existe/pas ! decodebin")

    capture = kvm_media.Capture(("top",), broken, lambda name, sample: None)
    capture.want({"fast": True})
    assert wait_for(lambda: capture.gave_up)
    assert tries == [0, 1, 2, 3] and capture.error
    capture.close()
    assert capture.join(3)


def test_a_capture_that_only_fails_once_comes_back():
    kvm_media.Gst.init(None)
    got = []
    capture = kvm_media.Capture(("top",), lambda names, settings, attempt: chain() if attempt else "nimporte quoi",
                                lambda name, sample: got.append(name))
    capture.want({"fast": True})
    assert wait_for(lambda: len(got) > 3) and not capture.gave_up
    first = capture.pipe.get_by_name("pay_top").get_property("seqnum")
    capture.restart()  # la même piste continue pour le navigateur : la numérotation se suit
    assert wait_for(lambda: capture._sequence.get("top") and len(got) > 10)
    assert 0 < (capture._sequence["top"] - first) % 65536 < 200
    capture.close()
    assert capture.join(3) and capture.pipe is None


def test_a_still_screen_is_woken_up_and_never_given_up(monkeypatch):
    kvm_media.Gst.init(None)
    monkeypatch.setattr(kvm_media, "FIRST_PICTURE_S", 0.3)
    woken, tries = [], []

    def frozen(names, settings, attempt):  # raccordée, mais aucune image : la vanne laisse passer le format seul
        tries.append(attempt)
        return chain(source="videotestsrc is-live=true ! valve drop=true drop-mode=forward-sticky-events")

    if not kvm_media.Gst.ElementFactory.make("valve").find_property("drop-mode"):
        pytest.skip("GStreamer trop ancien")
    capture = kvm_media.Capture(("top",), frozen, lambda name, sample: None, woken.append)
    capture.want({"fast": True})
    assert wait_for(lambda: capture.still)
    wait_for(lambda: False, 1.0)
    assert woken and tries == [0, 2] and not capture.gave_up  # une seule relance, avec l'autre format
    capture.close()
    capture.join(3)


def test_a_second_window_takes_over_only_when_asked():
    import kvm_server

    class Open:
        connected, told = True, []

        def tell(self, message):
            self.told.append(message)

        def close(self, wait=False):
            raise InterruptedError  # la suite de l'ouverture ne concerne pas ce test

    state = kvm_server.State.__new__(kvm_server.State)
    state.session, state.page = Open(), "a"
    with pytest.raises(kvm_server.Taken):
        state._open("vp8", "both", None, True, "b", asked=False)  # reconnexion automatique d'un vieil onglet
    assert state.page == "a" and not Open.told
    with pytest.raises(InterruptedError):
        state._open("vp8", "both", None, True, "b", asked=True)
    assert state.page == "b" and Open.told == [{"t": "taken"}]


def test_a_blocked_video_restarts_the_server_once(monkeypatch):
    import kvm_server

    class Stuck:
        closed, connected, still, stuck_for, told = False, True, False, 0.0, []

        def problem(self):
            return self.why

        def tell(self, message):
            self.told.append(message)

    state = kvm_server.State.__new__(kvm_server.State)
    state.busy_since, state.error, state._told_still, state.session = None, "", False, Stuck()
    reasons = []
    state.restart = reasons.append
    Stuck.why = ""
    state.watch_video()
    assert not reasons
    Stuck.stuck_for = kvm_server.STUCK_S + 1
    state.watch_video()
    Stuck.stuck_for, Stuck.why = 0.0, "aucune image"
    monkeypatch.setenv("OMNITHOR_KVM_RESTARTS", "0")
    state.watch_video()
    assert reasons == ["capture bloquée", "aucune image"]
    monkeypatch.setenv("OMNITHOR_KVM_RESTARTS", "1")  # déjà relancé : le dire une fois, sans tourner en rond
    state.watch_video()
    state.watch_video()
    assert len(reasons) == 2 and Stuck.told == [{"t": "trouble", "text": "aucune image"}]


def test_the_console_side_restarts_a_blocked_server(monkeypatch, tmp_path):
    import kvm_control
    server = tmp_path / "server.py"
    server.write_text("import json, os, sys, time\nn = int(os.environ['OMNITHOR_KVM_RESTARTS'])\n"
                      "print(json.dumps({'code': '123456', 'n': n}), flush=True)\n"
                      "if n < 2: os._exit(75)\nsys.stdin.read()\n")
    monkeypatch.setattr(kvm_control, "SERVER", str(server))
    monkeypatch.setattr(kvm_control, "FLAG", str(tmp_path / "flag"))
    monkeypatch.setattr(kvm_control.time, "sleep", lambda s: None)
    control = kvm_control.KvmControl()
    control.start()
    assert wait_for(lambda: control.info.get("n") == 2) and control.running
    control.stop()
    assert not control.running and not kvm_control.wanted()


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


@pytest.mark.parametrize("ended", [True, False])
def test_the_server_leaves_only_once_its_capture_has_stopped(ended):
    from types import SimpleNamespace
    done = []
    session = SimpleNamespace(close=lambda wait=False: (done.append(wait), ended)[1])
    keys = SimpleNamespace(leave=lambda: done.append("released"), dev=SimpleNamespace(close=lambda: done.append("closed")))
    assert kvm_server.leave(SimpleNamespace(session=session, input=keys)) is ended
    assert done == ["released", True, "closed"]
    assert kvm_server.leave(SimpleNamespace(session=None, input=None))


def test_the_server_is_never_killed_while_it_still_has_time_to_stop():
    """Killed while it films, it can take gamescope down, and the game with it."""
    import kvm_control
    import kvm_media
    assert kvm_control.PATIENCE_S >= kvm_media.CLOSE_S + 0.3 + 0.5              # leave() attend 0,3 s de plus


@pytest.mark.parametrize("closed,ends", [(False, True), (False, False), (True, True), (True, False), (False, None)])
def test_the_server_stops_filming_before_it_starts_again(monkeypatch, closed, ends):
    """ends : ce que répond close(wait=True) ; None : il ne répond pas. Une capture bloquée : gamescope est mis en pause d'abord."""
    import time
    import kvm_media
    from types import SimpleNamespace
    done = []
    monkeypatch.setattr(kvm_media, "CLOSE_S", 0.1, raising=False)
    monkeypatch.setattr(kvm_server.os, "_exit", lambda code: done.append(code))
    monkeypatch.setattr(kvm_server.capture_stall, "hold", lambda: done.append("pause"))
    session = SimpleNamespace(closed=closed, close=lambda wait=False: wait and (time.sleep(2) if ends is None else ends))
    began = time.monotonic()
    kvm_server.State.restart(SimpleNamespace(session=session), "image bloquée")
    assert done == ([] if ends else ["pause"]) + [kvm_server.RESTART]
    assert time.monotonic() - began < 1.5
    done.clear()
    kvm_server.State.restart(SimpleNamespace(session=None), "image bloquée")
    assert done == [kvm_server.RESTART]


def test_switching_a_frozen_server_off_does_not_block_the_touch_screen(monkeypatch, tmp_path):
    import time
    import kvm_control
    server = tmp_path / "server.py"
    server.write_text("import json, os, time\nprint(json.dumps({'code': '1', 'pid': os.getpid()}), flush=True)\ntime.sleep(30)\n")
    asked = []
    monkeypatch.setattr(kvm_control, "SERVER", str(server))
    monkeypatch.setattr(kvm_control, "FLAG", str(tmp_path / "flag"))
    monkeypatch.setattr(kvm_control, "PATIENCE_S", 0.6, raising=False)
    monkeypatch.setattr(kvm_control.capture_stall, "ask", lambda: asked.append(True))
    monkeypatch.setattr(kvm_control.capture_stall, "hold", lambda bottom=True: None)
    monkeypatch.setattr(kvm_control.top_feed, "forget", lambda: None)
    control = kvm_control.KvmControl()
    control.start()
    assert wait_for(lambda: control.info.get("pid"))
    first, pid = control.proc, control.info["pid"]
    began = time.monotonic()
    control.stop()
    assert time.monotonic() - began < 0.3 and not control.running
    control.start()                                                # remis aussitôt : il attend que le port soit libre
    assert control.running and first.poll() is None
    assert wait_for(lambda: control.info.get("pid") not in (None, pid)) and first.poll() is not None and asked
    control.stop()
    control.start()
    control.stop()                                                 # le dernier mot l'emporte
    time.sleep(1.0)
    assert not control.running and control.proc is None and not kvm_control.wanted()
    control.start()
    assert wait_for(lambda: control.info.get("pid"))
    last = control.proc
    control.stop(forget=False)                                     # l'écran du bas s'arrête : lui attend
    assert last.poll() is not None and kvm_control.wanted()


class Keys:
    """Des appareils virtuels qui retiennent ce qui est enfoncé."""
    kb, mouse, tablet = "kb", "mouse", "tablet"

    def __init__(self):
        self.down, self.pressed = set(), []

    def emit(self, fd, *events):
        for kind, code, value in events:
            if kind == 1:
                (self.down.add if value else self.down.discard)(code)
                self.pressed += [code] if value else []


def test_what_is_held_is_let_go_when_the_network_is_cut(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(kvm_input.time, "monotonic", lambda: now[0])
    inp = kvm_input.Input(Keys())
    inp.handle({"t": "k", "c": 17, "d": 1})
    now[0] += 60
    inp.watch()
    assert inp.dev.down == {17}                                                # une page d'avant, qui ne dit jamais qu'elle est là
    for _ in range(5):
        inp.handle({"t": "here"})
        now[0] += 1
        inp.watch()
    assert inp.dev.down == {17}
    now[0] += 3
    inp.watch()
    assert inp.dev.down == set()


def test_a_text_being_typed_stops_with_the_connection():
    import threading
    inp = kvm_input.Input(Keys())
    left = []
    typing = threading.Thread(target=lambda: left.append(inp.type_text("a" * 2000)))
    typing.start()
    wait_for(lambda: len(inp.dev.pressed) > 5)
    inp.release_all()                                                          # la page perd le focus : le texte continue
    wait_for(lambda: len(inp.dev.pressed) > 12)
    inp.leave()
    count = len(inp.dev.pressed)
    typing.join(2)
    assert not typing.is_alive() and len(inp.dev.pressed) - count <= 1 and inp.dev.down == set() and left[0] > 1500


def test_a_text_too_long_says_how_much_is_missing(monkeypatch):
    monkeypatch.setattr(kvm_input.time, "sleep", lambda s: None)
    assert kvm_input.Input(Keys()).type_text("a" * 5000 + "bcd") == 3
    assert kvm_input.Input(Keys()).type_text("aé") == 0


def test_nothing_is_received_once_the_connection_is_closed():
    from types import SimpleNamespace
    said = []
    session = SimpleNamespace(closed=False, on_message=said.append)
    kvm_media.Session._receive(session, None, '{"t":"k"}')
    session.closed = True
    kvm_media.Session._receive(session, None, '{"t":"k"}')
    assert len(said) == 1


def test_waiting_for_the_owner_to_allow_the_desktop_is_not_a_blockage():
    """KDE asks on the console the first time: answering within a minute must not restart the server."""
    import threading
    state = kvm_server.State.__new__(kvm_server.State)
    seen = []
    state.lock, state.busy_since, state.session, state.page = threading.Lock(), None, None, ""
    state.portal = type("Portal", (), {"start": lambda self: seen.append(state.busy_since)})()
    state._open = lambda *a: (seen.append(state.busy_since is not None), ("sdp", []))[1]
    assert state.open_session("vp8") == ("sdp", []) and seen == [None, True] and state.busy_since is None


def test_the_reason_of_a_refused_upload_reaches_the_page(monkeypatch, tmp_path):
    import http.client
    import os
    import threading
    from types import SimpleNamespace
    state = SimpleNamespace(auth=SimpleNamespace(check=lambda *a: True), last_active=0, heard=0, error="")
    monkeypatch.setattr(kvm_server.Handler, "state", state, raising=False)
    monkeypatch.setattr(kvm_server.Handler, "setup", kvm_server.BaseHTTPRequestHandler.setup)
    monkeypatch.setattr(kvm_server.kvm_files, "download_dir", lambda: str(tmp_path))
    monkeypatch.setattr(kvm_server.os, "statvfs", lambda path: os.statvfs_result((4096, 4096, 10, 1, 1, 1, 1, 1, 0, 255)))
    server = kvm_server.ThreadingHTTPServer(("127.0.0.1", 0), kvm_server.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        for path in ("/api/upload?name=x", "/api/save-upload?appid=42"):
            (tmp_path / ".local/share").mkdir(parents=True, exist_ok=True)
            monkeypatch.setenv("HOME", str(tmp_path))
            link = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
            link.request("POST", path, body=bytes(30 << 20), headers={"X-KVM": "1", "Cookie": "kvm=x"})
            answer = link.getresponse()
            assert answer.status == 413 and "pas assez de place" in json.loads(answer.read())["error"]
            link.close()
        link = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
        link.request("POST", "/api/login", body=b"pas du json", headers={"X-KVM": "1"})
        assert link.getresponse().status == 500 and state.error == ""          # personne n'est entré : rien à dire sur la console
    finally:
        server.shutdown()
        server.server_close()
