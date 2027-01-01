"""Mesures du tableau de bord. Elles ne tournent que tant qu'il est affiché.

FPS : gamescope envoie la durée de chaque image dans une file de messages SysV, destinée à la surcouche de
performance de Steam (mangoapp). On n'en prend que quelques-uns par seconde, pour ne pas la priver des siens.
GPU : le pilote msm publie le temps passé sur la puce dans /proc/<pid>/fdinfo (drm-engine-gpu).
Une mesure indisponible vaut None, et s'affiche « — ».
"""
from __future__ import annotations

import ctypes as C
import glob
import os
import shutil
import socket
import struct
import threading
import time
from collections import deque

HISTORY = 90            # points gardés pour les courbes (un par seconde)
FPS_STALE_S = 3.0
IPC_NOWAIT, MSG_NOERROR = 0o4000, 0o10000
GPU_PATH = "/sys/class/devfreq/3d00000.gpu"
BATTERY_PATH = "/sys/class/power_supply/battery"


def _read_int(path: str) -> int | None:
    try:
        with open(path, encoding="ascii") as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return None


def fan(root: str = "/sys/class/hwmon") -> tuple[int | None, int | None]:
    """(tours par minute, puissance du moteur en %). None pour ce que la console ne dit pas."""
    for path in sorted(glob.glob(f"{root}/hwmon*/fan1_input")):
        rpm = _read_int(path)
        if rpm is not None:
            pwm = _read_int(os.path.join(os.path.dirname(path), "pwm1"))
            return rpm, pwm * 100 // 255 if pwm is not None and 0 <= pwm <= 255 else None  # comme la page Jeu
    return None, None


def parse_frame(data: bytes) -> tuple[int, float] | None:
    """(pid de l'application, images par seconde) d'un message de gamescope, après son type.

    Champs serrés : version u32, pid u32, app_frametime_ns u64, deux octets FSR, visible_frametime_ns u64.
    """
    if len(data) < 26:
        return None
    pid, app = struct.unpack_from("=IQ", data, 4)
    visible = struct.unpack_from("=Q", data, 18)[0]
    for ns in (app, visible):
        if 1_000_000 <= ns <= 1_000_000_000:  # 1 à 1000 images/s ; sinon valeur sentinelle
            return pid, 1e9 / ns
    return None


def find_queue(table: str, comm_of=None) -> int | None:
    """L'identifiant de la file dont le dernier expéditeur est gamescope (contenu de /proc/sysvipc/msg)."""
    def read_comm(pid):
        try:
            with open(f"/proc/{pid}/comm", encoding="utf-8") as f:
                return f.read().strip()
        except OSError:
            return ""

    for line in table.splitlines()[1:]:
        fields = line.split()
        if len(fields) > 5 and (comm_of or read_comm)(fields[5]).startswith("gamescope"):
            return int(fields[1])
    return None


class _Message(C.Structure):
    _fields_ = [("mtype", C.c_long), ("data", C.c_char * 256)]


