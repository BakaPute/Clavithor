"""L'affichage de l'écran du haut n'est pas toujours « :0 »."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import displays  # noqa: E402


@pytest.mark.parametrize("noted,bottom,alive,expected", [
    (":0", ":1", (0, 1, 2), ":0"),
    (":1", ":0", (0, 1, 2), ":1"),      # le bas a démarré le premier
    (None, ":0", (0, 1, 2), ":1"),      # pas encore noté : celui qui n'est pas en bas
    (":0", ":0", (0, 1), ":1"),         # note d'une session précédente
    (":3", ":0", (0, 1), ":1"),         # affichage disparu
    (None, None, (0,), ":0"),           # mode bureau
    (None, None, (), ":0"),
])
def test_the_top_screen_is_found(tmp_path, noted, bottom, alive, expected):
    sockets = tmp_path / "x"
    sockets.mkdir()
    for number in alive:
        (sockets / f"X{number}").touch()
    (sockets / "autre").touch()
    if noted:
        (tmp_path / "gamescope-environment").write_text(f"DISPLAY={noted}\nGAMESCOPE_WAYLAND_DISPLAY=gamescope-0\n")
    if bottom:
        (tmp_path / "armada-bottom-env").write_text(f"unset A\nDISPLAY={bottom}\nWAYLAND_DISPLAY=gamescope-secondary\n")
    assert displays.top(str(tmp_path), str(sockets)) == expected


def test_nothing_assumes_display_zero_any_more():
    folder = Path(__file__).resolve().parent.parent / "bin"
    guilty = [f.name for f in folder.glob("*.py") if f.name != "displays.py" and ('":0"' in f.read_text(encoding="utf-8").replace("(\":0\") comme", ""))]
    assert guilty == []
