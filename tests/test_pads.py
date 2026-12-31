"""La page Touches : cases, combinaisons, macros, manette, et le choix d'une zone avec zoom."""
import json
import math
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import gamepad  # noqa: E402
import pad_items  # noqa: E402
import pads  # noqa: E402


def tile(**kw):
    return pads.clean_tile({"x": 0, "y": 0, "w": 4, "h": 4, "items": ["k:30"], **kw})


def player():
    log = []
    return pads.Player(lambda item, down: log.append((item, down)), wait=lambda stop, seconds: None), log


def until(condition, seconds=5):
    end = time.monotonic() + seconds
    while not condition() and time.monotonic() < end:
        time.sleep(0.003)
    assert condition()


# -- actions ------------------------------------------------------------------------------------------------
def test_only_known_actions_are_accepted():
    good = ["k:30", "m:left", "m:up", "v:down", "g:South", "s:L:up", "s:R:right", "y:rollleft", "p:0.51,0.3200", "p:1.0,0.0", "a:page:map", "a:off"]
    bad = ["", "k:", "k:0", "k:999", "k:-1", "m:zz", "g:Turbo", "s:X:up", "s:L", "y:", "p:2.0,0.1", "p:1.5,0.1", "p:a,b", "a:page:settings", "rm -rf", None, 3, "k:30;"]
    assert all(pad_items.valid(i) for i in good) and not any(pad_items.valid(i) for i in bad)
    assert pad_items.label("s:L:up") == "Stick gauche haut" and pad_items.label("k:71") == "Num 7" and pad_items.label("k:30", lambda c: "A") == "A"


def test_everything_the_page_offers_is_a_valid_action():
    pytest.importorskip("gi").require_version("Gtk", "3.0")
    ui = pytest.importorskip("ui", exc_type=(ImportError, ValueError))
    assert ui
    import page_pads
    for category in pad_items.MIXED:
        boxes = page_pads._boxes(category)
        assert boxes and all(pad_items.valid(i) for items, *_ in boxes for i in items), category
        for i, (_, _, x, y, w, h, _) in enumerate(boxes):
            assert x >= 14 and x + w <= 1227 and y >= 250 and y + h <= (450 if category == "keyboard" else 960), (category, i)
            for _, _, x2, y2, w2, h2, _ in boxes[i + 1:]:
                assert not (x < x2 + w2 and x2 < x + w and y < y2 + h2 and y2 < y + h), (category, i)


# -- cases --------------------------------------------------------------------------------------------------
def test_the_buttons_of_1_3_0_are_taken_over(tmp_path):
    path = tmp_path / "pads.json"
    path.write_text(json.dumps({"": [{"x": 0, "y": 0, "w": 2, "h": 1, "keys": [29, 31], "how": "hold", "name": "Sauver"},
                                     {"x": 2, "y": 0, "w": 1, "h": 1, "keys": [0x110], "how": "toggle", "name": ""},
                                     {"x": 5, "y": 3, "w": 1, "h": 1, "keys": [2, 3], "how": "steps", "name": ""}], "42": []}))
    store = pads.Pads(str(path))
    a, b, c = store.layouts[""]["tiles"]
    assert (a["x"], a["w"], a["h"], a["items"], a["name"]) == (0, 8, 4, ["k:29", "k:31"], "Sauver")
    assert b["items"] == ["m:left"] and b["how"] == "toggle" and (c["x"], c["y"]) == (20, 12)
    assert c["kind"] == "macro" and [s for s in c["steps"] if s[0] != "wait"] == [["down", "k:2"], ["up", "k:2"], ["down", "k:3"], ["up", "k:3"]]
    store.save()
    again = pads.Pads(str(path))
    assert again.layouts == store.layouts and store.own("42") and not store.own("7")


@pytest.mark.parametrize("raw", ["[]", "3", "{", '{"version": 2}', '{"version": 2, "layouts": {"": {"tiles": 3, "back": "../../etc/passwd", "style": 4}}}',
                                 '{"version": 2, "layouts": {"": {"tiles": [1, null, {"x": 23, "y": 0, "w": 4, "h": 4}, {"x": 0, "y": 0, "w": 1, "h": 1}], "back": ".x"}}}'])
