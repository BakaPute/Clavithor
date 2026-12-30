"""La page « Jeu » : profils d'Armada Control, génération d'images LSFG, bilan de partie et alertes.

Rien n'est recopié : les profils passent par le service d'Armada (`armada-power`), que lit aussi Armada Control, et
les réglages LSFG sont ceux de ~/.config/lsfg-vk/conf.toml, que lit aussi Decky LSFG-VK. Les deux restent d'accord.
"""
from __future__ import annotations

import configparser
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import tomllib

import atomic_json
import gleipnir_view
import i18n

PROFILES = ("eco", "balanced", "performance")
PROFILE_NAMES = {"eco": "Éco", "balanced": "Équilibré", "performance": "Performance"}
CURVE_NAMES = {"relaxed": "silencieuse", "moderate": "modérée", "aggressive": "énergique"}
POWER_CONFIGS = ("/usr/share/armada/power-profiles.conf", "/etc/armada/power-profiles.conf")
MULTIPLIERS = (1, 2, 3, 4)
FLOW_MIN, FLOW_MAX = 0.25, 1.0
MIN_SESSION_S = 60
BATTERY_LOW, BATTERY_CRITICAL, HOT, COOL = 15, 5, 90, 80


# -- jeu en cours -------------------------------------------------------------------------------------------
def running_appid(proc: str = "/proc") -> str | None:
    """Steam lance chaque jeu sous « reaper SteamLaunch AppId=N »."""
    for path in glob.glob(f"{proc}/[0-9]*/cmdline"):
        try:
            with open(path, "rb") as f:
                args = f.read(4096).split(b"\0")
        except OSError:
            continue
        if b"SteamLaunch" in args:
            for arg in args:
                if arg.startswith(b"AppId=") and arg[6:].isdigit() and arg[6:] != b"0":
                    return arg[6:].decode()
    return None


def game_name(appid: str, home: str | None = None) -> str:
    steam = os.path.join(home or os.path.expanduser("~"), ".local/share/Steam")
    libraries = [steam]
    try:
        with open(os.path.join(steam, "steamapps/libraryfolders.vdf"), encoding="utf-8", errors="replace") as f:
            libraries += re.findall(r'"path"\s+"([^"]+)"', f.read())
    except OSError:
        pass
    for library in libraries:
        try:
            with open(os.path.join(library, f"steamapps/appmanifest_{appid}.acf"), encoding="utf-8", errors="replace") as f:
                found = re.search(r'"name"\s+"([^"]+)"', f.read())
        except OSError:
            continue
        if found:
            return found.group(1)
    return "Jeu hors Steam" if len(appid) > 8 else f"Jeu {appid}"


TOOLS = re.compile(r"^(Proton|Steam Linux Runtime|Steamworks|SteamVR|Lossless Scaling|FEX)")


def libraries(home: str | None = None) -> list[str]:
    steam = os.path.join(home or os.path.expanduser("~"), ".local/share/Steam")
    found = [steam]
    try:
        with open(os.path.join(steam, "steamapps/libraryfolders.vdf"), encoding="utf-8", errors="replace") as f:
            found += [p for p in re.findall(r'"path"\s+"([^"]+)"', f.read()) if p != steam]
    except OSError:
        pass
    return found


def installed_games(home: str | None = None) -> list[tuple[str, str]]:
    """[(appid, nom)] des jeux installés, sans les outils, par ordre alphabétique."""
    games = {}
    for library in libraries(home):
        for path in glob.glob(os.path.join(glob.escape(library), "steamapps/appmanifest_*.acf")):
            appid = path.rsplit("_", 1)[1][:-4]
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    found = re.search(r'"name"\s+"([^"]+)"', f.read())
            except OSError:
                continue
            if found and not TOOLS.match(found.group(1)):
                games[appid] = found.group(1)
    return sorted(games.items(), key=lambda g: g[1].lower())


