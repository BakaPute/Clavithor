"""La manette de la Thor, commandée depuis l'écran du bas.

Un appui est écrit dans la manette physique elle-même (/dev/input/eventN), par la partie administrateur : le noyau le
transmet comme un vrai bouton, à Armada puis à Steam puis au jeu, qui ne voit donc pas de deuxième joueur.
InputPlumber a bien une commande pour cela, SendEvent, mais jusqu'à la 0.83 au moins elle plante à chaque appel (un
envoi « bloquant » dans une tâche asynchrone) et ne répond jamais. Il n'y a donc pas de gyroscope ici.
Sticks : -1 à 1, vers le bas = positif."""
from __future__ import annotations

import fcntl
import glob
import json
import math
import os
import queue
import select
import socket
import stat
import struct
import threading
import time

import pad_items
from finger import EV_ABS, EV_KEY, EV_SYN, EVENT

STICKS = {"L": "Gamepad:Axis:LeftStick", "R": "Gamepad:Axis:RightStick"}
TRIGGERS = {"L": "LeftTrigger", "R": "RightTrigger"}
WAYS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
AGAIN_S = 0.1        # un stick tenu est redemandé : sans nouvelles, la partie administrateur le relâche
EVENTS = {*STICKS.values(), *(f"Gamepad:Trigger:{t}" for t in TRIGGERS.values()), *(f"Gamepad:Button:{b}" for b in pad_items.BUTTONS)}
RELAY = "/run/omnithor-pad.sock"
HEAR = ("", "alone", "shared")  # écouter la vraie manette : non, seul (le jeu ne reçoit rien), ou en même temps que le jeu

# Les codes du pilote rsinput. BTN_NORTH et BTN_WEST y sont donnés par leur place, et Armada les échange (carte « ayn2 »)
KEYS = {"South": 0x130, "East": 0x131, "West": 0x133, "North": 0x134, "LeftBumper": 0x136, "RightBumper": 0x137, "Select": 0x13A,
        "Start": 0x13B, "Guide": 0x13C, "LeftStick": 0x13D, "RightStick": 0x13E, "QuickAccess": 0x116,
        "DPadUp": 0x220, "DPadDown": 0x221, "DPadLeft": 0x222, "DPadRight": 0x223}
AXES = {STICKS["L"]: (0x00, 0x01), STICKS["R"]: (0x03, 0x04), "Gamepad:Trigger:LeftTrigger": (0x02,), "Gamepad:Trigger:RightTrigger": (0x05,)}
SOUTH = 0x130


def allowed(event, value) -> bool:
    """Ce que la partie administrateur accepte de transmettre : des boutons et des axes de manette, rien d'autre."""
    if not isinstance(event, str) or event not in EVENTS:
        return False
    if event.startswith("Gamepad:Button:"):
        return isinstance(value, bool)
    numbers = value if isinstance(value, (list, tuple)) else [value]
    return len(numbers) == len(AXES[event]) and all(isinstance(n, (int, float)) and not isinstance(n, bool) and -1 <= n <= 1 for n in numbers)


def _has(bits: str, code: int) -> bool:
    """Un bit d'un fichier « capabilities » : des mots de 64 bits en hexadécimal, le plus grand d'abord."""
    words = bits.split()[::-1]
    return code // 64 < len(words) and bool(int(words[code // 64], 16) >> code % 64 & 1)


def find_real(sys_dir: str = "/sys/class/input", dev_dirs=("/dev/input", "/dev/inputplumber/sources")) -> tuple[str, str]:
    """(chemin, nom) de la manette de la console : ni une manette virtuelle, ni une manette branchée ou Bluetooth."""
    found = []
    for folder in glob.glob(os.path.join(glob.escape(sys_dir), "event*")):
        def read(name):
            try:
                with open(os.path.join(folder, "device", name), errors="replace") as f:
                    return f.read().strip()
            except OSError:
                return ""
        # Le pilote de la Thor se dit « USB » (gamepad-bus de sa description matérielle) alors qu'il est soudé : c'est sa
        # place (phys) qui le reconnaît, jamais son bus.
        own, real = read("phys").startswith("rsinput"), os.path.realpath(folder)
        if "/virtual/" in real or not own and (read("id/bustype") in ("0003", "0005") or not _has(read("capabilities/key"), SOUTH)
                                               or not _has(read("capabilities/abs"), 0)):
            continue
        path = next((p for p in (os.path.join(d, os.path.basename(folder)) for d in dev_dirs) if os.path.exists(p)), "") or private_node(read(os.path.join(folder, "dev")))
        if path:
            found.append((not own, path, read("name")))
    return min(found)[1:] if found else ("", "")


