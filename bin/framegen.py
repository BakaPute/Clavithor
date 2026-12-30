"""La génération d'images de Lossless Scaling (moteur lsfg-vk 2.1), gérée de bout en bout par Clavithor.

- Le moteur est téléchargé à la demande, à une adresse et une empreinte fixées ici ; il n'est pas dans ce dépôt.
- Sa couche Vulkan ne s'active que pour les jeux qui ont un profil (« enable_environment ») : ailleurs, rien ne change.
- Armada lance le relais déclaré dans plugin.json (~/.clavithor-lsfg) devant chaque jeu : aucune option de lancement
  à écrire. Le relais charge les réglages du jeu et lance le jeu ; sans profil, il ne fait que le lancer.
"""
from __future__ import annotations

import glob
import hashlib
import http.client
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import tarfile
import tempfile
import threading
import tomllib
import urllib.request

VERSION = "2.1.0"
URL = ("https://github.com/virtudude/decky-lsfg-vk/releases/download/lsfg-vk-2.1.0-aarch64/"
       "lsfg-vk-2.1.0-aarch64.tar.xz")
SHA256 = "052df6c2e063f6cc018ccf8816c39f3032e48cb7ba35ab2b3293dd362e7c8d86"
MAX_BYTES = 8 << 20
LIB, CLI = "lib/liblsfg-vk-layer.so", "bin/lsfg-vk-cli"
LAYER = "VK_LAYER_CLAVITHOR_frame_generation"
MANIFEST = "VkLayer_CLAVITHOR_frame_generation.json"
WRAPPER = ".clavithor-lsfg"  # le même nom que dans plugin.json
LOSSLESS_APPID, BRANCH = "993090", "lsfg-vk"

MULTIPLIERS = (1, 2, 3, 4)
MODELS = ("lsfg-3.1", "lsfg-4.0")
FLOW_MIN, FLOW_MAX = 0.25, 1.0
DEFAULTS = {"multiplier": 2, "flow_scale": 0.8, "performance_mode": True, "model": "lsfg-3.1"}

SCRIPT = """#!/bin/sh
# Clavithor : génération d'images, jeu par jeu. Sans profil, ce relais ne fait que lancer le jeu.
dir="$HOME/.config/thor-input/lsfg"
app="$STEAM_COMPAT_APP_ID"
case "$app" in ''|0|*[!0-9]*) app="$SteamAppId" ;; esac
case "$app" in ''|0|*[!0-9]*) app="$SteamGameId" ;; esac
case "$app" in
  ''|0|*[!0-9]*) ;;
  *)
    if [ -r "$dir/games/$app.env" ]; then
      . "$dir/games/$app.env"
      : > "$dir/launches/$app" 2>/dev/null
      : > "$LSFGVK_LOG_FILE" 2>/dev/null
    fi
    ;;
esac
exec "$@"
"""


class FramegenError(Exception):
    """Le message est montré tel quel à l'écran (et traduit par i18n)."""


