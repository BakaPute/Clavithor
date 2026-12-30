"""Les lumières des sticks : quatre zones RVB par stick ; chaque stick a sa couleur et son effet.

L'écran du bas écrit les réglages (rgb.json) ; la partie administrateur les applique, car les LED sont réservées
à l'administrateur. Tant que « gérées par » vaut « armada », rien n'est touché ; en revenant à Armada, son propre
outil (armada-rgb apply) remet sa couleur. Sa configuration n'est jamais modifiée.
"""
from __future__ import annotations

import colorsys
import glob
import json
import math
import os
import subprocess
import threading
import time

LEDS = "/sys/class/leds"
ZONES = {"left": ("rgb:l1", "rgb:l2", "rgb:l3", "rgb:l4"), "right": ("rgb:r1", "rgb:r2", "rgb:r3", "rgb:r4")}
EFFECTS = ("static", "zones", "duo", "gradient", "breathe", "fade", "rotate", "rainbow", "spectrum", "heartbeat",
           "blink", "sparkle", "fire", "temperature", "battery", "gauge")
ANIMATED = ("breathe", "fade", "rotate", "rainbow", "spectrum", "heartbeat", "blink", "sparkle", "fire")
TURNABLE = ("zones", "duo", "gradient")  # fixes ou tournants, au choix
COLORED = ("static", "duo", "gradient", "breathe", "fade", "rotate", "heartbeat", "blink", "sparkle", "fire", "gauge")
SECOND = ("duo", "gradient", "fade", "blink", "sparkle", "fire")  # utilisent aussi la deuxième couleur
SENSING = ("temperature", "battery", "gauge")
# Les réglages d'un stick ; chacun a les siens.
STICK = {"effect": "static", "color": "00C8FF", "color2": "8000FF", "zones": ("FF0000", "FFB000", "00FF30", "00C8FF"),
         "spin": True, "brightness": 40, "speed": 3, "reverse": False,
         "temp_low": 40, "temp_high": 85, "gradient": True, "batt_low": 20, "batt_high": 50}
DEFAULTS = {"owner": "armada", "left": STICK, "right": dict(STICK, color="FF2D6F")}
# Paliers réglables : (bas, haut, bornes du bas, bornes du haut). Le haut reste au moins GAP au-dessus du bas.
LEVELS = (("temp_low", "temp_high", (30, 80), (40, 95)), ("batt_low", "batt_high", (5, 60), (10, 95)))
GAP = 5
ASLEEP_FLAG = "/run/armada/fake-suspend.active"  # la « veille » d'Armada
ARMADA_TOOL = "/usr/libexec/armada/armada-rgb-env"  # « apply » avec les réglages de la machine
SPEEDS = (0.12, 0.25, 0.45, 0.8, 1.4)  # tours ou respirations par seconde, pour les vitesses 1 à 5


def is_color(value) -> bool:
    return isinstance(value, str) and len(value) == 6 and all(c in "0123456789abcdefABCDEF" for c in value)


def moves(stick: dict) -> bool:
    """Vrai si l'effet change avec le temps."""
    return stick["effect"] in ANIMATED or (stick["effect"] in TURNABLE and stick["spin"])


def clean_stick(raw, default: dict) -> dict:
    out = dict(default)
    if not isinstance(raw, dict):
        return out
    if raw.get("effect") in EFFECTS:
        out["effect"] = raw["effect"]
    for key in ("color", "color2"):
        if is_color(raw.get(key)):
            out[key] = raw[key].upper()
    zones = raw.get("zones")
    if isinstance(zones, (list, tuple)) and len(zones) == len(default["zones"]) and all(map(is_color, zones)):
        out["zones"] = tuple(value.upper() for value in zones)
    out["spin"] = raw.get("spin") is not False
    for key, low, high in (("brightness", 0, 100), ("speed", 1, len(SPEEDS))):
        value = raw.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            out[key] = min(high, max(low, value))
    out["reverse"] = raw.get("reverse") is True
    out["gradient"] = raw.get("gradient") is not False
    for low, high, low_range, high_range in LEVELS:
        for key, (start, end) in ((low, low_range), (high, high_range)):
            value = raw.get(key)
            if isinstance(value, int) and not isinstance(value, bool):
                out[key] = min(end, max(start, value))
        out[high] = max(out[high], out[low] + GAP)
    return out


def clean(raw) -> dict:
    """Des réglages toujours valides, quoi que contienne le fichier."""
    raw = raw if isinstance(raw, dict) else {}
    out = {"owner": "clavithor" if raw.get("owner") == "clavithor" else "armada"}
    # l'ancien fichier : un seul effet pour les deux, et « left » / « right » ne disaient que la couleur
    shared = not isinstance(raw.get("left"), dict) and not isinstance(raw.get("right"), dict)
    for side in ZONES:
        stick = dict(raw, color=raw.get(side)) if shared else raw.get(side)
        out[side] = clean_stick(stick, DEFAULTS[side])
    return out