def private_node(number: str, path: str = "/run/omnithor-pad-event") -> str:
    """La manette existe, mais son fichier a été rangé ailleurs : un accès à nous, réservé à l'administrateur."""
    try:
        major, minor = map(int, number.split(":"))
        if os.path.lexists(path):
            os.unlink(path)
        os.mknod(path, 0o600 | stat.S_IFCHR, os.makedev(major, minor))
        return path
    except (OSError, ValueError):
        return ""


def seen_devices(sys_dir: str = "/sys/class/input") -> str:
    """Les appareils présents, pour comprendre d'une photo pourquoi la manette n'est pas trouvée."""
    names = []
    for path in sorted(glob.glob(os.path.join(glob.escape(sys_dir), "event*", "device", "name"))):
        try:
            with open(path, errors="replace") as f:
                names.append(f.read().strip()[:24])
        except OSError:
            pass
    return ", ".join(names)


class RealPad:
    """Écrit dans la manette physique. Le pilote ne signale un bouton que lorsqu'il change : l'appui tient tout seul.
    Un stick, lui, envoie sa position sans arrêt. Tant qu'une case le tient, le noyau est réglé (« fuzz ») pour ignorer
    ce que dit le vrai ; ce réglage est toujours rendu, au plus tard une seconde après la dernière demande."""

    KEEP_S = 1.0

    def __init__(self, find=find_real) -> None:
        self._find, self.fd, self.name, self.error, self.path = find, None, "", "", ""
        self.keys: set[int] = set()
        self.held: dict[int, float] = {}          # axe tenu : moment de la dernière demande
        self.held_value: dict[int, int] = {}
        self.range: dict[int, tuple[int, ...]] = {}
        self._lock = threading.RLock()
        self._thread: threading.Thread | None = None
        self.closed = False                       # ce programme s'arrête : ne plus rien prendre au jeu

    def find(self) -> bool:
        with self._lock:
            if self.fd is not None:
                try:
                    fcntl.ioctl(self.fd, 0x80184540, bytes(24))  # EVIOCGABS : répond-elle toujours ?
                    return True
                except OSError as err:  # après une veille, elle a pu changer de numéro
                    self._lost(err)
            path, name = self._find()
            if not path:
                self.error = f"manette introuvable parmi : {seen_devices()}"
                return False
            try:
                self.fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
                for code in (c for codes in AXES.values() for c in codes):
                    value, low, high, fuzz, flat, res = struct.unpack("6i", fcntl.ioctl(self.fd, 0x80184540 + code, bytes(24)))  # EVIOCGABS
                    broken = fuzz >= high - low   # laissé par un arrêt brutal de ce programme
                    self.range[code] = (low, high, (30 if code in (2, 5) else 0) if broken else fuzz, flat, res)
                    if broken:
                        self._ignore(code, value, False)
            except OSError as err:
                self._lost(err)
                return False
            self.name, self.error, self.path = name, "", path
            return True

    def _ignore(self, code: int, value: int, on: bool) -> None:
        """on : le noyau garde cette valeur, quoi que dise le vrai stick."""
        low, high, fuzz, flat, res = self.range[code]
        fcntl.ioctl(self.fd, 0x401845C0 + code, struct.pack("6i", value, low, high, 8 * (high - low) if on else fuzz, flat, res))  # EVIOCSABS

    def _heard(self) -> dict[int, int]:
        """La dernière valeur de chaque axe reçue par ceux qui lisent la manette, depuis le dernier appel."""
        last: dict[int, int] = {}
        try:
            while data := os.read(self.fd, EVENT.size * 256):
                last.update((code, value) for *_, kind, code, value in EVENT.iter_unpack(data) if kind == EV_ABS)
        except BlockingIOError:
            pass
        return last

    def _lost(self, err) -> None:
        self.error = str(err)
        fd, self.fd = self.fd, None
        self.keys.clear()
        self.held.clear()
        self.held_value.clear()
        if fd is not None:
            os.close(fd)

    def _write(self, events) -> bool:
        for _ in range(2):  # la manette a pu changer de numéro après une veille
            if not self.find():
                return False
            try:
                axes = [(code, value) for kind, code, value in events if kind == EV_ABS]
                for code, value in axes:
                    if code in self.held:
                        self._ignore(code, self.held_value.get(code, 0), False)
                held = {code: value for code, value in axes if code in self.held}
                if held:
                    self._heard()  # vider ce qui attendait
                for _ in range(5):
                    os.write(self.fd, b"".join(EVENT.pack(0, 0, *e) for e in events) + EVENT.pack(0, 0, EV_SYN, 0, 0))
                    for code, value in held.items():
                        self._ignore(code, value, True)
                        self.held_value[code] = value
                    # le vrai stick a pu parler entre l'appui et le verrou : le jeu en resterait là, on recommence
                    said = self._heard() if held else {}
                    slipped = {code: said[code] for code, value in held.items() if said.get(code, value) != value}
                    if not slipped:
                        break
                    for code, value in slipped.items():
                        self._ignore(code, value, False)
                    events = [(EV_ABS, code, held[code]) for code in slipped]
                self.error = ""
                return True
            except OSError as err:
                self._lost(err)
        return False

    def send(self, event: str, value) -> bool:
        name = event.rsplit(":", 1)[1]
        with self._lock:
            if self.closed:
                return False
            if event in AXES:
                return self._place(AXES[event], value if isinstance(value, (list, tuple)) else (value,))
            if name in KEYS:
                (self.keys.add if value else self.keys.discard)(KEYS[name])
                return self._write([(EV_KEY, KEYS[name], int(value))])
        if name in TRIGGERS.values():  # la course de la gâchette suffit
            return True
        return chord(event) if value else True

    def _place(self, codes, values) -> bool:
        if not self.find():
            return False
        raws = [round(v * self.range[code][1] if v >= 0 else -v * self.range[code][0]) for code, v in zip(codes, values)]
        now = time.monotonic()
        if any(raws):
            if [self.held_value.get(code) if code in self.held else None for code in codes] == raws:
                self.held.update(dict.fromkeys(codes, now))   # déjà là : seulement prolonger
                return True
            self.held.update(dict.fromkeys(codes, now))
            if self._thread is None:
                self._thread = threading.Thread(target=self._expire, name="pad-hold", daemon=True)
                self._thread.start()
            return self._write([(EV_ABS, code, raw) for code, raw in zip(codes, raws)])
        return self._let_go([code for code in codes if code in self.held])

    def _let_go(self, codes) -> bool:
        if not codes:
            return True
        try:
            for code in codes:
                self._ignore(code, self.held_value.pop(code, 0), False)
                self.held.pop(code)
        except OSError as err:
            self._lost(err)
            return True                                       # disparue : plus rien n'est tenu
        return self._write([(EV_ABS, code, 0) for code in codes])

    def _expire(self) -> None:
        while True:
            time.sleep(self.KEEP_S / 4)
            with self._lock:
                old = time.monotonic() - self.KEEP_S
                self._let_go([code for code, asked in self.held.items() if asked < old])
                if not self.held:
                    self._thread = None
                    return

    def release(self) -> None:
        with self._lock:
            if self.fd is not None:
                keys = [(EV_KEY, code, 0) for code in self.keys]
                self.keys.clear()
                if keys:
                    self._write(keys)
                self._let_go(list(self.held))

    def close(self) -> None:
        """Rend tout, et refuse la suite : l'écran du bas redemande un stick tenu dix fois par seconde."""
        with self._lock:
            self.release()
            self.closed = True


