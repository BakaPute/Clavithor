"""What runs as administrator: files it writes for the user, the fan settings it gives back, the tests it must not lose."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "bin")]
import tuning  # noqa: E402


def test_the_original_fan_settings_survive_a_power_cut(tmp_path, monkeypatch):
    """Cut between the two files: the values from before must still be known, whichever was written last."""
    config, saved = tmp_path / "power.conf", tmp_path / "saved.json"
    original = "[profile.balanced]\ngpu_max = 0.50\nfan_curve = moderate\n"
    config.write_text(original)
    run = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0)  # noqa: E731
    curve = {"fan": [30] * 6, "custom": None}
    nothing = {"fan": None, "custom": None}
    real = tuning._write

    def cut(path, text, *more):
        if path == str(config):
            raise KeyboardInterrupt
        real(path, text, *more)
    for before, asked in ((nothing, curve), (curve, nothing)):
        tuning.apply(before, str(config), str(saved), run=run)
        monkeypatch.setattr(tuning, "_write", cut)
        with pytest.raises(KeyboardInterrupt):
            tuning.apply(asked, str(config), str(saved), run=run)
        monkeypatch.setattr(tuning, "_write", real)
        tuning.apply(nothing, str(config), str(saved), run=run)
        assert "omnithor" not in config.read_text() and "moderate" in config.read_text()
        assert json.loads(saved.read_text()) == {}


def test_removing_the_plugin_gives_armada_its_fan_back(tmp_path):
    config, saved = tmp_path / "power.conf", tmp_path / "saved.json"
    config.write_text("[profile.balanced]\ngpu_max = 0.50\n")
    calls = []
    run = lambda cmd, **kw: calls.append(cmd[1:]) or subprocess.CompletedProcess(cmd, 0)  # noqa: E731
    tuning.apply({"fan": [30] * 6, "custom": {"cpu": "large", "gpu": 60}}, str(config), str(saved), run=run)
    tuning.give_back(str(config), str(saved), run=run)
    assert "omnithor" not in config.read_text() and "0.50" in config.read_text() and not saved.exists()
    calls.clear()
    tuning.give_back(str(config), str(saved), run=run)                         # rien n'avait été changé : ne toucher à rien
    assert calls == []


def test_the_uninstaller_carries_what_gives_the_fan_back(tmp_path, monkeypatch):
    import asyncio
    from test_driver_sync import build_plugin, load
    home, plugin = tmp_path / "home", tmp_path / "plugins/omnithor"
    home.mkdir()
    build_plugin(plugin)
    for name in ("tuning.py", "atomic_json.py"):
        (plugin / "driver/bin" / name).write_text((ROOT / "bin" / name).read_text())
    module, ran = load(home, plugin), []
    monkeypatch.setattr(module, "_run", lambda cmd, timeout=0: ran.append(cmd))
    one = module.Plugin()
    import shutil
    shutil.rmtree(plugin)                                                      # la boutique efface le dossier avant de prévenir
    asyncio.run(one._uninstall())
    folder = Path(ran[0][3]).parent
    assert (folder / "tuning.py").read_text() == (ROOT / "bin/tuning.py").read_text() and (folder / "atomic_json.py").is_file()
    assert folder.stat().st_mode & 0o777 == 0o700
    done = subprocess.Popen(["python3", "-I", "-B", "-c", module.GIVE_BACK.replace("tuning.give_back()", "print(tuning.SAVED)"), str(folder)],
                            stdout=subprocess.PIPE, text=True).communicate(timeout=20)[0]
    assert done.strip() == tuning.SAVED and "give_back" in module.CLEANUP and "give_back" in (ROOT / "uninstall.sh").read_text()


@pytest.fixture
def module(tmp_path):
    from test_driver_sync import build_plugin, load
    home, plugin = tmp_path / "home", tmp_path / "plugins/omnithor"
    home.mkdir()
    build_plugin(plugin)
    return load(home, plugin)


def test_the_administrator_never_writes_through_a_link_left_in_the_home(tmp_path, module):
    target, bin_dir = tmp_path / "etc-passwd", module.APP_DIR / "bin"
    target.write_text("racine")
    bin_dir.mkdir(parents=True)
    (bin_dir / "engine.py.tmp").symlink_to(target)
    changed = module._sync_driver()
    assert not changed["errors"] and target.read_text() == "racine"
    assert (bin_dir / "engine.py").read_text() == "X = 1\n" and not (bin_dir / "engine.py").is_symlink()
    assert (bin_dir / "thor_app.py").stat().st_mode & 0o777 == 0o755


def test_the_administrator_never_writes_in_a_folder_behind_a_link(tmp_path, module, monkeypatch):
    """« ~/.config/systemd/user » made a link to « /etc/systemd/system » would hand a system service over to the user."""
    from types import SimpleNamespace
    system = tmp_path / "etc-systemd"
    system.mkdir()
    units = module.HOME / ".config/systemd"
    units.mkdir(parents=True)
    (units / "user").symlink_to(system)
    mine, real = module.HOME.stat(), module.Path.stat
    owner = SimpleNamespace(st_uid=mine.st_uid + 1, st_gid=mine.st_gid)        # ici, « root » est celui qui lance le test
    monkeypatch.setattr(module.Path, "stat", lambda self, **how: owner if self == module.HOME else real(self, **how))
    for name in ("chown", "fchown"):
        monkeypatch.setattr(module.os, name, lambda *a, **how: None)
    changed, done = module._sync_driver(), module._first_setup()
    assert list(system.iterdir()) == [] and any("omnithor.service" in e for e in changed["errors"]) and any("reveil.conf" in e for e in done["errors"])
    assert (module.APP_DIR / "bin/engine.py").is_file()                        # le reste est installé


def test_a_home_folder_moved_elsewhere_by_its_user_still_works(tmp_path, module):
    moved = tmp_path / "carte"
    moved.mkdir()
    (module.HOME / ".local").mkdir(exist_ok=True)
    (module.HOME / ".local/share").symlink_to(moved)
    assert module._sync_driver()["errors"] == []
    assert (moved / "omnithor/bin/engine.py").is_file()


def test_the_administrator_never_gives_away_a_file_behind_a_link(tmp_path, module, monkeypatch):
    from types import SimpleNamespace
    given, elsewhere = [], tmp_path / "etc"
    elsewhere.mkdir()
    (elsewhere / "shadow").touch()
    settings = module.CONFIG_PATH.parent
    settings.parent.mkdir(parents=True)
    settings.symlink_to(elsewhere)
    monkeypatch.setattr(module.os, "chown", lambda path, uid, gid, **how: given.append((path, how)))
    mine = module.HOME.stat()
    owner = SimpleNamespace(st_uid=mine.st_uid + 1, st_gid=mine.st_gid)
    monkeypatch.setattr(module, "ADMIN", mine.st_uid)                          # ici, « root » est celui qui lance le test
    module._own_settings(settings, owner)
    assert given == []
    settings.unlink()
    settings.mkdir()
    (settings / "config.json").touch()
    (settings / "lien").symlink_to(elsewhere / "shadow")
    module._own_settings(settings, owner)
    assert all(how.get("follow_symlinks") is False for _, how in given)
    assert "config.json" in [os.path.basename(str(p)) for p, _ in given]


@pytest.mark.parametrize("linked", [".config", ".config/omnithor"])
def test_a_link_to_the_administrator_s_folders_in_the_home_is_refused(tmp_path, module, monkeypatch, linked):
    """Decky's plugins are in the home too, and belong to the administrator: owning them means running as administrator."""
    from types import SimpleNamespace
    given, plugins = [], module.HOME / "homebrew/plugins"
    (plugins / "omnithor").mkdir(parents=True)
    (plugins / "omnithor/main.py").write_text("à l'administrateur")
    link = module.HOME / linked
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(plugins if linked == ".config" else plugins / "omnithor")
    mine = module.HOME.stat()
    owner = SimpleNamespace(st_uid=mine.st_uid + 1, st_gid=mine.st_gid)        # ici, « root » est celui qui lance le test
    monkeypatch.setattr(module, "ADMIN", mine.st_uid)
    for name in ("chown", "fchown"):
        monkeypatch.setattr(module.os, name, lambda *a, **how: given.append(a))
    with pytest.raises(OSError):
        os.close(module._user_folder(module.CONFIG_PATH.parent, owner))
    module._own_settings(module.CONFIG_PATH.parent, owner)
    assert given == [] and sorted(os.listdir(plugins / "omnithor")) == ["main.py"]


