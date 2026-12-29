#!/usr/bin/env python3
"""Mesure où le mode bureau perd ses images. Bouger une fenêtre pendant le test."""
import os
import time

import kvm_media as m
from gi.repository import Gst


def mesure(label: str, portal, tail: str, seconds: int = 6) -> None:
    _, props = portal.streams[0]
    node = portal.streams[0][0]
    desc = f"pipewiresrc name=src fd={portal.fd()} path={node} do-timestamp=true ! {tail}fakesink name=out sync=false"
    count, pipe = [0], Gst.parse_launch(desc)

    def seen(*_):
        count[0] += 1
        return Gst.PadProbeReturn.OK

    pipe.get_by_name("out").get_static_pad("sink").add_probe(Gst.PadProbeType.BUFFER, seen)
    start_cpu, start = sum(os.times()[:2]), time.monotonic()
    pipe.set_state(Gst.State.PLAYING)
    msg = pipe.get_bus().timed_pop_filtered(seconds * Gst.SECOND, Gst.MessageType.ERROR)
    elapsed = time.monotonic() - start
    caps = pipe.get_by_name("src").get_static_pad("src").get_current_caps()
    print(f"{label}: {count[0] / elapsed:.1f} images/s, processeur {100 * (sum(os.times()[:2]) - start_cpu) / elapsed:.0f} %")
    if msg:
        print("   erreur:", msg.parse_error()[0].message)
    if label == "brut":
        print("   format:", caps.to_string()[:300] if caps else "aucun")
    pipe.set_state(Gst.State.NULL)


def main() -> None:
    m.ensure_pipewiresrc(print)
    portal = m.Portal()
    portal.start()
    print("flux KDE:", [(n, p.get("size"), p.get("position")) for n, p in portal.streams])
    try:
        print("écrans:", m.desktop_outputs(m._run(["kscreen-doctor", "-o"])))
    except Exception as err:
        print("kscreen-doctor:", err)
    print("Bouge une fenêtre sans arrêt pendant 40 secondes…")
    convert = "videoconvert n-threads=4 ! videoscale n-threads=4 ! video/x-raw,format=NV12,width=1280,height=720 ! "
    mesure("brut", portal, "")
    mesure("memoire-ordinaire", portal, "video/x-raw ! ")
    mesure("conversion", portal, convert)
    mesure("encodeur-materiel", portal, convert + "v4l2h264enc ! video/x-h264,level=(string)4 ! ")
    mesure("encodeur-logiciel", portal, "videoconvert ! videoscale ! video/x-raw,format=I420,width=1280,height=720 ! "
                                        "vp8enc deadline=1 cpu-used=8 threads=4 ! ")


if __name__ == "__main__":
    main()
