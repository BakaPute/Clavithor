"""La page « Jeu » : jeu en cours, profils Armada, LSFG, bilan et alertes."""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))

import framegen
import game_info as G  # noqa: E402


def test_running_game_comes_from_the_steam_reaper(tmp_path):
    for pid, cmd in (("10", b"bash\0-c\0AppId=1\0"), ("20", b"/x/reaper\0SteamLaunch\0AppId=271590\0--\0game\0")):
        (tmp_path / pid).mkdir()
        (tmp_path / pid / "cmdline").write_bytes(cmd)
    assert G.running_appid(str(tmp_path)) == "271590"
    assert G.running_appid(str(tmp_path / "10")) is None


def test_game_name_is_found_in_any_library(tmp_path):
    steam, card = tmp_path / ".local/share/Steam/steamapps", tmp_path / "card"
    steam.mkdir(parents=True)
    (card / "steamapps").mkdir(parents=True)
    (steam / "libraryfolders.vdf").write_text(f'"libraryfolders" {{ "1" {{ "path" "{card}" }} }}')
    (card / "steamapps/appmanifest_42.acf").write_text('"AppState" {\n "name" "Hollow Knight"\n}')
    assert G.game_name("42", str(tmp_path)) == "Hollow Knight"
    assert G.game_name("7", str(tmp_path)) == "Jeu 7"
    assert G.game_name("3111222333", str(tmp_path)) == "Jeu hors Steam"


CONF = """[general]
default_profile=balanced
[profile.eco]
label=Eco
fan_curve=relaxed
[profile.balanced]
label=Balanced
fan_curve=moderate
[profile.performance]
label=Performance
fan_curve=90:255,45:51
[fan_curve.relaxed]
curve=98:255,0:51
[fan_curve.moderate]
curve=96:255,55:51
"""


def test_armada_curves_and_status(tmp_path):
    (tmp_path / "power.conf").write_text(CONF)
    config = G.power_config((str(tmp_path / "power.conf"), str(tmp_path / "absent")))
    assert config["balanced"]["curve"] == [(55, 51), (96, 255)] and config["balanced"]["curve_name"] == "modérée"
    assert config["performance"]["curve"] == [(45, 51), (90, 255)] and config["performance"]["curve_name"] == "personnalisée"
    calls = []

    def run(cmd, **kw):
        calls.append(cmd[1:])
        return subprocess.CompletedProcess(cmd, 0, "profile=Eco\nfan_pwm=102\ntemperature=61\n", "")

    power = G.Power(run, "armada-power")
    assert power.status(config) == {"profile": "eco", "fan_pwm": 102, "temperature": 61}
    assert power.set_profile("performance") and calls[-1] == ["profile", "performance"]
    assert not power.set_profile("turbo; rm") and len(calls) == 2
    assert G.Power(run, "").status(config) is None


def test_session_report():
    s = G.Session()
    base = {"cpu_temp": 60, "gpu_temp": 55, "bat_status": "Discharging", "bat_watts": -8.0}
    for i in range(30):
        assert s.feed("42", "Jeu", dict(base, fps=60 if i else 30, bat_cap=90 - i // 10), now=1000 + i * 5) is None
    report = s.feed(None, None, {}, now=1200)
    assert report["name"] == "Jeu" and report["seconds"] == 145 and report["battery_used"] == 2
    assert report["fps_avg"] == 59 and report["cpu_max"] == 60 and report["watts_avg"] == 8.0
    s.feed("43", "Court", {}, now=2000)
    assert s.feed(None, None, {}, now=2010) is None  # trop court pour un bilan


def test_alerts_speak_once_per_episode():
    a = G.Alerts()
    low = {"bat_cap": 15, "bat_status": "Discharging", "cpu_temp": 50}
    assert "15" in a.check(low) and a.check(low) is None
    assert a.check(dict(low, bat_cap=14)) is None
    assert "5" in a.check(dict(low, bat_cap=5))
    assert a.check(dict(low, bat_status="Charging")) is None and a.check(low)
    hot = {"cpu_temp": 92, "bat_cap": 80}
    assert "92" in a.check(hot) and a.check(hot) is None
    assert a.check(dict(hot, cpu_temp=85)) is None and a.check(hot) is None
    assert a.check(dict(hot, cpu_temp=70)) is None and a.check(hot)


def test_watch_follows_a_game_from_start_to_report(tmp_path):
    lsfg = framegen.Framegen(str(tmp_path), run=lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0))
    lsfg.installed = lambda: True
    assert lsfg.create("271590", "GTA V")

    class Meter:
        def start(self): pass
        def stop(self): pass
        def read(self): return 58.0

    class Power:
        def status(self, config): return {"profile": "eco"}
        def set_profile(self, name): return False

    game, messages = ["271590"], []
    watch = G.GameWatch(lambda: {"bat_cap": 50, "bat_status": "Discharging"}, Meter(), str(tmp_path / "r.json"),
                        on_alert=messages.append, power=Power(), lsfg=lsfg, find=lambda: game[0], name=lambda a: "GTA V",
                        configs=())
    watch._stop.set()  # pas d'attente entre deux mesures
    watch.visible = True
    watch.step(now=100)
    assert watch.data["name"] == "GTA V" and watch.data["lsfg"]["multiplier"] == 2
    watch.set_lsfg("multiplier", 3).join()
    assert watch.data["lsfg"]["multiplier"] == 3 and not messages
    watch.set_profile("performance").join()
    assert messages == ["Armada n'a pas accepté le profil"]
    watch.step(now=300)
    game[0] = None
    watch.step(now=305)
    assert watch.data["report"]["fps_avg"] == 58 and G.load_report(str(tmp_path / "r.json"))["name"] == "GTA V"


def test_start_time_of_the_running_game(tmp_path):
    process = tmp_path / "77"
    process.mkdir()
    (tmp_path / "stat").write_text("cpu 1 2\nbtime 1000\n")
    (process / "cmdline").write_bytes(b"/x/reaper\0SteamLaunch\0AppId=42\0--\0game\0")
    ticks = os.sysconf("SC_CLK_TCK")
    (process / "stat").write_text("77 (rea) per) S " + " ".join(["0"] * 18) + f" {50 * ticks} 0\n")
    assert G.started_at("42", str(tmp_path)) == 1050 and G.started_at("4", str(tmp_path)) is None


def test_the_time_asleep_is_not_play_time():
    session = G.Session()
    for now in range(0, 1200, 5):
        session.feed("42", "Jeu", {"fps": 60}, now)
    for now in range(30_000, 30_600, 5):                                       # la console a dormi huit heures
        session.feed("42", "Jeu", {"fps": 60}, now)
    report = session.feed(None, None, {}, 30_605)
    assert 1790 <= report["seconds"] <= 1800 and report["ended"] == 30_595
