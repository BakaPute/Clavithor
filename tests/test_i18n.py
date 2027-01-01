"""Langues et claviers."""
import ast
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bin"))

import i18n  # noqa: E402
import i18n_web  # noqa: E402
import keyboard_layout as kl  # noqa: E402
from kvm_page import PAGE  # noqa: E402


def test_every_line_has_all_languages_and_keeps_its_blanks():
    for table in (i18n.T, i18n_web.TEXTS, i18n_web.PARTS):
        for french, others in table.items():
            assert len(others) == 4 and all(others), french
            assert all(o.count("{}") == french.count("{}") for o in others), french


def test_texts_drawn_on_the_bottom_screen_are_translated():
    """Toute phrase française avec accent ou de plusieurs mots passée à l'écran doit être dans la table."""
    missing = []
    for name in ("ui", "page_map", "page_pads", "page_share", "page_aod", "zonepick"):
        for node in ast.walk(ast.parse((ROOT / f"bin/{name}.py").read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) in (
                    "text", "say", "tf", "Widget", "card", "_sure", "_r_note", "_r_select", "_r_switch", "_r_button", "_r_shown"):
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        v = arg.value
                        if re.search(r"[éèàçÉÊ]| [a-zé]{3,}", v) and v not in i18n.T:
                            missing.append(v)
    assert not missing


@pytest.mark.parametrize("name", list(kl.LAYOUTS))
def test_each_layout_types_the_whole_alphabet_once(name):
    rows = kl.create_qwerty_rows(name)
    labels = [k.label for row in rows for k in row]
    assert all(labels.count(c) == 1 for c in "abcdefghijklmnopqrstuvwxyz1234567890" if name != "fr" or c.isalpha())
    codes = [k.code for row in rows for k in row]
    assert len(codes) == len(set(codes))


def test_system_language_prefers_steam(tmp_path):
    assert i18n.system_language(str(tmp_path), {"LANG": "de_DE.UTF-8"}) == "de"
    assert i18n.system_language(str(tmp_path), {"LANG": "pt_BR.UTF-8"}) == "en"
    (tmp_path / ".steam").mkdir()
    (tmp_path / ".steam/registry.vdf").write_text('"Registry" { "language"\t\t"french" }')
    assert i18n.system_language(str(tmp_path), {"LANG": "de_DE.UTF-8"}) == "fr"
    assert i18n.choose("it", "fr") == "it" and i18n.choose("auto", "fr") == "fr"


def test_system_layout_comes_from_the_session_file(tmp_path):
    assert kl.system_layout(str(tmp_path / "absent")) == "fr"
    (tmp_path / "k.conf").write_text("XKB_DEFAULT_LAYOUT=de\n")
    assert kl.system_layout(str(tmp_path / "k.conf")) == "de"


def test_web_page_is_left_alone_in_french():
    assert i18n_web.translate(PAGE, "fr") == PAGE
    english = i18n_web.translate(PAGE, "en")
    assert '<html lang="en">' in english and "Sign in" in english and english.count("</body>") == 1


def test_every_action_of_the_keys_page_has_its_translation():
    import pad_items
    names = [*pad_items.MOUSE.values(), *pad_items.MOVES.values(), *pad_items.TURNS.values(), *pad_items.STICK.values(), *pad_items.ACTIONS.values(),
             *(n for n, _ in (*pad_items.MEDIA, *pad_items.READY)), *(t for _, name, note, _ in pad_items.TYPES for t in (name, note))]
    assert [n for n in names if n not in i18n.T and n != "Alt + Tab"] == []


def _messages(name):
    """Les phrases des erreurs d'un module, telles qu'elles arrivent à l'écran."""
    found = set()
    for node in ast.walk(ast.parse((ROOT / f"bin/{name}.py").read_text(encoding="utf-8"))):
        if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call):
            for arg in node.exc.args:
                arg = arg.values[-1] if isinstance(arg, ast.BoolOp) else arg      # « erreur reçue, ou phrase »
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    found.add(arg.value)
    return found


def test_errors_shown_on_the_bottom_screen_are_translated():
    for name in ("peer", "settings_backup", "tuning", "framegen", "mirror", "kvm_media"):
        assert [m for m in _messages(name) if m not in i18n.T] == [], name


def test_errors_shown_on_the_web_page_are_translated():
    for name in ("saves", "kvm_media"):
        assert [m for m in _messages(name) if m not in i18n_web.TEXTS and m not in i18n_web.PARTS] == [], name


def test_errors_with_a_detail_are_translated_too():
    said = "Module de capture introuvable pour PipeWire 1.6.2-1.fc45. Internet est-il actif ? No match"
    assert i18n.tr(said, "en") == "Capture module not found for PipeWire 1.6.2-1.fc45. Is the Internet on? No match"
    assert i18n.tr("manette introuvable parmi : a, b", "de").startswith("Controller nicht gefunden") and i18n.tr(said, "fr") == said
    assert i18n.tr("Module vidéo « x » introuvable. Internet est-il actif ? ", "es").startswith("Módulo de vídeo «x»")
    assert i18n.tr("Un jeu {} quelconque", "en") == "Un jeu {} quelconque"