def chord(event: str) -> bool:
    """L4, L5, R4, R5 : la Thor n'a pas ces boutons. InputPlumber sait les donner à Steam, mais seulement en appui bref."""
    try:
        from gi.repository import Gio, GLib
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        bus.call_sync("org.shadowblip.InputPlumber", "/org/shadowblip/InputPlumber/CompositeDevice0", "org.shadowblip.Input.CompositeDevice",
                      "SendButtonChord", GLib.Variant("(as)", ([event],)), None, Gio.DBusCallFlags.NO_AUTO_START, 1000, None)
        return True
    except Exception:  # sans conséquence pour les autres boutons
        return False


class Translator:
    """Ce que dit la vraie manette → les actions des cases : « g:South », « s:L:up »… Un stick compte comme quatre
    directions, avec un peu de marge pour qu'il n'hésite pas à la limite."""

    ON, OFF = 0.55, 0.35

    def __init__(self, ranges: dict) -> None:
        self.ranges, self.down = ranges, set()
        self.names = {code: "g:" + name for name, code in KEYS.items()}

    def _set(self, item: str, on: bool) -> list[tuple[str, bool]]:
        if on == (item in self.down):
            return []
        (self.down.add if on else self.down.discard)(item)
        return [(item, on)]

    def __call__(self, kind: int, code: int, value: int) -> list[tuple[str, bool]]:
        if kind == EV_KEY and code in self.names and value in (0, 1):
            return self._set(self.names[code], bool(value))
        if kind != EV_ABS or code not in self.ranges:
            return []
        low, high = self.ranges[code][:2]
        part = value / high if value >= 0 else -value / low if low else 0.0
        if code in (0x02, 0x05):
            ways = (("g:LeftTrigger" if code == 0x02 else "g:RightTrigger", part),)
        else:
            stick = "s:L:" if code < 0x02 else "s:R:"
            back, forth = ("left", "right") if code in (0x00, 0x03) else ("up", "down")
            ways = ((stick + back, -part), (stick + forth, part))
        found = []
        for item, push in ways:  # le relâchement d'un côté avant l'appui de l'autre
            if item in self.down and push < self.OFF:
                found += self._set(item, False)
        for item, push in ways:
            if push > self.ON:
                found += self._set(item, True)
        return found


