"""Les mesures de la console, telles qu'une case « Infos » ou l'écran éteint les montrent. Sans dessin.

Chacune dit ce qu'elle demande à DashStats (parts) : rien ne tourne pour une mesure que personne ne regarde."""
from __future__ import annotations

import time
from typing import Callable, NamedTuple

NONE = "—"
DAYS = ("lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim.")


class Shown(NamedTuple):
    value: str          # le nombre
    unit: str = ""      # écrit plus petit, seulement s'il y a la place
    tint: str = ""      # heat : selon la température ; low : batterie faible
    label: str = ""     # à la place du nom court


class Measure(NamedTuple):
    name: str                       # dans la liste où on la choisit
    short: str                      # dans la case
    read: Callable[[dict], Shown]   # d'après les mesures connues ; une absente vaut None
    parts: frozenset = frozenset()  # ce que DashStats doit mesurer pour elle


def _of(key: str, form: str = "{:.0f}", unit: str = "", tint: str = "", scale: float = 1.0) -> Callable[[dict], Shown]:
    def read(data: dict) -> Shown:
        value = data.get(key)
        return Shown(NONE) if value is None else Shown(form.format(value * scale), unit, tint)
    return read


def hours(value: float) -> str:
    return f"{int(value)} h {int(value * 60) % 60:02d}"


def _left(data: dict) -> Shown:
    value = data.get("bat_hours")
    label = "Pleine dans" if data.get("bat_status") == "Charging" else ""
    return Shown(NONE) if value is None else Shown(hours(value), label=label)


def _watts(data: dict) -> Shown:
    value = data.get("bat_watts")
    label = {"Charging": "Charge", "Discharging": "Conso"}.get(data.get("bat_status"), "")
    return Shown(NONE) if value is None else Shown(f"{abs(value):.1f}", "W", label=label)


def _frame_ms(data: dict) -> Shown:
    fps = data.get("fps")
    return Shown(f"{1000 / fps:.1f}", "ms") if fps else Shown(NONE)


def _volume(data: dict) -> Shown:
    return Shown("Muet") if data.get("vol_muted") else _of("vol_pct", "{:.0f} %")(data)


def _date(data: dict) -> Shown:
    now = time.localtime(data.get("now"))
    return Shown(time.strftime("%d/%m", now), label=DAYS[now.tm_wday])


def _uptime(data: dict) -> Shown:
    value = data.get("uptime_s")
    return Shown(NONE) if value is None else Shown(hours(value / 3600))


def _played(data: dict) -> Shown:
    value = data.get("played_s")
    return Shown(NONE) if value is None else Shown(hours(value / 3600))


def _parts(*names: str) -> frozenset:
    return frozenset(names)


ALL: dict[str, Measure] = {
    "cpu_temp": Measure("Température processeur", "CPU", _of("cpu_temp", "{:.0f}°", tint="heat")),
    "gpu_temp": Measure("Température graphique", "GPU", _of("gpu_temp", "{:.0f}°", tint="heat")),
    "cpu_load": Measure("Charge processeur", "CPU", _of("cpu_load", "{:.0f} %")),
    "gpu_load": Measure("Charge graphique", "GPU", _of("gpu_load", "{:.0f} %"), _parts("gpu")),
    "cpu_ghz": Measure("Fréquence processeur", "CPU", _of("cpu_ghz", "{:.1f}", "GHz")),
    "gpu_mhz": Measure("Fréquence graphique", "GPU", _of("gpu_mhz", "{:.0f}", "MHz")),
    "fan_rpm": Measure("Ventilateur en tr/min", "Ventilo", _of("fan_rpm", "{:.0f}", "tr/min"), _parts("fan")),
    "fan_pct": Measure("Ventilateur en %", "Ventilo", _of("fan_pct", "{:.0f} %"), _parts("fan")),
    "fps": Measure("Images par seconde", "FPS", _of("fps"), _parts("fps")),
    "frame_ms": Measure("Durée d'une image", "Image", _frame_ms, _parts("fps")),
    "ram_gb": Measure("Mémoire en Go", "RAM", _of("ram_used_gb", "{:.1f}", "Go")),
    "ram_pct": Measure("Mémoire en %", "RAM", _of("ram_pct", "{:.0f} %")),
    "battery": Measure("Batterie en %", "Batterie", _of("bat_cap", "{:.0f} %", tint="low")),
    "watts": Measure("Consommation en watts", "Puissance", _watts),
    "left": Measure("Temps de batterie restant", "Reste", _left, _parts("left")),
    "time": Measure("Heure", "Heure", lambda data: Shown(time.strftime("%H:%M", time.localtime(data.get("now"))))),
    "date": Measure("Date", "Date", _date),
    "played": Measure("Temps de jeu", "En jeu", _played),
    "disk": Measure("Stockage libre", "Disque", _of("disk_free", "{:.0f}", "Go", scale=1e-9), _parts("disk")),
    "volume": Measure("Volume", "Volume", _volume),
    "top_light": Measure("Luminosité haut", "Écran haut", _of("top_bright_pct", "{:.0f} %")),
    "bottom_light": Measure("Luminosité bas", "Écran bas", _of("bot_bright_pct", "{:.0f} %")),
    "ip": Measure("Adresse sur le réseau", "IP", lambda data: Shown(data.get("ip") or NONE), _parts("net")),
    "uptime": Measure("Allumée depuis", "Allumée", _uptime, _parts("uptime")),
}


def clean(raw, known=ALL, most: int = 12) -> list[str]:
    """Des mesures connues, sans doublon, dans l'ordre choisi."""
    return list(dict.fromkeys(k for k in raw if isinstance(k, str) and k in known))[:most] if isinstance(raw, list) else []


def parts(keys) -> frozenset:
    return frozenset().union(*(ALL[k].parts for k in keys if k in ALL))


def read(keys, data: dict) -> list[Shown]:
    """Ce qu'il faut écrire, le nom court compris."""
    found = []
    for key in keys:
        shown = ALL[key].read(data)
        found.append(shown._replace(label=shown.label or ALL[key].short))
    return found
