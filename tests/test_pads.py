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
    assert again.layouts[""] == store.layouts[""] and again.others("7") == [""]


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
    assert store.shown("7")["tiles"] == [] and store.others("7") == [""]      # chaque jeu a ses cases
    store.borrow("7", "")
    store.shown("7")["tiles"][0]["items"].append("k:5")
    assert a["items"] == ["k:30"] and store.others(None) == ["7"]


def test_the_keyboard_menus_of_1_4_0_become_steam_menus(tmp_path):
    path = tmp_path / "p.json"
    tiles = [tile(items=["k:29", "k:3"]), tile(x=4, items=["k:29", "k:2"], name="Moi"), tile(x=8, items=["k:29", "k:46"])]
    path.write_text(json.dumps({"version": 2, "layouts": {"": {"tiles": tiles, "back": "", "style": "solid"}}}))
    store = pads.Pads(str(path))
    assert [t["items"] for t in store.shown("")["tiles"]] == [["a:quick"], ["a:steam"], ["k:29", "k:46"]]
    assert pad_items.ready_name(["a:quick"]) == "Menu rapide" and pad_items.ready_name(["k:46"]) == ""
    store.shown("9")["tiles"].append(tile(items=["k:29", "k:3"]))              # refait exprès depuis : gardé tel quel
    store.save()
    assert pads.Pads(str(path)).shown("9")["tiles"][0]["items"] == ["k:29", "k:3"]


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
                   ("doigt", "touch", 0.5, 0.25), ("doigt", "lift"), "a:page:map"]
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
    pad.release()
    last = {}
    for event, value in pad.bus.sent:
        last[event] = value
    assert last["Gamepad:Axis:RightStick"] == (0.0, 0.0) and last["Gamepad:Button:RightTrigger"] is False
    assert last["Gamepad:Trigger:RightTrigger"] == 0.0


class Kernel:
    """La manette physique : retient ce qu'on y écrit. (Vérifié avec un vrai noyau : voir docs/gamepad.md)"""
    def __init__(self, ok=True):
        self.ok, self.sent, self.name, self.error, self.released = ok, [], "AYN Odin2 Gamepad", "" if ok else "absente", 0

    def find(self):
        return self.ok

    def send(self, event, value):
        self.sent.append((event, value))
        return self.ok

    def close(self):
        self.release()

    def release(self):
        self.released += 1


def test_only_controller_events_go_through_the_administrator_part():
    good = [("Gamepad:Button:South", True), ("Gamepad:Axis:LeftStick", [0, -1.0]), ("Gamepad:Trigger:LeftTrigger", 0.5)]
    bad = [("Keyboard:KeyA", True), ("Gamepad:Button:South", 1), ("Gamepad:Button:Turbo", True), ("Gamepad:Axis:LeftStick", [0]), (["a"], True),
           ("Gamepad:Axis:LeftStick", [0, float("nan")]), ("Gamepad:Axis:LeftStick", [0, 1.5]), ("Gamepad:Trigger:LeftTrigger", True),
           ("Gamepad:Axis:LeftStick", ["a", "b"]), ({}, 1), (3, 1)]
    assert all(gamepad.allowed(*g) for g in good) and not any(gamepad.allowed(*b) for b in bad)
    lines = [json.dumps({"e": e, "v": v}).encode() for e, v in (("Gamepad:Axis:LeftStick", [0, 1]), ("Gamepad:Axis:RightStick", [0, 1]), ("Gamepad:Axis:LeftStick", [1, 0]),
             ("Gamepad:Button:South", True), ("Gamepad:Axis:LeftStick", [0, 0]), ("Gamepad:Button:South", False), ("Keyboard:KeyA", True))]
    assert gamepad.latest([b"{", b"[]", b"4", *lines]) == [("Gamepad:Axis:RightStick", [0, 1]), ("Gamepad:Axis:LeftStick", [1, 0]), ("Gamepad:Button:South", True),
                                                           ("Gamepad:Axis:LeftStick", [0, 0]), ("Gamepad:Button:South", False)]


def test_the_relay_carries_the_buttons_and_nothing_stays_pressed(tmp_path):
    import os
    kernel, path = Kernel(), str(tmp_path / "pad.sock")
    relay = gamepad.Relay(os.getuid(), path, kernel)
    assert os.stat(path).st_mode & 0o777 == 0o600
    link = gamepad.Link(path=path)
    pad = gamepad.Gamepad(link)
    assert not pad.ready()                                                     # l'écran n'attend pas
    until(lambda: link.up)
    pad.button("South", True)
    pad.button("South", False)
    until(lambda: len(kernel.sent) == 2)
    assert kernel.sent == [("Gamepad:Button:South", True), ("Gamepad:Button:South", False)] and link.name == kernel.name
    kernel.ok, kernel.error = False, "absente"
    pad.button("East", True)
    until(lambda: not link.up)
    assert link.error == "absente"
    before = kernel.released
    link._socket.shutdown(2)                                                   # l'écran du bas s'arrête
    until(lambda: kernel.released > before)
    relay.close()