# -- profils et ventilateur (Armada) ------------------------------------------------------------------------
def curve_points(value: str) -> list[tuple[int, int]]:
    """« 90:255,45:51 » -> [(45, 51), (90, 255)] ; liste vide si ce n'est pas une courbe."""
    points = []
    for part in value.split(","):
        temp, sep, pwm = part.strip().partition(":")
        if not sep or not temp.lstrip("-").isdigit() or not pwm.isdigit():
            return []
        points.append((int(temp), min(255, int(pwm))))
    return sorted(points)


def power_config(paths=POWER_CONFIGS) -> dict:
    """{profil: {label, curve_name, curve}} d'après la configuration d'Armada (la sienne puis celle de l'utilisateur)."""
    parser = configparser.ConfigParser()
    try:
        parser.read(paths)
    except (configparser.Error, OSError, UnicodeDecodeError):
        return {}
    out = {}
    for name in PROFILES:
        section = f"profile.{name}"
        if not parser.has_section(section):
            continue
        ref = parser.get(section, "fan_curve", fallback="").strip().lower()
        points = curve_points(ref) or curve_points(parser.get(f"fan_curve.{ref}", "curve", fallback=""))
        out[name] = {"label": parser.get(section, "label", fallback="") or name, "curve": points,
                     "curve_name": "personnalisée" if ":" in ref else CURVE_NAMES.get(ref, ref)}
    return out


class Power:
    def __init__(self, run=subprocess.run, tool: str | None = None) -> None:
        self.run = run
        self.tool = tool if tool is not None else shutil.which("armada-power")

    def status(self, config: dict) -> dict | None:
        """{profile, fan_pwm, temperature} ou None si le service d'Armada ne répond pas."""
        if not self.tool:
            return None
        try:
            result = self.run([self.tool, "status"], capture_output=True, text=True, timeout=4, check=True)
        except (OSError, subprocess.SubprocessError):
            return None
        values = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
        shown = values.get("profile", "").strip().lower()  # le service renvoie le nom affiché
        profile = next((k for k, v in config.items() if v["label"].lower() == shown), shown)

        def number(key):
            return int(values[key]) if values.get(key, "").isdigit() else None
        return {"profile": profile, "fan_pwm": number("fan_pwm"), "temperature": number("temperature")}

    def set_profile(self, name: str) -> bool:
        if not self.tool or name not in PROFILES:
            return False
        try:
            self.run([self.tool, "profile", name], capture_output=True, text=True, timeout=8, check=True)
        except (OSError, subprocess.SubprocessError):
            return False
        return True


