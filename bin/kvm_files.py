"""Fichiers échangés avec la page web : dossiers à parcourir, téléchargement, envoi.

On ne sort jamais du dossier personnel ni des cartes et disques branchés, et rien de caché n'est montré :
ni un nom qui commence par un point, ni un lien qui mènerait ailleurs."""
from __future__ import annotations

import glob
import os
import subprocess
import zipfile

MEDIA = ("/run/media", "/media")
SHOWN = 2000
SYSTEM_DIRS = {"DESKTOP", "DOWNLOAD", "PICTURES", "VIDEOS"}


def system_dir(kind: str, fallback: str) -> str:
    assert kind in SYSTEM_DIRS
    home = os.path.expanduser("~")
    try:
        path = subprocess.run(["xdg-user-dir", kind], capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        path = ""
    # un dossier jamais défini répond le dossier personnel lui-même
    return path if path and os.path.normpath(path) != os.path.normpath(home) else os.path.join(home, fallback)


def download_dir() -> str:
    """Le dossier d'échange, recréé s'il a été supprimé."""
    base = system_dir("DOWNLOAD", "Downloads")
    folder = os.path.join(base, "OmniThor")
    old = os.path.join(base, "Clavithor")  # ancien nom du projet, à retirer dans quelques versions
    if os.path.isdir(old) and not os.path.lexists(folder):
        try:
            os.rename(old, folder)
        except OSError:
            pass
    os.makedirs(folder, exist_ok=True)
    return folder


def safe_name(name: str) -> str:
    name = os.path.basename(name.replace("\\", "/")).strip().lstrip(".")
    return "".join(c for c in name if c.isprintable())[:150] or "fichier"


def free_path(folder: str, name: str) -> str:
    stem, ext = os.path.splitext(name)
    path, n = os.path.join(folder, name), 1
    while os.path.lexists(path):
        n += 1
        path = os.path.join(folder, f"{stem} ({n}){ext}")
    return path


def cards(media=MEDIA) -> list[str]:
    """Cartes SD et disques montés : /run/media/<utilisateur>/<nom> ou /run/media/<nom>."""
    found = []
    for root in media:
        for path in sorted(glob.glob(os.path.join(root, "*")) + glob.glob(os.path.join(root, "*", "*"))):
            if os.path.ismount(path) and os.access(path, os.R_OK | os.X_OK):
                found.append(os.path.realpath(path))
    return list(dict.fromkeys(found))


def screenshot_dirs() -> list[str]:
    return glob.glob(os.path.expanduser("~/.local/share/Steam/userdata/*/760/remote/*/screenshots"))


def _inside(path: str, root: str) -> bool:
    if path != root and not path.startswith(root.rstrip("/") + "/"):
        return False
    return not any(part.startswith(".") for part in os.path.relpath(path, root).split("/") if part != ".")


def allowed(path: str) -> str | None:
    """Le chemin réel, s'il a le droit d'être vu."""
    if not path.startswith("/") or "\0" in path:
        return None
    real = os.path.realpath(path)
    if any(_inside(real, os.path.realpath(root)) for root in (os.path.expanduser("~"), *cards(), *screenshot_dirs())):
        return real
    return None


def _entry(e: os.DirEntry) -> dict | None:
    try:
        if e.name.startswith(".") or not (e.is_dir() or e.is_file()):
            return None
        if e.is_symlink() and not allowed(e.path):
            return None
        stat, folder = e.stat(), e.is_dir()
        return {"name": e.name, "path": e.path, "dir": folder, "size": 0 if folder else stat.st_size, "time": stat.st_mtime}
    except OSError:  # effacé entre-temps, lien cassé
        return None


def _scan(folder: str) -> list[dict]:
    with os.scandir(folder) as found:
        return [entry for e in found if (entry := _entry(e))]


def listing(asked: str) -> dict:
    """Le contenu d'un dossier. "" : le dossier d'échange ; "steam" : toutes les captures d'écran de Steam."""
    shots = screenshot_dirs()
    places = [{"id": "omnithor", "path": download_dir()}]
    for name, kind, fallback in (("downloads", "DOWNLOAD", "Downloads"), ("pictures", "PICTURES", "Pictures"),
                                 ("videos", "VIDEOS", "Videos")):
        path = system_dir(kind, fallback)
        if os.path.isdir(path):
            places.append({"id": name, "path": path})
    if shots:
        places.append({"id": "steam", "path": "steam"})
    places.append({"id": "home", "path": os.path.expanduser("~")})
    places = [p if p["path"] == "steam" else {**p, "path": os.path.realpath(p["path"])} for p in places]  # /home est un lien sur Armada
    places += [{"id": "card", "path": path, "name": os.path.basename(path)} for path in cards()]

    if asked == "steam":
        entries = [entry for folder in shots for entry in _scan(folder) if not entry["dir"]]
        entries.sort(key=lambda e: -e["time"])
        return {"path": "steam", "parent": None, "writable": False, "places": places, "entries": entries[:SHOWN]}
    exchange = places[0]["path"]
    folder = allowed(asked or exchange)
    if not folder or not os.path.isdir(folder):
        raise FileNotFoundError("Dossier introuvable")
    entries = _scan(folder)
    if folder == exchange:
        entries.sort(key=lambda e: (not e["dir"], -e["time"]))  # le dernier arrivé en premier
    else:
        entries.sort(key=lambda e: (not e["dir"], e["name"].casefold()))
    parent = os.path.dirname(folder)
    return {"path": folder, "parent": parent if allowed(parent) else None, "writable": os.access(folder, os.W_OK | os.X_OK),
            "places": places, "entries": entries[:SHOWN]}


def write_zip(folder: str, out) -> None:
    """Un dossier entier, envoyé au fil de l'eau : rien n'est écrit sur la Thor. Non compressé, pour aller vite."""
    top = os.path.basename(folder)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED, strict_timestamps=False) as z:
        for base, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if not d.startswith(".") and not os.path.islink(os.path.join(base, d))]
            for name in files:
                path = os.path.join(base, name)
                if name.startswith(".") or os.path.islink(path) or not os.path.isfile(path):
                    continue
                try:
                    source = open(path, "rb")
                except OSError:  # illisible : le reste part quand même
                    continue
                with source:
                    info = zipfile.ZipInfo.from_file(path, os.path.join(top, os.path.relpath(path, folder)), strict_timestamps=False)
                    with z.open(info, "w", force_zip64=True) as target:
                        while chunk := source.read(1 << 18):
                            target.write(chunk)
