"""Lumières des sticks : réglages toujours valides, effets, écriture et retour à Armada."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bin"))

import rgb  # noqa: E402

ALL = [zone for zones in rgb.ZONES.values() for zone in zones]


def leds(tmp_path, order="red green blue"):
    for zone in ALL:
        folder = tmp_path / "leds" / zone
        folder.mkdir(parents=True)
        for name, value in (("multi_index", order), ("max_brightness", "255"), ("multi_intensity", "0 0 0"),
                            ("brightness", "0")):
            (folder / name).write_text(value + "\n")
    return rgb.Leds(str(tmp_path / "leds"))


def shown(tmp_path, zone):
    return (tmp_path / "leds" / zone / "multi_intensity").read_text().strip()


def test_settings_are_always_usable(tmp_path):
    assert rgb.clean(None) == rgb.DEFAULTS
    got = rgb.clean({"owner": "x", "effect": "boum", "left": "../etc", "right": "00ff00", "brightness": 900, "speed": True})
    assert got == dict(rgb.DEFAULTS, right="00FF00", brightness=100)
    target = tmp_path / "secret.json"
    target.write_text(json.dumps({"owner": "clavithor"}))
    os.symlink(target, tmp_path / "rgb.json")
    assert rgb.load(str(tmp_path / "rgb.json"))["owner"] == "armada"  # un lien n'est pas suivi


def test_each_stick_has_its_colour_and_effects_move():
    base = dict(rgb.DEFAULTS, owner="clavithor", left="FF0000", right="0000FF", brightness=50)
    still = rgb.frame(base, 0.0)
    assert still["rgb:l1"] == (128, 0, 0) and still["rgb:r4"] == (0, 0, 128) and set(still) == set(ALL)
    for effect in rgb.ANIMATED:
        settings = dict(base, effect=effect)
        assert rgb.frame(settings, 0.0) != rgb.frame(settings, 0.4)
    spin = rgb.frame(dict(base, effect="rotate"), 0.0)
    assert spin["rgb:l1"][0] == 128 and spin["rgb:l3"][0] < 20  # une tête lumineuse, l'opposé presque éteint
    cold, hot = (rgb.frame(dict(base, effect="temperature"), 0.0, temperature=t)["rgb:l1"] for t in (35, 90))
    assert cold[2] > cold[0] and hot == (128, 0, 0)
    assert rgb.frame(dict(base, effect="battery"), 0.0, battery=10)["rgb:r1"] == (128, 0, 0)
    assert rgb.frame(dict(base, effect="battery"), 0.0, battery=80)["rgb:r1"][1] == 128
    assert rgb.from_hue(rgb.hue_of("00FF00")) == "00FF00"


def test_temperature_and_battery_levels_can_be_chosen(tmp_path):
    assert rgb.clean({"temp_low": 90, "temp_high": 50})["temp_high"] == 85  # bas borné à 80, haut au-dessus
    assert rgb.clean({"batt_low": 60, "batt_high": 10, "gradient": 0})["batt_high"] == 65
    base = dict(rgb.DEFAULTS, effect="temperature", brightness=100, temp_low=60, temp_high=75, gradient=False)
    at = lambda t, **more: rgb.frame(dict(base, **more), 0.0, temperature=t)["rgb:l1"]
    assert at(60) == (0, 70, 255) and at(61) == (0, 255, 60) and at(75) == (255, 0, 0)
    assert at(60, gradient=True)[2] == 255 and at(75, gradient=True) == (255, 0, 0)
    battery = dict(rgb.DEFAULTS, effect="battery", brightness=100, batt_low=30, batt_high=80)
    level = lambda b: rgb.frame(battery, 0.0, battery=b)["rgb:r1"]
    assert level(30) == (255, 0, 0) and level(31) == level(80) == (255, 140, 0) and level(81) == (0, 255, 60)
    # la même température que le tableau de bord : la plus chaude des moyennes processeur / puce graphique
    for i, (kind, value) in enumerate((("cpuss0-thermal", 50000), ("cpuss1-thermal", 60000), ("cpu3-top-thermal", 99000),
                                       ("gpuss0-thermal", 52000), ("skin", 80000))):
        zone = tmp_path / f"thermal_zone{i}"
        zone.mkdir()
        (zone / "type").write_text(kind + "\n")
        (zone / "temp").write_text(f"{value}\n")
    assert rgb.sensors(str(tmp_path), str(tmp_path / "battery")) == (55, 100, False)


def test_armada_is_left_alone_until_asked_and_gets_the_lights_back(tmp_path):
    calls = []
    path = tmp_path / "rgb.json"
    lights = rgb.Lights(str(path), leds(tmp_path, "blue green red"),
                        run=lambda cmd, **kw: calls.append(cmd) or subprocess.CompletedProcess(cmd, 0),
                        asleep_flag=str(tmp_path / "asleep"), clock=lambda: 0.0)
    lights.step()
    lights.stop()
    assert not calls and shown(tmp_path, "rgb:l1") == "0 0 0"

    def choose(**settings):
        path.write_text(json.dumps(settings))
        os.utime(path, ns=(len(calls) + choose.n, choose.n))
        choose.n += 1
        return lights.step()
    choose.n = 1

    assert choose(owner="clavithor", left="FF0000", right="00FF00", brightness=100) == 0.25
    assert shown(tmp_path, "rgb:l1") == "0 0 255" and shown(tmp_path, "rgb:r2") == "0 255 0"  # ordre du matériel
    (tmp_path / "leds/rgb:l1/multi_intensity").write_text("9 9 9\n")  # Armada a réécrit : on reprend
    lights.step()
    assert shown(tmp_path, "rgb:l1") == "0 0 255"
    (tmp_path / "asleep").touch()
    lights.step()
    assert shown(tmp_path, "rgb:l1") == "0 0 0"
    (tmp_path / "asleep").unlink()
    assert choose(owner="clavithor", effect="rainbow") == 0.05
    choose(owner="armada")
    assert calls == [[rgb.ARMADA_TOOL, "apply"]]
    lights.stop()
    assert len(calls) == 1