# -- génération d'images (lsfg-vk 2) ------------------------------------------------------------------------
class Lsfg:
    """Change un réglage d'un [[profile]] sans réécrire le reste du fichier."""

    def __init__(self, home: str | None = None, run=subprocess.run) -> None:
        home = home or os.path.expanduser("~")
        self.path = os.path.join(home, ".config/lsfg-vk/conf.toml")
        self.cli = os.path.join(home, ".local/bin/lsfg-vk-cli")
        self.run = run

    def installed(self) -> bool:
        return os.path.isfile(self.path)

    def _load(self) -> tuple[str, list]:
        with open(self.path, encoding="utf-8") as f:
            content = f.read()
        data = tomllib.loads(content)
        if data.get("version") != 2:
            raise ValueError("version de configuration inconnue")
        return content, data.get("profile", [])

    @staticmethod
    def _index(profiles: list, appid: str) -> int | None:
        for i, profile in enumerate(profiles):
            active = profile.get("active_in", [])
            if str(appid) in ([active] if isinstance(active, str) else [str(a) for a in active]):
                return i
        return None

    def all(self) -> dict:
        """{appid: multiplicateur} de tous les profils."""
        try:
            _, profiles = self._load()
        except (OSError, ValueError):
            return {}
        found = {}
        for profile in profiles:
            active = profile.get("active_in", [])
            for appid in [active] if isinstance(active, str) else active:
                if str(appid).isdigit():
                    found[str(appid)] = int(profile.get("multiplier", 2))
        return found

    def delete(self, appid: str) -> bool:
        """Retire le [[profile]] de ce jeu, et lui seul."""
        try:
            content, profiles = self._load()
            index = self._index(profiles, appid)
            if index is None:
                return False
            lines = content.split("\n")
            start = [n for n, line in enumerate(lines) if line.strip() == "[[profile]]"][index]
            end = next((n for n in range(start + 1, len(lines)) if lines[n].lstrip().startswith("[")), len(lines))
            rest = "\n".join(lines[:start] + lines[end:]).rstrip("\n") + "\n"
            return self._write(rest)
        except (OSError, ValueError, IndexError):
            return False

    def profile(self, appid: str) -> dict | None:
        try:
            _, profiles = self._load()
        except (OSError, ValueError):
            return None
        i = self._index(profiles, appid)
        if i is None:
            return None
        found = profiles[i]
        return {"multiplier": int(found.get("multiplier", 2)), "flow_scale": float(found.get("flow_scale", 1.0)),
                "performance_mode": bool(found.get("performance_mode", False))}

    def create(self, appid: str, name: str) -> bool:
        """Ajoute un profil ×2 pour ce jeu, à la fin du fichier."""
        if not str(appid).isdigit():
            return False
        try:
            content, profiles = self._load()
            if self._index(profiles, appid) is not None:
                return True
            if any(p.get("name") == name for p in profiles):
                name = f"{name} ({appid})"
            block = ("[[profile]]", f"name = {json.dumps(name, ensure_ascii=False)}", f'active_in = [ "{appid}" ]',
                     'pacing_mode = "vsync"', "multiplier = 2", "flow_scale = 0.8", "performance_mode = true")
            return self._write(content.rstrip("\n") + "\n\n" + "\n".join(block) + "\n")
        except (OSError, ValueError):
            return False

    def set(self, appid: str, key: str, value) -> bool:
        if key == "multiplier" and value in MULTIPLIERS:
            written = str(int(value))
        elif key == "flow_scale":
            written = str(round(min(FLOW_MAX, max(FLOW_MIN, float(value))), 2))
        elif key == "performance_mode":
            written = "true" if value else "false"
        else:
            return False
        try:
            content, profiles = self._load()
            index = self._index(profiles, appid)
            if index is None:
                return False
            lines = content.split("\n")
            starts = [n for n, line in enumerate(lines) if line.strip() == "[[profile]]"]
            start = starts[index]
            end = next((n for n in range(start + 1, len(lines)) if lines[n].lstrip().startswith("[")), len(lines))
            pattern = re.compile(rf"^\s*{key}\s*=")
            at = next((n for n in range(start + 1, end) if pattern.match(lines[n])), None)
            if at is None:
                lines.insert(start + 1, f"{key} = {written}")
            else:
                lines[at] = f"{key} = {written}"
            return self._write("\n".join(lines))
        except (OSError, ValueError, IndexError):
            return False

    def _write(self, content: str) -> bool:
        tomllib.loads(content)
        fd, temp = tempfile.mkstemp(prefix=".conf.toml.", dir=os.path.dirname(self.path))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(content)
            os.chmod(temp, 0o644)
            if os.access(self.cli, os.X_OK):  # le même contrôle que Decky LSFG-VK
                try:
                    if self.run([self.cli, "validate", "--config", temp], capture_output=True, timeout=10).returncode:
                        return False
                except subprocess.SubprocessError:
                    return False
            os.replace(temp, self.path)
            return True
        finally:
            if os.path.exists(temp):
                os.unlink(temp)


def lsfg_loaded(proc: str = "/proc") -> bool:
    """Vrai si un programme en cours a la couche LSFG en mémoire : alors les réglages s'appliquent en direct."""
    for path in glob.glob(os.path.join(glob.escape(proc), "[0-9]*", "maps")):
        try:
            with open(path, "rb") as f:
                if b"liblsfg-vk-layer" in f.read():
                    return True
        except OSError:
            continue
    return False