class FrameMeter:
    """Un fil à part : msgrcv attend la prochaine image, parfois longtemps (écran figé)."""

    def __init__(self) -> None:
        self.active = threading.Event()
        self.samples: deque = deque(maxlen=8)  # (instant, fps)
        self._thread = None
        self._libc = None
        self.pause = 0.35  # entre deux lectures ; plus long quand on regarde de loin en loin

    def start(self) -> None:
        self.active.set()
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="dash-fps", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self.active.clear()

    def read(self) -> float | None:
        now = time.monotonic()
        recent = [fps for at, fps in list(self.samples) if now - at < FPS_STALE_S]
        return sorted(recent)[len(recent) // 2] if recent else None

    def _receive(self, queue: int, flags: int) -> bytes | None:
        msg = _Message()
        size = self._libc.msgrcv(queue, C.byref(msg), 256, 1, flags | MSG_NOERROR)
        return bytes(C.string_at(C.addressof(msg) + _Message.data.offset, size)) if size > 0 else None

    def poll(self, queue: int, wait: bool = True) -> None:
        """Vide les messages en attente (personne ne les lit si la surcouche est absente), garde le dernier."""
        last = None
        for _ in range(4096):
            data = self._receive(queue, IPC_NOWAIT)
            if data is None:
                break
            last = data
        if last is None and wait:
            last = self._receive(queue, 0)
        frame = last and parse_frame(last)
        if frame and frame[0] != os.getpid():  # pas les images du clavier lui-même
            self.samples.append((time.monotonic(), frame[1]))

    def _run(self) -> None:
        try:
            self._libc = C.CDLL(None, use_errno=True)
            self._libc.msgrcv.restype = C.c_ssize_t
            self._libc.msgrcv.argtypes = [C.c_int, C.c_void_p, C.c_size_t, C.c_long, C.c_int]
        except (OSError, AttributeError):
            return
        while True:
            self.active.wait()
            queue = None
            try:
                with open("/proc/sysvipc/msg", encoding="ascii") as f:
                    queue = find_queue(f.read())
            except OSError:
                pass
            if queue is None:
                time.sleep(3.0)
                continue
            self.poll(queue)
            time.sleep(self.pause)


class GpuLoad:
    def __init__(self, proc: str = "/proc") -> None:
        self.proc = proc
        self.previous: dict = {}
        self.at = 0.0

    def clients(self) -> dict:
        found = {}
        for fd_dir in glob.glob(f"{self.proc}/[0-9]*/fd"):
            try:
                names = os.listdir(fd_dir)
            except OSError:
                continue  # processus d'un autre utilisateur
            for name in names:
                try:
                    if not os.readlink(f"{fd_dir}/{name}").startswith("/dev/dri/"):
                        continue
                    with open(f"{fd_dir}info/{name}", encoding="ascii") as f:
                        info = dict(line.split(":", 1) for line in f if ":" in line)
                    found[info["drm-client-id"].strip()] = int(info["drm-engine-gpu"].split()[0])
                except (OSError, KeyError, ValueError, IndexError):
                    continue
        return found

    def read(self, now: float) -> int | None:
        current = self.clients()
        previous, self.previous = self.previous, current
        elapsed, self.at = now - self.at, now
        common = current.keys() & previous.keys()
        if not common or not 0 < elapsed < 10:
            return None
        return min(100, max(0, round(sum(current[k] - previous[k] for k in common) / (elapsed * 1e7))))


class DashStats:
    def __init__(self) -> None:
        self.frames = FrameMeter()
        self.gpu = GpuLoad()
        self.history = {k: deque(maxlen=HISTORY) for k in ("cpu_load", "gpu_load", "cpu_temp", "gpu_temp", "fps")}
        self.data: dict = {}
        self._active = threading.Event()
        self._thread = None
        self._cores: dict = {}
        self._asked: tuple = (None, 1.0)  # (ce qu'il faut mesurer ou None pour tout, période)
        self._soon = 0                    # mesures à prendre vite : une charge se calcule entre deux
        self._wake = threading.Event()

    def set_active(self, on: bool, parts: frozenset | None = None, every: float = 1.0) -> None:
        """parts : seulement ces mesures (gpu, fps, fan, left, disk, net, uptime) ; None : toutes, pour la page Infos."""
        if on == self._active.is_set() and (not on or (parts, every) == self._asked):
            return
        if not on:
            self._active.clear()
            self.frames.stop()
            return
        self._asked, self._soon = (parts, every), 2
        self._active.set()
        self._wake.set()
        if parts is None or "fps" in parts:
            self.frames.pause = 0.35 if every <= 1.0 else FPS_STALE_S / 2
            self.frames.start()
        else:
            self.frames.stop()
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="dash-stats", daemon=True)
            self._thread.start()

    def cores(self) -> list[int]:
        loads = []
        try:
            with open("/proc/stat", encoding="ascii") as f:
                for line in f:
                    name, *values = line.split()
                    if not (name.startswith("cpu") and name[3:].isdigit()):
                        continue
                    values = [int(v) for v in values]
                    idle, total = values[3] + values[4], sum(values)
                    old_idle, old_total = self._cores.get(name, (idle, total))
                    self._cores[name] = (idle, total)
                    span = total - old_total
                    loads.append(max(0, min(100, round(100 * (1 - (idle - old_idle) / span)))) if span > 0 else 0)
        except (OSError, ValueError, IndexError):
            return []
        return loads

    def sample(self, base: dict, parts: frozenset | None = None) -> None:
        """base : les mesures déjà prises par HardwareStats (températures, charge, batterie)."""
        if parts is not None:
            takers = {"gpu": lambda: {"gpu_load": self.gpu.read(time.monotonic())}, "fps": lambda: {"fps": self.frames.read()}, "disk": self._disk,
                      "fan": lambda: dict(zip(("fan_rpm", "fan_pct"), fan())), "left": lambda: self._left(base), "net": self._net, "uptime": self._uptime}
            self.data = {key: value for part in parts for key, value in takers[part]().items()}
            return
        data = {"cores": self.cores(), "gpu_load": self.gpu.read(time.monotonic()), "fps": self.frames.read()}
        top = _read_int(f"{GPU_PATH}/max_freq")
        data["gpu_max_mhz"] = top // 1_000_000 if top else None
        data["fan_rpm"], data["fan_pct"] = fan()
        data.update(self._disk(), **self._left(base), **self._net(), **self._uptime())
        for key, ring in self.history.items():
            ring.append(data[key] if key in data else base.get(key))
        self.data = data

    @staticmethod
    def _disk() -> dict:
        try:
            disk = shutil.disk_usage(os.path.expanduser("~"))
            return {"disk_free": disk.free, "disk_total": disk.total}
        except OSError:
            return {"disk_free": None, "disk_total": None}

    @staticmethod
    def _left(base: dict) -> dict:
        now_c, full_c = _read_int(f"{BATTERY_PATH}/charge_now"), _read_int(f"{BATTERY_PATH}/charge_full")
        current = abs(_read_int(f"{BATTERY_PATH}/current_now") or 0)
        if now_c and current > 50_000 and base.get("bat_status") in ("Charging", "Discharging"):
            left = (full_c or now_c) - now_c if base["bat_status"] == "Charging" else now_c
            return {"bat_hours": max(0.0, left / current)}
        return {"bat_hours": None}

    @staticmethod
    def _net() -> dict:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("192.0.2.1", 9))  # aucun paquet envoyé : donne l'adresse sur le réseau local
                return {"ip": s.getsockname()[0]}
        except OSError:
            return {"ip": None}

    @staticmethod
    def _uptime() -> dict:
        try:
            with open("/proc/uptime", encoding="ascii") as f:
                return {"uptime_s": float(f.read().split()[0])}
        except (OSError, ValueError, IndexError):
            return {"uptime_s": None}

    def _run(self) -> None:
        while True:
            self._active.wait()
            self._wake.clear()
            parts, every = self._asked
            try:
                self.sample(self.source(), parts)
            except Exception:  # une mesure qui échoue ne doit pas arrêter les suivantes
                pass
            self._soon = max(0, self._soon - 1)
            self._wake.wait(min(1.0, every) if self._soon else every)

    source = staticmethod(dict)  # remplacé par HardwareStats.get_stats
