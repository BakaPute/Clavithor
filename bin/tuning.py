"""Courbes de ventilateur et profils perso, par-dessus la configuration d'Armada.

L'écran du bas (utilisateur) ne peut pas écrire /etc/armada. Il dépose une demande ; le module Decky, qui tourne en
administrateur, la vérifie et l'applique (`serve`). Seules des valeurs bornées passent : six vitesses, un niveau de
processeur, un plafond de puce graphique. Les valeurs d'origine de chaque clé touchée sont gardées pour être remises.
"""
from __future__ import annotations

import configparser
import io
import json
import os
import subprocess
import tempfile

import atomic_json

TEMPS = (40, 50, 60, 70, 80, 90)
RECOMMENDED = (20, 20, 20, 20, 50, 80)  # en dessous : une alerte à l'écran, rien n'est empêché
SLOTS = ("eco", "balanced", "performance")
CUSTOM_SLOT = "balanced"           # un profil perso emprunte ce mode d'Armada
CPU_LEVELS = ("none", "small", "medium", "large")
CPU_NAMES = {"none": "Libre", "small": "Bridé un peu", "medium": "Bridé moyen", "large": "Bridé fort"}
GPU_STEPS = (60, 70, 80, 90, 100)
MAX_CURVES, MAX_PROFILES = 3, 4
FACTORY = "/usr/share/armada/power-profiles.conf"
CONFIG = "/etc/armada/power-profiles.conf"
SAVED = "/etc/armada/power-profiles.omnithor.json"  # les valeurs d'avant
CURVE_SECTION = "fan_curve.omnithor"
CHARGE_ACTIONS = ("install", "test", "enable", "disable", "target", "sleep")
TARGET_MIN, TARGET_MAX = 60, 100  # limite de charge ; 100 : pas de limite
BUILTIN = {"relaxed": "Silencieuse", "moderate": "Modérée", "aggressive": "Énergique"}
DEFAULT_CURVE = [20, 20, 30, 40, 60, 90]


def check_curve(values) -> list[int]:
    """Six pourcentages de 0 à 100, dans l'ordre des températures. Aucune autre limite : c'est voulu."""
    if not isinstance(values, (list, tuple)) or len(values) != len(TEMPS):
        raise ValueError("courbe invalide")
    return [min(100, max(0, int(value))) for value in values]


def below_recommended(values) -> list[int]:
    """Les températures où la courbe passe sous le conseil."""
    return [temp for temp, value, floor in zip(TEMPS, values, RECOMMENDED) if value < floor]


def curve_text(values) -> str:
    """Le format d'Armada. Au-delà du dernier point, et sous le premier, la vitesse reste la même."""
    values = check_curve(values)
    points = [*zip(reversed(TEMPS), reversed(values)), (0, values[0])]
    return ",".join(f"{t}:{round(p * 255 / 100)}" for t, p in points)


def validate_request(raw) -> dict:
    """{"fan": [6 %] ou None, "custom": {"cpu", "gpu"} ou None}, ou {"charge": action, "target": %, "sleep": bool}."""
    if not isinstance(raw, dict):
        raise ValueError("demande invalide")
    if "charge" in raw:
        if raw["charge"] not in CHARGE_ACTIONS:
            raise ValueError("action inconnue")
        target = raw.get("target", 80)
        if isinstance(target, bool) or not isinstance(target, int) or not TARGET_MIN <= target <= TARGET_MAX:
            raise ValueError("limite invalide")
        return {"charge": raw["charge"], "target": target, "sleep": raw.get("sleep") is True}
    fan = None if raw.get("fan") is None else check_curve(raw["fan"])
    custom = raw.get("custom")
    if custom is not None:
        if not isinstance(custom, dict) or custom.get("cpu") not in CPU_LEVELS or custom.get("gpu") not in GPU_STEPS:
            raise ValueError("profil invalide")
        custom = {"cpu": custom["cpu"], "gpu": custom["gpu"]}
    return {"fan": fan, "custom": custom}


