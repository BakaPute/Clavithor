"""Disclaimer: This project was developed with AI assistance, hand-edited, audited, and extensively tested on physical hardware.

OmniThor Decky Plugin Backend with diagnostic logging, telemetry & quick controls.
"""
from __future__ import annotations

import asyncio
import errno
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

# Ensure plugin directory is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from debug_codes import DebugCode, DebugLogger, run_self_diagnostics

PLUGIN_DIR = Path(__file__).resolve().parent
FOLDER, OLD_FOLDER = "omnithor", "thor-input"  # le dossier du module, et celui des versions 1.1.0 et antérieures
# The user whose session the driver runs in. OMNITHOR_HOME exists so tests can point the installer at a temp directory.
HOME = Path(os.environ.get("OMNITHOR_HOME", "/var/home/armada"))
SOCKET_PATH = "/run/user/1000/omnithor.sock"
CONFIG_PATH = HOME / ".config/omnithor/config.json"
APP_DIR = HOME / ".local/share/omnithor"
APP_PATH = str(APP_DIR / "bin/thor_app.py")

# Release zip only (the Armada Store unpacks the plugin folder and nothing else): driver files shipped inside the plugin
# under driver/. With deploy.sh there is no driver/ folder and the installer does nothing.
DRIVER_SRC = PLUGIN_DIR / "driver"


def _send_ipc(request: dict) -> dict:
    if not os.path.exists(SOCKET_PATH):
        return {"ok": False, "code": int(DebugCode.ERR_SOCKET_CONNECT), "error": "socket not found"}
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(2.0)
            s.connect(SOCKET_PATH)
            s.sendall(json.dumps(request).encode("utf-8"))
            chunks, total = [], 0
            while True:  # the driver closes the connection after replying, and a status reply is several KB
                chunk = s.recv(65536)
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > 1024 * 1024:
                    raise ValueError("reply too large")
            data = b"".join(chunks)
            if not data:
                return {"ok": False, "code": int(DebugCode.ERR_SOCKET_PROTOCOL), "error": "empty response"}
            return json.loads(data.decode("utf-8"))
    except Exception as err:
        return {"ok": False, "code": int(DebugCode.ERR_SOCKET_TIMEOUT), "error": str(err)}


def _driver_files() -> list[tuple[Path, Path, int]]:
    """(source, destination, mode) for every driver file the plugin ships. Empty when there is no driver/ folder."""
    if not DRIVER_SRC.is_dir():
        return []
    files: list[tuple[Path, Path, int]] = []
    for src in sorted((DRIVER_SRC / "bin").glob("*.py")):
        mode = 0o755 if src.name in ("thor_app.py", "omnithor_manager.py") else 0o644
        files.append((src, APP_DIR / "bin" / src.name, mode))
    files.append((PLUGIN_DIR / "debug_codes.py", APP_DIR / "debug_codes.py", 0o644))
    files.append((DRIVER_SRC / "systemd/omnithor.service", HOME / ".config/systemd/user/omnithor.service", 0o644))
    for name in ("omnithor.desktop", "omnithor-stop.desktop"):
        files.append((DRIVER_SRC / "share" / name, HOME / ".local/share/applications" / name, 0o755))
    files.append((DRIVER_SRC / "share/omnithor.svg", HOME / ".local/share/icons/hicolor/scalable/apps/omnithor.svg", 0o644))
    return [f for f in files if f[0].is_file()]


def _old_plugin() -> str:
    """Ce qu'il y a dans l'ancien dossier : "ours", "other" (le module d'origine, installé par ailleurs) ou ""."""
    try:
        name = json.loads((PLUGIN_DIR.parent / OLD_FOLDER / "plugin.json").read_text(encoding="utf-8")).get("name")
    except (OSError, ValueError, AttributeError):
        return ""
    return "ours" if name in ("OmniThor", "Clavithor") else "other"


def _settle_folder() -> bool:
    """La mise à jour depuis la 1.1.0 écrit dans l'ancien dossier du module : il prend son nom actuel, et Decky repart.
    Vrai s'il faut s'arrêter là, parce que Decky va redémarrer."""
    old, new = PLUGIN_DIR.parent / OLD_FOLDER, PLUGIN_DIR.parent / FOLDER
    if PLUGIN_DIR == old:
        if (new / "plugin.json").is_file():
            return True  # l'autre est chargé aussi : il efface celui-ci
        try:
            shutil.rmtree(new, ignore_errors=True)
            os.rename(old, new)
        except OSError:
            return False  # tout marche aussi depuis l'ancien dossier
        try:
            _restart_decky(1)
            return True
        except (OSError, subprocess.SubprocessError):
            os.rename(new, old)
            return False
    if PLUGIN_DIR == new and _old_plugin() == "ours":
        shutil.rmtree(old, ignore_errors=True)
        try:
            _restart_decky(1)
            return True
        except (OSError, subprocess.SubprocessError):
            return False
    return False