def _write_text(path: str, content: str, mode: int = 0o644) -> None:
    """Remplace le fichier d'un coup : le moteur relit la configuration dès qu'elle change."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".clavithor.", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.chmod(temp, mode)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def _read(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def _download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "Clavithor"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read(MAX_BYTES + 1)


def _locked(method):
    def held(self, *args):
        with self._lock:
            return method(self, *args)
    return held


class Framegen:
    def __init__(self, home: str | None = None, run=subprocess.run, fetch=_download, sha256: str = SHA256) -> None:
        self.home = home or os.path.expanduser("~")
        self.run, self.fetch, self.sha256 = run, fetch, sha256
        self.engine = os.path.join(self.home, ".local/share/clavithor-lsfg")
        self.lib = os.path.join(self.engine, LIB)
        self.cli = os.path.join(self.engine, CLI)
        self.version_file = os.path.join(self.engine, "version")
        self.manifest = os.path.join(self.home, ".local/share/vulkan/implicit_layer.d", MANIFEST)
        self.folder = os.path.join(self.home, ".config/thor-input/lsfg")
        self.config = os.path.join(self.folder, "conf.toml")
        self.wrapper = os.path.join(self.home, WRAPPER)
        self.decky_config = os.path.join(self.home, ".config/lsfg-vk/conf.toml")
        self._lock = threading.RLock()  # un seul à la fois lit puis réécrit les profils

    # -- moteur ---------------------------------------------------------------------------------------------
    def installed(self) -> bool:
        return (all(os.path.isfile(p) for p in (self.lib, self.cli, self.manifest))
                and (_read(self.version_file) or "").strip() == VERSION)

    def write_wrapper(self) -> None:
        """Toujours présent, même sans moteur : Armada l'attend devant chaque jeu."""
        for folder in ("games", "launches", "logs"):
            os.makedirs(os.path.join(self.folder, folder), exist_ok=True)
        if _read(self.wrapper) != SCRIPT or not os.access(self.wrapper, os.X_OK):
            _write_text(self.wrapper, SCRIPT, 0o755)

    def install(self) -> None:
        try:
            data = self.fetch(URL)
        except (OSError, http.client.HTTPException) as exc:
            raise FramegenError("Téléchargement impossible : vérifie la connexion.") from exc
        if len(data) > MAX_BYTES or hashlib.sha256(data).hexdigest() != self.sha256:
            raise FramegenError("Le fichier téléchargé n'est pas celui attendu : rien n'a été installé.")
        try:
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:xz") as archive:
                members = {m.name.removeprefix("./"): m for m in archive.getmembers() if m.isfile()}
                for name, target, mode in ((LIB, self.lib, 0o644), (CLI, self.cli, 0o755)):
                    content = archive.extractfile(members[name]).read()
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with open(target + ".new", "wb") as f:
                        f.write(content)
                    os.chmod(target + ".new", mode)
                    os.replace(target + ".new", target)
            layer = {"name": LAYER, "type": "GLOBAL", "library_path": self.lib, "api_version": "1.4.350",
                     "implementation_version": "2", "description": "lsfg-vk (Clavithor)",
                     "enable_environment": {"CLAVITHOR_LSFG": "1"},
                     "disable_environment": {"DISABLE_CLAVITHOR_LSFG": "1"}}
            _write_text(self.manifest, json.dumps({"file_format_version": "1.1.0", "layer": layer}, indent=2) + "\n")
            _write_text(self.version_file, VERSION + "\n")
            self.write_wrapper()
            profiles = self._profiles() or self._imported()
            if not self._save(profiles):
                raise FramegenError("Le moteur a refusé la configuration.")
        except (OSError, KeyError, tarfile.TarError, AttributeError) as exc:
            raise FramegenError("Installation du moteur impossible.") from exc

    def remove(self) -> None:
        """Retire le moteur et désactive les jeux ; les réglages restent pour une réinstallation."""
        for path in [self.manifest, *glob.glob(os.path.join(glob.escape(self.folder), "games", "*.env"))]:
            try:
                os.unlink(path)
            except FileNotFoundError:
                pass
        shutil.rmtree(self.engine, ignore_errors=True)

    # -- Lossless Scaling -----------------------------------------------------------------------------------
    def lossless(self) -> dict:
        """{state, dll} : « missing » (pas installé), « branch » (mauvaise version dans Steam) ou « ok »."""
        steam = os.path.join(self.home, ".local/share/Steam")
        folders = [steam] + re.findall(r'"path"\s+"([^"]+)"',
                                       _read(os.path.join(steam, "steamapps/libraryfolders.vdf")) or "")
        state = "missing"
        for folder in folders:
            game = os.path.join(folder, "steamapps/common/Lossless Scaling")
            if not os.path.isdir(game):
                continue
            state = "branch"
            dll = os.path.join(game, "lsfg-vk.dll")
            if os.path.isfile(dll):
                return {"state": "ok", "dll": dll}
        return {"state": state, "dll": None}

    # -- profils --------------------------------------------------------------------------------------------
    def _profiles(self, path: str | None = None) -> dict:
        """{appid: {name, multiplier, flow_scale, performance_mode, model}}."""
        try:
            data = tomllib.loads(_read(path or self.config) or "")
        except ValueError:
            return {}
        found = {}
        for profile in data.get("profile", []):
            active = profile.get("active_in", [])
            for appid in [active] if isinstance(active, str) else active:
                if not str(appid).isdigit():
                    continue
                try:
                    found[str(appid)] = self._clean(profile.get("name") or str(appid), profile)
                except (TypeError, ValueError):
                    continue
        return found

    @staticmethod
    def _clean(name: str, profile: dict) -> dict:
        model = profile.get("model")
        return {"name": str(name),
                "multiplier": min(4, max(1, int(profile.get("multiplier", DEFAULTS["multiplier"])))),
                "flow_scale": round(min(FLOW_MAX, max(FLOW_MIN, float(profile.get("flow_scale",
                                                                                 DEFAULTS["flow_scale"])))), 2),
                "performance_mode": bool(profile.get("performance_mode", DEFAULTS["performance_mode"])),
                "model": model if model in MODELS else DEFAULTS["model"]}

    def _imported(self) -> dict:
        """Les profils déjà faits avec Decky LSFG-VK, repris à la première installation."""
        return self._profiles(self.decky_config)

    def render(self, profiles: dict) -> str:
        lines = ["version = 2", "", "[global]", "allow_fp16 = true"]
        dll = self.lossless()["dll"]
        if dll:
            lines.append(f"dll = {json.dumps(dll, ensure_ascii=False)}")
        if not profiles:  # le moteur exige au moins un profil
            lines += ["", "[[profile]]", 'name = "Clavithor"', "multiplier = 1"]
        names = set()
        for appid, profile in sorted(profiles.items()):
            name = profile["name"]
            if name in names:
                name = f"{name} ({appid})"
            names.add(name)
            lines += ["", "[[profile]]", f"name = {json.dumps(name, ensure_ascii=False)}", f'active_in = [ "{appid}" ]',
                      'pacing_mode = "vsync"', f'model = "{profile["model"]}"',
                      f"multiplier = {profile['multiplier']}", f"flow_scale = {profile['flow_scale']}",
                      f"performance_mode = {str(profile['performance_mode']).lower()}",
                      "override_present_mode = true", "preserve_swapchain_image_count = false"]
        return "\n".join(lines) + "\n"

    def _game_env(self, appid: str) -> str:
        values = {"CLAVITHOR_LSFG": "1", "DISABLE_LSFGVK": "1",  # un autre lsfg-vk ne doit pas doubler les images
                  "LSFGVK_CONFIG": self.config, "LSFGVK_LOG_FILE": os.path.join(self.folder, "logs", f"{appid}.log"),
                  "LSFGVK_LOG_LEVEL": "info", "SteamAppId": appid,
                  "ENABLE_GAMESCOPE_WSI": "0", "DXVK_HDR": "0"}  # les mêmes précautions que Decky LSFG-VK
        return "".join(f"export {key}={shlex.quote(value)}\n" for key, value in values.items())

    def _save(self, profiles: dict) -> bool:
        content = self.render(profiles)
        os.makedirs(self.folder, exist_ok=True)
        fd, temp = tempfile.mkstemp(prefix=".conf.", suffix=".toml", dir=self.folder)
        os.close(fd)
        try:
            _write_text(temp, content)
            if os.access(self.cli, os.X_OK):
                try:
                    if self.run([self.cli, "validate", "--config", temp], capture_output=True, timeout=10).returncode:
                        return False
                except (OSError, subprocess.SubprocessError):
                    return False
            os.replace(temp, self.config)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)
        folder = os.path.join(self.folder, "games")
        for appid in profiles:
            path, wanted = os.path.join(folder, f"{appid}.env"), self._game_env(appid)
            if _read(path) != wanted:  # sa date dit depuis quand le jeu doit être relancé
                _write_text(path, wanted)
        for path in glob.glob(os.path.join(glob.escape(folder), "*.env")):
            if os.path.basename(path)[:-4] not in profiles:
                os.unlink(path)
        return True

    def all(self) -> dict:
        """{appid: multiplicateur}."""
        return {appid: p["multiplier"] for appid, p in self._profiles().items()}

    def profile(self, appid: str) -> dict | None:
        return self._profiles().get(str(appid))

    @_locked
    def create(self, appid: str, name: str) -> bool:
        if not self.installed() or not str(appid).isdigit():
            return False
        profiles = self._profiles()
        profiles.setdefault(str(appid), dict(DEFAULTS, name=name))
        return self._save(profiles)

    @_locked
    def set(self, appid: str, key: str, value) -> bool:
        profiles = self._profiles()
        profile = profiles.get(str(appid))
        allowed = {"multiplier": value in MULTIPLIERS, "model": value in MODELS, "performance_mode": True,
                   "flow_scale": isinstance(value, (int, float))}
        if profile is None or not allowed.get(key):
            return False
        profiles[str(appid)] = self._clean(profile["name"], dict(profile, **{key: value}))
        return self._save(profiles)

    @_locked
    def delete(self, appid: str) -> bool:
        profiles = self._profiles()
        return profiles.pop(str(appid), None) is not None and self._save(profiles)

    @_locked
    def refresh_dll(self) -> None:
        """Lossless Scaling a pu être installé, déplacé ou changé de version depuis."""
        if self.installed() and self.render(self._profiles()) != _read(self.config):
            self._save(self._profiles())

    # -- diagnostic -----------------------------------------------------------------------------------------
    def launched(self, appid: str) -> bool:
        """Vrai si le jeu est parti par le relais depuis que son profil existe."""
        try:
            return (os.path.getmtime(os.path.join(self.folder, "launches", str(appid)))
                    >= os.path.getmtime(os.path.join(self.folder, "games", f"{appid}.env")))
        except OSError:
            return False

    def log_line(self, appid: str) -> str:
        """La dernière ligne utile du journal du moteur pour ce jeu."""
        content = _read(os.path.join(self.folder, "logs", f"{appid}.log")) or ""
        lines = [re.sub(r"\x1b\[[0-9;]*m", "", line).strip() for line in content.splitlines() if line.strip()]
        lines = [re.sub(r"^\(lsfg-vk\) (\[INFO\]: )?", "", line) for line in lines]
        errors = [line for line in lines if re.search(r"error|fail|unable|invalid", line, re.IGNORECASE)]
        chosen = [line for line in lines if line.startswith("Using profile")]
        return (errors or chosen or lines or [""])[-1]

    def loaded(self, proc: str = "/proc") -> bool:
        """Vrai si un programme en cours a notre couche en mémoire."""
        wanted = f"clavithor-lsfg/{LIB}".encode()
        for path in glob.glob(os.path.join(glob.escape(proc), "[0-9]*", "maps")):
            try:
                with open(path, "rb") as f:
                    if wanted in f.read():
                        return True
            except OSError:
                continue
        return False