def apply_to(config_text: str, saved: dict, request: dict) -> tuple[str, dict]:
    """(nouvelle configuration, valeurs à remettre plus tard). Remet d'abord ce qui avait été changé."""
    parser = configparser.ConfigParser()
    parser.optionxform = str
    parser.read_string(config_text)
    for entry, value in saved.items():
        section, _, key = entry.partition("\n")
        if value is None:
            if parser.has_section(section):
                parser.remove_option(section, key)
        else:
            if not parser.has_section(section):
                parser.add_section(section)
            parser.set(section, key, value)
    parser.remove_section(CURVE_SECTION)
    before: dict = {}

    def change(section, key, value):
        entry = f"{section}\n{key}"
        if entry not in before:
            before[entry] = parser.get(section, key, fallback=None) if parser.has_section(section) else None
        if value is None:
            if parser.has_section(section):
                parser.remove_option(section, key)
            return
        if not parser.has_section(section):
            parser.add_section(section)
        parser.set(section, key, value)

    if request["fan"] is not None:
        parser.add_section(CURVE_SECTION)
        parser.set(CURVE_SECTION, "label", "OmniThor")
        parser.set(CURVE_SECTION, "curve", curve_text(request["fan"]))
        parser.set(CURVE_SECTION, "min_pwm", "0")  # sinon Armada remonte tout à 20 %
        for slot in SLOTS:
            change(f"profile.{slot}", "fan_curve", "omnithor")
    custom = request["custom"]
    if custom is not None:
        section = f"profile.{CUSTOM_SLOT}"
        change(section, "cpu_underclock", custom["cpu"])
        change(section, "gpu_max", f"{custom['gpu'] / 100:.2f}")
        for key in ("gpu_max_mhz", "cpu_max_policy0", "cpu_max_policy3", "cpu_max_policy7"):
            change(section, key, None)  # ces clés passeraient devant les deux précédentes
    for section in parser.sections():
        if not parser.options(section):
            parser.remove_section(section)
    out = io.StringIO()
    parser.write(out)
    return out.getvalue(), before


