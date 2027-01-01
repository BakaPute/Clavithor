"""Sauvegarde des réglages, des parties, et échange entre deux Thor."""
import json
import os
import socket
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import framegen  # noqa: E402
import peer  # noqa: E402
import saves  # noqa: E402
import settings_backup as sb  # noqa: E402


# -- réglages -----------------------------------------------------------------------------------------------
def test_settings_travel_without_the_remote_control_secrets(tmp_path):
    here, there = tmp_path / "ici", tmp_path / "la-bas"
    (here / "kvm").mkdir(parents=True)
    (here / "kvm/key.pem").write_text("secret")
    (here / "ui.json").write_text('{"accent": "Rose"}')
    (here / "per-game.json").write_text('{"games": {"1": {"fan": 0}}, "usual": {"fan": 1}, "active": "1"}')
    path = sb.make(str(here), str(tmp_path / "echange"), 0)
    assert not any("kvm" in n or "key" in n for n in zipfile.ZipFile(path).namelist())
    (tmp_path / "echange/autre.zip").write_bytes(b"pas un zip")
    assert sb.listing(str(tmp_path / "echange")) == [path]
    sb.restore(path, str(there))
    assert json.loads((there / "ui.json").read_text()) == {"accent": "Rose"}
    assert json.loads((there / "per-game.json").read_text()) == {"games": {"1": {"fan": 0}}, "usual": None, "active": None}
    assert " à " in sb.label(path)


@pytest.mark.parametrize("content", [{}, {sb.MARK: '{"omnithor": 2}'}, {sb.MARK: "[]"}, {sb.MARK: '{"omnithor": 1}', "ui.json": "{"}])
def test_a_wrong_file_changes_nothing(tmp_path, content):
    path = tmp_path / "x.zip"
    with zipfile.ZipFile(path, "w") as z:
        for name, text in content.items():
            z.writestr(name, text)
    with pytest.raises(ValueError):
        sb.restore(str(path), str(tmp_path / "la"))
    assert not (tmp_path / "la").exists()


def test_a_backup_writes_only_the_files_it_should(tmp_path):
    path = tmp_path / "x.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(sb.MARK, '{"omnithor": 1}')
        z.writestr("../dehors.json", "{}")
        z.writestr("kvm/key.pem", "x")
        z.writestr("config.json", '{"a": 1}')
    sb.restore(str(path), str(tmp_path / "la"))
    assert [p.name for p in tmp_path.rglob("*") if p.is_file()] == ["x.zip", "config.json"]


def test_lsfg_profiles_are_rewritten_for_this_console(tmp_path):
    there, here = framegen.Framegen(str(tmp_path / "a")), framegen.Framegen(str(tmp_path / "b"))
    text = there.render({"42": dict(framegen.DEFAULTS, name="Jeu", multiplier=3)})
    assert here.adopt(text) and here.all() == {"42": 3}
    assert not here.adopt("n'importe quoi") and here.all() == {"42": 3}


def test_settings_are_put_back_all_together_or_not_at_all(tmp_path, monkeypatch):
    here, there = tmp_path / "ici", tmp_path / "la-bas"
    for folder, accent in ((here, "Rose"), (there, "Vert")):
        folder.mkdir()
        (folder / "config.json").write_text(json.dumps({"mode": accent}))
        (folder / "ui.json").write_text(json.dumps({"accent": accent}))
    (here / "maps.json").write_text("{}")
    path, real = sb.make(str(here), str(tmp_path / "echange"), 0), sb.atomic_json.write_json_atomic

    def full(target, data, *more):
        if target.endswith("maps.json"):
            raise OSError(28, "No space left on device")
        real(target, data, *more)
    monkeypatch.setattr(sb.atomic_json, "write_json_atomic", full)
    with pytest.raises((ValueError, OSError)):
        sb.restore(path, str(there))
    assert json.loads((there / "config.json").read_text()) == {"mode": "Vert"} and json.loads((there / "ui.json").read_text()) == {"accent": "Vert"}
    assert not (there / "maps.json").exists()


