"""La limite réglable, dans le vrai script, sur une fausse batterie."""
import json
import os
import subprocess
import time
from pathlib import Path

SCRIPT = str(Path(__file__).resolve().parents[1] / "gleipnir/gleipnir")


def world(tmp_path, capacity):
    battery, usb, state = tmp_path / "ps/battery", tmp_path / "ps/qcom-battmgr-usb", tmp_path / "state"
    for folder in (battery, usb, state):
        folder.mkdir(parents=True)
    values = {"capacity": capacity, "status": "Charging", "current_now": 1500000, "voltage_now": 4000000, "temp": 300,
              "health": "Good", "constant_charge_current": 9000000, "constant_charge_current_max": 9000000}
    for name, value in values.items():
        (battery / name).write_text(f"{value}\n")
    (usb / "online").write_text("1\n")
    env = dict(os.environ, GLEIPNIR_PS_BASE=str(tmp_path / "ps"), GLEIPNIR_STATE_DIR=str(state), GLEIPNIR_KERNEL="k",
               GLEIPNIR_NO_SYSLOG="1", GLEIPNIR_ALLOW_NONROOT="1", GLEIPNIR_POLL_S="1", GLEIPNIR_SETTLE_S="30",
               GLEIPNIR_MIN_HOLD_S="0", GLEIPNIR_WAIT_S="1", GLEIPNIR_WAIT_STEP_DS="1", GLEIPNIR_HOLD_S="1")
    (state / "verified").write_text(f"node={battery}/constant_charge_current\nvalue=100000\nkernel=k\n")
    return battery / "constant_charge_current", env


def call(env, *args):
    """Popen et non run : la suite bloque subprocess.run pour ne jamais toucher au matériel (ici tout est faux)."""
    process = subprocess.Popen(["bash", SCRIPT, *args], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    out, _ = process.communicate(timeout=20)
    return process.returncode, out


def wait(node, wanted):
    for _ in range(100):
        if node.read_text().strip() == wanted:
            return True
        time.sleep(0.1)
    return False


def test_the_ceiling_is_read_and_bounded(tmp_path):
    _, env = world(tmp_path, 50)
    status = lambda: json.loads(call(env, "--status", "--json")[1])
    assert (status()["target"], status()["release_at"]) == (80, 77)
    assert call(env, "--set-target", "65")[0] == 0 and (status()["target"], status()["release_at"]) == (65, 62)
    for bad in ("59", "101", "x", ""):
        assert call(env, "--set-target", bad)[0] == 1
    assert status()["target"] == 65


def test_a_running_daemon_follows_the_slider(tmp_path):
    node, env = world(tmp_path, 70)
    daemon = subprocess.Popen(["bash", SCRIPT], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1.5)
        assert node.read_text().strip() == "9000000"  # 70 % sous la limite de 80 %
        call(env, "--set-target", "65")
        assert wait(node, "100000")  # charge coupée
        call(env, "--set-target", "100")
        assert wait(node, "9000000")  # plus de limite
    finally:
        daemon.terminate()
        daemon.wait(timeout=30)
