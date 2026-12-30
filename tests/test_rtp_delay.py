"""L'indication « affiche sans attendre » : dans l'offre, dans les paquets, et retirée de la réponse."""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
gi = pytest.importorskip("gi")
rtp_delay = pytest.importorskip("rtp_delay")
try:
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
except (ImportError, ValueError):
    pytest.skip("GStreamer absent", allow_module_level=True)


def test_every_picture_carries_the_mark():
    Gst.init(None)
    pipe = Gst.parse_launch("videotestsrc num-buffers=12 ! vp8enc deadline=1 target-bitrate=8000000 ! rtpvp8pay ! appsink name=out "
                            "sync=false emit-signals=true")
    pad = pipe.get_by_name("out").get_static_pad("sink")
    assert rtp_delay.no_wait(pad)
    packets = []

    def got(sink):
        buffer = sink.emit("pull-sample").get_buffer()
        packets.append(buffer.extract_dup(0, buffer.get_size()))
        return Gst.FlowReturn.OK

    pipe.get_by_name("out").connect("new-sample", got)
    pipe.set_state(Gst.State.PLAYING)
    pipe.get_bus().timed_pop_filtered(10 * Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR)
    pipe.set_state(Gst.State.NULL)
    first = {}
    for packet in packets:  # le premier paquet de chaque image
        first.setdefault(packet[4:8], packet)
    assert len(first) == 12
    for packet in first.values():
        assert packet[0] & 0x10 and packet[12:16] == b"\xbe\xde\x00\x01"
        assert packet[16] == rtp_delay.IDENT << 4 | 2 and packet[17:20] == b"\0\0\0"


def test_offer_and_answer():
    offer = "v=0\r\nm=video 9 UDP/TLS/RTP/SAVPF 96\r\nc=x\r\nm=audio 0 RTP 111\r\n"
    rtp_delay._lib = rtp_delay._lib or rtp_delay._load()
    sent = rtp_delay.announce(offer)
    assert sent.count(rtp_delay.URI) == 1 and sent.index(rtp_delay.URI) < sent.index("m=audio")
    assert rtp_delay.announce(sent) == sent
    assert rtp_delay.forget(sent) == offer