def _legacy():
    """Le module qui reprend les fichiers des anciennes versions ; livré avec les fichiers de l'écran du bas."""
    path = DRIVER_SRC / "bin/legacy.py"
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("omnithor_legacy", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _user_folder(folder: Path, owner, links: bool = True) -> int:
    """Ouvre un dossier de l'utilisateur, créé à son nom s'il manque. Refuse celui qu'un lien ferait tomber chez l'administrateur,
    même rangé dans le dossier de l'utilisateur : les modules de Decky y sont. links=False : refuse tout lien."""
    linked = False

    def his(fd: int) -> bool:
        return not linked or os.fstat(fd).st_uid == owner.st_uid

    fd = os.open(HOME, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for name in folder.relative_to(HOME).parts:
            try:
                try:
                    inner = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                except OSError as err:
                    if not links or err.errno not in (errno.ELOOP, errno.ENOTDIR):
                        raise
                    linked = True
                    inner = os.open(name, os.O_RDONLY | os.O_DIRECTORY, dir_fd=fd)
            except FileNotFoundError:
                if not his(fd):
                    raise PermissionError(f"{folder} : un lien mène hors des dossiers de l'utilisateur") from None
                os.mkdir(name, 0o755, dir_fd=fd)
                inner = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                os.fchown(inner, owner.st_uid, owner.st_gid)
            os.close(fd)
            fd = inner
        if not his(fd):
            raise PermissionError(f"{folder} : un lien mène hors des dossiers de l'utilisateur")
        return fd
    except BaseException:
        os.close(fd)
        raise


def _write_for(dst: Path, data: bytes, mode: int, owner) -> None:
    """Écrit un fichier de l'utilisateur en administrateur : dans le dossier ouvert, sous un nom imprévisible."""
    folder = _user_folder(dst.parent, owner)
    try:
        tmp = f".{dst.name}.{os.urandom(6).hex()}.tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=folder)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fchmod(f.fileno(), mode)
                os.fchown(f.fileno(), owner.st_uid, owner.st_gid)
            os.replace(tmp, dst.name, src_dir_fd=folder, dst_dir_fd=folder)
        except BaseException:
            os.unlink(tmp, dir_fd=folder)
            raise
    finally:
        os.close(folder)


def _sync_driver() -> dict:
    """Copy the shipped driver files into the user's home when they are missing or differ. Returns what changed."""
    changed = {"bin": False, "unit": False, "any": False, "errors": []}
    try:
        st = HOME.stat()
    except OSError:
        return changed
    for src, dst, mode in _driver_files():
        try:
            data = src.read_bytes()
            if dst.is_file() and dst.read_bytes() == data:
                continue
            _write_for(dst, data, mode, st)
            changed["any"] = True
            changed["bin" if APP_DIR in dst.parents else "unit" if dst.suffix == ".service" else "any"] = True
        except Exception as exc:  # one bad file must not stop the plugin from loading
            changed["errors"].append(f"{dst}: {exc}")
    return changed


WAKE_UNIT = """[Service]
ExecStartPost=-/bin/sh -c 'sleep 5; armada-run-bottom -- gamescopectl drm_sleep_internal_screen 0'
"""
DESKTOP_START = """[Desktop Entry]
Type=Application
Name=OmniThor (bureau)
Exec=/usr/bin/python3 {home}/.local/share/omnithor/bin/desktop_start.py
OnlyShowIn=KDE;
"""
ETC = Path("/etc")
BOTTOM_BRIGHTNESS = ETC / "armada/bottom-screen-brightness"


ADMIN = 0


def _own_settings(settings: Path, owner) -> None:
    """Rend à l'utilisateur ce qui appartient à l'administrateur dans son dossier de réglages, sans jamais suivre un lien."""
    try:
        folder = _user_folder(settings, owner, links=False)
    except OSError:  # un lien en chemin : ce qu'il y a au bout n'est peut-être pas à lui
        return
    try:
        for name in (".", *os.listdir(folder)):
            if os.stat(name, dir_fd=folder, follow_symlinks=False).st_uid == ADMIN != owner.st_uid:
                os.chown(name, owner.st_uid, owner.st_gid, dir_fd=folder, follow_symlinks=False)
    finally:
        os.close(folder)


def _first_setup() -> dict:
    """Ce que la ligne de commande installait en plus du module : fait ici, une installation depuis Decky suffit.
    Un fichier déjà là n'est jamais remplacé."""
    done = {"unit": False, "errors": []}
    if not DRIVER_SRC.is_dir():
        return done
    try:
        owner = HOME.stat()
    except OSError:
        return done
    settings = CONFIG_PATH.parent
    try:  # créé ici par l'administrateur, ce dossier empêcherait l'écran du bas d'enregistrer ses réglages
        os.close(_user_folder(settings, owner))
        _own_settings(settings, owner)
    except OSError as err:
        done["errors"].append(f"{settings}: {err}")
    for path, text, unit in (
            (HOME / ".config/systemd/user/omnithor.service.d/reveil.conf", WAKE_UNIT, True),
            (HOME / ".config/autostart/omnithor-bureau.desktop", DESKTOP_START.format(home=HOME), False)):
        try:
            if path.exists() or path.is_symlink():
                continue
            _write_for(path, text.encode(), 0o644, owner)
            done["unit"] = done["unit"] or unit
        except OSError as err:
            done["errors"].append(f"{path}: {err}")
    try:  # la luminosité du bas se règle depuis l'écran du bas, sans droits administrateur
        if BOTTOM_BRIGHTNESS.is_file() and not BOTTOM_BRIGHTNESS.is_symlink() and BOTTOM_BRIGHTNESS.stat().st_uid != owner.st_uid:
            os.chown(BOTTOM_BRIGHTNESS, owner.st_uid, -1, follow_symlinks=False)
    except OSError as err:
        done["errors"].append(f"{BOTTOM_BRIGHTNESS}: {err}")
    return done


# Rend à Armada ses courbes de ventilateur et ses limites. Lancé en administrateur : jamais depuis un dossier de l'utilisateur.
GIVE_BACK = "import sys; sys.path.insert(0, sys.argv[1]); import tuning; tuning.give_back()"

# Decky désinstalle aussi le module juste avant de le réinstaller : on attend, et si le module est revenu, rien n'est retiré.
CLEANUP = r"""#!/bin/bash
home="$1"; plugins="$2"; user="$(stat -c %U "$home")"
[ -d "$plugins/omnithor" ] && exit 0
ctl() { systemctl --machine="$user@.host" --user "$@"; }
if [ -e /var/local/bin/gleipnir ] && [ ! -d "$plugins/gleipnir" ]; then
    systemctl disable --now gleipnir.service gleipnir-sleep.service
    /var/local/bin/gleipnir --restore
    rm -f /var/local/bin/gleipnir /etc/systemd/system/gleipnir.service /etc/systemd/system/gleipnir-sleep.service
    rm -rf /var/lib/gleipnir
    systemctl daemon-reload
fi
ctl disable --now omnithor.service
rm -rf "$home/.local/share/omnithor" "$home/.local/share/omnithor-gst" "$home/.local/share/omnithor-lsfg" \
       "$home/.config/systemd/user/omnithor.service.d" "$home/.config/omnithor/kvm"
rm -f "$home/.config/systemd/user/omnithor.service" "$home/.config/autostart/omnithor-bureau.desktop" \
      "$home/.config/environment.d/90-clavier-fr.conf" "$home/.config/environment.d/50-omnithor-cursor.conf" "$home/.omnithor-lsfg" "$home/.clavithor-lsfg" \
      "$home/.local/share/vulkan/implicit_layer.d/VkLayer_OMNITHOR_frame_generation.json" \
      "$home/.config/omnithor/lsfg/games/"*.env \
      "$home/.local/share/applications/omnithor.desktop" "$home/.local/share/applications/omnithor-stop.desktop" \
      "$home/.local/share/icons/hicolor/scalable/apps/omnithor.svg"
[ -f "$(dirname "$0")/tuning.py" ] && /usr/bin/python3 -I -B -c "GIVE_BACK" "$(dirname "$0")"
for file in /etc/armada/bottom-screen-brightness /etc/armada/bottom-screen-brightness-sync; do [ -e "$file" ] && chown root "$file"; done
ctl daemon-reload
ctl enable --now armada-bottom-screen.service
""".replace("GIVE_BACK", GIVE_BACK)


def _is_running() -> bool:
    res = _send_ipc({"action": "get_status"})
    return bool(res.get("ok"))


def _default_config() -> dict:
    return {
        "mode": "trackpad",
        "sensitivity": 1.5,
        "glide": True,
        "friction": 5,
        "scroll_speed": 3,
        "tap_to_click": True,
        "long_press_right_click": False,
        "long_press_delay_ms": 450,
        "two_finger_right_click": True,
        "three_finger_middle_click": False,
        "three_finger_swipe_enabled": False,
        "mirror_dim": False,
        "mirror_dim_floor_percent": 3,
        "keyboard_repeat_delay_ms": 350,
        "keyboard_repeat_interval_ms": 60,
        "keyboard_caps_window_ms": 350,
        "gleipnir_ribbon": False,
        "ps_mode_auto": True,
        "ps_touch_rotation": 0,
        "haptics": True,
    }



def _read_config() -> dict:
    cfg = _default_config()
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, encoding="utf-8") as f:
                cfg.update(json.load(f))
        except Exception:
            pass
    return cfg


# Copy of bin/atomic_json.py (only main.py is installed here). It runs as root, so it keeps the config file's owner and mode.
def _write_json_atomic(path, data, indent: int = 2) -> None:
    path = os.fspath(path)
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    payload = json.dumps(data, indent=indent)  # serialise first: a failure here leaves the file alone
    try:
        ref = os.stat(path)
    except OSError:
        ref = os.stat(folder)  # a new file takes the folder's owner
        ref_mode = None
    else:
        ref_mode = ref.st_mode & 0o7777
    fd, tmp = tempfile.mkstemp(prefix=os.path.basename(path) + ".", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, ref_mode if ref_mode is not None else 0o644)
        chown = getattr(os, "chown", None)
        if chown is not None:
            try:
                chown(tmp, ref.st_uid, ref.st_gid)
            except OSError:
                pass  # not allowed to (not root) or not needed: the owner is already the caller
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _save_config(data: dict) -> None:
    try:
        folder = _user_folder(CONFIG_PATH.parent, HOME.stat())
        try:
            _write_json_atomic(f"/proc/self/fd/{folder}/{CONFIG_PATH.name}", data)
        finally:
            os.close(folder)
    except Exception:
        pass


# --- mise à jour depuis GitHub ---
REPO = os.environ.get("OMNITHOR_REPO", "BakaPute/OmniThor")
VERSION_FILE = PLUGIN_DIR / "VERSION"


def _system_env(**more: str) -> dict:
    """Decky embarque ses propres bibliothèques, qui casseraient les outils du système."""
    return {**{k: v for k, v in os.environ.items() if not k.startswith(("LD_", "PYTHON", "_MEI"))}, **more}


def _run(cmd: list[str], timeout: int = 120) -> str:
    return subprocess.run(cmd, env=_system_env(), capture_output=True, text=True, timeout=timeout, check=True).stdout


def _call(cmd: list[str]) -> int:
    env = _system_env()
    try:
        return subprocess.run(cmd, env=env, capture_output=True, timeout=20).returncode
    except subprocess.SubprocessError:
        return 1


def _current_version() -> str:
    try:
        return VERSION_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _latest_version() -> str:
    sha = _run(["curl", "-fsSL", "-H", "Accept: application/vnd.github.sha",
                f"https://api.github.com/repos/{REPO}/commits/main"], 30).strip()
    if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("réponse de GitHub inattendue")
    return sha


def _update_status(latest: str, **extra) -> dict:
    current = _current_version()
    return {"current": current[:7] or "inconnue", "latest": latest[:7], "available": latest != current, **extra}


def _replace_plugin(new: Path) -> None:
    """Tout ou rien : la version est d'abord copiée en entier sur le même disque, puis les deux dossiers sont échangés.
    Hors du dossier des modules : Decky y chargerait la copie comme un module de plus."""
    parking = Path(tempfile.mkdtemp(prefix=".omnithor-", dir=PLUGIN_DIR.parent.parent))
    try:
        shutil.copytree(new, parking / "new")
        os.chmod(parking / "new", PLUGIN_DIR.stat().st_mode & 0o7777)
        os.sync()
        os.rename(PLUGIN_DIR, parking / "old")
        try:
            os.rename(parking / "new", PLUGIN_DIR)
        except OSError:
            os.rename(parking / "old", PLUGIN_DIR)
            raise
    finally:
        shutil.rmtree(parking, ignore_errors=True)


def _install_version(sha: str) -> None:
    """Télécharge cette version, la construit, la vérifie, puis remplace le module."""
    if not os.access(PLUGIN_DIR, os.W_OK):
        raise PermissionError("droits insuffisants : relance une fois la commande d'installation")
    with tempfile.TemporaryDirectory() as tmp:
        archive, source, out = Path(tmp, "src.tar.gz"), Path(tmp, "src"), Path(tmp, "out")
        _run(["curl", "-fsSL", f"https://codeload.github.com/{REPO}/tar.gz/{sha}", "-o", str(archive)])
        source.mkdir()
        _run(["tar", "-xzf", str(archive), "-C", str(source), "--strip-components=1"])
        package = Path(tmp, "OmniThor.zip")
        _run(["/usr/bin/python3", "-B", str(source / "scripts/build-zip.py"), str(package)])
        _run(["/usr/bin/python3", "-I", "-m", "zipfile", "-e", str(package), str(out)])
        new = out / FOLDER
        compile((new / "main.py").read_bytes(), "main.py", "exec")  # une version illisible n'est pas installée
        json.loads((new / "plugin.json").read_text(encoding="utf-8"))
        (new / "VERSION").write_text(sha + "\n", encoding="utf-8")
        _replace_plugin(new)


def _start_root_service() -> subprocess.Popen | None:
    """La partie administrateur (ventilateur, profils, limite de charge), avec le Python du système."""
    folder = DRIVER_SRC / "bin" if DRIVER_SRC.is_dir() else PLUGIN_DIR / "bin"
    script = folder / "root_service.py"
    if not script.is_file():
        return None
    env = _system_env()
    return subprocess.Popen(["/usr/bin/python3", "-I", "-B", str(script), str(HOME), str(PLUGIN_DIR)], env=env)


def _restart_decky(seconds: int = 3) -> None:
    # différé et détaché : le redémarrage ne doit pas tuer la réponse
    _run(["systemd-run", f"--on-active={seconds}", "--timer-property=AccuracySec=100ms", "systemctl", "restart", "plugin_loader.service"], 15)


class Plugin:
    def __init__(self) -> None:
        self.logger = DebugLogger("plugin")
        self._service = None
        self._watch = None
        self._menu_turn = 0
        self._menus: socket.socket | None = None  # demandes de menus venues de l'écran du bas
        self._light: socket.socket | None = None  # et de luminosité
        self._light_wait: asyncio.Future | None = None
        self._restorers = {}  # gardés ici : au moment du retrait, le dossier du module peut déjà avoir disparu
        for name in ("tuning.py", "atomic_json.py"):
            try:
                self._restorers[name] = (DRIVER_SRC / "bin" / name).read_bytes()
            except OSError:
                pass

    async def _unload(self) -> None:
        if self._service:
            self._service.terminate()
            self._service = None
        if self._light_wait:
            self._light_wait.cancel()
        for box, name in ((self._menus, "omnithor-menu.sock"), (self._light, "omnithor-light.sock")):
            if box:
                box.close()
                try:  # sans panneau pour l'écouter, l'écran du bas doit prendre un autre chemin
                    os.unlink(Path(SOCKET_PATH).with_name(name))
                except OSError:
                    pass
        self._menus = self._light = None

    async def _uninstall(self) -> None:
        """Module retiré depuis Decky : l'écran du bas est rendu à Armada une demi-minute plus tard. Les réglages restent."""
        try:
            script = Path(tempfile.mkdtemp(prefix="omnithor-")) / "cleanup.sh"
            script.write_text(CLEANUP, encoding="utf-8")
            for name, data in self._restorers.items():
                script.with_name(name).write_bytes(data)
            _run(["systemd-run", "--on-active=30", "/bin/bash", str(script), str(HOME), str(PLUGIN_DIR.parent)], 4)
        except (OSError, subprocess.SubprocessError) as err:
            self.logger.log(DebugCode.ERR_SERVICE_STOP, f"uninstall: {err}")

    async def _watch_removal(self, pause: float = 10.0) -> None:
        """L'Armada Store efface le dossier du module sans le dire à Decky : on le remarque, et on se retire comme depuis Decky."""
        missing = 0
        while missing < 3:  # une mise à jour ne laisse le dossier absent qu'un instant
            await asyncio.sleep(pause)
            missing = 0 if (PLUGIN_DIR / "plugin.json").exists() else missing + 1
            if not missing and self._service and self._service.poll() is not None:
                self.logger.log(DebugCode.ERR_SERVICE_START, f"root service ended ({self._service.poll()}), started again")
                try:
                    self._service = _start_root_service()
                except OSError as err:
                    self.logger.log(DebugCode.ERR_SERVICE_START, f"root service: {err}")
        await self._uninstall()
        await self._unload()

    async def _main(self) -> None:
        """Called automatically by Decky Loader on startup."""
        self.logger.log(DebugCode.DAEMON_STARTING, "Decky initialized OmniThor plugin")
        legacy = _legacy()
        if legacy:
            legacy.defuse()
        if _settle_folder():
            self.logger.log(DebugCode.DAEMON_STARTING, "Old plugin folder settled, Decky restarts")
            return
        if legacy and _old_plugin() != "other":  # ses fichiers à lui portent les mêmes noms : ne pas les prendre
            for err in legacy.migrate(HOME, Path(SOCKET_PATH).parent, self._user_systemctl, etc=ETC, run=_call):
                self.logger.log(DebugCode.ERR_SERVICE_START, f"old files: {err}")
        changed = _sync_driver()
        for err in changed["errors"]:
            self.logger.log(DebugCode.ERR_SERVICE_START, f"driver install: {err}")
        setup = _first_setup()
        for err in setup["errors"]:
            self.logger.log(DebugCode.ERR_SERVICE_START, f"first setup: {err}")
        if changed["any"]:
            self.logger.log(DebugCode.DAEMON_STARTING, "Installed or updated the shipped driver files in the user's home")
        if changed["unit"] or setup["unit"]:
            self._run_systemctl("daemon-reload", None)
        try:
            self._service = _start_root_service()
        except OSError as err:
            self.logger.log(DebugCode.ERR_SERVICE_START, f"root service: {err}")
        self._watch = asyncio.get_running_loop().create_task(self._watch_removal())
        cfg = _read_config()
        if cfg.get("enabled", True):
            if not _is_running():  # arrêté, ou trop occupé pour répondre : il aurait alors gardé les anciens fichiers
                self._start_service("restart" if changed["bin"] or changed["unit"] else "start")
            elif changed["bin"] or changed["unit"]:
                self._run_systemctl("restart")
        else:
            if _is_running():
                self._stop_service()

    def _user_systemctl(self, *args: str) -> None:
        """Attend la fin, contrairement à _run_systemctl : l'ancien service doit être arrêté avant de déplacer ses fichiers."""
        env = _system_env(XDG_RUNTIME_DIR="/run/user/1000", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus")
        for where in ("--machine=armada@.host", None):
            try:
                if subprocess.run(["systemctl", *([where] if where else []), "--user", *args], env=env,
                                  capture_output=True, timeout=25).returncode == 0:
                    return
            except (OSError, subprocess.SubprocessError):
                pass

    def _run_systemctl(self, action: str, unit: str | None = "omnithor.service") -> bool:
        env = _system_env(XDG_RUNTIME_DIR="/run/user/1000", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus")

        # un démarrage dure 5 s (réveil de l'écran) : ne pas retenir Decky pendant ce temps
        wait = ["--no-block"] if action in ("start", "restart") else []
        tail = [action, *wait] + ([unit] if unit else [])
        cmds = [
            ["systemctl", "--machine=armada@.host", "--user", *tail],
            ["systemctl", "--user", *tail],
        ]
        success = False
        for cmd in cmds:
            try:
                res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=5.0)
                if res.returncode == 0:
                    success = True
                    break
            except Exception:
                pass
        if not success:
            self.logger.log(
                DebugCode.ERR_SERVICE_STOP if "stop" in action else DebugCode.ERR_SERVICE_START,
                f"systemctl {action} {unit} failed",
            )
        return success

    def _start_service(self, how: str = "start") -> None:
        self._run_systemctl("disable", "armada-bottom-screen.service")
        self._run_systemctl("enable", "omnithor.service")
        self._run_systemctl(how, "omnithor.service")

    def _stop_service(self) -> None:
        self._run_systemctl("stop", "omnithor.service")
        self._run_systemctl("disable", "omnithor.service")
        self._run_systemctl("enable", "armada-bottom-screen.service")
        self._run_systemctl("start", "armada-bottom-screen.service")

    async def get_status(self) -> dict:
        def _get():
            running = _is_running()
            cfg = _read_config()
            if running:
                res = _send_ipc({"action": "get_status"})
                debug_info = _send_ipc({"action": "get_debug"})
                cfg.update(res)
                return {
                    "enabled": True,
                    "code": int(DebugCode.OK),
                    "mode": cfg.get("mode", "trackpad"),
                    "sensitivity": cfg.get("sensitivity", 1.5),
                    "glide": cfg.get("glide", True),
                    "friction": cfg.get("friction", 5),
                    "scroll_speed": cfg.get("scroll_speed", 3),
                    "tap_to_click": cfg.get("tap_to_click", True),
                    "long_press_right_click": cfg.get("long_press_right_click", False),
                    "long_press_delay_ms": cfg.get("long_press_delay_ms", 450),
                    "two_finger_right_click": cfg.get("two_finger_right_click", True),
                    "three_finger_middle_click": cfg.get("three_finger_middle_click", False),
                    "three_finger_swipe_enabled": cfg.get("three_finger_swipe_enabled", False),
                    "mirror_dim": cfg.get("mirror_dim", False),
                    "mirror_dim_floor_percent": cfg.get("mirror_dim_floor_percent", 3),
                    "keyboard_repeat_delay_ms": cfg.get("keyboard_repeat_delay_ms", 350),
                    "keyboard_repeat_interval_ms": cfg.get("keyboard_repeat_interval_ms", 60),
                    "keyboard_caps_window_ms": cfg.get("keyboard_caps_window_ms", 350),
                    "gleipnir_ribbon": cfg.get("gleipnir_ribbon", False),
                    "gleipnir_available": res.get("gleipnir_available", False),
                    "ps_mode_auto": cfg.get("ps_mode_auto", True),
                    "ps_focused": res.get("ps_focused", False),
                    "haptics": cfg.get("haptics", True),
                    "haptics_available": res.get("haptics_available", False),
                    "bottom_dimmed": res.get("bottom_dimmed", False),
                    "pen_mode": res.get("pen_mode", "off"),
                    "cursor_stay_visible": res.get("cursor_stay_visible", False),
                    "cursor_stay_visible_active": res.get("cursor_stay_visible_active", False),
                    "telemetry": debug_info.get("telemetry", {}),
                    "touch_device": debug_info.get("touch_device", ""),
                    "state": debug_info.get("state", "IDLE"),
                    "hardware_stats": res.get("hardware_stats", {}),
                }
            return {
                "enabled": False,
                "code": int(DebugCode.DAEMON_STOPPED),
                **cfg,
                "telemetry": {},
                "touch_device": "",
                "state": "STOPPED",
                "hardware_stats": {},
            }

        return await asyncio.to_thread(_get)

    async def set_enabled(self, enabled: bool) -> dict:
        def _set():
            cfg = _read_config()
            cfg["enabled"] = enabled
            _save_config(cfg)

            if enabled:
                self.logger.log(DebugCode.DAEMON_STARTING, "Starting omnithor.service via systemd")
                self._start_service()
            else:
                self.logger.log(DebugCode.DAEMON_STOPPING, "Stopping omnithor.service via systemd")
                self._stop_service()
            return {"ok": True, "enabled": enabled}

        await asyncio.to_thread(_set)

        # Polling loop up to 3.0s waiting for socket state to synchronize
        for _ in range(30):
            await asyncio.sleep(0.1)
            running = await asyncio.to_thread(_is_running)
            if running == enabled:
                break

        return await self.get_status()


    async def set_mode(self, mode: str) -> dict:
        def _set():
            cfg = _read_config()
            cfg["mode"] = mode
            _save_config(cfg)
            if _is_running():
                _send_ipc({"action": "set_mode", "mode": mode})
            return {"ok": True, "mode": mode}

        return await asyncio.to_thread(_set)

    async def set_settings(self, settings: dict | None = None, **kwargs) -> dict:
        def _set():
            cfg = _read_config()
            merged = {}
            if settings and isinstance(settings, dict):
                merged.update(settings)
            merged.update(kwargs)
            cfg.update(merged)
            _save_config(cfg)
            self.logger.log(DebugCode.SETTINGS_UPDATED, f"updated={list(merged.keys())}")
            if _is_running():
                payload = {"action": "set_settings"}
                payload.update(merged)
                _send_ipc(payload)
            return {"ok": True, "settings": cfg}

        return await asyncio.to_thread(_set)

    async def set_volume(self, volume: int) -> dict:
        def _set():
            if _is_running():
                return _send_ipc({"action": "set_volume", "volume": int(volume)})
            return {"ok": False}

        return await asyncio.to_thread(_set)

    async def toggle_mute(self) -> dict:
        def _set():
            if _is_running():
                return _send_ipc({"action": "toggle_mute"})
            return {"ok": False}

        return await asyncio.to_thread(_set)

    async def set_brightness(self, target: str, percent: int) -> dict:
        def _set():
            if _is_running():
                action = "set_top_brightness" if target == "top" else "set_bottom_brightness"
                return _send_ipc({"action": action, "brightness": int(percent)})
            return {"ok": False}

        return await asyncio.to_thread(_set)

    async def set_pen_mode(self, mode: str) -> dict:
        """off, pen or pen_plus. Pen + also keeps Game Mode's pointer visible, which applies when Game Mode next starts."""
        def _set():
            if _is_running():
                return _send_ipc({"action": "set_pen_mode", "mode": mode})
            return {"ok": False}

        return await asyncio.to_thread(_set)

    async def get_dead_lsfg(self) -> dict:
        """Les jeux qui ont un profil LSFG, et les relais d'anciens outils LSFG qui ne sont plus sur la console."""
        def _get():
            games = [p.stem for p in (HOME / ".config/omnithor/lsfg/games").glob("*.env") if p.stem.isdigit()]
            dead = []
            for name in (".lsfg", "lsfg", ".local/bin/lsfg", ".local/bin/lsfg-vk-experimental"):
                if games and not os.path.lexists(HOME / name):
                    dead += [f"{base}/{name}" for base in ("~", "$HOME", "/home/armada", "/var/home/armada")]
            if games and os.path.lexists(HOME / ".clavithor-lsfg"):  # l'ancien relais, encore dans les options d'un jeu
                dead += [f"{base}/.clavithor-lsfg" for base in ("~", "$HOME", "/home/armada", "/var/home/armada")]
            return {"games": sorted(games), "dead": dead}

        return await asyncio.to_thread(_get)

    @staticmethod
    def _mailbox(box: socket.socket | None, name: str) -> socket.socket:
        """Où l'écran du bas dépose ses demandes. Recréée si son fichier a disparu."""
        path = str(Path(SOCKET_PATH).with_name(name))
        if box is not None and os.path.exists(path):
            return box
        if box:
            box.close()
        if os.path.lexists(path):
            os.unlink(path)
        box = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        box.setblocking(False)
        mask = os.umask(0o177)  # à l'utilisateur seul dès sa création
        try:
            box.bind(path)
        finally:
            os.umask(mask)
        owner = HOME.stat()
        os.chown(path, owner.st_uid, owner.st_gid, follow_symlinks=False)
        return box

    async def next_brightness(self) -> str:
        """Le panneau attend ici ce que l'écran du bas demande à Steam : un pourcentage pour l'écran du haut, "?" pour
        connaître celui de Steam, "" au bout d'un moment. Pendant un glissement, seul le dernier compte."""
        if self._light_wait:  # l'interface de Steam a pu redémarrer : seul le dernier à attendre reçoit la demande
            self._light_wait.cancel()
        box = self._light = self._mailbox(self._light, "omnithor-light.sock")
        wait = self._light_wait = asyncio.ensure_future(asyncio.get_running_loop().sock_recv(box, 64))
        done, _ = await asyncio.wait({wait}, timeout=20)
        if not done:
            wait.cancel()
        if not done or wait.cancelled() or wait.exception():
            return ""
        asked = wait.result()
        try:
            while True:
                later = box.recv(64)
                asked = asked if later == b"?" else later  # une question ne fait pas oublier un réglage
        except OSError:  # plus rien en attente
            pass
        asked = asked.decode("ascii", "replace")
        return asked if asked == "?" or asked.isdecimal() and 0 < int(asked) <= 100 else ""

    async def steam_brightness(self, percent: float) -> dict:
        """Ce que Steam affiche, à chaque changement."""
        return await asyncio.to_thread(_send_ipc, {"action": "steam_brightness", "brightness": float(percent)})

    async def next_menu(self) -> str:
        """Le panneau attend ici : "steam" ou "quick" quand l'écran du bas veut ouvrir un menu de Steam, "" au bout d'un moment."""
        self._menu_turn += 1  # l'interface de Steam a pu redémarrer : seul le dernier à attendre reçoit la demande
        turn = self._menu_turn
        self._menus = self._mailbox(self._menus, "omnithor-menu.sock")
        for _ in range(int(20 / 0.04)):
            if turn != self._menu_turn or self._menus is None:
                break
            try:
                asked = self._menus.recv(64).decode("ascii", "replace")
                return asked if asked in ("steam", "quick") else ""
            except BlockingIOError:
                await asyncio.sleep(0.04)
        return ""

    async def check_update(self) -> dict:
        def _check():
            try:
                return _update_status(_latest_version())
            except Exception as err:
                return {"error": f"GitHub injoignable : {err}"[:200]}

        return await asyncio.to_thread(_check)

    async def apply_update(self) -> dict:
        def _apply():
            try:
                sha = _latest_version()
                _install_version(sha)
                _restart_decky()
                return _update_status(sha, updated=True)
            except Exception as err:
                detail = getattr(err, "stderr", "") or str(err)
                self.logger.log(DebugCode.ERR_SERVICE_START, f"update: {detail}")
                return {"error": f"Mise à jour impossible : {detail}"[:200]}

        return await asyncio.to_thread(_apply)

    async def run_diagnostics(self) -> dict:
        return await asyncio.to_thread(run_self_diagnostics)