def test_a_damaged_file_gives_an_empty_page(tmp_path, raw):
    (tmp_path / "p.json").write_text(raw)
    assert pads.Pads(str(tmp_path / "p.json")).shown("5") == {"tiles": [], "back": "", "style": "solid"}


def test_tiles_are_cleaned():
    t = tile(items=["k:30", "k:30", "zz", *(f"k:{n}" for n in range(40, 60))], how="?", name="n" * 99)
    assert len(t["items"]) == pads.MAX_ITEMS and t["items"][0] == "k:30" and t["how"] == "hold" and len(t["name"]) == pads.MAX_NAME
    m = tile(kind="macro", steps=[["down", "k:2"], ["wait", 5], ["wait", -3], ["wait", 1e9], ["down", "x"], ["up"], 4, ["wait", True]], repeat="?")
    assert m["steps"] == [["down", "k:2"], ["wait", 5]] and m["repeat"] == "once"
    assert tile(kind="map", box=[9, 9, 9, 9])["box"] == [0.0, 0.0, 1.0, 1.0] and tile(kind="stick", side="Z")["side"] == "L"


def test_a_new_tile_lands_under_the_finger_without_covering_another():
    tiles = []
    first = pads.Pads.spot(tiles, 12.2, 8.1)
    assert (first["x"], first["y"], first["w"]) == (10, 6, 4)
    tiles.append(first)
    for x, y in ((14.5, 8.1), (9.5, 7), (0, 0), (23.9, 15.9)):
        spot = pads.Pads.spot(tiles, x, y)
        assert spot["x"] <= x < spot["x"] + spot["w"] and pads.Pads.free(tiles, spot)
    walls = [tile(x=0, y=0, w=24, h=7), tile(x=0, y=9, w=24, h=7), tile(x=0, y=7, w=10, h=2), tile(x=12, y=7, w=12, h=2)]
    assert pads.Pads.spot(walls, 11, 8) == {"x": 10, "y": 7, "w": 2, "h": 2} and pads.Pads.spot(walls[:3] + [tile(x=11, y=7, w=13, h=2)], 10.5, 8) is None


def test_moving_stretching_and_copying(tmp_path):
    store = pads.Pads(str(tmp_path / "p.json"))
    tiles = store.shown(None)["tiles"]
    a, b = tile(), tile(x=6)
    tiles += [a, b]
    assert store.reshape(tiles, a, w=6) and not store.reshape(tiles, a, w=7) and not store.reshape(tiles, a, h=1) and not store.reshape(tiles, b, x=21)
    new = store.duplicate(tiles, a)
    assert new["items"] == a["items"] and new["items"] is not a["items"] and pads.Pads.free(tiles, new, new)
    store.set_own("7", True)
    store.shown("7")["tiles"][0]["items"].append("k:5")
    assert a["items"] == ["k:30"]


# -- jouer --------------------------------------------------------------------------------------------------
def test_nothing_stays_pressed():
    play, log = player()
    combo, lock, same = tile(items=["s:L:up", "g:West"]), tile(items=["k:42"], how="toggle"), tile(items=["g:West"])
    play.down(1, combo)
    play.down(2, same)
    play.up(1)
    assert log == [("s:L:up", True), ("g:West", True), ("s:L:up", False)]  # X est encore tenu par l'autre case
    play.up(2)
    assert log[-1] == ("g:West", False)
    play.down(3, lock)
    play.up(3)
    assert log[-1] == ("k:42", True) and play.on(lock)
    play.down(4, combo)
    play.release()
    state = dict(log)
    assert not any(state.values()) and not play.on(lock)
    size = len(log)
    play.up(4)                                                # le doigt se lève après : rien de plus
    assert len(log) == size


def test_a_macro_plays_in_order_and_lets_go_of_everything():
    play, log = player()
    play.down(1, tile(kind="macro", steps=[["down", "k:29"], ["wait", 40], ["down", "k:46"], ["up", "k:46"], ["down", "g:South"]]))
    play.up(1)
    until(lambda: not play.macros)
    assert log == [("k:29", True), ("k:46", True), ("k:46", False), ("g:South", True), ("g:South", False), ("k:29", False)]


