"""Quel écran est branché où. Sur la Thor Lite, les deux dalles sont inversées par rapport à la Thor."""
from __future__ import annotations

MODEL_PATH = "/sys/firmware/devicetree/base/model"


STEAM_HELPER = "/usr/bin/steamos-polkit-helpers/steamos-priv-write"  # par où Steam règle la luminosité


def has_sync() -> bool:
    """Cet Armada sait-il régler les deux écrans ensemble (« Sync Brightness ») ?"""
    try:
        with open(STEAM_HELPER, encoding="utf-8", errors="replace") as f:
            return "bottom-screen-brightness-sync" in f.read(1 << 18)
    except OSError:
        return False


def is_lite(path: str = MODEL_PATH) -> bool:
    try:
        with open(path, "rb") as f:
            return f.read(200).rstrip(b"\0").strip() == b"AYN Thor Lite"
    except OSError:
        return False


def panels(lite: bool) -> dict[str, str]:
    """D'après /usr/lib/armada/devices/ayn-thor.conf et ayn-thor-lite.conf."""
    first = {"connector": "DSI-1", "backlight": "/sys/class/backlight/ae94000.dsi.0"}
    second = {"connector": "DSI-2", "backlight": "/sys/class/backlight/ae96000.dsi.0"}
    top, bottom = (first, second) if lite else (second, first)
    return {"top_connector": top["connector"], "top_backlight": top["backlight"],
            "bottom_connector": bottom["connector"], "bottom_backlight": bottom["backlight"]}


_here = panels(is_lite())
TOP_CONNECTOR, TOP_BACKLIGHT = _here["top_connector"], _here["top_backlight"]
BOTTOM_CONNECTOR, BOTTOM_BACKLIGHT = _here["bottom_connector"], _here["bottom_backlight"]