def test_one_file_that_cannot_be_put_back_does_not_lose_the_others(tmp_path, monkeypatch):
    here, there = tmp_path / "ici", tmp_path / "la"
    here.mkdir(), there.mkdir()
    names = ("config.json", "ui.json", "pads.json")
    for name in names:
        (here / name).write_text('{"a": "nouveau"}')
        (there / name).write_text('{"a": "ancien"}')
    path, real, stuck = sb.make(str(here), str(tmp_path / "copies"), 0), os.replace, []

    def replace(src, dst, **how):
        if str(src).endswith(".avant") and not stuck:
            stuck.append(os.path.basename(str(dst)))
            raise OSError("disque en panne")
        real(src, dst, **how)

    def put(found, settings):
        for name in names:
            (there / name).unlink()
            (there / name).write_text('{"a": "nouveau"}')
        raise OSError("disque plein")
    monkeypatch.setattr(sb, "_put", put)
    monkeypatch.setattr(sb.os, "replace", replace)
    with pytest.raises(OSError, match="disque plein"):
        sb.restore(path, str(there))
    assert stuck and all("ancien" in (there / n).read_text() for n in names if n not in stuck)
    assert "ancien" in (there / (stuck[0] + ".avant")).read_text()             # celui-là reste à côté, pas perdu


def test_a_disk_still_full_while_putting_settings_back_loses_nothing(tmp_path, monkeypatch):
    """Nothing can be written any more, not even the old content: it must still be there, whole."""
    import builtins
    here, there = tmp_path / "ici", tmp_path / "la-bas"
    for folder, accent in ((here, "Rose"), (there, "Vert")):
        (folder / sb.BACKS).mkdir(parents=True)
        (folder / "config.json").write_text(json.dumps({"mode": accent}))
        (folder / sb.BACKS / "a.png").write_text(accent)
    (here / sb.BACKS / "b.png").write_text("plus de place")
    path, real = sb.make(str(here), str(tmp_path / "echange"), 0), builtins.open

    def full(target, mode="r", *more, **how):
        if full.now and "w" in mode:
            raise OSError(28, "No space left on device")
        full.now = full.now or "b.png" in str(target) and "w" in mode
        if full.now:
            raise OSError(28, "No space left on device")
        return real(target, mode, *more, **how)
    full.now = False
    monkeypatch.setattr(builtins, "open", full)
    with pytest.raises(OSError):
        sb.restore(path, str(there))
    monkeypatch.undo()
    assert json.loads((there / "config.json").read_text()) == {"mode": "Vert"} and (there / sb.BACKS / "a.png").read_text() == "Vert"
    assert sorted(p.name for p in there.rglob("*") if p.is_file()) == ["a.png", "config.json"]


@pytest.mark.parametrize("harm", ["bits", "infini"])
def test_a_damaged_backup_is_refused_in_plain_words(tmp_path, harm):
    path = tmp_path / "x.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(sb.MARK, '{"omnithor": 1}')
        z.writestr("ui.json", json.dumps({"a": float("inf")} if harm == "infini" else {str(i): i * 7919 for i in range(400)}))
    if harm == "bits":
        with zipfile.ZipFile(path) as z:
            at = z.getinfo("ui.json").header_offset + 60
        data = bytearray(path.read_bytes())
        data[at:at + 40] = b"\xff" * 40
        path.write_bytes(data)
    with pytest.raises(ValueError, match="Ce fichier n'est pas une sauvegarde d'OmniThor"):
        sb.restore(str(path), str(tmp_path / "la"))


# -- parties ------------------------------------------------------------------------------------------------
@pytest.fixture
def console(tmp_path):
    steam = tmp_path / ".local/share/Steam"
    user = steam / "steamapps/compatdata/42/pfx/drive_c/users/steamuser"
    for name, text in (("Documents/Jeu/partie1.sav", "un"), ("AppData/Local/Jeu/reglages.ini", "r"), ("AppData/Local/Temp/gros.tmp", "x"),
                       ("AppData/Roaming/Microsoft/x", "x")):
        (user / name).parent.mkdir(parents=True, exist_ok=True)
        (user / name).write_text(text)
    (steam / "userdata/7/42/remote").mkdir(parents=True)
    (steam / "userdata/7/42/remote/nuage.dat").write_text("n")
    (steam / "steamapps/appmanifest_42.acf").write_text('"name" "Jeu"')
    (user / "Documents/lien").symlink_to("/etc")
    return tmp_path, user


