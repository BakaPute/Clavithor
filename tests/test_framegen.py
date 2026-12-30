"""La génération d'images gérée par OmniThor : moteur, relais de lancement, profils."""
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bin"))

import framegen  # noqa: E402


def archive():
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:xz") as tar:
        for name in ("./lib/liblsfg-vk-layer.so", "./bin/lsfg-vk-cli", "./share/ignored"):
            info = tarfile.TarInfo(name)
            info.size = 4
            tar.addfile(info, io.BytesIO(b"elf\n"))
    return out.getvalue()


def make(tmp_path, data=None, dll=True):
    data = archive() if data is None else data
    lossless = tmp_path / ".local/share/Steam/steamapps/common/Lossless Scaling"
    lossless.mkdir(parents=True, exist_ok=True)
    if dll:
        (lossless / "lsfg-vk.dll").write_bytes(b"MZ")
    return framegen.Framegen(str(tmp_path), run=lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0),
                             fetch=lambda url: data, sha256=hashlib.sha256(archive()).hexdigest())


def test_a_wrong_download_installs_nothing(tmp_path):
    engine = make(tmp_path, data=b"autre chose")
    with pytest.raises(framegen.FramegenError):
        engine.install()
    assert not engine.installed() and not os.path.exists(engine.lib) and not os.path.exists(engine.manifest)
    assert not engine.create("42", "Jeu")


def test_install_makes_a_layer_that_stays_off_elsewhere(tmp_path):
    engine = make(tmp_path)
    engine.install()
    assert engine.installed() and os.access(engine.cli, os.X_OK) and os.access(engine.wrapper, os.X_OK)
    layer = json.loads(Path(engine.manifest).read_text())["layer"]
    assert layer["enable_environment"] == {"CLAVITHOR_LSFG": "1"} and layer["library_path"] == engine.lib
    assert tomllib.loads(Path(engine.config).read_text())["profile"] == [{"name": "OmniThor", "multiplier": 1}]


def test_the_name_armada_launches_is_the_one_we_write(tmp_path):
    declared = json.loads((ROOT / "plugin.json").read_text())["armada"]["launch"]["wrapper"]
    assert declared == "~/" + framegen.WRAPPER


def test_profiles_drive_the_config_and_the_game_environment(tmp_path):
    engine = make(tmp_path)
    engine.install()
    assert engine.create("42", 'Jeu "spécial"') and engine.create("43", 'Jeu "spécial"')
    assert engine.set("42", "multiplier", 3) and engine.set("42", "flow_scale", 9) and engine.set("42", "model", "lsfg-4.0")
    assert not engine.set("42", "multiplier", 12) and not engine.set("42", "model", "x") and not engine.set("7", "multiplier", 2)
    assert engine.profile("42") == {"name": 'Jeu "spécial"', "multiplier": 3, "flow_scale": 1.0,
                                    "performance_mode": False, "model": "lsfg-4.0", "pending": []}  # 4.0 : pas de mode léger
    config = tomllib.loads(Path(engine.config).read_text())
    assert config["global"]["dll"].endswith("Lossless Scaling/lsfg-vk.dll")
    assert [p["active_in"] for p in config["profile"]] == [["42"], ["43"]] and len({p["name"] for p in config["profile"]}) == 2
    env = Path(engine.folder, "games/42.env").read_text()
    for line in ("export CLAVITHOR_LSFG=1", "export DISABLE_LSFGVK=1", "export SteamAppId=42", "export ENABLE_GAMESCOPE_WSI=0"):
        assert line in env
    # rien n'a changé : le fichier n'est pas réécrit (le moteur recharge le jeu à chaque écriture)
    before = os.stat(engine.config).st_ino
    engine.refresh_dll()
    assert os.stat(engine.config).st_ino == before
    assert engine.delete("43") and engine.all() == {"42": 3} and not os.path.exists(os.path.join(engine.folder, "games/43.env"))
    engine.remove()
    assert not engine.installed() and not os.path.exists(engine.manifest) and os.path.exists(engine.wrapper)
    assert engine.all() == {"42": 3}  # les réglages restent


