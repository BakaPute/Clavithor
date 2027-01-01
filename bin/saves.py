"""Les sauvegardes des jeux Windows : copiées dans un zip, gardées sur la Thor, téléchargées ou remises.

Elles sont cherchées là où les jeux les rangent : Documents, Saved Games et AppData du « PC » que Proton crée pour
chaque jeu, et le dossier du cloud de Steam. Un jeu qui enregistre à côté de son programme n'est pas couvert."""
from __future__ import annotations

import glob
import os
import re
import shutil
import threading
import time
import zipfile
import zlib

import game_info

KEPT = 6
TRIES, AGAIN_S = 3, 0.5
MAX_FILE, MAX_TOTAL = 256 << 20, 2 << 30
PREFIX = "pfx/drive_c/users/steamuser"
PLACES = ("Documents", "Saved Games", "AppData/Roaming", "AppData/Local", "AppData/LocalLow", "My Documents")
# Rien d'utile là-dedans, et parfois des gigaoctets
SKIPPED = re.compile(r"(^|/)(Temp|Microsoft|CrashDumps|Crashes|D3DSCache|NVIDIA|CEF|EBWebView|Cache|Caches|GPUCache|ShaderCache|Shader ?Cache"
                     r"|DerivedDataCache|webcache[^/]*|Logs?|CrashReportClient|INetCache|Package Cache)(/|$)", re.IGNORECASE)
LOGS = re.compile(r"(\.log|/output_log\.txt)$", re.IGNORECASE)  # un jeu y écrit sans arrêt : pas une partie
STAMP = re.compile(r"\d{8}-\d{6}(-avant)?(-pc)?")
_lock = threading.Lock()


class SavesError(Exception):
    """Le message est montré tel quel."""


def _store(home: str, appid: str) -> str:
    return os.path.join(home, ".local/share/omnithor-saves", appid)


def roots(appid: str, home: str) -> dict[str, str]:
    """{nom dans le zip: dossier}."""
    found = {}
    for library in game_info.libraries(home):
        base = os.path.join(library, "steamapps/compatdata", appid, PREFIX)
        if os.path.isdir(base):
            for place in PLACES:
                path = os.path.join(base, place)
                if os.path.isdir(path) and not os.path.islink(path):
                    found[f"pc/{place}"] = path
            break
    for path in sorted(glob.glob(os.path.join(glob.escape(home), ".local/share/Steam/userdata/*", appid, "remote"))):
        if os.path.isdir(path) and not os.path.islink(path):
            found[f"cloud/{path.split('/')[-3]}"] = path
    return found


def files(appid: str, home: str) -> dict[str, str]:
    """{nom dans le zip: fichier}."""
    found = {}
    for name, root in roots(appid, home).items():
        for base, dirs, names in os.walk(root):
            inside = os.path.relpath(base, root)
            inside = "" if inside == "." else inside + "/"
            dirs[:] = [d for d in dirs if not SKIPPED.search(inside + d) and not os.path.islink(os.path.join(base, d))]
            for file in names:
                path = os.path.join(base, file)
                try:
                    if not os.path.islink(path) and os.path.isfile(path) and os.path.getsize(path) <= MAX_FILE:
                        found[f"{name}/{inside}{file}"] = path
                except OSError:
                    continue
    return found


def copies(appid: str, home: str) -> list[dict]:
    """Les copies gardées, la plus récente d'abord."""
    found = []
    for path in sorted(glob.glob(os.path.join(glob.escape(_store(home, appid)), "*.zip")), reverse=True):
        ident = os.path.basename(path)[:-4]
        if STAMP.fullmatch(ident):
            found.append({"id": ident, "size": os.path.getsize(path), "before": "-avant" in ident,
                          "time": time.mktime(time.strptime(ident[:15], "%Y%m%d-%H%M%S"))})
    return found


def path_of(appid: str, ident: str, home: str) -> str | None:
    if not appid.isdigit() or not STAMP.fullmatch(ident):
        return None
    path = os.path.join(_store(home, appid), ident + ".zip")
    return path if os.path.isfile(path) else None


def overview(home: str, running: str | None) -> list[dict]:
    """Les jeux dont on trouve des sauvegardes, ou dont on garde des copies."""
    found = []
    for appid, name in game_info.installed_games(home):
        kept = copies(appid, home)
        if kept or roots(appid, home):
            found.append({"appid": appid, "name": name, "running": appid == running, "copies": kept})
    return found


def _free_name(folder: str, now: float | None, end: str) -> str:
    now = time.time() if now is None else now
    while True:
        path = os.path.join(folder, time.strftime("%Y%m%d-%H%M%S", time.localtime(now)) + end + ".zip")
        if not os.path.exists(path):
            return path
        now += 1


def _pack(found: dict[str, str], path: str) -> bool:
    """Faux si le jeu écrivait dans un fichier pendant qu'on le copiait : il serait à moitié ancien, à moitié neuf."""
    def state(source: str) -> tuple:
        stat = os.stat(source)
        return stat.st_size, stat.st_mtime_ns, stat.st_ino

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        for name, source in sorted(found.items()):
            try:
                before = state(source)
                z.write(source, name)
                if state(source) != before and not LOGS.search(name):
                    return False
            except FileNotFoundError:  # remplacé à cet instant
                if not LOGS.search(name):
                    return False
    return bool(found)


def _weight(found: dict[str, str]) -> int:
    total = 0
    for path in found.values():
        try:
            total += os.path.getsize(path)
        except OSError:  # remplacé à cet instant : _pack s'en apercevra
            continue
    return total


