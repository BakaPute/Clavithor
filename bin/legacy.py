"""Reprise des fichiers des versions 1.1.0 et antérieures, qui portaient les anciens noms du projet.

Tout ce qui connaît encore ces noms est ici, dans scripts/build-release.py et dans les listes de nettoyage de main.py
et d'uninstall.sh. À retirer dans quelques versions, quand plus aucune console n'aura ces fichiers.

Lancé par main.py en administrateur, avant l'installation des fichiers. Chaque étape regarde ce qui reste : une coupure
au milieu se rattrape au démarrage suivant, et sans ancien fichier rien n'est touché."""
from __future__ import annotations

import glob
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

OLD_FOLDER = "thor-input"
OLD_UNIT = "touch-master.service"
OLD_RELAY = ".clavithor-lsfg"

# (ancien, nouveau), depuis le dossier personnel
MOVED = (
    (".config/thor-input", ".config/omnithor"),
    (".local/state/thor-input", ".local/state/omnithor"),
    (".local/share/clavithor-lsfg", ".local/share/omnithor-lsfg"),
    (".local/share/clavithor/gst", ".local/share/omnithor-gst"),
    (".config/environment.d/50-ratatoskr-cursor.conf", ".config/environment.d/50-omnithor-cursor.conf"),
    (".local/share/vulkan/implicit_layer.d/VkLayer_CLAVITHOR_frame_generation.json",
     ".local/share/vulkan/implicit_layer.d/VkLayer_OMNITHOR_frame_generation.json"),
)
# Remplacés par ceux que main.py installe
DROPPED = (
    ".local/share/thor-input", ".local/share/clavithor", ".config/systemd/user/touch-master.service",
    ".config/systemd/user/touch-master.service.d", ".config/autostart/ratatoskr-bureau.desktop",
    ".local/share/applications/touch-master.desktop", ".local/share/applications/touch-master-stop.desktop",
    ".local/share/icons/hicolor/scalable/apps/touch-master.svg",
    "homebrew/settings/thor-input", "homebrew/data/thor-input", "homebrew/logs/thor-input",
)
RUNTIME = (("clavithor-awake", "omnithor-awake"), ("clavithor-kvm.json", "omnithor-kvm.json"))
# Dans les fichiers qui citent un ancien nom ; dans cet ordre
WORDS = (("/.config/thor-input/", "/.config/omnithor/"), ("clavithor", "omnithor"), ("CLAVITHOR", "OMNITHOR"), ("Ratatoskr", "OmniThor"))
PASS_THROUGH = '#!/bin/sh\n# Ancien relais LSFG, encore cité dans les options de lancement d\'un jeu : il ne fait que lancer le jeu.\nexec "$@"\n'