def test_model_and_light_mode_wait_for_the_next_launch_while_the_game_runs(tmp_path):
    engine = make(tmp_path)
    engine.install()
    engine.create("42", "Jeu")
    game = lambda: tomllib.loads(Path(engine.config).read_text())["profile"][0]

    assert engine.set("42", "model", "lsfg-4.0", running=True)
    assert game()["model"] == "lsfg-3.1" and game()["performance_mode"] is True  # la partie en cours n'est pas touchée
    assert engine.profile("42")["model"] == "lsfg-4.0" and engine.profile("42")["pending"] == ["model", "performance_mode"]
    assert engine.set("42", "multiplier", 4, running=True)  # le multiplicateur, lui, est immédiat
    assert game()["multiplier"] == 4 and game()["model"] == "lsfg-3.1" and engine.profile("42")["multiplier"] == 4

    environment = {"HOME": str(tmp_path), "PATH": os.environ["PATH"], "SteamAppId": "42"}
    assert subprocess.Popen([engine.wrapper, "true"], env=environment).wait(timeout=10) == 0
    assert game()["model"] == "lsfg-4.0" and game()["multiplier"] == 4 and not os.path.exists(engine.next_config)
    assert engine.profile("42")["pending"] == []

    # revenir en arrière avant le lancement : plus rien n'attend
    assert engine.set("42", "model", "lsfg-3.1", running=True) and os.path.exists(engine.next_config)
    assert engine.set("42", "model", "lsfg-4.0", running=True) and not os.path.exists(engine.next_config)
    # jeu fermé sans relance : le prochain changement applique aussi ce qui attendait
    engine.set("42", "model", "lsfg-3.1", running=True)
    assert engine.set("42", "multiplier", 2) and game()["model"] == "lsfg-3.1" and not os.path.exists(engine.next_config)
    assert game()["performance_mode"] is True  # revenu avec 3.1


def test_a_generation_started_off_is_not_woken_up_during_the_game(tmp_path):
    engine = make(tmp_path)
    engine.install()
    engine.create("42", "Jeu")
    engine.set("42", "multiplier", 1)
    game = lambda: tomllib.loads(Path(engine.config).read_text())["profile"][0]

    assert engine.set("42", "multiplier", 2, running=True)  # le jeu se figerait
    assert game()["multiplier"] == 1 and engine.profile("42")["multiplier"] == 2
    assert engine.profile("42")["pending"] == ["multiplier"]
    assert engine.set("42", "multiplier", 1, running=True) and not os.path.exists(engine.next_config)
    engine.set("42", "multiplier", 3, running=True)
    environment = {"HOME": str(tmp_path), "PATH": os.environ["PATH"], "SteamAppId": "42"}
    Path(engine.folder, "logs/42.log").write_text("la partie d'avant\n")
    assert subprocess.Popen([engine.wrapper, "true"], env=environment).wait(timeout=10) == 0
    assert game()["multiplier"] == 3
    assert Path(engine.folder, "logs/42.avant.log").read_text() == "la partie d'avant\n"
    # lancée active : on change, on désactive en direct
    assert engine.set("42", "multiplier", 2, running=True) and game()["multiplier"] == 2
    assert engine.set("42", "multiplier", 1, running=True) and game()["multiplier"] == 1


def test_decky_profiles_are_taken_over(tmp_path):
    engine = make(tmp_path)
    old = tmp_path / ".config/lsfg-vk/conf.toml"
    old.parent.mkdir(parents=True)
    old.write_text('version = 2\n\n[[profile]]\nname = "Just Cause 2"\nactive_in = [ "8190" ]\nmultiplier = 3\n')
    engine.install()
    assert engine.all() == {"8190": 3} and old.exists()


def test_the_wrapper_gives_the_settings_to_that_game_only(tmp_path):
    engine = make(tmp_path)
    engine.install()
    engine.create("42", "Jeu")

    def launch(**env):
        clean = {"HOME": str(tmp_path), "PATH": os.environ["PATH"], **env}
        process = subprocess.Popen([engine.wrapper, "sh", "-c", 'echo "$CLAVITHOR_LSFG|$SteamAppId|$0|$1"', "a b", "c"],
                                   env=clean, stdout=subprocess.PIPE, text=True)
        return process.communicate(timeout=10)[0].strip()

    assert not engine.launched("42")
    assert launch(SteamAppId="42") == "1|42|a b|c" and engine.launched("42")
    assert launch(STEAM_COMPAT_APP_ID="0", SteamGameId="42") == "1|42|a b|c"
    assert launch(SteamAppId="99") == "|99|a b|c" and launch() == "||a b|c"
    assert launch(SteamAppId="../x") == "|../x|a b|c"