def _write(path: str, text: str, mode: int = 0o644, owner: tuple | None = None) -> None:
    fd, temp = tempfile.mkstemp(prefix=".omnithor.", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
            os.fchmod(f.fileno(), mode)  # sur le fichier ouvert : un lien glissé à sa place n'est pas suivi
            if owner:
                os.fchown(f.fileno(), *owner)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def apply(request: dict, config: str = CONFIG, saved_path: str = SAVED, factory: str = FACTORY, run=subprocess.run) -> None:
    request = validate_request(request)
    try:
        with open(config, encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        text = ""
    try:
        with open(saved_path, encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        saved = {}
    new, before = apply_to(text, saved, request)
    os.makedirs(os.path.dirname(config), exist_ok=True)
    if {**before, **saved} != saved:
        _write(saved_path, json.dumps({**before, **saved}))  # d'abord : de quoi revenir en arrière, même coupé ici
    _write(config, new)
    _write(saved_path, json.dumps(before))
    run(["/usr/bin/armada-power", "reload"], capture_output=True, timeout=15, check=True)
    if request["custom"] is not None:
        run(["/usr/bin/armada-power", "profile", CUSTOM_SLOT], capture_output=True, timeout=10, check=True)


def give_back(config: str = CONFIG, saved_path: str = SAVED, run=subprocess.run) -> None:
    """OmniThor est retiré : Armada retrouve ses courbes et ses limites."""
    try:
        with open(saved_path, encoding="utf-8") as f:
            changed = bool(json.load(f))
    except (OSError, ValueError):
        return
    if changed:
        apply({"fan": None, "custom": None}, config, saved_path, run=run)
    os.unlink(saved_path)


def serve(request_path: str, result_path: str, owner: tuple | None, do=apply, charge=None) -> bool:
    """Traite la demande en attente. Le dossier appartient à l'utilisateur : ni lien suivi, ni fichier énorme."""
    try:
        fd = os.open(request_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return False
    try:
        with os.fdopen(fd, "rb") as f:
            data = f.read(4097)
        os.unlink(request_path)
        ident = None
        try:
            if len(data) > 4096:
                raise ValueError("demande trop longue")
            raw = json.loads(data)
            ident = raw.get("id") if isinstance(raw, dict) else None
            request = validate_request(raw)
            if "charge" in request:
                charge(request["charge"], request["target"], request["sleep"])
            else:
                do(request)
            result = {"id": ident, "ok": True}
        except Exception as error:  # la réponse dit pourquoi ; la boucle continue
            result = {"id": ident, "ok": False, "error": str(error)[:200]}
        _write(result_path, json.dumps(result), 0o644, owner)
    except OSError:
        return False
    return True


# -- côté écran du bas --------------------------------------------------------------------------------------
class Store:
    """Mes courbes, mes profils et ce qui est choisi ; chaque choix est envoyé au module Decky."""

    def __init__(self, directory: str) -> None:
        self.path = os.path.join(directory, "tuning.json")
        self.request_path = os.path.join(directory, "tuning-request.json")
        self.result_path = os.path.join(directory, "tuning-result.json")
        # à part : une demande du ventilateur, écrite dans la même seconde, l'effacerait
        self.charge_path = os.path.join(directory, "charge-request.json")
        self.charge_result = os.path.join(directory, "charge-result.json")
        self.curves: list[list[int]] = []
        self.profiles: list[dict] = []
        self.fan: int | None = None      # courbe perso imposée à tous les modes
        self.profile: int | None = None  # profil perso actif
        self.waiting: dict[str, str] = {}  # fichier de réponse -> demande qui l'attend
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            self.curves = [check_curve(c) for c in data.get("curves", [])][:MAX_CURVES]
            self.profiles = [{"cpu": p["cpu"], "gpu": p["gpu"], "curve": p.get("curve")} for p in data.get("profiles", [])
                             if p.get("cpu") in CPU_LEVELS and p.get("gpu") in GPU_STEPS][:MAX_PROFILES]
            for key in ("fan", "profile"):
                setattr(self, key, data.get(key) if isinstance(data.get(key), int) else None)
        except OSError:
            pass
        except (ValueError, TypeError, KeyError, AttributeError):
            atomic_json.aside(self.path)
        if self.fan is not None and not 0 <= self.fan < len(self.curves):
            self.fan = None
        if self.profile is not None and not 0 <= self.profile < len(self.profiles):
            self.profile = None

    def save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        _write(self.path, json.dumps({"curves": self.curves, "profiles": self.profiles, "fan": self.fan, "profile": self.profile}))

    def request(self) -> dict:
        chosen = self.profiles[self.profile] if self.profile is not None else None
        curve = self.fan
        if chosen and chosen.get("curve") is not None and chosen["curve"] < len(self.curves):
            curve = chosen["curve"]
        return {"fan": self.curves[curve] if curve is not None else None,
                "custom": {"cpu": chosen["cpu"], "gpu": chosen["gpu"]} if chosen else None}

    def _ask(self, request_path: str, result_path: str, request: dict) -> None:
        self.waiting[result_path] = os.urandom(6).hex()
        _write(request_path, json.dumps(dict(request, id=self.waiting[result_path])))

    def send(self) -> None:
        self.save()
        self._ask(self.request_path, self.result_path, self.request())

    def renew(self, saved_path: str = SAVED) -> None:
        """OmniThor retiré puis remis : Armada a retrouvé ses valeurs, mais le choix est toujours là. Il est redemandé."""
        if (self.fan is not None or self.profile is not None) and not os.path.exists(saved_path):
            try:
                _write(self.request_path, json.dumps(self.request()))
            except OSError:
                pass

    def answer(self) -> dict | None:
        """La réponse à une demande en attente, une seule fois."""
        for path, ident in list(self.waiting.items()):
            try:
                with open(path, encoding="utf-8") as f:
                    result = json.load(f)
            except (OSError, ValueError):
                continue
            if result.get("id") == ident:
                del self.waiting[path]
                return result
        return None

    def pending(self) -> list[str]:
        """Les demandes que personne n'est venu chercher."""
        return [path for path in (self.request_path, self.charge_path) if os.path.exists(path)]

    def send_charge(self, action: str, target: int = 80, sleep: bool = False) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self._ask(self.charge_path, self.charge_result, {"charge": action, "target": target, "sleep": sleep})

    def add_curve(self, start=None) -> int | None:
        if len(self.curves) >= MAX_CURVES:
            return None
        self.curves.append(check_curve(start or DEFAULT_CURVE))
        self.save()
        return len(self.curves) - 1

    def remove_curve(self, index: int) -> None:
        del self.curves[index]
        shift = lambda i: None if i is None or i == index else i - 1 if i > index else i
        self.fan = shift(self.fan)
        for p in self.profiles:
            p["curve"] = shift(p.get("curve"))
        self.send()

    def add_profile(self) -> int | None:
        if len(self.profiles) >= MAX_PROFILES:
            return None
        self.profiles.append({"cpu": "medium", "gpu": 90, "curve": None})
        self.save()
        return len(self.profiles) - 1

    def remove_profile(self, index: int) -> None:
        del self.profiles[index]
        was = self.profile
        self.profile = None if was in (None, index) else was - 1 if was > index else was
        self.send()
