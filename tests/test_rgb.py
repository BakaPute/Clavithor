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


def both(effect="static", **stick):
    """Les deux sticks réglés pareil, chacun avec sa couleur."""
    return {"owner": "clavithor", "left": dict(rgb.STICK, color="FF0000", effect=effect, **stick),
            "right": dict(rgb.STICK, color="0000FF", effect=effect, **stick)}


def test_settings_are_always_usable(tmp_path):
    assert rgb.clean(None) == rgb.DEFAULTS
    got = rgb.clean({"owner": "x", "left": {"effect": "boum", "color": "../etc", "speed": True},
                     "right": {"color": "00ff00", "brightness": 900}})
    assert got["owner"] == "armada" and got["left"] == rgb.STICK
    assert got["right"] == dict(rgb.STICK, color="00FF00", brightness=100)
    target = tmp_path / "secret.json"
    target.write_text(json.dumps({"owner": "clavithor"}))
    os.symlink(target, tmp_path / "rgb.json")
    assert rgb.load(str(tmp_path / "rgb.json"))["owner"] == "armada"  # un lien n'est pas suivi


def test_the_previous_single_effect_file_is_taken_over():
    got = rgb.clean({"owner": "clavithor", "effect": "rainbow", "left": "00FF00", "right": "112233", "brightness": 70,
                     "speed": 5, "temp_low": 50})
    for side, color in (("left", "00FF00"), ("right", "112233")):
        assert got[side] == dict(rgb.STICK, color=color, effect="rainbow", brightness=70, speed=5, temp_low=50)


def test_each_stick_has_its_colour_and_effects_move():
    still = rgb.frame(both(brightness=50), 0.0)
    assert still["rgb:l1"] == (128, 0, 0) and still["rgb:r4"] == (0, 0, 128) and set(still) == set(ALL)
    spin = rgb.frame(both("rotate", brightness=50), 0.0)
    assert spin["rgb:l1"][0] == 128 and spin["rgb:l3"][0] < 20  # une tête lumineuse, l'opposé presque éteint
    cold, hot = (rgb.frame(both("temperature", brightness=50), 0.0, temperature=t)["rgb:l1"] for t in (35, 90))
    assert cold[2] > cold[0] and hot == (128, 0, 0)
    assert rgb.frame(both("battery", brightness=50), 0.0, battery=10)["rgb:r1"] == (128, 0, 0)
    assert rgb.frame(both("battery", brightness=50), 0.0, battery=80)["rgb:r1"][1] == 128
    assert rgb.from_hue(rgb.hue_of("00FF00")) == "00FF00"


def test_one_stick_can_show_the_rainbow_and_the_other_the_battery():
    mixed = dict(both(), left=dict(rgb.STICK, effect="rainbow", brightness=100),
                 right=dict(rgb.STICK, effect="battery", brightness=20))
    first, later = rgb.frame(mixed, 0.0, battery=80), rgb.frame(mixed, 0.7, battery=80)
    assert first["rgb:l1"] != later["rgb:l1"] and first["rgb:r1"] == later["rgb:r1"] == (0, 51, 12)


def test_every_effect_gives_valid_colours_and_moving_ones_move():
    for effect in rgb.EFFECTS:
        settings = both(effect, brightness=100, color2="00FF00")
        images = [rgb.frame(settings, n * 0.13, temperature=60, battery=60) for n in range(40)]
        assert all(set(i) == set(ALL) and all(0 <= c <= 255 for rgb_ in i.values() for c in rgb_) for i in images), effect
        assert (len({tuple(sorted(i.items())) for i in images}) > 1) == rgb.moves(settings["left"]), effect


def test_zones_two_colours_and_the_gauge():
    zones = ("FF0000", "00FF00", "0000FF", "000000")
    still = rgb.frame(both("zones", zones=zones, spin=False, brightness=100), 7.0)
    assert [still[z] for z in rgb.ZONES["left"]] == [(255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 0, 0)]
    turning = both("zones", zones=zones, brightness=100, speed=1)
    quarter = 0.25 / rgb.SPEEDS[0]  # un quart de tour : chaque couleur avance d'une zone
    assert rgb.frame(turning, quarter)["rgb:l2"] == (255, 0, 0)
    assert rgb.frame(dict(turning, left=dict(turning["left"], reverse=True)), quarter)["rgb:l4"] == (255, 0, 0)
    duo = rgb.frame(both("duo", color2="00FF00", spin=False, brightness=100), 0.0)
    assert duo["rgb:l1"] == (255, 0, 0) and duo["rgb:l3"] == (0, 255, 0)
    gauge = lambda battery: rgb.frame(both("gauge", brightness=100), 0.0, battery=battery)
    assert [gauge(50)[z][0] > 200 for z in rgb.ZONES["left"]] == [True, True, False, False]
    assert gauge(15)["rgb:r1"][2] == 0 and gauge(15)["rgb:r1"][0] > 0  # rouge sous le palier
    police = rgb.frame(both("blink", color2="000000", brightness=100), 0.0)
    assert police["rgb:l1"] == (255, 0, 0) and police["rgb:r1"] == (0, 0, 0)  # en opposition
    got = rgb.clean({"left": {"zones": ["FF0000", "x", "00FF00", "0000FF"], "color2": "zz"}})["left"]
    assert got["zones"] == rgb.STICK["zones"] and got["color2"] == rgb.STICK["color2"]


def test_temperature_and_battery_levels_can_be_chosen(tmp_path):
    stick = rgb.clean({"left": {"temp_low": 90, "temp_high": 50}})["left"]
    assert (stick["temp_low"], stick["temp_high"]) == (80, 85)  # bas borné à 80, haut au-dessus
    assert rgb.clean({"left": {"batt_low": 60, "batt_high": 10}})["left"]["batt_high"] == 65
    levels = dict(brightness=100, temp_low=60, temp_high=75)
    at = lambda t, gradient=False: rgb.frame(both("temperature", gradient=gradient, **levels), 0.0, temperature=t)["rgb:l1"]
    assert at(60) == (0, 70, 255) and at(61) == (0, 255, 60) and at(75) == (255, 0, 0)
    assert at(60, True)[2] == 255 and at(75, True) == (255, 0, 0)
    battery = both("battery", brightness=100, batt_low=30, batt_high=80)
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

    assert choose(owner="clavithor", left={"color": "FF0000", "brightness": 100},
                  right={"color": "00FF00", "brightness": 100}) == 0.25
    assert shown(tmp_path, "rgb:l1") == "0 0 255" and shown(tmp_path, "rgb:r2") == "0 255 0"  # ordre du matériel
    (tmp_path / "leds/rgb:l1/multi_intensity").write_text("9 9 9\n")  # Armada a réécrit : on reprend
    lights.step()
    assert shown(tmp_path, "rgb:l1") == "0 0 255"
    (tmp_path / "asleep").touch()
    lights.step()
    assert shown(tmp_path, "rgb:l1") == "0 0 0"
    (tmp_path / "asleep").unlink()
    assert choose(owner="clavithor", left={"effect": "rainbow"}) == 0.05  # un seul stick animé suffit
    choose(owner="armada")
    assert calls == [[rgb.ARMADA_TOOL, "apply"]]
    lights.stop()
    assert len(calls) == 1
