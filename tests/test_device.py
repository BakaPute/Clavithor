"""La Thor Lite a ses deux écrans inversés, et une console neuve n'a pas encore de luminosité enregistrée."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))
import device  # noqa: E402
import root_service  # noqa: E402


def test_the_lite_has_its_panels_swapped(tmp_path):
    model = tmp_path / "model"
    model.write_bytes(b"AYN Thor Lite\0")
    assert device.is_lite(str(model))
    model.write_bytes(b"AYN Thor\0")
    assert not device.is_lite(str(model)) and not device.is_lite(str(tmp_path / "absent"))
    thor, lite = device.panels(False), device.panels(True)
    assert thor["top_connector"] == "DSI-2" and thor["bottom_backlight"].endswith("ae94000.dsi.0")
    assert lite["top_connector"] == thor["bottom_connector"] and lite["bottom_backlight"] == thor["top_backlight"]


def test_the_saved_brightness_is_created_and_lent(tmp_path):
    (tmp_path / "brightness").write_text("102\n")
    (tmp_path / "max_brightness").write_text("255\n")
    saved, me = tmp_path / "saved", os.getuid()
    root_service.lend_brightness(me, str(saved), str(tmp_path))
    assert saved.read_text() == "40\n"
    saved.write_text("70\n")
    root_service.lend_brightness(me, str(saved), str(tmp_path))
    assert saved.read_text() == "70\n"  # jamais remplacée
    other = tmp_path / "other"
    root_service.lend_brightness(me, str(other), str(tmp_path / "absent"))
    assert not other.exists()  # pas d'écran du bas : rien n'est créé
    if me == 0:
        root_service.lend_brightness(1234, str(saved), str(tmp_path))
        assert saved.stat().st_uid == 1234
        link = tmp_path / "link"
        link.symlink_to(tmp_path / "brightness")
        root_service.lend_brightness(1234, str(link), str(tmp_path))
        assert (tmp_path / "brightness").stat().st_uid == 0  # un lien n'est pas suivi