# -- bilan de partie ----------------------------------------------------------------------------------------
class Session:
    """Nourri toutes les quelques secondes ; rend le bilan quand le jeu se ferme."""

    def __init__(self) -> None:
        self.appid = None

    def feed(self, appid, name, sample: dict, now: float | None = None) -> dict | None:
        now = time.time() if now is None else now
        report = None
        if appid != self.appid:
            report = self._report()
            self.appid = appid
            if appid:
                self.name, self.start, self.last = name, now, now
                self.fps, self.cpu, self.gpu, self.watts, self.used = [], 0, 0, [], 0
                self.battery = None
        if not appid:
            return report
        self.last = now
        if sample.get("fps"):
            self.fps.append(sample["fps"])
        self.cpu = max(self.cpu, sample.get("cpu_temp") or 0)
        self.gpu = max(self.gpu, sample.get("gpu_temp") or 0)
        level = sample.get("bat_cap")
        if sample.get("bat_status") == "Discharging":
            if sample.get("bat_watts") is not None:
                self.watts.append(abs(sample["bat_watts"]))
            if self.battery is not None and level is not None and level < self.battery:
                self.used += self.battery - level
            self.battery = level
        else:
            self.battery = None
        return report

    def _report(self) -> dict | None:
        if not self.appid or self.last - self.start < MIN_SESSION_S:
            return None
        ordered = sorted(self.fps)
        return {"name": self.name, "seconds": int(self.last - self.start), "ended": int(self.last),
                "fps_avg": round(sum(ordered) / len(ordered)) if ordered else None,
                "fps_low": round(ordered[len(ordered) // 20]) if ordered else None,
                "cpu_max": round(self.cpu), "gpu_max": round(self.gpu), "battery_used": self.used,
                "watts_avg": round(sum(self.watts) / len(self.watts), 1) if self.watts else None}


def load_report(path: str) -> dict | None:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) and {"name", "seconds"} <= data.keys() else None
    except (OSError, ValueError):
        return None


def save_report(path: str, report: dict) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        atomic_json.write_json_atomic(path, report)
    except OSError:
        pass


# -- alertes ------------------------------------------------------------------------------------------------
class Alerts:
    """Un message une seule fois par épisode ; il faut revenir à la normale pour qu'il revienne."""

    def __init__(self) -> None:
        self.battery = 101  # dernier seuil signalé
        self.hot = False

    def check(self, sample: dict) -> str | None:
        level, status = sample.get("bat_cap"), sample.get("bat_status")
        if status == "Charging" or (level or 0) > BATTERY_LOW + 5:
            self.battery = 101
        elif status == "Discharging" and level:
            for limit in (BATTERY_CRITICAL, BATTERY_LOW):
                if level <= limit < self.battery:
                    self.battery = limit
                    return i18n.tf("Batterie faible : {} %", level)
        temp = max(sample.get("cpu_temp") or 0, sample.get("gpu_temp") or 0)
        if temp >= HOT and not self.hot:
            self.hot = True
            return i18n.tf("La console chauffe : {} °C", f"{temp:.0f}")
        if temp < COOL:
            self.hot = False
        return None


# -- le fil qui surveille -----------------------------------------------------------------------------------
class GameWatch:
    """Toutes les quelques secondes, hors du fil de l'écran : jeu en cours, bilan, alertes et, si la page est
    affichée, l'état des profils et de LSFG."""

    PERIOD_S = 5.0

    def __init__(self, source, meter, report_path: str, on_change=lambda: None, on_alert=lambda message: None,
                 power: Power | None = None, lsfg: Lsfg | None = None, find=running_appid, name=game_name,
                 configs=POWER_CONFIGS, home: str | None = None, loaded=lsfg_loaded,
                 gleipnir=gleipnir_view.read_status) -> None:
        self.loaded, self.gleipnir = loaded, gleipnir
        self.source, self.meter, self.report_path = source, meter, report_path
        self.on_change, self.on_alert = on_change, on_alert
        self.power, self.lsfg = power or Power(), lsfg or Lsfg()
        self.find, self.name, self.configs, self.home = find, name, configs, home
        self.picked: str | None = None  # le jeu choisi dans le gestionnaire LSFG
        self.session, self.alerts = Session(), Alerts()
        self.visible, self.alerting = False, True
        self.data = {"appid": None, "name": None, "power": None, "curves": {}, "lsfg": None, "lsfg_installed": False,
                     "games": [], "profiles": {}, "loaded": False, "gleipnir": None,
                     "report": load_report(report_path)}
        self._wake, self._stop = threading.Event(), threading.Event()
        self._thread = None
        self._lock = threading.Lock()

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="game-watch", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()

    def show(self, visible: bool) -> None:
        if visible and not self.visible:
            self._wake.set()  # mesurer tout de suite à l'ouverture de la page
        self.visible = visible

    def _fps(self) -> float | None:
        """Une courte écoute : la file des images sert aussi à la surcouche de performances."""
        self.meter.start()
        self._stop.wait(1.0)
        fps = self.meter.read()
        self.meter.stop()
        return fps

    @property
    def selected(self) -> str | None:
        return self.picked or self.data["appid"] or next((g[0] for g in self.data["games"]), None)

    def poke(self) -> None:
        """Relire tout de suite."""
        self._wake.set()

    def pick(self, appid: str) -> threading.Thread:
        self.picked = appid
        self.data["lsfg"] = None
        return self._later(lambda: True, "")

    def refresh(self) -> None:
        """Relit profils et réglages LSFG."""
        with self._lock:
            curves = power_config(self.configs)
            self.data.update(games=installed_games(self.home), profiles=self.lsfg.all(),
                             loaded=bool(self.data["appid"]) and self.loaded())
            appid = self.selected
            self.data.update(curves=curves, power=self.power.status(curves), lsfg_installed=self.lsfg.installed(),
                             lsfg=self.lsfg.profile(appid) if appid else None, gleipnir=self.gleipnir())
        self.on_change()

    def step(self, now: float | None = None) -> None:
        appid = self.find()
        if appid != self.data["appid"]:
            self.picked = None  # un jeu qui démarre reprend la main sur le gestionnaire
            self.data.update(appid=appid, name=self.name(appid) if appid else None, lsfg=None)
        if self.visible:  # avant d'écouter les images : la page s'affiche sans attendre
            self.refresh()
        sample = dict(self.source())
        if appid:
            sample["fps"] = self._fps()
        report = self.session.feed(appid, self.data["name"], sample, now)
        if report:
            save_report(self.report_path, report)
            self.data["report"] = report
            self.on_change()
        message = self.alerts.check(sample)
        if message and self.alerting:
            self.on_alert(message)

    def set_profile(self, name: str) -> threading.Thread:
        return self._later(lambda: self.power.set_profile(name), "Armada n'a pas accepté le profil")

    def set_lsfg(self, key: str, value) -> threading.Thread:
        appid = self.selected
        return self._later(lambda: bool(appid) and self.lsfg.set(appid, key, value), "Réglage LSFG non enregistré")

    def delete_lsfg(self) -> threading.Thread:
        appid = self.selected
        return self._later(lambda: bool(appid) and self.lsfg.delete(appid), "Profil LSFG non supprimé")

    def create_lsfg(self) -> threading.Thread:
        appid = self.selected
        name = dict(self.data["games"]).get(appid) or self.data["name"] or appid
        return self._later(lambda: bool(appid) and self.lsfg.create(appid, name), "Profil LSFG non créé")

    def _later(self, action, failure: str) -> threading.Thread:
        def work():
            if not action():
                self.on_alert(failure)
            self.refresh()
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        return thread

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.step()
            except Exception:  # un fichier illisible ne doit pas arrêter la surveillance
                pass
            self._wake.wait(self.PERIOD_S)
            self._wake.clear()