def make(appid: str, home: str, now: float | None = None, before: bool = False, spare: str = "") -> str:
    """Copie les sauvegardes actuelles ; rend l'identifiant de la copie. spare : une copie dont on a encore besoin."""
    if not appid.isdigit():
        raise SavesError("Jeu inconnu")
    with _lock:
        found = files(appid, home)
        if not found:
            raise SavesError("Aucune sauvegarde trouvée pour ce jeu")
        if _weight(found) > MAX_TOTAL:
            raise SavesError("Les fichiers de ce jeu dépassent 2 Go : ce ne sont pas que des sauvegardes")
        folder = _store(home, appid)
        os.makedirs(folder, exist_ok=True)
        path = _free_name(folder, now, "-avant" if before else "")
        try:
            for _ in range(TRIES):
                if _pack(found, path + ".part"):
                    break
                time.sleep(AGAIN_S)
                fresh = files(appid, home)
                if found.keys() - fresh.keys():  # effacé pour de bon, ou le jeu est en train de le remplacer : regarder encore
                    time.sleep(AGAIN_S)
                    fresh = files(appid, home)
                found = fresh
            else:
                raise SavesError("Le jeu est en train d'enregistrer : recommence dans un instant")
            os.replace(path + ".part", path)
        finally:
            if os.path.exists(path + ".part"):
                os.remove(path + ".part")
        for kind in (True, False):  # les plus anciennes partent, les copies de sécurité à part
            for old in [c for c in copies(appid, home) if c["before"] is kind and c["id"] != spare][KEPT:]:
                os.remove(os.path.join(folder, old["id"] + ".zip"))
        return os.path.basename(path)[:-4]


# Ce que lève un zip abîmé, chiffré ou d'une sorte inconnue
DAMAGED = (zipfile.BadZipFile, zlib.error, EOFError, RuntimeError, NotImplementedError)


def check(path: str) -> list[zipfile.ZipInfo]:
    """Un zip reçu du PC : seulement des chemins attendus, et pas de bombe."""
    try:
        with zipfile.ZipFile(path) as z:
            members = [m for m in z.infolist() if not m.is_dir()]
    except (OSError, zipfile.BadZipFile) as err:
        raise SavesError("Ce zip n'est pas une copie de sauvegardes") from err
    for m in members:
        parts = m.filename.split("/")
        if parts[0] not in ("pc", "cloud") or len(parts) < 3 or any(p in ("", ".", "..") for p in parts) or "\\" in m.filename or "\0" in m.filename:
            raise SavesError("Ce zip n'est pas une copie de sauvegardes")
    if not members or sum(m.file_size for m in members) > MAX_TOTAL or any(m.file_size > MAX_FILE for m in members):
        raise SavesError("Ce zip n'est pas une copie de sauvegardes")
    return members


def adopt(appid: str, path: str, home: str) -> str:
    """Range un zip venu du PC parmi les copies de ce jeu."""
    if not appid.isdigit():
        raise SavesError("Jeu inconnu")
    check(path)
    try:
        with zipfile.ZipFile(path) as z:
            whole = z.testzip() is None
    except (*DAMAGED, OSError):
        whole = False
    if not whole:
        raise SavesError("Ce zip est abîmé")
    folder = _store(home, appid)
    os.makedirs(folder, exist_ok=True)
    target = _free_name(folder, None, "-pc")
    shutil.move(path, target)
    return os.path.basename(target)[:-4]


def restore(appid: str, ident: str, home: str, running: str | None) -> str | None:
    """Remet une copie. L'état actuel est d'abord copié à part : son identifiant est rendu, pour revenir en arrière."""
    path = path_of(appid, ident, home)
    if not path:
        raise SavesError("Copie introuvable")
    if appid == running:
        raise SavesError("Ferme d'abord le jeu")
    members, where = check(path), roots(appid, home)
    targets = {}
    for m in members:
        root = next((r for r in sorted(where, key=len, reverse=True) if m.filename.startswith(r + "/")), None)
        if root is None:
            continue  # un compte Steam ou un dossier qui n'existe pas ici
        target = os.path.join(where[root], m.filename[len(root) + 1:])
        if os.path.commonpath((os.path.realpath(where[root]), os.path.realpath(target))) != os.path.realpath(where[root]):
            raise SavesError("Ce zip n'est pas une copie de sauvegardes")
        targets[m.filename] = target
    if not targets:
        raise SavesError("Lance le jeu une fois sur cette Thor, puis recommence")
    now = files(appid, home)
    kept = make(appid, home, before=True, spare=ident) if now else None
    with _lock:
        try:  # tout est prêt à côté avant de toucher au premier fichier : jamais un mélange de deux parties
            with zipfile.ZipFile(path) as z:
                for name, target in targets.items():
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with z.open(name) as source, open(target + ".omnithor", "wb") as f:
                        shutil.copyfileobj(source, f, 1 << 18)
                        f.flush()
                        os.fsync(f.fileno())
                    saved = time.mktime((*z.getinfo(name).date_time, 0, 0, -1))
                    os.utime(target + ".omnithor", (saved, saved))  # certains jeux, et Steam, comparent les dates
        except (*DAMAGED, OSError, ValueError, OverflowError) as err:
            for target in targets.values():
                if os.path.lexists(target + ".omnithor"):
                    os.remove(target + ".omnithor")
            raise SavesError("Copie abîmée ou disque plein : rien n'a été changé") from err
        for target in targets.values():
            os.replace(target + ".omnithor", target)
        # Retrouver l'état exact : ce qui a été créé depuis part aussi. Tout est dans la copie de sécurité.
        covered = {next(r for r in sorted(where, key=len, reverse=True) if n.startswith(r + "/")) for n in targets}
        for name, source in now.items():
            if name not in targets and any(name.startswith(r + "/") for r in covered):
                os.remove(source)
    return kept


def delete(appid: str, ident: str, home: str) -> None:
    path = path_of(appid, ident, home)
    if path:
        os.remove(path)
