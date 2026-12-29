#!/usr/bin/env python3
"""Start the bottom screen driver inside Plasma Desktop Mode (run from ~/.config/autostart)."""
import os
import subprocess
import sys
from pathlib import Path


def systemctl(*args: str) -> int:
    return subprocess.run(["systemctl", "--user", *args], check=False).returncode


if __name__ == "__main__":
    if systemctl("is-active", "--quiet", "gamescope-session-plus@steam.service") == 0:
        sys.exit(0)  # still in Game Mode: the touch-master service handles the screen there
    systemctl("stop", "touch-master.service")
    env = dict(os.environ, RATATOSKR_DESKTOP="1", GDK_BACKEND="x11", PYTHONUNBUFFERED="1")
    app = str(Path(__file__).with_name("thor_app.py"))
    os.execve(sys.executable, [sys.executable, app], env)