def load(path: str) -> dict:
    """Le fichier appartient à l'utilisateur : ni lien suivi, ni lecture sans fin."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as f:
            return clean(json.loads(f.read(4096)))
    except (OSError, ValueError):
        return dict(DEFAULTS)


def rgb_of(color: str) -> tuple[int, int, int]:
    return int(color[:2], 16), int(color[2:4], 16), int(color[4:], 16)


def hue_of(color: str) -> float:
    return colorsys.rgb_to_hsv(*(c / 255 for c in rgb_of(color)))[0]


def from_hue(hue: float) -> str:
    return "".join(f"{round(c * 255):02X}" for c in colorsys.hsv_to_rgb(hue % 1.0, 1.0, 1.0))


def _from_hsv(hue: float, sat: float = 1.0, val: float = 1.0) -> tuple[int, int, int]:
    return tuple(round(c * 255) for c in colorsys.hsv_to_rgb(hue % 1.0, sat, val))


def _mix(a: tuple, b: tuple, share: float) -> tuple:
    return tuple(a[i] + (b[i] - a[i]) * share for i in range(3))


def _noise(*key: int) -> float:
    """Un hasard reproductible entre 0 et 1 : la même image pour le même instant."""
    value = 2166136261
    for part in key:
        value = ((value ^ (part & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    value ^= value >> 15
    value = (value * 2246822519) & 0xFFFFFFFF
    return (value ^ (value >> 13)) / 0xFFFFFFFF


def _ring(colors: list, position: float) -> tuple:
    """La couleur à cette place d'un anneau de couleurs, entre deux voisines."""
    low = math.floor(position)
    return _mix(colors[low % len(colors)], colors[(low + 1) % len(colors)], position - low)


def frame(settings: dict, seconds: float, temperature: float = 0.0, battery: int = 100,
          charging: bool = False) -> dict[str, tuple[int, int, int]]:
    """La couleur de chaque zone à cet instant, luminosité comprise."""
    out: dict[str, tuple[int, int, int]] = {}
    for side, (name, zones) in enumerate(ZONES.items()):
        stick = settings[name]
        effect, turn = stick["effect"], seconds * SPEEDS[stick["speed"] - 1]
        base, other, count = rgb_of(stick["color"]), rgb_of(stick["color2"]), len(zones)
        for i, zone in enumerate(zones):
            color, level = base, 1.0
            step = -i if stick["reverse"] else i
            if effect == "breathe":
                level = 0.08 + 0.92 * (0.5 - 0.5 * math.cos(math.tau * turn))
            elif effect == "rotate":
                head = (turn * len(zones)) % len(zones)
                away = (head - step % len(zones)) % len(zones)  # la traîne derrière la tête
                away = min(away, away - len(zones), key=abs)
                level = max(0.05, 1.0 - abs(away) / 1.6)
            elif effect in ("zones", "duo"):
                ring = [rgb_of(c) for c in stick["zones"]] if effect == "zones" else [base, base, other, other]
                way = -1 if stick["reverse"] else 1
                color = _ring(ring, i - way * turn * count) if stick["spin"] else ring[i]
            elif effect == "gradient":
                place = step / count - (turn if stick["spin"] else 0.0)
                color = _mix(base, other, 0.5 - 0.5 * math.cos(math.tau * place))
            elif effect == "fade":
                color = _mix(base, other, 0.5 - 0.5 * math.cos(math.tau * turn))
            elif effect == "spectrum":
                color = _from_hsv(turn * 0.35 + side * 0.5)
            elif effect == "heartbeat":  # deux battements rapprochés, puis le repos
                beat = (turn * 1.6) % 1.0
                level = max(0.04, *(math.exp(-((beat - at) / 0.07) ** 2) for at in (0.12, 0.38)))
            elif effect == "blink":  # les deux sticks en opposition : avec deux couleurs, un gyrophare
                color = base if (turn * 1.5 + side * 0.5) % 1.0 < 0.5 else other
            elif effect == "sparkle":
                slot, part = divmod(turn * 7.0, 1.0)
                if _noise(int(slot), side, i) < 0.22:
                    color = _mix(base, other, 1.0 - part)
                    level = 1.0 - 0.75 * part
                else:
                    level = 0.18
            elif effect == "fire":
                slot, part = divmod(turn * 12.0, 1.0)
                flicker = lambda n: _noise(n, side, i) * (1.0 - part) + _noise(n + 1, side, i) * part
                color = _mix(base, other, flicker(int(slot)))
                level = 0.3 + 0.7 * flicker(int(slot) + 977)
            elif effect == "gauge":  # le niveau de batterie, zone après zone
                if battery <= stick["batt_low"]:
                    color = (255, 0, 0)
                place = count - 1 - i if stick["reverse"] else i
                level = min(1.0, max(0.03, battery / 100 * count - place))
                if charging:
                    level *= 0.35 + 0.65 * (0.5 - 0.5 * math.cos(math.tau * seconds * 0.35))
            elif effect == "rainbow":
                color = _from_hsv(turn + step / len(zones) + side * 0.5)
            elif effect == "temperature":  # bleu jusqu'au palier bas, rouge à partir du palier haut
                low, high = stick["temp_low"], stick["temp_high"]
                if stick["gradient"]:
                    color = _from_hsv(0.62 * (1.0 - min(1.0, max(0.0, (temperature - low) / (high - low)))))
                else:
                    color = (255, 0, 0) if temperature >= high else (0, 255, 60) if temperature > low else (0, 70, 255)
            elif effect == "battery":
                color = ((0, 255, 60) if battery > stick["batt_high"] else
                         (255, 140, 0) if battery > stick["batt_low"] else (255, 0, 0))
                if charging:
                    level = 0.25 + 0.75 * (0.5 - 0.5 * math.cos(math.tau * seconds * 0.35))
            level *= stick["brightness"] / 100
            out[zone] = tuple(round(c * level) for c in color)
    return out