@pytest.mark.parametrize("repeat", ["hold", "toggle"])
def test_a_looping_macro_stops(repeat):
    log = []
    play = pads.Player(lambda item, down: log.append((item, down)))
    one = tile(kind="macro", steps=[["down", "k:2"], ["up", "k:2"]], repeat=repeat)
    play.down(1, one)
    if repeat == "toggle":
        play.up(1)
    until(lambda: len(log) >= 6)
    assert play.on(one)
    if repeat == "toggle":
        play.down(2, one)
    play.up(1 if repeat == "hold" else 2)
    until(lambda: not play.macros)
    assert len(log) < 60 and log[-1] == ("k:2", False)       # jamais une boucle folle
    play.down(3, tile(kind="macro", steps=[["down", "k:3"], ["wait", 10_000]], repeat="once"))
    until(lambda: log[-1] == ("k:3", True))
    play.release()                                            # quitter la page coupe un long délai
    until(lambda: log[-1] == ("k:3", False), 1)


def test_a_recording_keeps_its_rhythm():
    events = [(10.0, "down", "k:29"), (10.12, "down", "k:46"), (10.2, "up", "k:46")]
    assert pads.recorded(events) == [["down", "k:29"], ["wait", 120], ["down", "k:46"], ["wait", 80], ["up", "k:46"], ["wait", 40], ["up", "k:29"]]
    assert {s[1] for s in pads.recorded(events, 40) if s[0] == "wait"} == {40}
    assert pads.recorded([]) == [] and pads.recorded([(0, "down", "k:2"), (99, "up", "k:2")])[1] == ["wait", pads.WAIT_MAX]


def test_each_action_goes_to_the_right_device():
    log = []

    class Spy:
        def __init__(self, name):
            self.name = name

        def __getattr__(self, call):
            return lambda *a: log.append((self.name, call, *a))
    hands = pads.Hands(lambda: Spy("clavier"), Spy("manette"), lambda: Spy("doigt"), lambda name: log.append(name))
    for item in ("k:30", "m:right", "g:North", "s:R:up", "y:left", "p:0.5,0.25", "a:page:map"):
        hands.act(item, True)
        hands.act(item, False)
    assert log == [("clavier", "key", 30, True), ("clavier", "key", 30, False), ("clavier", "mouse_button", 0x111, True), ("clavier", "mouse_button", 0x111, False),
                   ("manette", "button", "North", True), ("manette", "button", "North", False), ("manette", "stick", "R", "up", True), ("manette", "stick", "R", "up", False),
                   ("manette", "turn", "left", True), ("manette", "turn", "left", False), ("doigt", "touch", 0.5, 0.25), ("doigt", "lift"), "a:page:map"]
    log.clear()
    hands.act("v:right", True)
    hands.act("m:down", True)
    until(lambda: len(log) > 12)
    hands.act("v:right", False)
    hands.act("m:down", False)
    until(lambda: hands._thread is None)
    moves, wheel = [e for e in log if e[1] == "emit_mouse_rel"], [e for e in log if e[1] == "emit_scroll"]
    assert all(e[2] > 0 and e[3] == 0 for e in moves) and wheel and all(e[2:] == (0, -120) for e in wheel) and len(wheel) < len(moves)
    pads.Hands(lambda: None, None, lambda: None).act("p:0.5,0.5", True)  # pas de doigt virtuel sur le bureau


# -- manette ------------------------------------------------------------------------------------------------
class Bus:
    def __init__(self):
        self.sent, self.lock = [], threading.Lock()

    def ready(self):
        return True

    def send(self, event, value):
        self.sent.append((event, value))