def test_diagnosis_reads_the_log_and_the_loaded_layer(tmp_path):
    engine = make(tmp_path, dll=False)
    assert engine.lossless()["state"] == "branch"
    engine.install()
    log = Path(engine.folder, "logs/42.log")
    log.write_text("lsfg-vk: Loaded\n\x1b[31mERROR Unable to locate lsfg-vk.dll\x1b[0m\nbye\n")
    assert engine.log_line("42") == "ERROR Unable to locate lsfg-vk.dll" and engine.log_line("7") == ""
    log.write_text("(lsfg-vk) [INFO]: Loaded lsfg-vk layer version 2.1.0\n(lsfg-vk) [INFO]: Using profile with name 'Jeu' "
                   "(identified via Steam App ID)\n(lsfg-vk) [INFO]:   Performance mode: true\n")
    assert engine.log_line("42") == "Using profile with name 'Jeu' (identified via Steam App ID)"
    proc = tmp_path / "proc/5"
    proc.mkdir(parents=True)
    (proc / "maps").write_text("7f00 r-xp /home/armada/.local/lib/liblsfg-vk-layer.so\n")
    assert not engine.loaded(str(tmp_path / "proc"))  # un autre lsfg-vk ne compte pas
    (proc / "maps").write_text(f"7f00 r-xp {engine.lib}\n")
    assert engine.loaded(str(tmp_path / "proc"))


def test_leftovers_of_another_tool_do_not_replace_the_profile(tmp_path):
    engine = make(tmp_path)
    engine.install()
    engine.create("42", "Jeu")

    def launch(*args, **env):
        clean = {"HOME": str(tmp_path), "PATH": os.environ["PATH"], "SteamAppId": "42", **env}
        shown = ["sh", "-c", 'echo "$LSFGVK_CONFIG|$LSFGVK_ENV$LSFGVK_PROFILE|$FOO|$0|$1"', "a b", ""]
        process = subprocess.Popen([engine.wrapper, *args, *shown], env=clean, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return process.communicate(timeout=10)[0].strip()

    good = f"{engine.config}||{{}}|a b|"
    assert launch(LSFGVK_ENV="1", LSFGVK_PROFILE="vieux") == good.format("")
    assert launch(f"{tmp_path}/.lsfg", "/var/home/armada/lsfg") == good.format("")  # outil désinstallé : le jeu part quand même
    assert launch("/usr/bin/env", "LSFGVK_ENV=1", "FOO=1") == good.format("1")
    # une fois la commande du jeu commencée, plus rien n'est retiré
    reaper = tmp_path / "reaper"
    reaper.write_text('#!/bin/sh\necho "$1 $2"\n')
    reaper.chmod(0o755)
    assert launch(str(reaper), "LSFGVK_ENV=1", "/home/x/lsfg") == "LSFGVK_ENV=1 /home/x/lsfg"
    # un jeu sans profil est lancé tel quel
    assert launch("/usr/bin/env", "LSFGVK_ENV=1", SteamAppId="99") == "|1||a b|"


def test_a_game_that_did_not_go_through_the_relay_is_noticed(tmp_path):
    engine = make(tmp_path)
    engine.install()
    engine.create("42", "Jeu")
    env, mark = os.path.join(engine.folder, "games/42.env"), os.path.join(engine.folder, "launches/42")
    os.utime(env, (1000, 1000))
    assert not engine.bypassed("42", None) and not engine.bypassed("7", 2000)
    assert not engine.bypassed("42", 900)      # profil créé pendant la partie
    assert engine.bypassed("42", 2000)         # jamais passé par le relais
    Path(mark).touch()
    os.utime(mark, (1995, 1995))
    assert not engine.bypassed("42", 2000)
    assert engine.bypassed("42", 3000)         # la partie d'avant, oui ; pas celle-ci