class Listener:
    """Écoute la vraie manette pour enregistrer une macro. Seul, il la prend au jeu ; le noyau la lui rend dès que ce
    fichier se ferme, même si ce programme est tué. Sans nouvelles de l'écran du bas, il s'arrête de lui-même."""

    LEASE_S = 4.0
    PATIENCE_S = 2.0     # le temps laissé pour relâcher les boutons avant de prendre ou de rendre la manette

    def __init__(self, pad, tell) -> None:
        self.pad, self.tell, self.mode = pad, tell, ""
        self._until = 0.0
        self._thread: threading.Thread | None = None

    def ask(self, mode: str) -> None:
        self._until, self.mode = time.monotonic() + self.LEASE_S, mode
        if mode and not (self._thread and self._thread.is_alive()):
            self._thread = threading.Thread(target=self._run, name="pad-listen", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self.mode = ""

    def _quiet(self, fd: int) -> bool:
        """Aucun bouton enfoncé : pris au milieu d'un appui, le jeu n'en verrait jamais la fin."""
        held = fcntl.ioctl(fd, 0x80604518, bytes(96))  # EVIOCGKEY
        return not any(held[code // 8] >> code % 8 & 1 for code in KEYS.values())

    def _run(self) -> None:
        fd = None
        try:
            if not self.pad.find():
                return self.tell({"heard": "", "error": self.pad.error[:200]})
            fd = os.open(self.pad.path, os.O_RDONLY | os.O_NONBLOCK)
            translate, taken, told, since = Translator(self.pad.range), False, None, None
            while self.mode and time.monotonic() < self._until:
                alone = self.mode == "alone"
                if alone == taken:
                    since = None
                elif since is None:
                    since = time.monotonic()
                if alone != taken and (self._quiet(fd) or time.monotonic() - since > self.PATIENCE_S):
                    try:
                        fcntl.ioctl(fd, 0x40044590, int(alone))  # EVIOCGRAB
                    except OSError:  # déjà prise par un autre programme : on ne l'entendrait pas
                        return self.tell({"heard": "", "error": "manette prise par un autre programme"})
                    taken = alone
                if told != self.mode and alone == taken:
                    told = self.mode
                    self.tell({"heard": told})
                if not select.select([fd], [], [], 0.1)[0]:
                    continue
                at = time.monotonic()
                for _, _, kind, code, value in EVENT.iter_unpack(os.read(fd, EVENT.size * 64)):
                    for item, down in translate(kind, code, value):
                        if told:
                            self.tell({"item": item, "down": down, "at": at})
            self.tell({"heard": ""})
        except OSError as err:
            self.tell({"heard": "", "error": str(err)})
        finally:
            if fd is not None:
                os.close(fd)


class Relay:
    """Côté administrateur : reçoit les appuis de l'écran du bas, et de lui seul, et les écrit dans la manette."""

    def __init__(self, owner: int, path: str = RELAY, pad=None) -> None:
        self.path, self.pad = path, pad or RealPad()
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
        self.pad.find()  # rend aussi aux sticks leur réglage, si ce programme avait été tué
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        old = os.umask(0o177)
        try:
            self.server.bind(path)
        finally:
            os.umask(old)
        os.chown(path, owner, -1)
        self.server.listen(2)
        threading.Thread(target=self._serve, name="pad-relay", daemon=True).start()

    def _serve(self) -> None:
        while True:
            try:
                link, _ = self.server.accept()
            except OSError:
                return
            threading.Thread(target=self._talk, args=(link,), daemon=True).start()

    def _talk(self, link: socket.socket) -> None:
        rest, told, lock = b"", None, threading.Lock()

        def tell(message: dict) -> None:
            with lock:
                link.sendall(json.dumps(message).encode() + b"\n")
        ears = Listener(self.pad, tell)
        with link:
            try:
                while True:
                    data = link.recv(16384)
                    if not data or len(rest) > 65536:
                        return
                    *lines, rest = (rest + data).split(b"\n")
                    for event, value in latest(lines):
                        if event == "listen":
                            ears.ask(value)
                            continue
                        ok = self.pad.find() if event is None else self.pad.send(event, value) or not self.pad.error
                        now = {"ok": ok, "name": self.pad.name, "error": "" if ok else self.pad.error[:200]}
                        if now != told or event is None:
                            told = now
                            tell(now)
            except OSError:
                return
            finally:
                ears.stop()
                self.pad.release()  # l'écran du bas s'est arrêté : rien ne reste appuyé

    def close(self) -> None:
        self.pad.close()
        self.server.close()
        try:
            os.unlink(self.path)
        except OSError:
            pass


def latest(lines) -> list[tuple]:
    """Les demandes d'un paquet. D'un axe répété, seule la dernière position compte ; un bouton n'est jamais sauté."""
    found: list[tuple] = []
    for line in lines:
        try:
            asked = json.loads(line)
            event, value = asked["e"], asked.get("v")
        except (ValueError, KeyError, TypeError):
            continue
        if event == "listen":
            if value in HEAR:
                found.append((event, value))
            continue
        if event is not None and not allowed(event, value):
            continue
        axis = event is not None and not event.startswith("Gamepad:Button:")
        if axis:  # depuis le dernier bouton : l'ordre entre un bouton et un stick, lui, compte
            for i in range(len(found) - 1, -1, -1):
                if found[i][0] == event:
                    del found[i]
                    break
                if found[i][0] in (None, "listen") or found[i][0].startswith("Gamepad:Button:"):
                    break
        found.append((event, value))
    return found


class Link:
    """Le chemin vers la partie administrateur, vu de l'écran du bas. send() ne bloque jamais."""

    def __init__(self, on_change=lambda: None, path: str = RELAY) -> None:
        self.on_change, self.path = on_change, path
        self.up = False
        self.name = self.error = ""
        self.heard = self.deaf = ""     # écoute de la vraie manette : son mode, ou pourquoi elle ne marche pas
        self.on_press = lambda item, down, at: None
        self._jobs: queue.Queue = queue.Queue()
        self._socket: socket.socket | None = None
        self._thread: threading.Thread | None = None
        self._try_at = self._open_at = 0.0

    def ready(self) -> bool:
        """Se prépare sans attendre ; vrai dès que la manette répond."""
        if not self.up and time.monotonic() >= self._try_at:
            self._try_at = time.monotonic() + 3
            self.send(None, None)
        return self.up

    def send(self, event, value) -> None:
        self._jobs.put((event, value))
        if self._thread is None:
            self._thread = threading.Thread(target=self._work, name="pad-link", daemon=True)
            self._thread.start()

    def listen(self, mode: str) -> None:
        """À redemander chaque seconde tant qu'on écoute ; "" pour arrêter."""
        if not mode:
            self.heard = self.deaf = ""
        self.send("listen", mode)

    def _set(self, up: bool, name: str = "", error: str = "") -> None:
        if (up, name, error) != (self.up, self.name, self.error):
            self.up, self.name, self.error = up, name, error
            self.on_change()

    def _open(self) -> None:
        link = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            link.settimeout(3)
            link.connect(self.path)
            link.sendall(b'{"e": null}\n')
            answers = link.makefile("rb")
            said = json.loads(answers.readline() or b"{}")
        except (OSError, ValueError) as err:
            link.close()
            return self._set(False, "", str(err))
        link.settimeout(None)
        self._socket = link
        threading.Thread(target=self._listen, args=(link, answers), daemon=True).start()
        self._set(bool(said.get("ok")), said.get("name", ""), said.get("error", ""))

    def _listen(self, link: socket.socket, answers) -> None:
        try:
            for line in answers:
                said = json.loads(line)
                if "item" in said:
                    self.on_press(said["item"], said["down"], said["at"])
                    continue
                if "heard" in said:
                    self.heard, self.deaf = said["heard"], said.get("error", "")
                    self.on_change()
                    continue
                self._set(bool(said.get("ok")), said.get("name", ""), said.get("error", ""))
        except (OSError, ValueError):
            pass
        if self._socket is link:  # Decky redémarre
            self._socket, self.heard = None, ""
            self._set(False)

    def _work(self) -> None:
        while True:
            event, value = self._jobs.get()
            if self._socket is None and (event is None or time.monotonic() >= self._open_at):
                self._open()
                self._open_at = time.monotonic() + 3  # sans manette, chaque appui n'attend pas à nouveau
                if event is None:
                    continue
            link = self._socket
            if link:
                try:
                    link.sendall(json.dumps({"e": event, "v": value}).encode() + b"\n")
                except OSError:
                    self._socket = None
                    self._set(False)


class Gamepad:
    def __init__(self, bus=None) -> None:
        self.bus = bus or Link()
        self.buttons: set[str] = set()
        self.ways: dict[str, set[str]] = {"L": set(), "R": set()}
        self.free: dict[str, tuple] = {}  # stick à l'écran : sa position exacte
        self._lock = threading.RLock()
        self._thread: threading.Thread | None = None

    def ready(self) -> bool:
        return self.bus.ready()

    def button(self, name: str, down: bool) -> None:
        with self._lock:
            (self.buttons.add if down else self.buttons.discard)(name)
            if name in TRIGGERS.values():  # la gâchette est analogique, et certains jeux ne lisent que sa course
                self.bus.send("Gamepad:Trigger:" + name, 1.0 if down else 0.0)
            self.bus.send("Gamepad:Button:" + name, down)
        self._run()

    def stick(self, side: str, way: str, down: bool) -> None:
        with self._lock:
            (self.ways[side].add if down else self.ways[side].discard)(way)
            self._send_stick(side)
        self._run()

    def place(self, side: str, x: float, y: float) -> None:
        """Le stick dessiné à l'écran. (0, 0) le relâche."""
        with self._lock:
            if x or y:
                size = max(1.0, math.hypot(x, y))
                self.free[side] = (x / size, y / size)
            else:
                self.free.pop(side, None)
            self._send_stick(side)
        self._run()

    def _position(self, side: str) -> tuple[float, float]:
        if side in self.free:
            return self.free[side]
        x, y = (sum(WAYS[w][i] for w in self.ways[side]) for i in (0, 1))
        size = max(1.0, math.hypot(x, y))
        return x / size, y / size

    def _send_stick(self, side: str) -> None:
        self.bus.send(STICKS[side], tuple(float(v) for v in self._position(side)))

    def _busy(self) -> bool:
        return bool(self.buttons & set(TRIGGERS.values()) or self.free or self.ways["L"] or self.ways["R"])

    def _run(self) -> None:
        if self._busy() and not (self._thread and self._thread.is_alive()):
            self._thread = threading.Thread(target=self._repeat, name="gamepad", daemon=True)
            self._thread.start()

    def _repeat(self) -> None:
        while True:
            with self._lock:
                if not self._busy():
                    self._thread = None
                    return
                for side in STICKS:
                    if side in self.free or self.ways[side]:
                        self._send_stick(side)
                    if TRIGGERS[side] in self.buttons:
                        self.bus.send("Gamepad:Trigger:" + TRIGGERS[side], 1.0)
            time.sleep(AGAIN_S)

    def release(self) -> None:
        with self._lock:
            for name in list(self.buttons):
                self.button(name, False)
            for side in STICKS:
                if side in self.free or self.ways[side]:
                    self.free.pop(side, None)
                    self.ways[side].clear()
                    self._send_stick(side)
