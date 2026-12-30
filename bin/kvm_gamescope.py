"""IPKVM, mode jeu : placer le curseur au pixel près sur l'écran du haut.

gamescope ignore les pointeurs absolus d'uinput, mais il a un serveur d'entrée (libei) fait pour la télécommande.
La position est donnée en pixels de la fenêtre qui reçoit la souris, lue sur le Xwayland de gamescope.
"""
from __future__ import annotations

import ctypes as C
import glob
import os
import select
import threading
import time

import displays

POINTER_ABSOLUTE = 1 << 1
SEAT_ADDED, DEVICE_ADDED, DEVICE_REMOVED, DEVICE_PAUSED, DEVICE_RESUMED, DISCONNECT = 3, 5, 6, 7, 8, 2
DEFAULT_SIZE = (1920, 1080)


def top_socket(runtime: str) -> str | None:
    """Le socket libei du gamescope du haut : tous sauf celui de l'écran du bas."""
    bottom = {os.path.basename(os.environ.get("LIBEI_SOCKET", ""))}
    link = os.path.join(runtime, "gamescope-secondary")
    if os.path.islink(link):
        bottom.add(os.path.basename(os.readlink(link)) + "-ei")
    found = sorted(p for p in glob.glob(os.path.join(runtime, "gamescope-*-ei"))
                   if os.path.basename(p) not in bottom)
    return found[0] if found else None


def surface_size(window: tuple, screen: tuple) -> tuple:
    """La fenêtre sous la souris si c'est un jeu ou l'interface ; une bulle ou un menu ne comptent pas."""
    return window if window[0] >= screen[0] * 0.6 and window[1] >= screen[1] * 0.6 else screen


def place(x: float, y: float, window: tuple, screen: tuple) -> tuple[float, float]:
    """Un point de l'écran (0..1) en pixels de la fenêtre, que gamescope agrandit au centre sans la déformer."""
    scale = min(screen[0] / window[0], screen[1] / window[1])
    return ((x * screen[0] - (screen[0] - window[0] * scale) / 2) / scale,
            (y * screen[1] - (screen[1] - window[1] * scale) / 2) / scale)


STEAM_APP = 769


