"""L'écran du haut n'est filmé que par un programme à la fois ; le contrôle à distance donne ses images aux cases."""
import fcntl
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import top_feed  # noqa: E402


@pytest.fixture(autouse=True)
def runtime(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    return tmp_path


def test_remote_control_waits_until_the_tiles_have_let_go():
    tiles = [top_feed.Lock(), top_feed.Lock()]
    assert all(t.take(fcntl.LOCK_SH) for t in tiles) and not top_feed.claimed()   # plusieurs cases filment ensemble
    writer = top_feed.Writer()
    assert not writer.claim(0.0) and top_feed.claimed()                           # demandé, pas encore obtenu

    def let_go():
        time.sleep(0.2)
        for t in tiles:
            t.drop()
    threading.Thread(target=let_go).start()
    assert writer.claim(2.0)
    late = top_feed.Lock()
    assert not late.take(fcntl.LOCK_SH)                                           # une case ouverte plus tard lit ses images
    writer.release()
    assert late.take(fcntl.LOCK_SH) and not top_feed.claimed()


def test_a_program_that_dies_does_not_keep_the_screen(runtime):
    import os
    import subprocess
    code = "import sys,os; sys.path.insert(0, sys.argv[1]); import top_feed; w = top_feed.Writer(); print(w.claim(), flush=True); sys.stdin.read()"
    bin_dir = str(Path(top_feed.__file__).parent)
    proc = subprocess.Popen([sys.executable, "-c", code, bin_dir], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    assert proc.stdout.readline().strip() == "True"
    proc.kill()
    proc.wait()
    old = time.time() - 60
    os.utime(runtime / "omnithor-top-claim", (old, old))
    assert not top_feed.claimed() and top_feed.Lock().take(fcntl.LOCK_SH)


def test_a_frozen_remote_control_loses_the_screen(runtime):
    """Il garde le verrou, mais ne reçoit plus d'images : sa demande vieillit."""
    import os
    writer = top_feed.Writer()
    assert writer.claim() and top_feed.claimed()
    old = time.time() - top_feed.CLAIM_S - 1
    os.utime(runtime / "omnithor-top-claim", (old, old))
    assert not top_feed.claimed() and not top_feed.Lock().take(fcntl.LOCK_SH)
    writer._beat_at = 0.0
    writer.beat()                                                                 # les images reviennent
    assert top_feed.claimed()
    top_feed.forget()
    assert not top_feed.claimed()


def test_the_pictures_travel_whole_and_once(runtime):
    writer, reader = top_feed.Writer(), top_feed.Reader()
    assert reader.get() is None and not writer.due(False)                         # aucune case : rien à déposer
    (runtime / "omnithor-mirror-1-1").touch()
    writer._look_at = 0.0
    assert writer.due(False)
    writer.put(b"a" * 6000, "NV12", 64, 32, [0, 4096], [128, 128])
    assert reader.get() == (b"a" * 6000, "NV12", 64, 32, [0, 4096], [128, 128]) and reader.get() is None
    writer.put(b"b" * 9000, "BGRx", 48, 40, [0], [192])                           # plus grande : un nouveau fichier
    assert reader.get() == (b"b" * 9000, "BGRx", 48, 40, [0], [192])
    time.sleep(0.05)
    assert not writer.due(True)                                                   # écran immobile : déjà vue
    (runtime / "omnithor-mirror-1-2").touch()
    writer._look_at = 0.0
    assert writer.due(True)                                                       # sauf par la case qui vient de s'ouvrir
    writer.close()
    assert reader.get() is None


def test_pictures_come_back_when_the_same_capture_starts_again(runtime):
    """Top screen, then bottom only, then top again: the tiles must see the pictures again."""
    writer, reader = top_feed.Writer(), top_feed.Reader()
    writer.put(b"a" * 6000, "NV12", 64, 32, [0, 4096], [128, 128])
    assert reader.get()
    writer.close()
    writer.put(b"b" * 6000, "NV12", 64, 32, [0, 4096], [128, 128])
    assert (runtime / "omnithor-top-feed").exists() and reader.get()[0] == b"b" * 6000
