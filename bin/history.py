"""L'historique des parties : temps de jeu, images par seconde, températures et batterie, jeu par jeu."""
from __future__ import annotations

import json
import os

import atomic_json

KEPT = 1500


def load(path: str) -> list[dict]:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return [s for s in data if isinstance(s, dict) and s.get("appid") and type(s.get("seconds")) is int and s["seconds"] > 0
                and type(s.get("ended")) is int][-KEPT:]
    except OSError:
        return []
    except (ValueError, TypeError):
        atomic_json.aside(path)
        return []


def add(path: str, session: dict) -> list[dict]:
    sessions = [*load(path), session][-KEPT:]
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        atomic_json.write_json_atomic(path, sessions)
    except OSError:
        pass
    return sessions


def _mean(sessions: list[dict], key: str) -> float | None:
    """La moyenne, où une longue partie compte plus qu'une courte."""
    known = [(s[key], s["seconds"]) for s in sessions if isinstance(s.get(key), (int, float))]
    total = sum(w for _, w in known)
    return sum(v * w for v, w in known) / total if total else None


def _top(sessions: list[dict], key: str):
    return max((s[key] for s in sessions if isinstance(s.get(key), (int, float))), default=None)


def by_game(sessions: list[dict]) -> dict[str, dict]:
    """{appid: résumé}, le dernier joué en premier."""
    grouped: dict[str, list[dict]] = {}
    for s in sessions:
        grouped.setdefault(str(s["appid"]), []).append(s)
    found = {}
    for appid, played in sorted(grouped.items(), key=lambda g: -max(s["ended"] for s in g[1])):
        hours = sum(s["seconds"] for s in played) / 3600
        used = [s for s in played if s.get("battery_used") and s["seconds"] > 0]
        fps, watts = _mean(played, "fps_avg"), _mean(played, "watts_avg")
        found[appid] = {
            "name": played[-1].get("name") or appid, "count": len(played), "seconds": round(hours * 3600),
            "ended": max(s["ended"] for s in played), "fps_avg": None if fps is None else round(fps),
            "cpu_max": _top(played, "cpu_max"), "gpu_max": _top(played, "gpu_max"),
            "watts_avg": None if watts is None else round(watts, 1),
            # combien de batterie part en une heure, sur les parties jouées sans chargeur
            "battery_hour": round(sum(s["battery_used"] for s in used) * 3600 / sum(s["seconds"] for s in used)) if used else None,
            "sessions": played[-20:]}
    return found


def length(seconds: int) -> str:
    minutes = seconds // 60
    return f"{minutes} min" if minutes < 60 else f"{minutes // 60} h {minutes % 60:02d}"