def sensors(thermal: str = "/sys/class/thermal", supply: str = "/sys/class/power_supply/battery") -> tuple:
    """(température, batterie %, en charge) : la plus chaude des deux moyennes que montre le tableau de bord."""
    def read(path: str) -> str:
        try:
            with open(path, encoding="ascii") as f:
                return f.read().strip()
        except (OSError, ValueError):
            return ""

    processor, graphics = [], []
    for zone in glob.glob(f"{thermal}/thermal_zone*"):
        kind, value = read(f"{zone}/type"), read(f"{zone}/temp")
        group = processor if kind.startswith("cpuss") else graphics if "gpu" in kind else None
        if group is not None and value.lstrip("-").isdigit():
            group.append(int(value) / 1000)
    temperature = max((round(sum(g) / len(g)) for g in (processor, graphics) if g), default=0)
    level = read(f"{supply}/capacity")
    return temperature, int(level) if level.isdigit() else 100, read(f"{supply}/status") == "Charging"


class Leds:
    """Écriture des zones : couleur dans multi_intensity, à pleine « brightness »."""

    def __init__(self, root: str = LEDS) -> None:
        self.root = root

    def available(self) -> bool:
        return all(os.path.isfile(os.path.join(self.root, z, "multi_intensity")) for zones in ZONES.values() for z in zones)

    def _read(self, zone: str, name: str) -> str:
        with open(os.path.join(self.root, zone, name), encoding="ascii") as f:
            return f.read().strip()

    def _write(self, zone: str, name: str, value: str) -> None:
        with open(os.path.join(self.root, zone, name), "w", encoding="ascii") as f:
            f.write(value + "\n")

    def show(self, colors: dict) -> None:
        """N'écrit que ce qui diffère : ce qu'un autre programme a changé est ainsi repris."""
        for zone, rgb in colors.items():
            order, top = self._read(zone, "multi_index").split(), int(self._read(zone, "max_brightness"))
            channels = dict(zip(("red", "green", "blue"), rgb))
            wanted = " ".join(str(round(channels.get(c, 0) * top / 255)) for c in order)
            if self._read(zone, "multi_intensity") != wanted:
                self._write(zone, "multi_intensity", wanted)
                self._write(zone, "brightness", str(top))  # l'écriture qui applique la couleur
            elif self._read(zone, "brightness") != str(top):
                self._write(zone, "brightness", str(top))


class Lights:
    """Tient les lumières à jour tant que Clavithor les gère."""

    def __init__(self, path: str, leds: Leds | None = None, run=subprocess.run, asleep_flag: str = ASLEEP_FLAG,
                 read_sensors=sensors, clock=time.monotonic) -> None:
        self.path, self.leds, self.run = path, leds or Leds(), run
        self.asleep_flag, self.read_sensors, self.clock = asleep_flag, read_sensors, clock
        self.owning = False
        self._seen, self._settings = None, dict(DEFAULTS)
        self._sensed, self._sense_at = (0.0, 100, False), -10.0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def settings(self) -> dict:
        try:
            stamp = os.lstat(self.path).st_mtime_ns
        except OSError:
            stamp = None
        if stamp != self._seen:
            self._seen, self._settings = stamp, load(self.path)
        return self._settings

    def release(self) -> None:
        """Rend les lumières à Armada."""
        if not self.owning:
            return
        self.owning = False
        try:
            self.run([ARMADA_TOOL, "apply"], capture_output=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass

    def step(self) -> float:
        """Une image ; renvoie le temps à attendre avant la suivante."""
        settings = self.settings()
        if settings["owner"] != "clavithor" or not self.leds.available():
            self.release()
            return 1.0
        self.owning = True
        if os.path.exists(self.asleep_flag):  # éteintes pendant la veille
            self.leds.show({zone: (0, 0, 0) for zones in ZONES.values() for zone in zones})
            return 1.0
        now = self.clock()
        effects = {settings[side]["effect"] for side in ZONES}
        if effects & set(SENSING) and now - self._sense_at >= 2.0:
            self._sensed, self._sense_at = self.read_sensors(), now
        self.leds.show(frame(settings, now, *self._sensed))
        if any(moves(settings[side]) for side in ZONES) or (effects & {"battery", "gauge"} and self._sensed[2]):
            return 0.05
        return 0.25

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                wait = self.step()
            except (OSError, ValueError):
                wait = 2.0
            self._stop.wait(wait)

    def start(self) -> None:
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)
        self.release()