class SurfaceSize:
    """La taille de la fenêtre sous la souris (un jeu en 720p n'a pas les coordonnées de l'interface Steam)."""

    def __init__(self, quiet: bool = True) -> None:
        self.x = None
        self.displays: dict[str, int] = {}
        try:
            x = C.CDLL("libX11.so.6")
        except OSError:
            return
        x.XOpenDisplay.restype, x.XOpenDisplay.argtypes = C.c_void_p, [C.c_char_p]
        x.XDefaultRootWindow.restype, x.XDefaultRootWindow.argtypes = C.c_ulong, [C.c_void_p]
        x.XInternAtom.restype, x.XInternAtom.argtypes = C.c_ulong, [C.c_void_p, C.c_char_p, C.c_int]
        x.XGetWindowProperty.argtypes = [C.c_void_p, C.c_ulong, C.c_ulong, C.c_long, C.c_long, C.c_int, C.c_ulong] + [C.c_void_p] * 5
        x.XQueryPointer.argtypes = [C.c_void_p, C.c_ulong] + [C.c_void_p] * 7
        x.XGetGeometry.argtypes = [C.c_void_p, C.c_ulong] + [C.c_void_p] * 7
        x.XFree.argtypes = [C.c_void_p]
        self._handler = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)(lambda *_: 0)
        if quiet:  # pas dans le processus du clavier : GTK a le sien
            x.XSetErrorHandler(self._handler)  # une fenêtre disparue ne doit pas arrêter le serveur
        self.x = x

    def _first(self) -> int | None:
        """Le premier affichage du gamescope du haut, où il écrit ce qui est au premier plan."""
        return self._open(displays.top()) if self.x else None

    def _open(self, name: str) -> int | None:
        if name not in self.displays:
            handle = self.x.XOpenDisplay(name.encode())
            if not handle:
                return None
            self.displays[name] = handle
            if hasattr(self.x, "XSetIOErrorExitHandler"):  # cet écran s'arrête : ne pas emporter le programme avec lui
                gone = self._gone = getattr(self, "_gone", None) or C.CFUNCTYPE(None, C.c_void_p, C.c_void_p)(self._forget)
                self.x.XSetIOErrorExitHandler(C.c_void_p(handle), gone, None)
        return self.displays[name]

    def _forget(self, handle: int, _data) -> None:
        self.displays = {name: known for name, known in self.displays.items() if known != handle}

    def _focused(self, first: int, name: bytes = b"GAMESCOPE_MOUSE_FOCUS_DISPLAY") -> int:
        atom = self.x.XInternAtom(first, name, 0)
        kind, fmt, count, after, data = C.c_ulong(), C.c_int(), C.c_ulong(), C.c_ulong(), C.c_void_p()
        self.x.XGetWindowProperty(first, self.x.XDefaultRootWindow(first), atom, 0, 16, 0, 0, C.byref(kind),
                                  C.byref(fmt), C.byref(count), C.byref(after), C.byref(data))
        if not data:
            return first
        # gamescope écrit le nom (":0") comme des entiers 32 bits : il tient dans le premier
        raw = C.string_at(data, 4) if count.value else b""
        self.x.XFree(data)
        name = raw.split(b"\0")[0].decode("ascii", "ignore")
        return (self._open(name) if name.startswith(":") else None) or first

    def pointer(self) -> tuple | None:
        """(x, y, largeur, hauteur) du pointeur sur l'écran du haut. Ne touche qu'à la fenêtre racine."""
        first = self._first()
        if not first:
            return None
        display = self._focused(first)
        top = self.x.XDefaultRootWindow(display)
        root, child = C.c_ulong(), C.c_ulong()
        rx, ry, wx, wy, mask = C.c_int(), C.c_int(), C.c_int(), C.c_int(), C.c_uint()
        x, y, w, h, border, depth = C.c_int(), C.c_int(), C.c_uint(), C.c_uint(), C.c_uint(), C.c_uint()
        if not self.x.XQueryPointer(display, top, C.byref(root), C.byref(child), C.byref(rx), C.byref(ry),
                                    C.byref(wx), C.byref(wy), C.byref(mask)):
            return None
        if not self.x.XGetGeometry(display, top, C.byref(root), C.byref(x), C.byref(y), C.byref(w), C.byref(h),
                                   C.byref(border), C.byref(depth)) or not w.value or not h.value:
            return None
        return rx.value, ry.value, w.value, h.value

    def steam_focused(self) -> bool:
        """L'interface Steam est-elle devant ? Dans un jeu, la souris doit rester une souris."""
        display = self._first()
        if not display:
            return False
        atom = self.x.XInternAtom(display, b"GAMESCOPE_FOCUSED_APP", 0)
        kind, fmt, count, after = C.c_ulong(), C.c_int(), C.c_ulong(), C.c_ulong()
        data = C.c_void_p()
        self.x.XGetWindowProperty(display, self.x.XDefaultRootWindow(display), atom, 0, 1, 0, 0, C.byref(kind),
                                  C.byref(fmt), C.byref(count), C.byref(after), C.byref(data))
        if not data.value:
            return True  # aucune application au premier plan
        app = C.cast(data, C.POINTER(C.c_ulong))[0] if count.value else 0
        self.x.XFree(data)
        return app in (0, STEAM_APP)

    def _number(self, display: int, name: bytes) -> int:
        """Une propriété numérique de gamescope sur la fenêtre racine, 0 si elle manque."""
        atom = self.x.XInternAtom(display, name, 0)
        kind, fmt, count, after, data = C.c_ulong(), C.c_int(), C.c_ulong(), C.c_ulong(), C.c_void_p()
        self.x.XGetWindowProperty(display, self.x.XDefaultRootWindow(display), atom, 0, 1, 0, 0, C.byref(kind),
                                  C.byref(fmt), C.byref(count), C.byref(after), C.byref(data))
        if not data.value:
            return 0
        value = C.cast(data, C.POINTER(C.c_ulong))[0] if count.value else 0
        self.x.XFree(data)
        return value

    def _box(self, display: int, window: int) -> tuple[int, int, int, int] | None:
        """(x, y, largeur, hauteur), ou None si la fenêtre n'existe plus."""
        root = C.c_ulong()
        x, y, w, h, border, depth = C.c_int(), C.c_int(), C.c_uint(), C.c_uint(), C.c_uint(), C.c_uint()
        if not window or not self.x.XGetGeometry(display, window, C.byref(root), C.byref(x), C.byref(y), C.byref(w),
                                                 C.byref(h), C.byref(border), C.byref(depth)) or not w.value or not h.value:
            return None
        return x.value, y.value, w.value, h.value

    def layout(self) -> dict:
        """Ce que l'on sait des fenêtres : « window » (celle qui a la souris), « screen », et « key », qui change avec elles."""
        first = self._first()
        if not first:
            return {"window": DEFAULT_SIZE, "screen": DEFAULT_SIZE, "origin": (0, 0), "steam": False, "key": None}
        display = self._focused(first)
        root = self.x.XDefaultRootWindow(display)
        screen = (self._box(display, root) or (0, 0, *DEFAULT_SIZE))[2:]
        other, child = C.c_ulong(), C.c_ulong()
        rx, ry, wx, wy, mask = C.c_int(), C.c_int(), C.c_int(), C.c_int(), C.c_uint()
        self.x.XQueryPointer(display, root, C.byref(other), C.byref(child), C.byref(rx), C.byref(ry), C.byref(wx),
                             C.byref(wy), C.byref(mask))
        under = self._box(display, child.value)
        front_id = self._number(first, b"GAMESCOPE_FOCUSED_WINDOW")
        front = self._box(self._focused(first, b"GAMESCOPE_FOCUS_DISPLAY"), front_id)
        app = self._number(first, b"GAMESCOPE_FOCUSED_APP")
        menu = app != self._number(first, b"GAMESCOPE_FOCUSED_APP_GFX")  # le menu Steam par-dessus un jeu a la souris
        if front and not menu:
            chosen = front
        elif under and surface_size(under[2:], screen) == under[2:]:
            chosen = under
        else:
            chosen = (0, 0, *screen)
        return {"window": chosen[2:], "screen": screen, "origin": chosen[:2], "steam": app in (0, STEAM_APP),
                "key": (display, front_id, app, chosen, screen)}


