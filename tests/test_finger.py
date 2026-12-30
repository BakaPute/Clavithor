"""Le doigt virtuel et la conversion « glisser » du pavé."""
import os
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))

import finger  # noqa: E402


class Bridge:
    def __init__(self):
        self.calls = []

    def mouse_button(self, code, down):
        self.calls.append(("button", code, down))

    def emit_mouse_rel(self, dx, dy):
        self.calls.append(("move", dx, dy))

    def release_all(self):
        self.calls.append(("release",))


class Spy:
    def __init__(self):
        self.calls = []

    def touch(self, x, y):
        self.calls.append(("touch", round(x, 3), round(y, 3)))

    def lift(self):
        self.calls.append(("lift",))


def drag(enabled=True, pointer=(960, 540, 1920, 1080)):
    bridge, spy = Bridge(), Spy()
    finger.FingerDrag(bridge, spy, lambda: pointer, lambda: enabled)
    return bridge, spy


def test_drag_becomes_a_finger_starting_at_the_pointer():
    bridge, spy = drag()
    bridge.mouse_button(0x110, True)
    bridge.emit_mouse_rel(3, 0)          # tremblement : rien encore
    bridge.emit_mouse_rel(-195, 0)
    bridge.emit_mouse_rel(-192, 108)
    bridge.mouse_button(0x110, False)
    assert bridge.calls == []            # ni clic ni mouvement de souris
    assert spy.calls == [("touch", 0.5, 0.5), ("touch", 0.4, 0.5), ("touch", 0.3, 0.6), ("lift",)]


def test_tap_stays_a_click_and_plain_moves_stay_mouse():
    bridge, spy = drag()
    bridge.emit_mouse_rel(10, 0)
    bridge.mouse_button(0x110, True)
    bridge.emit_mouse_rel(2, 1)
    bridge.mouse_button(0x110, False)
    bridge.mouse_button(0x111, True)
    assert bridge.calls == [("move", 10, 0), ("button", 0x110, True), ("button", 0x110, False), ("button", 0x111, True)]
    assert spy.calls == []


def test_switched_off_or_without_gamescope_it_is_a_mouse_drag():
    for bridge, spy in (drag(enabled=False), drag(pointer=None)):
        bridge.mouse_button(0x110, True)
        bridge.emit_mouse_rel(20, 0)
        bridge.mouse_button(0x110, False)
        assert bridge.calls == [("button", 0x110, True), ("move", 20, 0), ("button", 0x110, False)]
        assert spy.calls == []


def test_release_all_lifts_the_finger():
    bridge, spy = drag()
    bridge.mouse_button(0x110, True)
    bridge.emit_mouse_rel(50, 0)
    bridge.release_all()
    assert spy.calls[-1] == ("lift",) and bridge.calls == [("release",)]


def test_kernel_events_of_one_contact():
    read, write = os.pipe()
    f = finger.Finger(fd=write)
    f.touch(0.5, 1.2)
    f.touch(0.25, 0.5)
    f.lift()
    f.lift()  # déjà levé : rien
    data = os.read(read, 65536)
    events = [finger.EVENT.unpack_from(data, i)[2:] for i in range(0, len(data), finger.EVENT.size)]
    assert events.count((1, finger.BTN_TOUCH, 1)) == 1 and events.count((1, finger.BTN_TOUCH, 0)) == 1
    assert (3, finger.MT_Y, finger.MAX) in events and (3, finger.MT_ID, -1) in events
    assert sum(1 for e in events if e == (0, 0, 0)) == 3
    os.close(read)
    os.close(write)


def test_web_left_button_is_a_mouse_inside_a_game():
    import kvm_input

    class Devices:
        kb, mouse, tablet = 1, 2, 3
        sent = []

        def emit(self, fd, *events):
            self.sent.append((fd, *events))

    class Warp:
        def move(self, x, y):
            Devices.sent.append(("warp", x, y))

    inp = kvm_input.Input(Devices(), warp=Warp())
    inp.finger, inp.finger_wanted = Spy(), lambda: False
    for phase in ("down", "move", "up"):
        inp.handle({"t": "f", "p": phase, "x": 0.5, "y": 0.5})
    assert inp.finger.calls == [] and not inp.held
    assert [e for e in Devices.sent if e[0] == 2] == [(2, (1, 0x110, 1)), (2, (1, 0x110, 0))]
    # dans Steam, un appui presque immobile est un vrai clic de souris : un toucher court s'y perd
    inp.finger_wanted = lambda: True
    del Devices.sent[:]
    for phase, x in (("down", 0.1), ("move", 0.1 + 10 / 1920), ("up", 0.1 + 10 / 1920)):
        inp.handle({"t": "f", "p": phase, "x": x, "y": 0.2})
    assert Devices.sent == [("warp", 0.1, 0.2), (2, (1, 0x110, 1)), (2, (1, 0x110, 0))]
    assert inp.finger.calls == [] and not inp.held
    # en tirant, c'est un doigt parti de l'endroit de l'appui, et aucun clic
    del Devices.sent[:]
    for phase, y in (("down", 0.6), ("move", 0.59), ("move", 0.5), ("move", 0.4), ("up", 0.4)):
        inp.handle({"t": "f", "p": phase, "x": 0.1, "y": y})
    assert inp.finger.calls == [("touch", 0.1, 0.6), ("touch", 0.1, 0.5), ("touch", 0.1, 0.4), ("lift",)]
    assert Devices.sent == [("warp", 0.1, 0.6)]
    # connexion coupée pendant l'appui : ni clic ni doigt resté posé
    del Devices.sent[:], inp.finger.calls[:]
    inp.handle({"t": "f", "p": "down", "x": 0.1, "y": 0.2})
    inp.release_all()
    inp.handle({"t": "f", "p": "up", "x": 0.1, "y": 0.2})
    assert Devices.sent == [("warp", 0.1, 0.2)] and inp.finger.calls == [("lift",), ("lift",)]


def test_trackpad_tap_then_drag_with_the_real_gesture_engine():
    import time

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import engine as E

    class Full(Bridge):
        def tap_button(self, code, *a):
            self.mouse_button(code, True)
            self.mouse_button(code, False)

    bridge, spy = Full(), Spy()
    finger.FingerDrag(bridge, spy, lambda: (960, 540, 1920, 1080), lambda: True)
    g = E.TouchGestureProcessor(bridge)
    bridge.calls.clear()
    g.touch_down(1, 500, 300, 10.0)
    g.touch_up(1, 10.05)
    g.reset_all()
    g.touch_down(2, 505, 300, 10.15)
    for i in range(1, 7):
        g.touch_move(2, 505 + 30 * i, 300, 10.15 + 0.05 * i)
    g.touch_up(2, 10.47)
    g.reset_all()
    time.sleep(E.DRAG_LOCK_S + 0.2)
    assert not [c for c in bridge.calls if c[0] == "button"], bridge.calls  # aucun clic parasite
    assert spy.calls[0][0] == "touch" and spy.calls[-1] == ("lift",) and spy.calls[-2][1] > 0.5
