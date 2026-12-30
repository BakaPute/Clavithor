"""IPKVM : le son de la console, capté à part de l'image.

La capture d'écran ne donne une image que lorsque quelque chose bouge : dans la même chaîne, son horloge peut
retenir ou couper le son. Ici, une chaîne séparée lit la sortie audio en cours, suit les changements (casque
branché, écran externe) et essaie une autre méthode si rien n'arrive.
"""
from __future__ import annotations

import array
import json
import math
import subprocess
import threading
import time

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

CAPS = "audio/x-raw,format=S16LE,layout=interleaved,rate=48000,channels=2"
NO_DATA_S = 2.5     # aucune donnée : essayer une autre méthode
QUIET_S = 4.0       # silence alors qu'une autre sortie joue : la suivre
LOOK_EVERY_S = 2.0  # recherche d'un changement de sortie


def outputs(info: str, sinks: str) -> tuple[str, list[str]]:
    """La sortie par défaut et celles qui jouent, d'après « pactl -f json »."""
    default = json.loads(info).get("default_sink_name") or ""
    playing = [s["name"] for s in json.loads(sinks) if s.get("state") == "RUNNING" and s.get("name")]
    return ("" if default.startswith("@") else default), playing


def read_outputs() -> tuple[str, list[str]]:
    try:
        texts = [subprocess.run(["pactl", "-f", "json", *args], capture_output=True, text=True, timeout=3, check=True).stdout
                 for args in (["info"], ["list", "sinks"])]
        return outputs(*texts)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError):
        return "", []


def ways(name: str) -> list[tuple[str, str]]:
    """Les façons d'écouter une sortie, de la plus sûre à la dernière chance : (nom court, élément GStreamer)."""
    pulse = 'pulsesrc client-name="OmniThor" buffer-time=60000 latency-time=10000 device="{}"'
    native = 'pipewiresrc do-timestamp=true stream-properties="props,stream.capture.sink=true,media.category=Capture"'
    found = []
    if name:
        found += [("pulse", pulse.format(name + ".monitor")), ("pipewire", f'{native} target-object="{name}"')]
    return found + [("pulse, par défaut", pulse.format("@DEFAULT_MONITOR@")), ("pipewire, par défaut", native)]


class Sound:
    """Appelle push(octets) avec du son 48 kHz stéréo 16 bits, tant que start() n'est pas suivi de stop()."""

    def __init__(self, push, fixed: str | None = None, look=read_outputs) -> None:
        self.push, self.fixed, self.look = push, fixed, look
        self.output, self.way, self.error = "", "", ""
        self.peak = 0
        self.heard = self.loud = 0.0  # derniers instants avec des données, avec du son
        self._stop, self._on = threading.Event(), threading.Event()
        self._count = 0
        self._thread = threading.Thread(target=self._run, name="kvm-audio", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._on.set()

    def wanted(self, on: bool) -> None:
        """Personne n'écoute : la capture s'arrête."""
        if on:
            self._on.set()
        elif not self._stop.is_set():
            self._on.clear()

    def describe(self) -> dict:
        now, peak = time.monotonic(), self.peak
        self.peak = 0
        return {"flowing": now - self.heard < 1.0, "level": round(20 * math.log10(peak / 32768)) if peak else None,
                "output": self.output, "way": self.way, "error": self.error, "on": self._on.is_set()}

    def _data(self, sink) -> Gst.FlowReturn:
        buffer = sink.emit("pull-sample").get_buffer()
        data = buffer.extract_dup(0, buffer.get_size())
        self.heard = time.monotonic()
        self._count += 1
        if self._count % 4 == 0:  # le niveau n'a pas besoin de tout lire
            samples = array.array("h", data[:len(data) & ~1])[::8]
            top = max(max(samples, default=0), -min(samples, default=0))
            self.peak = max(self.peak, top)
            if top > 30:
                self.loud = self.heard
        if not self._stop.is_set():
            self.push(data)
        return Gst.FlowReturn.OK

    def _open(self, element: str):
        pipe = Gst.parse_launch(f"{element} ! queue max-size-time=100000000 leaky=downstream ! audioconvert ! audioresample ! "
                                f"{CAPS} ! appsink name=out emit-signals=true sync=false max-buffers=20 drop=true")
        pipe.get_by_name("out").connect("new-sample", self._data)
        pipe.set_state(Gst.State.PLAYING)
        return pipe

    def _run(self) -> None:
        chosen, tried = "", 0
        while not self._stop.is_set():
            if not self._on.is_set():
                self.way, self.error = "", ""
                self._on.wait()
                continue
            default, playing = ("", []) if self.fixed else self.look()
            if chosen not in (default, *playing):
                chosen, tried = default or (playing or [""])[0], 0
            options = [("essai", self.fixed)] if self.fixed else ways(chosen)
            self.output, (self.way, element) = chosen, options[tried % len(options)]
            pipe = None
            try:
                pipe = self._open(element)
                followed = self._listen(pipe, chosen, default)
            except Exception as err:  # élément absent de la console : passer au suivant
                self.error, followed = str(err)[:200], None
            finally:
                if pipe:
                    pipe.set_state(Gst.State.NULL)
            if followed is None:
                tried += 1
                self._stop.wait(0.3 if tried % len(options) else 3.0)
            else:
                chosen, tried = followed, 0

    def _listen(self, pipe, chosen: str, default: str) -> str | None:
        """Rend le nom d'une autre sortie à suivre, ou None si cette méthode ne donne rien."""
        opened = looked = time.monotonic()
        bus = pipe.get_bus()
        while not self._stop.is_set() and self._on.is_set():
            message = bus.timed_pop_filtered(200 * Gst.MSECOND, Gst.MessageType.ERROR | Gst.MessageType.EOS)
            now = time.monotonic()
            if message:
                self.error = message.parse_error()[0].message[:200] if message.type == Gst.MessageType.ERROR else "fin du son"
                return None
            if now - max(opened, self.heard) > NO_DATA_S:
                self.error = "aucune donnée"
                return None
            if self.heard > opened:
                self.error = ""
            if self.fixed or now - looked < LOOK_EVERY_S:
                continue
            looked = now
            new_default, playing = self.look()
            if new_default and new_default != default:
                return new_default
            others = [name for name in playing if name != chosen]
            if others and now - max(opened, self.loud) > QUIET_S:
                return others[0]
        return chosen
