"""A damaged settings file is put aside, never overwritten: what it held can still be recovered by hand."""
import json
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "bin")]
import atomic_json  # noqa: E402
import framegen  # noqa: E402
import history  # noqa: E402
import pads  # noqa: E402
import per_game  # noqa: E402
import tuning  # noqa: E402

DAMAGED = '{"version": 3, "layouts": {"42": {"til'


def _pads(folder):
    pads.Pads(str(folder / "pads.json")).save()
    return "pads.json"


def _per_game(folder):
    per_game.PerGame(str(folder / "per-game.json")).save()
    return "per-game.json"


def _history(folder):
    history.add(str(folder / "history.json"), {"appid": "1", "seconds": 5, "ended": 5})
    return "history.json"


def _tuning(folder):
    tuning.Store(str(folder)).save()
    return "tuning.json"


@pytest.mark.parametrize("use", [_pads, _per_game, _history, _tuning])
def test_a_damaged_file_is_put_aside_before_a_new_one_is_written(tmp_path, use):
    name = {_pads: "pads.json", _per_game: "per-game.json", _history: "history.json", _tuning: "tuning.json"}[use]
    (tmp_path / name).write_text(DAMAGED)
    assert use(tmp_path) == name
    json.loads((tmp_path / name).read_text())
    assert (tmp_path / (name + ".abime")).read_text() == DAMAGED


def test_a_missing_file_leaves_nothing_aside(tmp_path):
    for use in (_pads, _per_game, _history, _tuning):
        use(tmp_path)
    atomic_json.aside(str(tmp_path / "absent.json"))
    assert not list(tmp_path.glob("*.abime"))


def test_damaged_frame_generation_profiles_are_put_aside(tmp_path):
    engine = framegen.Framegen(str(tmp_path))
    Path(engine.folder).mkdir(parents=True, exist_ok=True)
    Path(engine.config).write_text("version = 2\n[[profile]]\nname = \"Jeu\nactive_in")
    assert engine.all() == {}
    assert Path(engine.config + ".abime").read_text().startswith("version = 2")


def test_the_screen_settings_and_the_map_are_put_aside_too(tmp_path):
    pytest.importorskip("gi")
    import modern_app
    app = modern_app.make(tmp_path)
    for name in ("config.json", "maps.json"):
        (tmp_path / name).write_text(DAMAGED)
    app._map_init()
    app.load_config()
    assert sorted(p.name for p in tmp_path.glob("*.abime")) == ["config.json.abime", "maps.json.abime"]


def test_a_number_out_of_bounds_only_costs_its_own_tile(tmp_path):
    good = {"kind": "act", "x": 0, "y": 0, "w": 4, "h": 4, "items": ["k:30"]}
    path = tmp_path / "pads.json"
    path.write_text(json.dumps({"version": 3, "layouts": {"42": {"tiles": [good, dict(good, x=float("inf"))]}, "43": {"tiles": [good]}}}))
    found = pads.Pads(str(path)).layouts
    assert len(found["42"]["tiles"]) == 1 and len(found["43"]["tiles"]) == 1
    path.write_text(json.dumps({"42": [{"keys": [float("inf")], "x": 0, "y": 0, "w": 1, "h": 1}, {"keys": [30], "x": 1, "y": 0, "w": 1, "h": 1}]}))
    assert len(pads.Pads(str(path)).layouts["42"]["tiles"]) == 1