def test_the_console_s_own_controller_is_found(tmp_path, monkeypatch):
    devices = tmp_path / "devices"
    sys_dir, dev = tmp_path / "input", tmp_path / "dev"
    sys_dir.mkdir()
    dev.mkdir()
    key = " ".join(f"{sum(1 << c % 64 for c in gamepad.KEYS.values() if c // 64 == word):x}" for word in range(8, -1, -1))
    rows = (("event1", "virtual/input/input1", "Microsoft X-Box 360 pad", "", "0003", key, "3f"),
            ("event2", "platform/usb/input2", "Manette USB", "usb-1", "0003", key, "3f"),
            ("event3", "platform/keys/input3", "gpio-keys-ayn", "gpio-keys/input0", "0019", "0", "0"),
            ("event4", "platform/uart/input4", "AYN Odin2 Gamepad", "rsinput-gamepad/input0", "0003", key, "3f"))
    for event, where, name, phys, bus, keys, axes in rows:
        folder = devices / where / event
        for file, text in (("name", name), ("phys", phys), ("id/bustype", bus), ("capabilities/key", keys), ("capabilities/abs", axes)):
            path = folder / "device" / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + "\n")
        (sys_dir / event).symlink_to(folder)
        (dev / event).touch()
    assert gamepad.find_real(str(sys_dir), (str(dev),)) == (str(dev / "event4"), "AYN Odin2 Gamepad")
    (dev / "event4").unlink()
    made = []
    (devices / "platform/uart/input4/event4/dev").write_text("13:68\n")
    monkeypatch.setattr(gamepad, "private_node", lambda number: made.append(number) or "")
    assert gamepad.find_real(str(sys_dir), (str(dev),)) == ("", "")
    assert "13:68" in made and "AYN Odin2 Gamepad" in gamepad.seen_devices(str(sys_dir))


def test_a_held_stick_is_kept_by_the_kernel_and_always_given_back(tmp_path, monkeypatch):
    import struct
    fuzz, wrote = {}, []

    def ioctl(_fd, request, data):
        code = request & 0x3F
        if request >> 30 == 2:                                                 # EVIOCGABS
            return struct.pack("6i", 0, *((0, 1552, 30) if code in (2, 5) else (-1408, 1400, 0)), 0, 0)
        fuzz[code] = struct.unpack("6i", data)[3]
        return data
    monkeypatch.setattr(gamepad.fcntl, "ioctl", ioctl)
    monkeypatch.setattr(gamepad.os, "write", lambda _fd, data: wrote.extend(e[2:] for e in gamepad.EVENT.iter_unpack(data) if e[2]) or len(data))
    (tmp_path / "event4").touch()
    pad = gamepad.RealPad(lambda: (str(tmp_path / "event4"), "x"))
    pad.KEEP_S = 0.2
    pad.send("Gamepad:Axis:LeftStick", [0.5, -1])
    assert wrote == [(3, 0, 700), (3, 1, -1408)] and fuzz[0] > 2808 and fuzz[1] > 2808
    pad.send("Gamepad:Axis:LeftStick", [0.5, -1])
    assert len(wrote) == 2                                                     # déjà là
    pad.send("Gamepad:Axis:LeftStick", [0, 0])
    assert wrote[2:] == [(3, 0, 0), (3, 1, 0)] and fuzz[0] == fuzz[1] == 0 and not pad.held
    pad.send("Gamepad:Trigger:RightTrigger", 1.0)
    assert wrote[-1] == (3, 5, 1552) and fuzz[5] > 1552
    until(lambda: not pad.held)                                                # sans nouvelles : rendu
    assert wrote[-1] == (3, 5, 0) and fuzz[5] == 30
    pad.send("Gamepad:Button:West", True)
    pad.release()
    assert wrote[-2:] == [(1, 0x133, 1), (1, 0x133, 0)]


def _pad_kernel(monkeypatch, gone=()):
    """A controller whose fuzz is remembered; descriptors listed in `gone` answer as a device that went away."""
    import struct
    fuzz = {}

    def ioctl(fd, request, data):
        if fd in gone:
            raise OSError(19, "No such device")
        if request >> 30 == 2:
            return struct.pack("6i", 0, -1408, 1408, 0, 0, 0)
        fuzz[request & 0x3F] = struct.unpack("6i", data)[3]
        return data
    monkeypatch.setattr(gamepad.fcntl, "ioctl", ioctl)
    monkeypatch.setattr(gamepad.os, "write", lambda _fd, data: len(data))
    return fuzz