def test_the_panel_never_saves_through_a_link_to_a_system_folder(tmp_path, module, monkeypatch):
    from types import SimpleNamespace
    system, settings = tmp_path / "etc", module.CONFIG_PATH.parent
    system.mkdir(), settings.parent.mkdir(parents=True, exist_ok=True)
    settings.symlink_to(system)
    mine, real = module.HOME.stat(), module.Path.stat
    other = SimpleNamespace(st_uid=mine.st_uid + 1, st_gid=mine.st_gid, st_mode=mine.st_mode)
    with monkeypatch.context() as m:
        m.setattr(module.Path, "stat", lambda self, **how: other if self == module.HOME else real(self, **how))
        module._save_config({"a": 1})
    assert list(system.iterdir()) == []
    settings.unlink()
    settings.mkdir()
    module._save_config({"a": 1})
    assert json.loads(module.CONFIG_PATH.read_text()) == {"a": 1}


def test_requests_in_a_folder_that_is_not_the_user_s_are_left_alone(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import root_service
    system = tmp_path / "etc"
    system.mkdir()
    (system / "tuning-request.json").write_text("{}")
    (tmp_path / ".config").mkdir()
    (tmp_path / ".config/omnithor").symlink_to(system)
    real = os.stat
    other = SimpleNamespace(st_uid=real(tmp_path).st_uid + 1, st_gid=0)
    monkeypatch.setattr(root_service.os, "stat", lambda path, **how: other if path == str(tmp_path) else real(path, **how))
    assert not root_service.step(str(tmp_path), SimpleNamespace(do=None))
    assert sorted(os.listdir(system)) == ["tuning-request.json"]


@pytest.mark.parametrize("was_on", [True, False])
def test_a_charge_test_cut_short_is_finished_at_the_next_start(tmp_path, was_on):
    """Decky restarted in the middle of the test: the limit must come back, and the screen must not say « running » forever."""
    import charge
    calls = []

    def run(cmd, **kw):
        calls.append(" ".join(map(str, cmd)))
        if "--test" in cmd:
            raise SystemExit                                                   # tout le module est arrêté ici
        return subprocess.CompletedProcess(cmd, 0, "active\n" if "is-active" in cmd and was_on else "", "")
    make = lambda: charge.Charge(ROOT / "gleipnir", run=run, binary=tmp_path / "bin/gleipnir",  # noqa: E731
                                 units=tmp_path / "units", state=tmp_path / "state")
    first = make()
    first._copy()
    (tmp_path / "state").mkdir()
    first.out.write_text("")
    first._start = lambda *a: None                                             # tué : il n'a rien pu remettre
    with pytest.raises(SystemExit):
        first._test()
    assert charge.verdict(first.out) == "running"
    calls.clear()
    after = make()
    after.resume()
    assert charge.verdict(after.out) == "aborted"
    assert any(c == "systemctl start gleipnir.service" for c in calls) == was_on
    assert any(c.endswith("--restore") for c in calls) != was_on
    calls.clear()
    after.resume()
    assert calls == []


@pytest.mark.parametrize("mark", [None, "", "0"])
def test_a_working_charge_limit_is_not_lifted_by_an_old_test(tmp_path, mark):
    """Cut under an older version, which left no mark: the service already holds the limit, nothing may lift it behind its back."""
    import charge
    calls = []

    def run(cmd, **kw):
        calls.append(" ".join(map(str, cmd)))
        return subprocess.CompletedProcess(cmd, 0, "active\n" if "is-active" in cmd else "", "")
    one = charge.Charge(ROOT / "gleipnir", run=run, binary=tmp_path / "g", units=tmp_path, state=tmp_path)
    one.binary.touch()
    one.out.write_text("-- baseline\n")
    if mark is not None:
        one.mark.write_text(mark)
    one.resume()
    assert not any("--restore" in c for c in calls) and charge.verdict(one.out) == "aborted" and not one.mark.exists()


def test_a_charge_test_still_running_is_left_alone(tmp_path):
    import charge
    calls = []
    one = charge.Charge(ROOT / "gleipnir", run=lambda cmd, **kw: calls.append(cmd), binary=tmp_path / "g", units=tmp_path, state=tmp_path)
    one.out.write_text("-- baseline\n")
    with one._hold():
        one.resume()
    assert calls == [] and charge.verdict(one.out) == "running"


def test_turning_the_charge_limit_off_waits_for_the_battery_to_be_released(tmp_path):
    """The daemon takes up to half a minute to give the charge back; systemd waits 90 s for it."""
    import charge
    waits = {}

    def run(cmd, timeout=None, **kw):
        waits[" ".join(map(str, cmd))] = timeout
        return subprocess.CompletedProcess(cmd, 0, "", "")
    charge.Charge(ROOT / "gleipnir", run=run, binary=tmp_path / "g", units=tmp_path, state=tmp_path).disable()
    assert waits["systemctl disable --now gleipnir.service"] >= 100


def test_the_administrator_part_leaves_when_decky_died_during_its_start(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import root_service
    parent, turns = [100], []

    class Slow:
        def __init__(self, *a): pass
        def refresh(self): parent[0] = 1                                       # Decky s'arrête pendant ce temps
        def resume(self): pass
        def do(self, *a): pass
        def start(self): pass
        def stop(self): pass
        def step(self): pass
        def close(self): pass
    monkeypatch.setattr(root_service, "os", SimpleNamespace(getppid=lambda: parent[0], path=os.path, stat=os.stat))
    for module, name in ((root_service.charge, "Charge"), (root_service.rgb, "Lights"), (root_service.boost, "Boost"), (root_service.gamepad, "Relay")):
        monkeypatch.setattr(module, name, Slow)
    monkeypatch.setattr(root_service, "lend_brightness", lambda *a: None)
    monkeypatch.setattr(root_service.signal, "signal", lambda *a: None)

    def sleep(_):
        turns.append(1)
        assert len(turns) < 3, "still running without Decky"
    monkeypatch.setattr(root_service.time, "sleep", sleep)
    root_service.main(str(tmp_path), str(tmp_path))


def test_the_screen_is_still_served_when_an_old_charge_test_cannot_be_cleaned(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import root_service
    served, turns, tried = [], [], []

    class Part:
        def __init__(self, *a): pass
        def resume(self):
            tried.append(1)
            raise subprocess.TimeoutExpired("gleipnir", 200)
        refresh = do = start = stop = step = close = lambda self, *a: None
    monkeypatch.setattr(root_service, "os", SimpleNamespace(getppid=lambda: 1 if len(turns) >= 15 else 100, path=os.path, stat=os.stat))
    for module, name in ((root_service.charge, "Charge"), (root_service.rgb, "Lights"), (root_service.boost, "Boost"), (root_service.gamepad, "Relay")):
        monkeypatch.setattr(module, name, Part)
    monkeypatch.setattr(root_service, "lend_brightness", lambda *a: None)
    monkeypatch.setattr(root_service.signal, "signal", lambda *a: None)
    monkeypatch.setattr(root_service, "step", lambda *a: served.append(1))
    monkeypatch.setattr(root_service.time, "sleep", lambda _: turns.append(1))
    root_service.main(str(tmp_path), str(tmp_path))
    assert len(served) == 15 and len(tried) == 2


def test_the_administrator_part_is_started_again_when_it_dies(tmp_path, module, monkeypatch):
    import asyncio
    (module.PLUGIN_DIR / "plugin.json").write_text("{}")

    class Dead:
        def poll(self): return 1
        def terminate(self): pass

    class Alive(Dead):
        def poll(self): return None
    started = []
    monkeypatch.setattr(module, "_start_root_service", lambda: started.append(1) or Alive())
    one = module.Plugin()
    one._service = Dead()

    async def scenario():
        watch = asyncio.create_task(one._watch_removal(0.01))
        await asyncio.sleep(0.2)
        assert started == [1]                                                  # une fois, puis il vit
        await one._unload()
        await asyncio.sleep(0.1)
        assert started == [1] and one._service is None                         # arrêté exprès : on ne le relance pas
        watch.cancel()
    asyncio.run(scenario())


def test_a_fan_choice_and_a_charge_choice_do_not_erase_each_other(tmp_path):
    from types import SimpleNamespace
    import root_service
    folder = tmp_path / ".config/omnithor"
    store = tuning.Store(str(folder))
    store.send_charge("enable")
    folder.joinpath("tuning.json").unlink(missing_ok=True)
    store.send()                                                               # dans la même seconde
    fan, charge = [], []
    real = tuning.serve.__defaults__
    tuning.serve.__defaults__ = (fan.append, None)
    try:
        root_service.step(str(tmp_path), SimpleNamespace(do=lambda *a: charge.append(a)))
    finally:
        tuning.serve.__defaults__ = real
    assert fan == [{"fan": None, "custom": None}] and charge == [("enable", 80, False)]
    assert store.answer()["ok"] and store.answer()["ok"] and store.answer() is None and not store.waiting


def test_a_refusal_is_told_even_when_another_request_followed(tmp_path):
    store = tuning.Store(str(tmp_path))
    store.send_charge("enable")
    store.send()

    def refuse(*a):
        raise RuntimeError("non")
    tuning.serve(store.charge_path, store.charge_result, None, charge=refuse)
    assert store.answer()["error"] == "non"
    assert store.waiting and not store.pending() == []                         # l'autre attend toujours


def test_system_tools_never_get_deckys_own_libraries(module, monkeypatch):
    seen = []
    for name in ("LD_LIBRARY_PATH", "PYTHONHOME", "_MEIPASS2"):
        monkeypatch.setenv(name, "/tmp/_MEI123")
    monkeypatch.setattr(module.subprocess, "run", lambda cmd, env=None, **kw: seen.append(env) or subprocess.CompletedProcess(cmd, 0, "", ""))
    one = module.Plugin()
    one._run_systemctl("start")
    one._user_systemctl("stop", "x.service")
    assert len(seen) == 2 and all(env["XDG_RUNTIME_DIR"] == "/run/user/1000" for env in seen)
    assert not [k for env in seen for k in env if k.startswith(("LD_", "PYTHON", "_MEI"))]


@pytest.mark.parametrize("answers", [True, False])
def test_new_files_are_always_loaded_after_an_update(tmp_path, module, monkeypatch, answers):
    """A bottom screen too busy to answer is still running the old files: « start » alone would leave it there."""
    import asyncio
    actions = []
    monkeypatch.setattr(module, "_is_running", lambda: answers)
    monkeypatch.setattr(module, "_legacy", lambda: None)
    monkeypatch.setattr(module, "_start_root_service", lambda: None)
    monkeypatch.setattr(module, "ETC", tmp_path)
    one = module.Plugin()
    monkeypatch.setattr(one, "_run_systemctl", lambda action, unit="omnithor.service": actions.append((action, unit)) or True)
    asyncio.run(one._main())
    assert ("restart", "omnithor.service") in actions and ("start", "omnithor.service") not in actions
    assert (("enable", "omnithor.service") in actions) != answers
    actions.clear()
    asyncio.run(one._main())                                                   # rien de neuf
    assert ("restart", "omnithor.service") not in actions


def test_a_second_stop_request_does_not_cut_the_cleanup(tmp_path):
    """Decky may ask twice: the controller, the Wi-Fi and the lights must all be given back."""
    code = f"""
import os, signal, sys, time
sys.path.insert(0, {str(ROOT / "bin")!r})
import root_service as r
class Part:
    def __init__(self, *a): pass
    refresh = resume = start = step = do = lambda self, *a: None
    def close(self): os.kill(os.getpid(), signal.SIGTERM); time.sleep(0.05); print("manette", flush=True)
    def stop(self): print("rendu", flush=True)
r.charge.Charge = r.rgb.Lights = r.boost.Boost = r.gamepad.Relay = Part
r.lend_brightness = lambda *a: None
r.time.sleep = lambda s: os.kill(os.getpid(), signal.SIGTERM) if s == 1.0 else None
r.main({str(tmp_path)!r}, {str(tmp_path)!r})
"""
    with subprocess.Popen([sys.executable, "-B", "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as one:
        out, err = one.communicate(timeout=20)
    assert out.split() == ["manette", "rendu", "rendu"], err
