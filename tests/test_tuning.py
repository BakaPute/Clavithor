"""Courbes et profils perso, demandes à la partie administrateur, limite de charge."""
import json
import os
import subprocess
import sys
import tomllib
from configparser import ConfigParser
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))

import charge  # noqa: E402
import game_info  # noqa: E402
import tuning  # noqa: E402

USER = "[profile.balanced]\ngpu_max = 0.95\ngpu_max_mhz = 600\n[fan]\nmin_pwm = 51\n"


def read(text):
    parser = ConfigParser()
    parser.read_string(text)
    return parser


def test_curve_is_kept_safe():
    assert tuning.safe_curve([0, 0, 0, 0, 0, 0]) == [20, 20, 20, 20, 50, 80]
    assert tuning.safe_curve([90, 30, 30, 30, 30, 200]) == [90, 90, 90, 90, 90, 100]
    with pytest.raises(ValueError):
        tuning.safe_curve([50])
    assert tuning.curve_text([20, 20, 30, 40, 60, 90]).startswith("100:255,90:230,80:153")


@pytest.mark.parametrize("bad", [None, {"fan": "x"}, {"fan": None, "custom": {"cpu": "turbo", "gpu": 80}},
                                 {"custom": {"cpu": "small", "gpu": 120}}, {"charge": "rm -rf"}])
def test_bad_requests_are_refused(bad):
    with pytest.raises((ValueError, TypeError)):
        tuning.validate_request(bad)


def test_choices_are_applied_then_fully_undone():
    changed, before = tuning.apply_to(USER, {}, {"fan": [30] * 6, "custom": {"cpu": "large", "gpu": 70}})
    got = read(changed)
    assert got.get("profile.balanced", "gpu_max") == "0.70" and not got.has_option("profile.balanced", "gpu_max_mhz")
    assert all(got.get(f"profile.{s}", "fan_curve") == "clavithor" for s in tuning.SLOTS)
    assert got.get("fan", "min_pwm") == "51"
    back, nothing = tuning.apply_to(changed, before, {"fan": None, "custom": None})
    assert nothing == {} and read(back) == read(USER)


def test_request_is_served_once_and_links_are_not_followed(tmp_path):
    store = tuning.Store(str(tmp_path))
    store.add_curve()
    store.fan = 0
    store.send()
    done = []
    assert tuning.serve(store.request_path, store.result_path, None, do=done.append)
    assert done == [{"fan": tuning.DEFAULT_CURVE, "custom": None}]
    assert store.answer()["ok"] and store.answer() is None
    assert not tuning.serve(store.request_path, store.result_path, None, do=done.append)
    (tmp_path / "secret").write_text('{"fan": null}')
    os.symlink(tmp_path / "secret", store.request_path)
    assert not tuning.serve(store.request_path, store.result_path, None, do=done.append) and len(done) == 1
    os.unlink(store.request_path)
    store.send_charge("test")
    asked = []
    assert tuning.serve(store.request_path, store.result_path, None, do=done.append, charge=asked.append)
    assert asked == ["test"] and len(done) == 1


def test_apply_writes_backup_and_reloads(tmp_path):
    calls = []
    run = lambda cmd, **kw: calls.append(cmd[1:]) or subprocess.CompletedProcess(cmd, 0)
    config, saved = tmp_path / "etc/power.conf", tmp_path / "etc/saved.json"
    tuning.apply({"fan": None, "custom": {"cpu": "small", "gpu": 90}}, str(config), str(saved), run=run)
    assert calls == [["reload"], ["profile", "balanced"]]
    tuning.apply({"fan": None, "custom": None}, str(config), str(saved), run=run)
    assert read(config.read_text()).sections() == [] and json.loads(saved.read_text()) == {}


def test_store_keeps_references_straight_when_a_curve_goes(tmp_path):
    store = tuning.Store(str(tmp_path))
    store.add_curve([30] * 6), store.add_curve([40] * 6)
    store.add_profile()
    store.profiles[0]["curve"], store.profile = 1, 0
    assert store.request()["fan"][0] == 40
    store.remove_curve(0)
    assert store.profiles[0]["curve"] == 0 and tuning.Store(str(tmp_path)).profiles == store.profiles
    store.remove_profile(0)
    assert store.profile is None and store.request() == {"fan": None, "custom": None}


def test_lsfg_profile_is_created_listed_and_removed(tmp_path):
    conf = tmp_path / ".config/lsfg-vk/conf.toml"
    conf.parent.mkdir(parents=True)
    conf.write_text('version = 2\n\n[global]\nallow_fp16 = true\n\n[[profile]]\nname = "A"\nactive_in = [ "1" ]\nmultiplier = 3\n')
    lsfg = game_info.Lsfg(str(tmp_path))
    assert lsfg.create("42", 'Jeu "spécial"') and lsfg.all() == {"1": 3, "42": 2}
    assert lsfg.delete("1") and lsfg.all() == {"42": 2} and not lsfg.delete("7")
    assert tomllib.loads(conf.read_text())["global"] == {"allow_fp16": True}


def test_lsfg_layer_is_seen_in_a_running_program(tmp_path):
    (tmp_path / "5").mkdir()
    (tmp_path / "5/maps").write_text("7f00 r-xp /usr/lib/libc.so\n")
    assert not game_info.lsfg_loaded(str(tmp_path))
    (tmp_path / "5/maps").write_text("7f00 r-xp /home/armada/.local/lib/liblsfg-vk-layer.so\n")
    assert game_info.lsfg_loaded(str(tmp_path))


def test_installed_games_skip_tools(tmp_path):
    apps = tmp_path / ".local/share/Steam/steamapps"
    apps.mkdir(parents=True)
    for appid, name in (("2", "Zelda-like"), ("3", "Proton 10.0"), ("4", "abc")):
        (apps / f"appmanifest_{appid}.acf").write_text(f'"name" "{name}"')
    assert game_info.installed_games(str(tmp_path)) == [("4", "abc"), ("2", "Zelda-like")]


def test_charge_install_test_and_disable(tmp_path):
    calls = []

    def run(cmd, stdout=None, **kw):
        calls.append(cmd)
        if "--test" in cmd:
            stdout.write("-- baseline\nPASS. Marker written\n")
        return subprocess.CompletedProcess(cmd, 0, "active\n" if "is-active" in cmd else "", "")

    source = Path(__file__).resolve().parents[1] / "gleipnir"
    limiter = charge.Charge(source, run=run, binary=tmp_path / "bin/gleipnir", units=tmp_path / "units", state=tmp_path / "state")
    limiter.do("install")
    assert os.access(tmp_path / "bin/gleipnir", os.X_OK) and (tmp_path / "units/gleipnir.service").is_file()
    limiter.do("test")
    limiter.test.join(5)
    assert charge.verdict(limiter.out) == "pass"
    assert ["systemctl", "stop", "gleipnir.service"] in calls and ["systemctl", "start", "gleipnir.service"] in calls
    limiter.do("disable")
    assert calls[-1] == [str(tmp_path / "bin/gleipnir"), "--restore"]
    assert charge.verdict(tmp_path / "absent") is None