def test_a_closed_relay_does_not_take_the_stick_again(tmp_path, monkeypatch):
    fuzz = _pad_kernel(monkeypatch)
    (tmp_path / "event4").touch()
    pad = gamepad.RealPad(lambda: (str(tmp_path / "event4"), "x"))
    relay = gamepad.Relay(gamepad.os.getuid(), str(tmp_path / "pad.sock"), pad)
    assert pad.send("Gamepad:Axis:LeftStick", [1, 0]) and fuzz[0] > 0
    relay.close()
    assert fuzz[0] == 0
    assert not pad.send("Gamepad:Axis:LeftStick", [1, 0])                      # l'écran du bas le redemande dix fois par seconde
    assert fuzz[0] == 0 and not pad.held


def test_the_controller_is_looked_for_again_when_its_number_changed(tmp_path, monkeypatch):
    gone, where = set(), [str(tmp_path / "event4")]
    _pad_kernel(monkeypatch, gone)
    for name in ("event4", "event7"):
        (tmp_path / name).touch()
    pad = gamepad.RealPad(lambda: (where[0], "x"))
    assert pad.find() and pad.path.endswith("event4")
    gone.add(pad.fd)                                                           # réveil : le même appareil, un autre numéro
    where[0] = str(tmp_path / "event7")
    with monkeypatch.context() as kept:                                        # le numéro de fichier libéré resservirait aussitôt
        kept.setattr(gamepad.os, "close", lambda fd: None)
        assert pad.find() and pad.path.endswith("event7")


def test_a_value_the_real_stick_slips_in_is_corrected(tmp_path, monkeypatch):
    """Between the press and the lock, the driver may still report the real stick: the game would keep that value."""
    _pad_kernel(monkeypatch)
    wrote, unread, slips = [], [], [3]

    def write(_fd, data):
        events = [e[2:] for e in gamepad.EVENT.iter_unpack(data) if e[2]]
        wrote.extend(events)
        unread.extend(events)
        if slips:
            unread.append((3, 0, slips.pop()))
        return len(data)

    def read(_fd, _size):
        if not unread:
            raise BlockingIOError
        data = b"".join(gamepad.EVENT.pack(0, 0, *e) for e in unread)
        unread.clear()
        return data
    monkeypatch.setattr(gamepad.os, "write", write)
    monkeypatch.setattr(gamepad.os, "read", read)
    (tmp_path / "event4").touch()
    pad = gamepad.RealPad(lambda: (str(tmp_path / "event4"), "x"))
    pad.send("Gamepad:Axis:LeftStick", [-1, 0])
    assert [e for e in wrote if e[1] == 0] == [(3, 0, -1408), (3, 0, -1408)]
    pad.send("Gamepad:Axis:LeftStick", [0, 0])


def test_the_real_buttons_become_the_actions_of_a_macro():
    say = gamepad.Translator({0: (-1408, 1400), 1: (-1408, 1408), 3: (-1408, 1408), 4: (-1408, 1408), 2: (0, 1552), 5: (0, 1552)})
    assert say(1, 0x130, 1) == [("g:South", True)] and say(1, 0x130, 1) == [] and say(1, 0x130, 2) == [] and say(1, 0x130, 0) == [("g:South", False)]
    assert say(1, 0x133, 1) == [("g:West", True)] and say(1, 0x138, 1) == []       # X ; la gâchette numérique ferait doublon
    assert say(3, 1, -500) == [] and say(3, 1, -1300) == [("s:L:up", True)] and say(3, 1, -650) == []
    assert say(3, 1, 1300) == [("s:L:up", False), ("s:L:down", True)] and say(3, 1, 20) == [("s:L:down", False)]
    assert say(3, 5, 1500) == [("g:RightTrigger", True)] and say(3, 5, 0) == [("g:RightTrigger", False)]
    assert all(pad_items.valid(item) for item in [*say.names.values(), "s:L:up", "s:R:left", "g:LeftTrigger"])


def test_listening_stops_by_itself_and_gives_the_controller_back(tmp_path, monkeypatch):
    import os
    calls = []

    def ioctl(_fd, request, data):
        if request == 0x40044590:
            calls.append(data)
        return bytes(96)
    pipe = str(tmp_path / "event4")
    os.mkfifo(pipe)
    write = os.open(pipe, os.O_RDWR)
    monkeypatch.setattr(gamepad.fcntl, "ioctl", ioctl)
    monkeypatch.setattr(gamepad.Listener, "LEASE_S", 0.6)
    kernel = Kernel()
    kernel.path, kernel.range = pipe, {}
    relay = gamepad.Relay(os.getuid(), str(tmp_path / "pad.sock"), kernel)
    link, heard = gamepad.Link(path=str(tmp_path / "pad.sock")), []
    link.on_press = lambda item, down, at: heard.append((item, down))
    link.listen("alone")
    until(lambda: link.heard == "alone")
    assert calls == [1]
    os.write(write, gamepad.EVENT.pack(0, 0, 1, 0x130, 1) + gamepad.EVENT.pack(0, 0, 1, 0x130, 0))
    until(lambda: len(heard) == 2)
    assert heard == [("g:South", True), ("g:South", False)]
    link.listen("shared")
    until(lambda: link.heard == "shared")
    assert calls == [1, 0]
    until(lambda: link.heard == "")                                            # plus redemandé : arrêté
    os.close(write)
    relay.close()


