#!/usr/bin/env python3
"""Mesure la cadence réelle de l'IPKVM. Bouger une fenêtre pendant le test."""
import os
import subprocess

import kvm_media as m
from gi.repository import Gst


def session_env() -> None:
    """Depuis SSH, reprendre l'écran Wayland de la session du bureau."""
    for pid in subprocess.run(["pgrep", "plasmashell"], capture_output=True, text=True).stdout.split():
        try:
            with open(f"/proc/{pid}/environ", "rb") as f:
                env = dict(v.split("=", 1) for v in f.read().decode(errors="ignore").split("\0") if "=" in v)
            os.environ["WAYLAND_DISPLAY"] = env["WAYLAND_DISPLAY"]
            return
        except (OSError, KeyError):
            continue


def chaine(label: str, found: dict, codec: str, change=lambda d: d, seconds: int = 8) -> None:
    """La chaîne de l'IPKVM telle quelle, sans le navigateur : images par seconde pour chaque écran."""
    description, names = m.pipeline_description(found, codec)
    description = change(description.replace("webrtcbin name=web bundle-policy=max-bundle latency=0", ""))
    for name in names:
        description = description.replace("! web.", f"! fakesink name={name} sync=false async=false", 1)
    pipe = Gst.parse_launch(description)
    count = {n: 0 for n in names if n != "audio"}

    def seen(_pad, info, name):
        count[name] += info.get_buffer().has_flags(Gst.BufferFlags.MARKER)  # dernier paquet d'une image
        return Gst.PadProbeReturn.OK

    for name in count:
        pipe.get_by_name(name).get_static_pad("sink").add_probe(Gst.PadProbeType.BUFFER, seen, name)
    pipe.set_state(Gst.State.PLAYING)
    msg = pipe.get_bus().timed_pop_filtered(seconds * Gst.SECOND, Gst.MessageType.ERROR)
    print(f"{label}:", ", ".join(f"{n} {c / seconds:.1f} images/s" for n, c in count.items()))
    if msg:
        print("   erreur:", msg.parse_error()[0].message)
    pipe.set_state(Gst.State.NULL)


def main() -> None:
    session_env()
    m.ensure_pipewiresrc(print)
    portal = m.Portal()
    codec = "h264" if m.hardware_h264_works() else "vp8"
    print("encodeur:", codec, "· écrans:", m.read_outputs() or "non lus")
    print("Bouge une fenêtre sans arrêt pendant 30 secondes…")
    chaine("chaine-actuelle", m.sources(portal), codec)
    chaine("sans-limite-de-cadence", m.sources(portal), codec,
           lambda d: d.replace("videorate drop-only=true max-rate=30", "identity"))
    chaine("sans-renvoi-ni-horodatage", m.sources(portal), codec,
           lambda d: d.replace("do-timestamp=true keepalive-time=100", ""))


if __name__ == "__main__":
    main()
