"""Tableau de bord : lecture des FPS (vraie file SysV) et de la charge graphique."""
import ctypes as C
import os
import struct
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "bin"), str(Path(__file__).resolve().parent)]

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


def test_the_fan_gives_its_speed_and_its_power(tmp_path):
    assert ds.fan(str(tmp_path)) == (None, None)
    other, fan = tmp_path / "hwmon1", tmp_path / "hwmon4"
    other.mkdir()
    (other / "pwm1").write_text("200")  # une puissance sans moteur : ce n'est pas le ventilateur
    assert ds.fan(str(tmp_path)) == (None, None)
    fan.mkdir()
    (fan / "fan1_input").write_text("3240\n")
    assert ds.fan(str(tmp_path)) == (3240, None)  # puissance inconnue : rien d'inventé
    for pwm, percent in (("0", 0), ("105", 41), ("255", 100), ("300", None), ("x", None)):
        (fan / "pwm1").write_text(pwm)
        assert ds.fan(str(tmp_path)) == (3240, percent)


def test_the_stats_page_shows_the_fan_power_only_when_it_is_known(tmp_path, monkeypatch):
    import types
    from collections import deque

    import cairo
    import modern_app
    app, drawn = modern_app.make(tmp_path, "dash"), []
    monkeypatch.setattr(modern_app.ui, "text", lambda cr, s, *a, **k: drawn.append(s))
    app.prefs["accent"] = "Cyan"
    app.stats = types.SimpleNamespace(get_stats=lambda: {})
    for data, expected in (({"fan_rpm": 3240, "fan_pct": 41}, "3240 tr/min · 41 %"), ({"fan_rpm": 3240, "fan_pct": None}, "3240 tr/min"), ({}, None)):
        drawn.clear()
        app.dash = types.SimpleNamespace(data=data, history={k: deque() for k in ("cpu_load", "gpu_load", "cpu_temp", "gpu_temp", "fps")})
        monkeypatch.setattr(modern_app.ui.i18n, "current", "fr")
        app._draw_dash(cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 1240, 1080)))
        found = [s for s in drawn if "tr/min" in s]
        assert found == ([f"Ventilateur {expected}"] if expected else [])
