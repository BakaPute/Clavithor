"""Tableau de bord : lecture des FPS (vraie file SysV) et de la charge graphique."""
import ctypes as C
import os
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))

import dash_stats as ds  # noqa: E402


def message(pid, app_ns, visible_ns=0):
    return struct.pack("=IIQBBQ", 1, pid, app_ns, 0, 0, visible_ns) + bytes(8)


def test_frame_message():
    assert ds.parse_frame(message(42, 16_666_667)) == (42, pytest.approx(60.0, 0.01))
    assert ds.parse_frame(message(42, 2**64 - 1, 33_333_333)) == (42, pytest.approx(30.0, 0.01))
    assert ds.parse_frame(message(42, 2**64 - 1, 0)) is None
    assert ds.parse_frame(b"court") is None


def test_queue_is_the_one_gamescope_writes_to():
    table = "key msqid perms cbytes qnum lspid lrpid\n1 7 666 0 0 100 0\n-1 9 666 0 0 200 0\n"
    assert ds.find_queue(table, {"100": "autre", "200": "gamescope-wl"}.get) == 9
    assert ds.find_queue(table, lambda pid: "autre") is None


def test_reads_frames_from_a_real_message_queue():
    libc = C.CDLL(None, use_errno=True)
    queue = libc.msgget(0, 0o1000 | 0o600)  # file privée
    if queue < 0:
        pytest.skip("pas de files SysV ici")
    try:
        meter = ds.FrameMeter()
        meter._libc = libc
        libc.msgrcv.restype = C.c_ssize_t
        libc.msgrcv.argtypes = [C.c_int, C.c_void_p, C.c_size_t, C.c_long, C.c_int]

        def send(pid, ns):
            body = message(pid, ns)
            raw = C.create_string_buffer(struct.pack("l", 1) + body)
            assert libc.msgsnd(queue, raw, len(body), 0o4000) == 0

        for ns in (100_000_000, 50_000_000, 25_000_000):  # le dernier message en attente compte
            send(42, ns)
        meter.poll(queue, wait=False)
        assert meter.read() == pytest.approx(40.0, 0.01)
        meter.samples.clear()
        send(os.getpid(), 16_000_000)  # nos propres images ne comptent pas
        meter.poll(queue, wait=False)
        assert meter.read() is None
    finally:
        libc.msgctl(queue, 0, None)


def test_gpu_load_from_fdinfo(tmp_path):
    fd = tmp_path / "12" / "fd"
    info = tmp_path / "12" / "fdinfo"
    fd.mkdir(parents=True)
    info.mkdir()
    for n in ("3", "4"):  # deux descripteurs du même client : comptés une fois
        os.symlink("/dev/dri/renderD128", fd / n)
    gpu = ds.GpuLoad(str(tmp_path))

    def at(ns, now):
        for n in ("3", "4"):
            (info / n).write_text(f"pos:\t0\ndrm-client-id:\t5\ndrm-engine-gpu:\t{ns} ns\n")
        return gpu.read(now)

    assert at(1_000_000_000, 100.0) is None  # il faut deux mesures
    assert at(1_600_000_000, 101.0) == 60


def test_missing_measures_are_none(monkeypatch):
    stats = ds.DashStats()
    monkeypatch.setattr(ds.glob, "glob", lambda pattern: [])
    stats.sample({"cpu_load": 10, "cpu_temp": 50, "gpu_temp": 40})
    assert stats.data["fps"] is None and stats.data["gpu_load"] is None and stats.data["fan_rpm"] is None
    assert list(stats.history["cpu_temp"]) == [50]
