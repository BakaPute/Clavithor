"""La page « Jeu » : jeu en cours, profils Armada, LSFG, bilan et alertes."""
import subprocess
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))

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


LSFG = """version = 2
# gardé tel quel

[global]
allow_fp16 = true

[[profile]]
name = "Autre"
active_in = [ "1" ]
multiplier = 4

[[profile]]
name = "GTA V"
active_in = [ "271590" ]
multiplier = 2
flow_scale = 0.8
pacing_mode = "vsync"
"""


def lsfg_at(tmp_path, content=LSFG):
    path = tmp_path / ".config/lsfg-vk/conf.toml"
    path.parent.mkdir(parents=True)
    path.write_text(content)
    return G.Lsfg(str(tmp_path)), path


def test_lsfg_changes_one_line_of_one_profile(tmp_path):
    lsfg, path = lsfg_at(tmp_path)
    assert lsfg.profile("271590") == {"multiplier": 2, "flow_scale": 0.8, "performance_mode": False}
    assert lsfg.set("271590", "multiplier", 3) and lsfg.set("271590", "performance_mode", True)
    assert lsfg.set("271590", "flow_scale", 9)
    text = path.read_text()
    assert lsfg.profile("271590") == {"multiplier": 3, "flow_scale": 1.0, "performance_mode": True}
    assert lsfg.profile("1")["multiplier"] == 4 and "# gardé tel quel" in text and 'pacing_mode = "vsync"' in text
    assert tomllib.loads(text)["global"] == {"allow_fp16": True}
    assert list(path.parent.iterdir()) == [path]  # pas de fichier temporaire oublié


def test_lsfg_refuses_what_it_does_not_understand(tmp_path):
    lsfg, path = lsfg_at(tmp_path)
    assert lsfg.profile("999") is None and not lsfg.set("999", "multiplier", 3)
    assert not lsfg.set("271590", "multiplier", 12) and not lsfg.set("271590", "dll", "x")
    path.write_text(LSFG.replace("version = 2", "version = 1"))
    assert lsfg.profile("271590") is None and not lsfg.set("271590", "multiplier", 3)
    assert "multiplier = 3" not in path.read_text()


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
    lsfg, _ = lsfg_at(tmp_path)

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
