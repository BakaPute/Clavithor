"""Fichiers de la page web : ce qu'on peut voir, prendre et déposer."""
import io
import os
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import kvm_files  # noqa: E402


@pytest.fixture
def home(tmp_path, monkeypatch):
    base = tmp_path / "home"
    (base / "Downloads").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(base))
    monkeypatch.setattr(kvm_files, "system_dir", lambda kind, fallback: str(base / fallback))
    monkeypatch.setattr(kvm_files, "cards", lambda: [])
    return base


def test_a_deleted_exchange_folder_comes_back(home):
    folder = home / "Downloads/OmniThor"
    assert kvm_files.listing("")["path"] == str(folder) and folder.is_dir()
    folder.rmdir()
    assert kvm_files.listing("")["entries"] == [] and folder.is_dir()


def test_nothing_hidden_or_outside_can_be_reached(home, tmp_path):
    (tmp_path / "secret").write_text("x")
    (home / ".ssh").mkdir()
    (home / ".ssh/id").write_text("x")
    (home / "sortie").symlink_to(tmp_path / "secret")
    (home / "clef").symlink_to(home / ".ssh")
    (home / "jeux").mkdir()
    for path in ("/etc/passwd", str(tmp_path), str(home / ".ssh"), str(home / ".ssh/id"), str(home / "sortie"),
                 str(home / "clef/id"), str(home / "../secret"), "relatif", "", str(home) + "\0", str(home) + "-voisin"):
        assert kvm_files.allowed(path) is None, path
    assert kvm_files.allowed(str(home)) == str(home)
    seen = kvm_files.listing(str(home))
    assert [e["name"] for e in seen["entries"]] == ["Downloads", "jeux"] and seen["parent"] is None


def test_steam_screenshots_are_one_list_although_their_folder_is_hidden(home):
    assert "steam" not in [p["id"] for p in kvm_files.listing("")["places"]]
    for n, app in enumerate(("220", "49520")):
        d = home / f".local/share/Steam/userdata/7/760/remote/{app}/screenshots"
        (d / "thumbnails").mkdir(parents=True)
        (d / f"{app}.jpg").write_bytes(b"i")
        os.utime(d / f"{app}.jpg", (n, n))
    seen = kvm_files.listing("steam")
    assert [e["name"] for e in seen["entries"]] == ["49520.jpg", "220.jpg"] and not seen["writable"]
    assert kvm_files.allowed(seen["entries"][0]["path"])
    assert not kvm_files.allowed(str(home / ".local/share/Steam/userdata/7"))


def test_a_folder_leaves_as_a_zip_without_its_hidden_files(home):
    d = home / "Sauvegardes"
    (d / "a").mkdir(parents=True)
    (d / "a/é.sav").write_bytes(b"partie")
    (d / ".cache").write_text("x")
    (d / "lien").symlink_to("/etc/passwd")

    class Pipe(io.RawIOBase):  # une connexion : ni retour en arrière, ni position
        data = b""

        def writable(self):
            return True

        def write(self, b):
            self.data += bytes(b)
            return len(b)
    out = Pipe()
    kvm_files.write_zip(str(d), out)
    z = zipfile.ZipFile(io.BytesIO(out.data))
    assert z.testzip() is None and z.namelist() == ["Sauvegardes/a/é.sav"]
    assert z.read("Sauvegardes/a/é.sav") == b"partie"


def test_a_name_already_taken_is_kept(home):
    (home / "x.sav").write_text("1")
    assert kvm_files.free_path(str(home), "x.sav").endswith("x (2).sav")


def test_a_home_reached_through_a_link_still_opens_on_its_own_folder(tmp_path, monkeypatch):
    """Sur Armada, /home est un lien vers /var/home."""
    (tmp_path / "var/home/armada/Downloads").mkdir(parents=True)
    (tmp_path / "home").symlink_to(tmp_path / "var/home")
    base = tmp_path / "home/armada"
    monkeypatch.setenv("HOME", str(base))
    monkeypatch.setattr(kvm_files, "system_dir", lambda kind, fallback: str(base / fallback))
    monkeypatch.setattr(kvm_files, "cards", lambda: [])
    seen = kvm_files.listing("")
    assert seen["path"] == seen["places"][0]["path"] and seen["writable"]