def test_the_stick_adds_its_directions_and_comes_back_to_rest():
    pad = gamepad.Gamepad(Bus())
    pad.stick("L", "up", True)
    assert pad.bus.sent[0] == ("Gamepad:Axis:LeftStick", (0.0, -1.0))     # vers le haut : négatif, comme la vraie manette
    pad.stick("L", "right", True)
    x, y = pad._position("L")
    assert math.isclose(math.hypot(x, y), 1) and x > 0 > y
    until(lambda: len(pad.bus.sent) > 5)                                   # répété tant qu'il est tenu
    pad.stick("L", "up", False)
    pad.stick("L", "right", False)
    until(lambda: pad._thread is None)
    assert pad.bus.sent[-1] == ("Gamepad:Axis:LeftStick", (0.0, 0.0))
    pad.place("R", 3, 0)
    assert pad._position("R") == (1.0, 0.0)
    pad.button("RightTrigger", True)
    assert pad.bus.sent[-2:] == [("Gamepad:Trigger:RightTrigger", 1.0), ("Gamepad:Button:RightTrigger", True)]
    pad.turn("left", True)
    pad.release()
    last = {}
    for event, value in pad.bus.sent:
        last[event] = value
    assert last["Gamepad:Axis:RightStick"] == (0.0, 0.0) and last["Gamepad:Button:RightTrigger"] is False
    assert last["Gamepad:Trigger:RightTrigger"] == 0.0 and last["Gyroscope:Center"] == (0.0, 0.0, 0.0)


def test_the_values_travel_in_the_form_armada_reads():
    GLib = pytest.importorskip("gi.repository.GLib")
    calls = []

    class System:
        def call(self, *args):
            calls.append(args[4].print_(True))
    bus = gamepad.Bus()
    bus._bus, bus._path = System(), "/x"
    bus.send("Gamepad:Button:South", True)
    bus.send("Gamepad:Axis:LeftStick", (0.0, -1.0))
    bus.send("Gamepad:Trigger:LeftTrigger", 1.0)
    assert calls == ["('Gamepad:Button:South', <true>)", "('Gamepad:Axis:LeftStick', <[0.0, -1.0]>)", "('Gamepad:Trigger:LeftTrigger', <1.0>)"] and GLib


# -- choisir une zone ---------------------------------------------------------------------------------------
@pytest.fixture
def picker():
    pytest.importorskip("gi").require_version("Gtk", "3.0")
    pytest.importorskip("ui", exc_type=(ImportError, ValueError))
    import zonepick
    return zonepick.ZonePicker


def test_zooming_makes_the_finger_precise(picker):
    pick = picker([0.02, 0.02, 0.1, 0.18])
    assert pick.zoom > 3 and all(0 <= v <= 1 for v in pick.view)
    x, y = pick.to_screen(0.07, 0.1)
    before = list(pick.box)
    pick.down(1, x, y)
    pick.move(1, x + 60, y)
    pick.up(1)
    moved = pick.box[0] - before[0]
    assert 0 < moved < 60 / 1212 / 3 + 0.001 and pick.box[2:] == before[2:]
    pick.scale(100)
    assert pick.zoom == pytest.approx(8)
    pick.nudge("right")
    assert pick.box[0] - before[0] - moved == pytest.approx(1 / 1920, abs=2e-4)
    pick.resize = True
    pick.nudge("down")
    assert pick.box[3] > before[3]
    pick.scale(1 / 100)
    assert pick.view == [0.0, 0.0, 1.0, 1.0]


def test_two_fingers_pinch_around_their_middle(picker):
    pick = picker()
    pick.down(1, 500, 400)
    pick.down(2, 700, 400)
    held = pick.to_image(600, 400)
    pick.move(1, 300, 400)
    pick.move(2, 900, 400)
    assert pick.zoom == pytest.approx(3) and pick.to_image(600, 400) == pytest.approx(held)
    box = list(pick.box)
    pick.up(1)
    pick.move(2, 100, 100)                                  # le doigt qui reste ne déplace rien
    pick.up(2)
    assert pick.box == box and not pick.down(3, 600, 900)


def test_a_point_stays_on_the_screen(picker):
    pick = picker(point=True)
    pick.down(1, 14, 92)
    assert pick.box[:2] == [0.0, 0.0]
    pick.move(1, 5000, 5000)
    assert pick.box[:2] == [1.0, 1.0]
    assert pad_items.valid(f"p:{pick.box[0]:.4f},{pick.box[1]:.4f}")