class _CursorImage(C.Structure):
    _fields_ = [("x", C.c_short), ("y", C.c_short), ("width", C.c_ushort), ("height", C.c_ushort), ("xhot", C.c_ushort),
                ("yhot", C.c_ushort), ("serial", C.c_ulong), ("pixels", C.POINTER(C.c_ulong)), ("atom", C.c_ulong),
                ("name", C.c_char_p)]


class CursorWatch:
    """Le jeu cache-t-il son curseur ? Oui : il vise à la souris. Non : un menu, il faut voir où l'on clique."""

    def __init__(self) -> None:
        self.size = SurfaceSize()  # ses propres connexions : lue depuis un autre fil que le pointeur
        self.fixes, self._known = None, {}
        try:
            fixes = C.CDLL("libXfixes.so.3")
        except OSError:
            return
        fixes.XFixesQueryExtension.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p]
        fixes.XFixesGetCursorImage.restype, fixes.XFixesGetCursorImage.argtypes = C.POINTER(_CursorImage), [C.c_void_p]
        self.fixes = fixes

    def hidden(self) -> bool | None:
        """None : impossible à savoir."""
        first = self.fixes and self.size._first()
        if not first:
            return None
        if self.size.steam_focused():
            return False  # Steam cache le sien au repos, mais on y clique toujours
        display = self.size._focused(first)
        if display not in self._known:
            event, error = C.c_int(), C.c_int()
            self._known[display] = bool(self.fixes.XFixesQueryExtension(display, C.byref(event), C.byref(error)))
        image = self._known[display] and self.fixes.XFixesGetCursorImage(display)
        if not image:
            return None
        cursor = image.contents
        count = cursor.width * cursor.height
        seen = sum(1 for pixel in cursor.pixels[:count] if (pixel >> 24) & 0xFF > 16) if count else 0
        self.size.x.XFree(image)
        return seen < 4  # un point isolé ne se voit pas


