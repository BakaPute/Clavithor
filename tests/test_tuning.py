"""Courbes et profils perso, demandes à la partie administrateur, limite de charge."""
import json
import os
import subprocess
import sys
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


def test_curve_is_free_and_only_flagged():
    assert tuning.check_curve([0, 0, 0, 0, 0, 0]) == [0] * 6  # aucune limite
    assert tuning.check_curve([90, 30, -5, 30, 30, 200]) == [90, 30, 0, 30, 30, 100]  # ni ordre imposé
    with pytest.raises(ValueError):
        tuning.check_curve([50])
    assert tuning.below_recommended([20, 0, 20, 20, 40, 80]) == [50, 80]
    assert tuning.below_recommended(tuning.DEFAULT_CURVE) == []
    assert tuning.curve_text([0, 20, 30, 40, 60, 90]) == "90:230,80:153,70:102,60:76,50:51,40:0,0:0"
    changed, _ = tuning.apply_to(USER, {}, {"fan": [0] * 6, "custom": None})
    assert read(changed).get("fan_curve.omnithor", "min_pwm") == "0"  # sinon Armada remonte à 20 %


@pytest.mark.parametrize("bad", [None, {"fan": "x"}, {"fan": None, "custom": {"cpu": "turbo", "gpu": 80}},
                                 {"custom": {"cpu": "small", "gpu": 120}}, {"charge": "rm -rf"},
                                 {"charge": "target", "target": 30}, {"charge": "target", "target": "90; rm"}])
def test_bad_requests_are_refused(bad):
    with pytest.raises((ValueError, TypeError)):
        tuning.validate_request(bad)


def test_choices_are_applied_then_fully_undone():
    changed, before = tuning.apply_to(USER, {}, {"fan": [30] * 6, "custom": {"cpu": "large", "gpu": 70}})
    got = read(changed)
    assert got.get("profile.balanced", "gpu_max") == "0.70" and not got.has_option("profile.balanced", "gpu_max_mhz")
    assert all(got.get(f"profile.{s}", "fan_curve") == "omnithor" for s in tuning.SLOTS)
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
    assert tuning.serve(store.charge_path, store.charge_result, None, do=done.append, charge=lambda *a: asked.append(a))
    assert asked == [("test", 80, False)] and len(done) == 1
    store.send_charge("target", 65)
    assert tuning.serve(store.charge_path, store.charge_result, None, do=done.append, charge=lambda *a: asked.append(a))
    assert asked[-1] == ("target", 65, False)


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
    limiter.do("target", 90)
    assert calls[-1] == [str(tmp_path / "bin/gleipnir"), "--set-target", "90"]
    limiter.do("sleep", sleep=True)
    assert calls[-1][1:] == ["--set-sleep-floor", "101"]
    limiter.do("disable")
    assert calls[-1] == [str(tmp_path / "bin/gleipnir"), "--restore"]
    (tmp_path / "bin/gleipnir").write_text("ancienne copie")
    calls.clear()
    limiter.refresh()  # après une mise à jour de OmniThor
    assert (tmp_path / "bin/gleipnir").read_bytes() == (source / "gleipnir").read_bytes()
    assert ["systemctl", "try-restart", "gleipnir.service"] in calls
    assert charge.verdict(tmp_path / "absent") is None


def test_the_chosen_curve_is_applied_again_after_a_reinstall(tmp_path):
    """Uninstalling gives Armada its own curves back but keeps the settings: the screen must not show a curve nobody applies."""
    saved, request = tmp_path / "saved.json", tmp_path / "tuning-request.json"
    store = tuning.Store(str(tmp_path))
    store.curves, store.fan = [[20, 20, 30, 40, 60, 90]], 0
    store.save()
    store.renew(str(saved))
    assert json.loads(request.read_text()) == {"fan": [20, 20, 30, 40, 60, 90], "custom": None} and not store.waiting
    request.unlink()
    saved.write_text("{}")                                                     # déjà appliquée : rien à redemander
    store.renew(str(saved))
    assert not request.exists()
    saved.unlink()
    store.fan = None                                                           # aucun choix : Armada garde les siennes
    store.renew(str(saved))
    assert not request.exists()
