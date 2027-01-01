"""The web page's own keyboard and mouse code, run by node with a pretend browser."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
from kvm_page import PAGE  # noqa: E402

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node absent")

BROWSER = """
const all = {}, timers = [], sent = [];
const listen = on => (type, f) => (on[type] = on[type] || []).push(f);
function make(id) {
  const on = {};
  return {id, on, addEventListener: listen(on), classList: {toggle() {}, contains: () => false}, style: {}, hidden: false, checked: true, value: "auto",
          tagName: "VIDEO", videoWidth: 100, videoHeight: 100, setPointerCapture() {}, getBoundingClientRect: () => ({left: 0, top: 0, width: 100, height: 100})};
}
const $ = id => all[id] = all[id] || make(id);
const win = {}, docOn = {};
const window = {}, navigator = {platform: "PLATFORM"}, toast = () => {}, status = () => {}, followAim = () => {}, grabMouse = () => {}, saveGame = () => {}, stopGame = () => {};
const document = {activeElement: {tagName: "BODY", blur() {}}, addEventListener: listen(docOn), querySelectorAll: () => [], pointerLockElement: null, hasFocus: () => true};
const addEventListener = listen(win);
const setInterval = f => timers.push(f);
const fire = (on, type, e) => (on[type] || []).forEach(f => f({preventDefault() {}, pointerId: 1, clientX: 50, clientY: 50, button: -1, buttons: 0, key: "", target: $("top"), ...e}));
"""


def run(script, platform="Win32"):
    """What the page sends for these gestures."""
    keys = PAGE[PAGE.index("const KEYS = {"):PAGE.index("const pings = new Map()")]
    typing = PAGE[PAGE.index("/* Clavier */"):PAGE.index("/* Boutons */")]
    code = (BROWSER.replace("PLATFORM", platform) + keys + typing
            + '\nchannel = {readyState: "open", send: s => sent.push(JSON.parse(s))};\n' + script + "\nconsole.log(JSON.stringify(sent));")
    # Popen et non run : la suite bloque subprocess.run pour ne jamais toucher au matériel
    with subprocess.Popen(["node", "-e", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as node:
        out, err = node.communicate(timeout=20)
    assert node.returncode == 0, err[-1500:]
    return json.loads(out)


def test_a_second_mouse_button_is_pressed_and_released():
    """While one button is down, the browser tells about the others as moves of the pointer."""
    said = run("""const t = $("top").on; $("drag").checked = false; direct = true;
      fire(t, "pointerdown", {button: 0, buttons: 1}); fire(t, "pointermove", {button: 2, buttons: 3});
      fire(t, "pointermove", {button: 0, buttons: 2}); fire(t, "pointerup", {button: 2, buttons: 0});""")
    assert [(m["b"], m["d"]) for m in said if m["t"] == "b"] == [(0, 1), (2, 1), (0, 0), (2, 0)]


def test_a_key_held_when_a_text_field_opens_is_released():
    said = run("""fire(win, "keydown", {code: "KeyW"}); document.activeElement = {tagName: "TEXTAREA", blur() {}};
      fire(win, "keydown", {code: "KeyA"}); fire(win, "keyup", {code: "KeyA"}); fire(win, "keyup", {code: "KeyW"});""")
    assert [(m["c"], m["d"]) for m in said] == [(17, 1), (17, 0)]


@pytest.mark.parametrize("platform,keys", [("MacIntel", [(125, 1), (46, 1), (125, 0), (46, 0)]), ("Win32", [(125, 1), (46, 1), (125, 0)])])
def test_a_mac_never_tells_the_end_of_a_key_pressed_with_command(platform, keys):
    said = run("""fire(win, "keydown", {code: "MetaLeft", key: "Meta"}); fire(win, "keydown", {code: "KeyC", key: "c"});
      fire(win, "keyup", {code: "MetaLeft", key: "Meta"});""", platform)
    assert [(m["c"], m["d"]) for m in said] == keys


def test_only_one_pointer_touches_the_bottom_screen():
    said = run("""const b = $("bottom").on;
      fire(b, "pointerdown", {pointerId: 1}); fire(b, "pointerdown", {pointerId: 2, clientX: 10}); fire(b, "pointermove", {pointerId: 2, clientX: 20});
      fire(b, "pointerup", {pointerId: 2}); fire(b, "pointermove", {pointerId: 1, clientX: 60}); fire(b, "pointerup", {pointerId: 1, clientX: 60});""")
    assert [(m["p"], m["x"]) for m in said if m["t"] == "touch"] == [("down", 0.5), ("move", 0.6), ("up", 0.6)]


@pytest.mark.parametrize("lost", ['fire(win, "blur", {})', 'fire(b, "lostpointercapture", {pointerId: 1})'])
def test_the_bottom_screen_answers_again_after_a_touch_whose_end_was_lost(lost):
    """The PC was locked, or a window took the mouse: the browser never says the button went up. A finger then gets a new number."""
    said = run("""const b = $("bottom").on;
      fire(b, "pointerdown", {pointerId: 1}); LOST; fire(b, "pointerdown", {pointerId: 2, clientX: 10}); fire(b, "pointerup", {pointerId: 2, clientX: 10});
      """.replace("LOST", lost))
    assert [m["p"] for m in said if m["t"] == "touch"][-2:] == ["down", "up"]
    assert [m.get("p", m["t"]) for m in said] in (["down", "release", "down", "up"], ["down", "up", "down", "up"])


def test_the_page_says_it_is_there_while_something_is_held():
    said = run("""const tick = () => timers.forEach(f => f()), t = $("top").on; $("drag").checked = false; direct = true;
      tick(); fire(win, "keydown", {code: "KeyW"}); tick(); fire(win, "keyup", {code: "KeyW"}); tick();
      fire(t, "pointerdown", {button: 0, buttons: 1}); tick(); fire(win, "blur", {}); tick();""")
    assert [m["t"] for m in said if m["t"] != "a"] == ["k", "here", "k", "b", "here", "release"]