def test_going_back_restores_the_exact_state_and_can_be_undone(console):
    home, user = console
    first = saves.make("42", str(home))
    with zipfile.ZipFile(saves.path_of("42", first, str(home))) as z:
        assert z.namelist() == ["cloud/7/nuage.dat", "pc/AppData/Local/Jeu/reglages.ini", "pc/Documents/Jeu/partie1.sav"]
    (user / "Documents/Jeu/partie1.sav").write_text("deux")
    (user / "Documents/Jeu/partie2.sav").write_text("nouvelle")
    before = saves.restore("42", first, str(home), None)
    assert (user / "Documents/Jeu/partie1.sav").read_text() == "un" and not (user / "Documents/Jeu/partie2.sav").exists()
    assert (user / "AppData/Local/Temp/gros.tmp").exists()  # pas copié, donc pas touché
    saves.restore("42", before, str(home), None)
    assert (user / "Documents/Jeu/partie1.sav").read_text() == "deux" and (user / "Documents/Jeu/partie2.sav").exists()
    game = saves.overview(str(home), "42")[0]
    assert game["name"] == "Jeu" and game["running"] and [c["before"] for c in game["copies"]].count(True) == 2


def test_a_running_game_is_left_alone(console):
    home, user = console
    first = saves.make("42", str(home))
    (user / "Documents/Jeu/partie1.sav").write_text("deux")
    with pytest.raises(saves.SavesError):
        saves.restore("42", first, str(home), "42")
    assert (user / "Documents/Jeu/partie1.sav").read_text() == "deux"


def test_only_the_latest_copies_are_kept(console):
    home, _ = console
    made = [saves.make("42", str(home), now=1_000_000 + i * 60) for i in range(saves.KEPT + 3)]
    assert [c["id"] for c in saves.copies("42", str(home))] == made[::-1][:saves.KEPT]


@pytest.mark.parametrize("name", ["../../.bashrc", "pc/../../x", "/etc/passwd", "pc//x", "autre/a/b", "pc/Documents\\..\\x"])
def test_a_trapped_zip_from_the_pc_is_refused(console, name):
    home, _ = console
    path = home / "recu.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(name, "x")
    with pytest.raises(saves.SavesError):
        saves.adopt("42", str(path), str(home))


def test_a_copy_from_another_console_comes_back(console):
    home, user = console
    path = home / "recu.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("pc/Documents/Jeu/partie1.sav", "ailleurs")
        z.writestr("cloud/999/nuage.dat", "autre compte")
    ident = saves.adopt("42", str(path), str(home))
    saves.restore("42", ident, str(home), None)
    assert (user / "Documents/Jeu/partie1.sav").read_text() == "ailleurs"
    assert (home / ".local/share/Steam/userdata/7/42/remote/nuage.dat").read_text() == "n"  # ce dossier n'était pas dans la copie
    assert saves.path_of("42", "../../x", str(home)) is None and saves.path_of("../42", ident, str(home)) is None


def test_going_back_to_the_oldest_copy_does_not_delete_it(console):
    """The safety copy made just before pushed the oldest ones out, including the one being restored."""
    home, user = console
    save = user / "Documents/Jeu/partie1.sav"
    made = []
    for i in range(saves.KEPT):
        save.write_text(f"avant {i}")
        made.append(saves.make("42", str(home), now=1_000_000 + i * 60, before=True))
    save.write_text("maintenant")
    kept = saves.restore("42", made[0], str(home), None)
    assert save.read_text() == "avant 0" and saves.path_of("42", kept, str(home)) and saves.path_of("42", made[0], str(home))


def test_a_damaged_copy_changes_nothing(console):
    home, user = console
    first = saves.make("42", str(home))
    path = saves.path_of("42", first, str(home))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        z.writestr("cloud/7/nuage.dat", "ancien nuage")
        z.writestr("pc/Documents/Jeu/partie1.sav", "ancienne partie")
    data = Path(path).read_bytes()
    Path(path).write_bytes(data.replace(b"ancienne partie", b"ancienne parXXe"))
    with pytest.raises(saves.SavesError):
        saves.restore("42", first, str(home), None)
    assert (home / ".local/share/Steam/userdata/7/42/remote/nuage.dat").read_text() == "n"
    assert (user / "Documents/Jeu/partie1.sav").read_text() == "un"
    assert not list(home.rglob("*.omnithor"))
    received = home / "recu.zip"
    received.write_bytes(Path(path).read_bytes())
    with pytest.raises(saves.SavesError):                                      # refusé dès son arrivée du PC
        saves.adopt("42", str(received), str(home))


