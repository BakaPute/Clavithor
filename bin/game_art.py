"""Images des jeux pour l'écran du bas, prises dans ce que Steam a déjà téléchargé : rien ne vient d'Internet.

Steam a changé plusieurs fois de rangement ; tous sont cherchés :
  librarycache/<appid>_library_600x900.jpg, librarycache/<appid>/library_600x900.jpg, librarycache/<appid>/<empreinte>/library_600x900.jpg
Une image personnalisée (config/grid) passe avant."""
from __future__ import annotations

import glob
import os
import queue
import re
import threading
import zlib
from collections import OrderedDict

COVERS = ("library_600x900", "library_capsule", "library_header", "header")
IMAGE = (".jpg", ".jpeg", ".png", ".webp")
KEPT = 150


def find(appid: str, home: str | None = None) -> str | None:
    steam = os.path.join(home or os.path.expanduser("~"), ".local/share/Steam")
    for name in (f"{appid}p", appid):  # verticale, puis horizontale
        for path in sorted(glob.glob(os.path.join(glob.escape(steam), f"userdata/*/config/grid/{name}.*"))):
            if path.lower().endswith(IMAGE):
                return path
    cache = os.path.join(steam, "appcache/librarycache")
    base = glob.escape(os.path.join(cache, appid))
    files = sorted(glob.glob(base + "/*") + glob.glob(base + "/*/*"))
    for cover in COVERS:
        flat = os.path.join(cache, f"{appid}_{cover}.jpg")
        if os.path.isfile(flat):
            return flat
        found = [f for f in files if os.path.basename(f).startswith(cover) and f.lower().endswith(IMAGE) and "blur" not in f]
        if found:
            return min(found, key=lambda f: len(os.path.basename(f)))  # la version sans langue ni « 2x »
    icon = os.path.join(cache, f"{appid}_icon.jpg")
    if os.path.isfile(icon):
        return icon
    return next((f for f in files if re.fullmatch(r"[0-9a-f]{40}\.(jpg|png)", os.path.basename(f))), None)


def load_square(path: str, size: int):
    """Une surface carrée, la partie centrale de l'image."""
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    pixbuf = GdkPixbuf.Pixbuf.new_from_file(path)
    w, h = pixbuf.get_width(), pixbuf.get_height()
    side = min(w, h)
    return _surface(pixbuf.new_subpixbuf((w - side) // 2, (h - side) // 2, side, side).scale_simple(size, size, GdkPixbuf.InterpType.BILINEAR))


def _surface(pixbuf):
    import cairo
    width, height = pixbuf.get_width(), pixbuf.get_height()
    if not pixbuf.get_has_alpha():
        pixbuf = pixbuf.add_alpha(False, 0, 0, 0)
    # GdkPixbuf range R V B A ; cairo veut B V R A, couleurs multipliées par l'opacité
    stride, pixels = pixbuf.get_rowstride(), pixbuf.get_pixels()
    data = bytearray(b"".join(pixels[y * stride:y * stride + width * 4] for y in range(height)))
    if any(a != 255 for a in data[3::4]):
        for i in range(0, len(data), 4):
            a = data[i + 3]
            data[i], data[i + 1], data[i + 2] = data[i] * a // 255, data[i + 1] * a // 255, data[i + 2] * a // 255
    data[0::4], data[2::4] = data[2::4], data[0::4]
    return cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, width, height, width * 4)


def _fitted(path: str, width: int, height: int):
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    return GdkPixbuf.Pixbuf.new_from_file_at_scale(path, width, height, True)


def load_fit(path: str, size: tuple[int, int]):
    """Une surface qui tient dans size, sans déformer l'image."""
    return _surface(_fitted(path, *size))


def sketch(path: str) -> bytes:
    """Une miniature de 16 × 9 points, pour reconnaître deux copies de la même image."""
    try:
        pixbuf = _fitted(path, 480, 480)
        from gi.repository import GdkPixbuf
        small = pixbuf.scale_simple(16, 9, GdkPixbuf.InterpType.HYPER)
        step, wide, pixels = small.get_n_channels(), small.get_rowstride(), small.get_pixels()
        return bytes(pixels[y * wide + x * step + c] for y in range(9) for x in range(16) for c in range(3))
    except Exception:
        return b""


def alike(a: bytes, b: bytes) -> bool:
    return len(a) == len(b) > 0 and sum(abs(x - y) for x, y in zip(a, b)) / len(a) < 2.0


def shrink(path: str, target: str, width: int, height: int) -> None:
    os.makedirs(os.path.dirname(target), exist_ok=True)
    _fitted(path, width, height).savev(target, "png", [], [])


class Art:
    """get() répond tout de suite : l'image si elle est prête, sinon rien, et elle est préparée à côté."""

    def __init__(self, on_ready=lambda: None, home: str | None = None, load=load_square, seek=None) -> None:
        self.on_ready, self.home, self.load, self.seek = on_ready, home, load, seek or find
        self._ready: OrderedDict = OrderedDict()
        self._asked: set = set()
        self._jobs: queue.LifoQueue = queue.LifoQueue()  # ce qui vient d'apparaître à l'écran d'abord
        self._thread: threading.Thread | None = None

    def get(self, appid: str, size: int):
        key = (appid, size)
        if key in self._ready:
            self._ready.move_to_end(key)
            return self._ready[key]
        if key not in self._asked:
            self._asked.add(key)
            self._jobs.put(key)
            if not self._thread:
                self._thread = threading.Thread(target=self._work, name="game-art", daemon=True)
                self._thread.start()
        return None

    def _work(self) -> None:
        while True:
            key = self._jobs.get()
            try:
                path = self.seek(key[0], self.home)
                image = self.load(path, key[1]) if path else None
            except Exception:  # image abîmée ou format inconnu : la tuile à initiales suffit
                image = None
            self._ready[key] = image
            while len(self._ready) > KEPT:
                try:
                    self._asked.discard(self._ready.popitem(last=False)[0])
                except KeyError:
                    break
            self.on_ready()


def initials(name: str) -> str:
    words = re.findall(r"\w+", name)
    if len(words) > 1:
        return (words[0][0] + words[1][0]).upper()
    return name.strip()[:2].capitalize() or "?"


def color(appid: str) -> tuple[float, float, float]:
    """Une teinte stable par jeu, assez sombre pour un texte clair."""
    import colorsys
    return colorsys.hsv_to_rgb(zlib.crc32(appid.encode()) % 360 / 360, 0.45, 0.42)
