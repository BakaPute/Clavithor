"""Tous les réglages d'OmniThor dans un seul fichier, à garder, à donner à une autre Thor ou à remettre plus tard.

Le code d'accès et le certificat du contrôle à distance n'y sont jamais."""
from __future__ import annotations

import glob
import json
import os
import re
import time
import zipfile
import zlib

import atomic_json

FILES = ("config.json", "ui.json", "rgb.json", "tuning.json", "per-game.json", "maps.json", "pads.json", "history.json")
PROFILES = "lsfg/conf.toml"
BACKS = "backgrounds"  # les fonds de la page Touches
MAX_BACKS = 40
MARK = "omnithor.json"
MAX_FILE = 4 << 20
NAME = "OmniThor reglages {}.zip"


def make(settings: str, folder: str, now: float | None = None) -> str:
    os.makedirs(folder, exist_ok=True)
    stamp = time.strftime("%Y-%m-%d %H.%M.%S", time.localtime(now))
    path = os.path.join(folder, NAME.format(stamp))
    with zipfile.ZipFile(path + ".part", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(MARK, json.dumps({"omnithor": 1, "made": stamp}))
        for name in (*FILES, PROFILES):
            source = os.path.join(settings, name)
            if os.path.isfile(source) and os.path.getsize(source) <= MAX_FILE:
                z.write(source, name)
        for source in sorted(glob.glob(os.path.join(glob.escape(settings), BACKS, "*.png")))[-MAX_BACKS:]:
            if os.path.getsize(source) <= MAX_FILE:
                z.write(source, f"{BACKS}/{os.path.basename(source)}", zipfile.ZIP_STORED)
    os.replace(path + ".part", path)
    return path


def _no_constant(name: str):
    raise UnicodeError(f"nombre impossible : {name}")  # « Infinity » : aucun réglage ne peut valoir cela


def read(path: str) -> dict[str, bytes]:
    """Le contenu d'une sauvegarde, seulement ce qu'on attend. ValueError si ce n'en est pas une."""
    try:
        with zipfile.ZipFile(path) as z:
            if json.loads(z.read(MARK)).get("omnithor") != 1:
                raise ValueError("version inconnue")
            found = {}
            backs = [n for n in z.namelist() if re.fullmatch(BACKS + r"/[\w-]+\.png", n)][:MAX_BACKS]
            for name in (*FILES, PROFILES, *backs):
                try:
                    info = z.getinfo(name)
                except KeyError:
                    continue
                if info.file_size > MAX_FILE:
                    raise ValueError("fichier trop grand")
                data = found[name] = z.read(name)
                if name.endswith(".json"):
                    json.loads(data, parse_constant=_no_constant)
            return found
    except (OSError, KeyError, zipfile.BadZipFile, zlib.error, EOFError, UnicodeError, json.JSONDecodeError, AttributeError,
            RuntimeError, NotImplementedError) as err:
        raise ValueError("Ce fichier n'est pas une sauvegarde d'OmniThor") from err


def listing(folder: str) -> list[str]:
    """Les sauvegardes du dossier, la plus récente d'abord. Elles peuvent avoir été renommées ou venir d'une autre Thor."""
    found = []
    for path in sorted(glob.glob(os.path.join(glob.escape(folder), "*.zip")), key=os.path.getmtime, reverse=True)[:40]:
        try:
            with zipfile.ZipFile(path) as z:
                if MARK in z.namelist():
                    found.append(path)
        except (OSError, zipfile.BadZipFile):
            continue
    return found


def restore(path: str, settings: str, lsfg=None) -> None:
    """lsfg : le Framegen de la console, qui réécrit lui-même les profils avec les chemins d'ici."""
    found = read(path)
    os.makedirs(settings, exist_ok=True)
    names, kept = [name for name in found if name != PROFILES], ".avant"
    for name in names:  # l'ancien fichier garde un deuxième nom : revenir en arrière ne demande aucune place sur le disque
        target = os.path.join(settings, name)
        if os.path.lexists(target + kept):
            os.unlink(target + kept)
        if os.path.exists(target):
            os.link(target, target + kept)
    try:
        _put(found, settings)
    except OSError:  # disque plein : revenir à ce qu'il y avait, plutôt qu'un mélange
        for name in names:
            target = os.path.join(settings, name)
            try:
                if os.path.exists(target + kept):
                    os.replace(target + kept, target)
                elif os.path.exists(target):
                    os.unlink(target)
            except OSError:  # celui-là garde son « .avant » à côté ; les autres reviennent
                continue
        raise
    for name in names:
        if os.path.exists(os.path.join(settings, name + kept)):
            os.unlink(os.path.join(settings, name + kept))
    if PROFILES in found and lsfg is not None:
        lsfg.adopt(found[PROFILES].decode("utf-8", "replace"))


def _put(found: dict[str, bytes], settings: str) -> None:
    for name, data in found.items():
        if name == PROFILES:
            continue
        if name.startswith(BACKS + "/"):
            target = os.path.join(settings, name)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            try:
                with open(target + ".part", "wb") as f:
                    f.write(data)
                os.replace(target + ".part", target)
            finally:
                if os.path.exists(target + ".part"):
                    os.unlink(target + ".part")
            continue
        content = json.loads(data)
        if name == "per-game.json" and isinstance(content, dict):
            content.update(usual=None, active=None)  # la partie en cours là-bas n'est pas celle d'ici
        atomic_json.write_json_atomic(os.path.join(settings, name), content)


def label(path: str) -> str:
    name = os.path.basename(path)[:-4]
    return re.sub(r"^OmniThor reglages (\d{4})-(\d\d)-(\d\d) (\d\d)\.(\d\d)\.\d\d", r"\3/\2/\1 à \4:\5", name)