def test_the_controller_is_not_taken_in_the_middle_of_a_press(tmp_path, monkeypatch):
    import os
    held, calls = bytearray(96), []

    def ioctl(_fd, request, data):
        if request == 0x40044590:
            calls.append(data)
        return bytes(held)
    pipe = str(tmp_path / "event4")
    os.mkfifo(pipe)
    write = os.open(pipe, os.O_RDWR)
    monkeypatch.setattr(gamepad.fcntl, "ioctl", ioctl)
    monkeypatch.setattr(gamepad.Listener, "PATIENCE_S", 0.6)
    kernel = Kernel()
    kernel.path, kernel.range = pipe, {}
    told = []
    ears = gamepad.Listener(kernel, told.append)
    ears.ask("shared")
    time.sleep(0.8)    # l'enregistrement dure depuis un moment
    held[0x130 // 8] |= 1 << 0x130 % 8
    ears.ask("alone")
    time.sleep(0.3)
    assert calls == []
    held[0x130 // 8] = 0
    until(lambda: calls == [1])
    ears.stop()
    ears._thread.join(2)
    os.close(write)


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


# -- fonds --------------------------------------------------------------------------------------------------
def test_the_copies_of_1_4_0_go_away_and_none_comes_back(tmp_path, monkeypatch):
    pytest.importorskip("gi").require_version("Gtk", "3.0")
    pytest.importorskip("ui", exc_type=(ImportError, ValueError))
    import cairo
    import page_pads
    shots, backs = tmp_path / "shots", tmp_path / "backs"
    shots.mkdir()
    backs.mkdir()

    def picture(path, *colour):
        surface = cairo.ImageSurface(cairo.FORMAT_RGB24, 960, 540)
        cr = cairo.Context(surface)
        cr.set_source_rgb(*colour)
        cr.paint()
        surface.write_to_png(str(path))
    picture(shots / "jeu.png", 0.8, 0.1, 0.1)
    for name in ("1767000001", "1767000002"):
        page_pads.game_art.shrink(str(shots / "jeu.png"), str(backs / f"{name}.png"), 600, 400)
    picture(backs / "1767000003.png", 0.1, 0.1, 0.8)                           # l'écran du haut : aucun original ailleurs
    monkeypatch.setattr(page_pads, "BACKS", str(backs))
    monkeypatch.setattr(page_pads.kvm_files, "screenshot_dirs", lambda: [str(shots)])
    monkeypatch.setattr(page_pads.kvm_files, "download_dir", lambda: str(tmp_path / "none"))

    class Page(page_pads.PadsPage):
        def __init__(self):
            self.pads, self._backs_tidy = pads.Pads(str(tmp_path / "p.json")), False
    page = Page()
    page._redraw = lambda: False
    page.pads.shown("5")["back"], page.pads.shown("6")["back"] = "1767000002.png", "1767000003.png"
    page._look_backs()
    copy = page._copy_name(str(shots / "jeu.png"))
    assert sorted(p.name for p in backs.iterdir()) == ["ecran-1767000003.png", copy]
    assert page.pads.shown("5")["back"] == copy and page.pads.shown("6")["back"] == "ecran-1767000003.png"
    assert sorted(Path(p).name for p in page._backs) == ["ecran-1767000003.png", "jeu.png"]


# -- menus de Steam -----------------------------------------------------------------------------------------
def test_the_panel_gets_the_menu_asked_by_the_bottom_screen(tmp_path, monkeypatch):
    import asyncio
    import socket
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    import main
    monkeypatch.setattr(main, "SOCKET_PATH", str(tmp_path / "omnithor.sock"))
    monkeypatch.setattr(main, "HOME", tmp_path)
    plugin = main.Plugin()

    async def ask():
        old = asyncio.create_task(plugin.next_menu())
        await asyncio.sleep(0.05)
        new = asyncio.create_task(plugin.next_menu())                          # l'interface de Steam a redémarré
        await asyncio.sleep(0.1)
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            s.sendto(b"quick", str(tmp_path / "omnithor-menu.sock"))
        return await old, await new
    assert asyncio.run(ask()) == ("", "quick")