def _there(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def _remove(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif _there(path):
        path.unlink()


def _merge(old: Path, new: Path) -> None:
    """Déplace old à la place de new. Si new existe déjà, le plus récent des deux l'emporte, fichier par fichier."""
    if not _there(new):
        parent, made = new.parent, []
        while not parent.exists():
            made.append(parent)
            parent = parent.parent
        new.parent.mkdir(parents=True, exist_ok=True)
        owner = old.lstat()
        for folder in made:
            os.chown(folder, owner.st_uid, owner.st_gid)
        os.rename(old, new)
    elif old.is_dir() and new.is_dir() and not old.is_symlink() and not new.is_symlink():
        for item in list(old.iterdir()):
            _merge(item, new / item.name)
        old.rmdir()
    elif old.lstat().st_mtime > new.lstat().st_mtime and old.is_dir() == new.is_dir():
        os.replace(old, new)
    else:
        _remove(old)


def _rewrite(path: Path) -> bool:
    """Remplace les anciens noms dans un fichier, en gardant propriétaire, droits et date."""
    if path.is_symlink() or not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    new = text
    for old_word, new_word in WORDS:
        new = new.replace(old_word, new_word)
    if new == text:
        return False
    st = path.stat()
    fd, temp = tempfile.mkstemp(prefix=".omnithor.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(new)
            os.fchmod(f.fileno(), st.st_mode & 0o7777)
            os.fchown(f.fileno(), st.st_uid, st.st_gid)
        os.utime(temp, ns=(st.st_atime_ns, st.st_mtime_ns))  # cette date dit si un jeu doit être relancé
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return True


def defuse(folder: str | None = None) -> None:
    """Installée par-dessus depuis Decky, l'ancienne version a programmé son retrait 30 s plus tard : elle ne verrait que
    son propre dossier a disparu, et arrêterait l'écran du bas. Son script est retiré avant."""
    for script in glob.glob(os.path.join(glob.escape(folder or tempfile.gettempdir()), "omnithor-*", "retrait.sh")):
        try:
            os.unlink(script)
        except OSError:
            pass


def _old_relay(home: Path) -> None:
    relay = home / OLD_RELAY
    if not _there(relay):
        return
    for path in glob.glob(str(home / ".local/share/Steam/userdata/*/config/localconfig.vdf")):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                if OLD_RELAY not in f.read():
                    continue
        except OSError:
            continue
        if relay.is_symlink() or relay.read_text(encoding="utf-8", errors="replace") != PASS_THROUGH:
            owner = home.stat()
            relay.unlink()
            relay.write_text(PASS_THROUGH, encoding="utf-8")
            relay.chmod(0o755)
            os.chown(relay, owner.st_uid, owner.st_gid)
        return  # le panneau de Decky le retire des options du jeu ; ce fichier partira au démarrage suivant
    relay.unlink()


def leftovers(home: Path) -> bool:
    return any(_there(home / old) for old, _ in MOVED) or any(_there(home / old) for old in DROPPED)


def migrate(home: Path, runtime: Path, ctl=lambda *args: None, etc: Path = Path("/etc"), tmp: Path = Path("/tmp"),
            run=subprocess.call) -> list[str]:
    """ctl(*args) : systemctl --user de la console. Renvoie les erreurs ; aucune n'empêche la suite."""
    errors: list[str] = []

    def attempt(action, *args) -> None:
        try:
            action(*args)
        except (OSError, ValueError, shutil.Error) as error:
            errors.append(f"{args[0] if args else ''}: {error}")

    if leftovers(home):
        # L'ancien écran du bas s'arrête d'abord : il écrirait encore dans les dossiers qu'on déplace
        if _there(home / ".config/systemd/user" / OLD_UNIT):
            ctl("disable", "--now", OLD_UNIT)
        for link in glob.glob(str(home / ".config/systemd/user/*.wants" / OLD_UNIT)):
            attempt(os.unlink, link)
        attempt(run, ["pkill", "-f", f"/.local/share/{OLD_FOLDER}/bin/"])
        for old, new in RUNTIME:
            if _there(runtime / old):
                attempt(os.replace, runtime / old, runtime / new)
        for old, new in MOVED:
            if _there(home / old):
                attempt(_merge, home / old, home / new)
        for old in DROPPED:
            attempt(_remove, home / old)
        for old in home.glob("*/Clavithor"):  # Téléchargements, quelle que soit la langue
            if old.is_dir():
                attempt(_merge, old, old.with_name("OmniThor"))
        attempt(_remove, runtime / "thor-input.sock")
        attempt(_remove, tmp / "thor-input-debug.log")
        settings = home / ".config/omnithor"
        for path in (settings / "rgb.json", *(settings / "lsfg/games").glob("*.env"), home / MOVED[4][1], home / MOVED[5][1]):
            attempt(_rewrite, path)
    attempt(_old_relay, home)

    # Courbes de ventilateur d'Armada : le nom de la nôtre change, pas ses valeurs
    if _there(etc / "armada/power-profiles.clavithor.json"):
        attempt(_merge, etc / "armada/power-profiles.clavithor.json", etc / "armada/power-profiles.omnithor.json")
    try:
        if _rewrite(etc / "armada/power-profiles.conf"):
            attempt(run, ["/usr/bin/armada-power", "reload"])
    except (OSError, ValueError) as error:
        errors.append(f"power-profiles.conf: {error}")
    if _there(etc / "sudoers.d/92-touch-master-backlight"):
        attempt(os.rename, etc / "sudoers.d/92-touch-master-backlight", etc / "sudoers.d/92-omnithor-backlight")
    return errors
