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


def test_two_files_of_the_same_name_arriving_together_are_both_kept(tmp_path):
    (tmp_path / "x.bin.part").write_text("à moi")                              # un fichier de l'utilisateur, jamais touché
    (tmp_path / "x.bin").write_text("déjà là")

    def slow(f):
        f.write(b"premier")
        assert kvm_files.arrive(str(tmp_path), "x.bin", lambda g: g.write(b"second")) == str(tmp_path / "x (2).bin")
    assert kvm_files.arrive(str(tmp_path), "x.bin", slow) == str(tmp_path / "x (3).bin")
    with pytest.raises(OSError):
        kvm_files.arrive(str(tmp_path), "x.bin", lambda f: (_ for _ in ()).throw(OSError("envoi interrompu")))
    assert {p.name: p.read_text() for p in tmp_path.iterdir()} == {
        "x.bin.part": "à moi", "x.bin": "déjà là", "x (2).bin": "second", "x (3).bin": "premier"}
    assert (tmp_path / "x (2).bin").stat().st_mode & 0o777 == 0o644


def test_a_very_long_name_with_accents_still_arrives(tmp_path):
    name = kvm_files.safe_name("é" * 300 + ".jpeg")
    assert name.endswith(".jpeg") and len(name.encode()) <= 220
    assert kvm_files.arrive(str(tmp_path), name, lambda f: None) and kvm_files.arrive(str(tmp_path), name, lambda f: None)


def test_what_an_interrupted_transfer_left_is_removed(home):
    import time
    folder, copies = home / "Downloads/OmniThor", home / ".local/share"
    folder.mkdir()
    copies.mkdir(parents=True)
    old, new, mine = folder / ".omnithor-a.part", folder / ".omnithor-b.part", folder / "film.part"
    for path in (old, new, mine, copies / ".omnithor-c.zip"):
        path.touch()
    for path in (old, mine, copies / ".omnithor-c.zip"):
        os.utime(path, (time.time() - 7200,) * 2)
    kvm_files.sweep()
    assert not old.exists() and new.exists() and mine.exists() and not (copies / ".omnithor-c.zip").exists()


def test_turning_remote_control_off_leaves_no_half_sent_file_anywhere(tmp_path):
    """Sent to an SD card: the program leaves without waiting for the thread that receives."""
    import threading
    started, end = threading.Event(), threading.Event()

    def fill(f):
        f.write(b"x" * 1000)
        started.set()
        end.wait(5)
    one = threading.Thread(target=lambda: pytest.raises(OSError, kvm_files.arrive, str(tmp_path), "film.mkv", fill))
    one.start()
    started.wait(5)
    try:
        kvm_files.abandon()
        assert list(tmp_path.iterdir()) == []
    finally:
        end.set()
        one.join()
    assert list(tmp_path.iterdir()) == []
    kvm_files.arrive(str(tmp_path), "film.mkv", lambda f: None)
    kvm_files.abandon()
    assert [p.name for p in tmp_path.iterdir()] == ["film.mkv"]


def test_a_name_in_another_encoding_does_not_block_its_folder(home):
    folder = home / "Downloads/OmniThor"
    folder.mkdir()
    (folder / "bon.txt").write_text("ok")
    with open(os.fsencode(str(folder)) + b"/caf\xe9.txt", "w") as f:
        f.write("ancien")
    assert [e["name"] for e in kvm_files.listing("")["entries"]] == ["bon.txt"]   # la page ne saurait pas demander l'autre
    out = io.BytesIO()
    kvm_files.write_zip(str(folder), out)
    with zipfile.ZipFile(io.BytesIO(out.getvalue())) as z:
        assert sorted(z.namelist()) == ["OmniThor/bon.txt", "OmniThor/caf\ufffd.txt"]