def test_a_full_disk_while_going_back_changes_nothing(console, monkeypatch):
    home, user = console
    first = saves.make("42", str(home))
    save, cloud = user / "Documents/Jeu/partie1.sav", home / ".local/share/Steam/userdata/7/42/remote/nuage.dat"
    save.write_text("deux")
    cloud.write_text("deux")
    real, count = saves.shutil.copyfileobj, []

    def full(source, target, *size):
        count.append(1)
        if len(count) == 3:
            raise OSError(28, "No space left on device")
        real(source, target, *size)
    monkeypatch.setattr(saves.shutil, "copyfileobj", full)
    monkeypatch.setattr(saves, "make", lambda *a, **k: "copie")                # la copie de sécurité, elle, est passée
    with pytest.raises(saves.SavesError):
        saves.restore("42", first, str(home), None)
    assert save.read_text() == cloud.read_text() == "deux" and not list(home.rglob("*.omnithor"))


def test_a_save_being_written_is_copied_again(console, monkeypatch):
    home, user = console
    save, real, count = user / "Documents/Jeu/partie1.sav", zipfile.ZipFile.write, []

    def busy(self, source, name):
        real(self, source, name)
        if source == str(save):
            count.append(1)
            if len(count) <= writes[0]:
                save.write_text("x" * (10 + len(count)))                       # le jeu enregistre à cet instant
    monkeypatch.setattr(zipfile.ZipFile, "write", busy)
    monkeypatch.setattr(saves, "AGAIN_S", 0.01, raising=False)
    writes = [1]
    made = saves.make("42", str(home))
    with zipfile.ZipFile(saves.path_of("42", made, str(home))) as z:
        assert z.read("pc/Documents/Jeu/partie1.sav").decode() == save.read_text() and len(count) == 2
    writes[0], count[:] = 99, []
    with pytest.raises(saves.SavesError):
        saves.make("42", str(home))
    assert [c["id"] for c in saves.copies("42", str(home))] == [made] and not list(home.rglob("*.part"))


# -- entre deux Thor ----------------------------------------------------------------------------------------
def test_a_log_written_all_the_time_does_not_prevent_the_copy(console, monkeypatch):
    """Unity games write « Player.log » next to their saves for as long as they run."""
    home, user = console
    log, real = user / "AppData/LocalLow/Studio/Jeu/Player.log", zipfile.ZipFile.write
    log.parent.mkdir(parents=True)
    log.write_text("x")

    def busy(self, source, name):
        real(self, source, name)
        if source == str(log):
            log.write_text(log.read_text() + "x")
    monkeypatch.setattr(zipfile.ZipFile, "write", busy)
    monkeypatch.setattr(saves, "AGAIN_S", 0)
    ident = saves.make("42", str(home))
    with zipfile.ZipFile(saves.path_of("42", ident, str(home))) as z:
        assert any(n.endswith("partie1.sav") for n in z.namelist())


@pytest.mark.parametrize("back", [True, False])
def test_a_save_being_replaced_is_never_missing_from_a_copy(console, monkeypatch, back):
    """The game deletes its save, then writes the new one: a copy made in between must wait for it, or refuse."""
    home, user = console
    save, real = user / "Documents/Jeu/partie1.sav", saves.files
    for other in list(real("42", str(home)).values()):
        if other != str(save):
            os.unlink(other)
    looks = []

    def files(appid, where):
        found = real(appid, where)
        looks.append(1)
        if len(looks) == 1:
            save.unlink()
        elif len(looks) == 2 and back:
            save.write_text("neuve")                                           # revenue juste après qu'on a regardé
        return found
    monkeypatch.setattr(saves, "files", files)
    monkeypatch.setattr(saves, "AGAIN_S", 0)
    if not back:
        with pytest.raises(saves.SavesError):
            saves.make("42", str(home))
        assert saves.copies("42", str(home)) == []
        return
    with zipfile.ZipFile(saves.path_of("42", saves.make("42", str(home)), str(home))) as z:
        assert [z.read(n) for n in z.namelist()] == [b"neuve"]