class _ExposeEvent(C.Structure):
    _fields_ = [("type", C.c_int), ("serial", C.c_ulong), ("send_event", C.c_int), ("display", C.c_void_p), ("window", C.c_ulong),
                ("x", C.c_int), ("y", C.c_int), ("width", C.c_int), ("height", C.c_int), ("count", C.c_int), ("pad", C.c_long * 24)]


class Waker:
    """gamescope n'envoie d'image que si la fenêtre a été redessinée. Écran immobile : on le provoque, sans rien changer à
    l'écran, en recopiant un point de la fenêtre sur lui-même et en demandant au programme de se redessiner."""

    EXPOSE, EXPOSURE_MASK, INCLUDE_INFERIORS = 12, 1 << 15, 1

    def __init__(self) -> None:
        self.size = SurfaceSize()  # ses propres connexions
        x = self.size.x
        if x:
            x.XCreateGC.restype, x.XCreateGC.argtypes = C.c_void_p, [C.c_void_p, C.c_ulong, C.c_ulong, C.c_void_p]
            x.XSetSubwindowMode.argtypes = [C.c_void_p, C.c_void_p, C.c_int]
            x.XCopyArea.argtypes = [C.c_void_p, C.c_ulong, C.c_ulong, C.c_void_p] + [C.c_int] * 2 + [C.c_uint] * 2 + [C.c_int] * 2
            x.XFreeGC.argtypes = [C.c_void_p, C.c_void_p]
            x.XSendEvent.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_long, C.c_void_p]
            x.XSync.argtypes = [C.c_void_p, C.c_int]

    def poke(self) -> bool:
        size, first = self.size, self.size._first()
        if not first:
            return False
        display = size._focused(first, b"GAMESCOPE_FOCUS_DISPLAY")
        return self.redraw(display, size._number(first, b"GAMESCOPE_FOCUSED_WINDOW"))

    def redraw(self, display: int, window: int) -> bool:
        x, box = self.size.x, self.size._box(display, window)
        if not box:
            return False
        gc = x.XCreateGC(display, window, 0, None)
        if gc:
            x.XSetSubwindowMode(display, gc, self.INCLUDE_INFERIORS)
            x.XCopyArea(display, window, window, gc, 0, 0, 1, 1, 0, 0)
            x.XFreeGC(display, gc)
        event = _ExposeEvent(type=self.EXPOSE, display=display, window=window, width=box[2], height=box[3])
        x.XSendEvent(display, window, 0, self.EXPOSURE_MASK, C.byref(event))
        x.XSync(display, 0)
        return True


