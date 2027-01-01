"""The real bottom-screen app (ui.ModernApp) without a window, a screen or devices, for the tests. Not a test itself."""
import os
import sys
import threading
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "bin")]

import burn_in  # noqa: E402
import engine  # noqa: E402
import gamepad  # noqa: E402
import keyboard_layout  # noqa: E402
import keyboard_settings  # noqa: E402
import modifiers  # noqa: E402
import pads  # noqa: E402
import ps_pad  # noqa: E402
import thor_app as core  # noqa: E402
import ui  # noqa: E402


class Bridge:
    """Remembers what is held, as the kernel would."""

    def __init__(self):
        self.down, self.ev = set(), []

    def _set(self, what, down):
        self.ev.append((what, down))
        (self.down.add if down else self.down.discard)(what)

    def key(self, code, down):
        self._set(code, down)

    mouse_button = key

    def tap_key(self, code, delay_s=0):
        self.ev.append((code, "tap"))

    def tap_button(self, code, *a):
        self.ev.append((code, "tap"))

    def emit_mouse_rel(self, dx, dy):
        self.ev.append(("move", dx, dy))

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return lambda *a, **k: None


class Bus:
    """The link to the administrator part, with every request noted."""

    def __init__(self):
        self.last, self.listened = {}, []
        self.up, self.name, self.error, self.heard, self.deaf = True, "Thor", "", "", ""

    def ready(self):
        return True

    def send(self, event, value):
        self.last[event] = value

    def listen(self, mode):
        self.listened.append(mode)


class Finger:
    def __init__(self):
        self.down = False

    def touch(self, x, y):
        self.down = True

    def lift(self):
        self.down = False


def make(tmp_path, mode="pads"):
    app = ui.ModernApp.__new__(ui.ModernApp)
    app.mode, app.bridge, app.input_lock = mode, Bridge(), threading.RLock()
    app.log = []
    app.logger = types.SimpleNamespace(log=lambda *a: app.log.append(a))
    app.gesture = engine.TouchGestureProcessor(app.bridge, app.logger)
    app.kb_layout = keyboard_layout.KeyboardLayout(0, 100, 1240, 800)
    app.haptics = types.SimpleNamespace(pulse=lambda: None)
    app.mods, app.burn_in = modifiers.ModifierState(), burn_in.BurnInProtector()
    app._touch_owner, app._pressed, app._sliding, app._list_touch = {}, {}, {}, {}
    app.held_key = app.held_key_tid = app.active_key_press = app.active_key_tid = app._slider_drag = app._shelf_tid = None
    app.held_ui_buttons = {}
    app.keyboard_cfg, app.last_key_label, app.last_event_time = dict(keyboard_settings.DEFAULTS), "", 0.0
    app.ui_hidden = app.screen_off = app.desktop = app._started = False
    app._repeat_stop, app._repeat_thread, app._start_key_repeat = threading.Event(), None, lambda key: None
    app.drawing_area = types.SimpleNamespace(queue_draw=lambda: None, queue_draw_area=lambda *a: None)
    app.save_config = lambda: None
    app.ps = ps_pad.PsPad(app.bridge, ps_pad.PsLayout(100, 1240, 1080))
    app.prefs = {"input_page": "trackpad", "chips": [], "rec_shared": False, "dash_s": 0, "hide_s": 0, "blank_s": 30, "stay_on": False, "aod": False,
                 "aod_show": ["time"], "aod_light": 40, "settings_page": "pointer"}
    app.kvm = types.SimpleNamespace(running=False, info={})
    app.game = types.SimpleNamespace(data={"appid": None, "name": None, "power": None, "games": []}, show=lambda on: None)
    app._fade, app._veil = None, 0.0
    app.touch_fd, app._parser, app._lag_ms_max, app._last_contacts, app.touch_stop = -1, None, 0.0, (0, 0), threading.Event()
    app.notice, app.notice_until, app._confirm, app.lights = "", 0.0, ("", 0.0), {}
    app.dash = types.SimpleNamespace(set_active=lambda *a: None, data={})
    app.tune = types.SimpleNamespace(waiting={}, fan=None, profile=None)
    app.past, app._stick, app._zone, app._open = {}, "both", 0, None
    core.CONFIG_PATH = os.path.join(str(tmp_path), "config.json")
    app._map_init()
    app._pads_init()
    app._aod_init()
    app._watch_map = app._watch_tiles = lambda: None  # no capture
    app.gamepad = app.hands.gamepad = gamepad.Gamepad(Bus())
    app.finger_drag = types.SimpleNamespace(finger=Finger())
    app.update_mode_bounds()
    return app


def tile(app, **what):
    """A tile placed on the page being shown."""
    new = pads.clean_tile({"x": 0, "y": 0, "w": 4, "h": 4, **what})
    app._layout()["tiles"].append(new)
    return new


def middle(app, what):
    x, y, w, h = app._tile_box(what)
    return x + w / 2, y + h / 2


def widget(app, wid):
    w = next(w for w in app.widgets() if w.wid == wid)
    return w.x + w.w / 2, w.y + w.h / 2