@pytest.fixture
def receiver(tmp_path):
    cert, key, folder = tmp_path / "c.pem", tmp_path / "k.pem", tmp_path / "recus"
    folder.mkdir()
    subprocess.check_call(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=OmniThor",
                           "-keyout", str(key), "-out", str(cert)], stderr=subprocess.DEVNULL)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    one = peer.Receiver(port=port, folder=lambda: str(folder), certificate=lambda: (str(cert), str(key)))
    one.start()
    yield one, folder, tmp_path
    one.stop()


def test_a_file_and_a_text_cross_over(receiver):
    one, folder, tmp = receiver
    sent = tmp / "é partie.bin"
    sent.write_bytes(os.urandom(700_000))
    parts = []
    sender = peer.Sender("127.0.0.1", one.port)
    sender.login(one.code)
    sender.file(str(sent), parts.append)
    sender.file(str(sent))
    sender.text("bonjour é")
    assert sorted(p.name for p in folder.iterdir()) == ["é partie (2).bin", "é partie.bin"]
    assert (folder / "é partie.bin").read_bytes() == sent.read_bytes() and parts[-1] == 1.0
    assert one.text == "bonjour é"


def test_the_reason_of_a_refusal_reaches_the_other_console(receiver, monkeypatch):
    one, folder, tmp = receiver
    sender = peer.Sender("127.0.0.1", one.port)
    sender.login(one.code)
    (tmp / "gros").write_bytes(bytes(40 << 20))
    monkeypatch.setattr(peer.os, "statvfs", lambda path: os.statvfs_result((4096, 4096, 10, 1, 1, 1, 1, 1, 0, 255)))
    with pytest.raises(OSError, match="Pas assez de place sur l'autre Thor"):
        sender.file(str(tmp / "gros"))


def test_a_console_reopened_at_once_can_be_found(receiver):
    import time
    one, _, _ = receiver
    port, found, end = one.port, [], time.monotonic() + 6
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as busy:              # la réception précédente, pas encore refermée
        one.stop()
        time.sleep(1.4)
        busy.bind(("0.0.0.0", port))
        time.sleep(0.3)
        one.start()
        time.sleep(0.3)
    while not found and time.monotonic() < end:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(0.3)
            s.sendto(peer.HELLO, ("127.0.0.1", port))
            try:
                found = s.recv(200)
            except OSError:
                time.sleep(0.1)
    assert found and json.loads(found)["port"] == port


def test_wrong_codes_close_the_door(receiver):
    one, folder, tmp = receiver
    (tmp / "x").write_text("x")
    wrong = "000000" if one.code != "000000" else "111111"
    with pytest.raises(OSError):
        peer.Sender("127.0.0.1", one.port).file(str(tmp / "x"))     # sans code
    for _ in range(peer.TRIES):
        with pytest.raises(OSError):
            peer.Sender("127.0.0.1", one.port).login(wrong)
    assert not one.open and not list(folder.iterdir())


def test_the_answer_to_one_question_is_useless_for_another(receiver):
    one, _, _ = receiver
    sender = peer.Sender("127.0.0.1", one.port)
    nonce = sender._post("/nonce", b"", 0)["nonce"]
    body = json.dumps({"nonce": nonce, "proof": peer.proof(one.code, sender._der, nonce)}).encode()
    assert sender._post("/hello", body, len(body))["token"]
    with pytest.raises(OSError):
        sender._post("/hello", body, len(body))                      # rejouée
    fake = json.dumps({"nonce": "x", "proof": peer.proof(one.code, b"autre certificat", "x")}).encode()
    with pytest.raises(OSError):
        sender._post("/hello", fake, len(fake))


def test_the_other_console_is_found(receiver):
    one, _, _ = receiver
    found = peer.discover(1.5, port=one.port, where=("127.0.0.1",))
    assert [(f["address"], f["port"]) for f in found] in ([("127.0.0.1", one.port)], [])  # [] si c'est notre propre adresse
    one.stop()
    assert peer.discover(0.4, port=one.port, where=("127.0.0.1",)) == []