class Warp:
    """Client libei minimal : un seul geste, « curseur en (x, y) »."""

    def __init__(self, path: str | None = None, surface=None) -> None:
        path = path or top_socket(os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000"))
        if not path:
            raise RuntimeError("Entrée de gamescope introuvable")
        lib = C.CDLL("libei.so.1")
        for name, res, args in (
                ("ei_new_sender", C.c_void_p, [C.c_void_p]), ("ei_configure_name", None, [C.c_void_p, C.c_char_p]),
                ("ei_setup_backend_socket", C.c_int, [C.c_void_p, C.c_char_p]), ("ei_get_fd", C.c_int, [C.c_void_p]),
                ("ei_dispatch", None, [C.c_void_p]), ("ei_get_event", C.c_void_p, [C.c_void_p]),
                ("ei_event_get_type", C.c_int, [C.c_void_p]), ("ei_event_get_seat", C.c_void_p, [C.c_void_p]),
                ("ei_event_get_device", C.c_void_p, [C.c_void_p]), ("ei_event_unref", C.c_void_p, [C.c_void_p]),
                ("ei_device_has_capability", C.c_bool, [C.c_void_p, C.c_int]), ("ei_device_ref", C.c_void_p, [C.c_void_p]),
                ("ei_device_start_emulating", None, [C.c_void_p, C.c_uint32]), ("ei_now", C.c_uint64, [C.c_void_p]),
                ("ei_device_pointer_motion_absolute", None, [C.c_void_p, C.c_double, C.c_double]),
                ("ei_device_frame", None, [C.c_void_p, C.c_uint64]), ("ei_unref", C.c_void_p, [C.c_void_p])):
            fn = getattr(lib, name)
            fn.restype, fn.argtypes = res, args
        self.lib, self.device, self.lock = lib, None, threading.Lock()
        self.path = path
        self.surface = surface or SurfaceSize()
        self._layout, self._seen_at, self._measured = None, 0.0, None
        self.ei = lib.ei_new_sender(None)
        lib.ei_configure_name(self.ei, b"OmniThor")
        if lib.ei_setup_backend_socket(self.ei, path.encode()) != 0:
            raise RuntimeError("Connexion à gamescope refusée")
        deadline = time.monotonic() + 3.0
        while not self.device and time.monotonic() < deadline:
            select.select([lib.ei_get_fd(self.ei)], [], [], 0.2)
            self._pump()
        if not self.device:
            raise RuntimeError("gamescope ne donne pas de pointeur")

    def _pump(self) -> None:
        lib = self.lib
        lib.ei_dispatch(self.ei)
        while event := lib.ei_get_event(self.ei):
            kind = lib.ei_event_get_type(event)
            if kind == SEAT_ADDED:  # liste d'arguments variable, terminée par un pointeur nul
                lib.ei_seat_bind_capabilities(C.c_void_p(lib.ei_event_get_seat(event)), C.c_int(POINTER_ABSOLUTE), C.c_void_p(None))
            elif kind == DEVICE_RESUMED:
                device = lib.ei_event_get_device(event)
                if lib.ei_device_has_capability(device, POINTER_ABSOLUTE):
                    self.device = lib.ei_device_ref(device)
                    lib.ei_device_start_emulating(device, 1)
            elif kind in (DEVICE_REMOVED, DEVICE_PAUSED, DISCONNECT):
                self.device = None
            lib.ei_event_unref(event)

    def describe(self) -> str:
        now = self._layout or {"window": DEFAULT_SIZE, "screen": DEFAULT_SIZE}
        size = lambda pair: "{}x{}".format(*pair)
        return (f"{os.path.basename(self.path)} fenêtre {size(now['window'])}, écran {size(now['screen'])}"
                + (f", mesurée {size(self._measured)}" if self._measured else ""))

    def _send(self, x: float, y: float) -> None:
        self.lib.ei_device_pointer_motion_absolute(self.device, x, y)
        self.lib.ei_device_frame(self.device, self.lib.ei_now(self.ei))
        self.lib.ei_dispatch(self.ei)

    def _settled(self, before, limit: float = 0.12) -> tuple | None:
        """La position lue une fois qu'elle a changé et ne bouge plus."""
        end, last = time.monotonic() + limit, None
        while time.monotonic() < end:
            time.sleep(0.008)
            spot = self.surface.pointer()
            spot = spot and spot[:2]
            if spot and spot != before and spot == last:
                return spot
            last = spot
        return None

    def _measure(self, layout: dict) -> tuple | None:
        """La taille de la fenêtre telle que gamescope la voit : envoyée très loin, la flèche s'arrête sur son bord.
        Seulement dans l'interface Steam, où cet aller-retour ne dérange rien."""
        ox, oy = layout["origin"]
        self._send(8, 8)
        start = self._settled(None)
        self._send(100_000, 100_000)
        corner = self._settled(start)
        if not start or not corner or abs(start[0] - ox - 8) > 2 or abs(start[1] - oy - 8) > 2:
            return None  # le pointeur lu n'est pas celui que l'on déplace
        size = (corner[0] - ox + 1, corner[1] - oy + 1)
        return size if size[0] >= 320 and size[1] >= 180 else None

    def move(self, x: float, y: float) -> bool:
        """x et y en fractions de l'écran du haut."""
        with self.lock:
            self._pump()
            if not self.device:
                return False
            now = time.monotonic()
            if self._layout is None or now - self._seen_at > 0.5:
                layout, known = self.surface.layout(), self._layout
                self._layout, self._seen_at = layout, now
                if known is None or layout["key"] != known["key"]:
                    self._measured = self._measure(layout) if layout["steam"] and layout["key"] else None
            self._send(*place(x, y, self._measured or self._layout["window"], self._layout["screen"]))
            return True
