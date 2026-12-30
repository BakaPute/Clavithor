"""Demande au navigateur d'afficher chaque image dès qu'elle arrive.

Sans indication, il en garde quelques-unes d'avance pour lisser la lecture. L'extension RTP « playout-delay »
(minimum 0, maximum 0) lui dit de ne pas attendre. GStreamer ne la connaît pas : elle est ajoutée ici au premier paquet
de chaque image, par les fonctions C de GStreamer (Python n'a pas le droit de modifier ces paquets).
"""
from __future__ import annotations

import ctypes as C
import re

URI = "http://www.webrtc.org/experiments/rtp-hdrext/playout-delay"
IDENT = 5
BUFFER, BUFFER_LIST, READ_WRITE, OK = 1 << 4, 1 << 5, 3, 1


class _Info(C.Structure):  # GstPadProbeInfo
    _fields_ = [("type", C.c_int), ("id", C.c_ulong), ("data", C.c_void_p), ("offset", C.c_uint64), ("size", C.c_uint)]


_CALL = C.CFUNCTYPE(C.c_int, C.c_void_p, C.POINTER(_Info), C.c_void_p)
_lib: tuple | None = None


def _load() -> tuple:
    gst, rtp = C.CDLL("libgstreamer-1.0.so.0"), C.CDLL("libgstrtp-1.0.so.0")
    for lib, name, result, args in (
            (gst, "gst_mini_object_make_writable", C.c_void_p, [C.c_void_p]),
            (gst, "gst_buffer_list_length", C.c_uint, [C.c_void_p]),
            (gst, "gst_buffer_list_get_writable", C.c_void_p, [C.c_void_p, C.c_uint]),
            (gst, "gst_pad_add_probe", C.c_ulong, [C.c_void_p, C.c_int, _CALL, C.c_void_p, C.c_void_p]),
            (rtp, "gst_rtp_buffer_map", C.c_int, [C.c_void_p, C.c_int, C.c_void_p]),
            (rtp, "gst_rtp_buffer_unmap", None, [C.c_void_p]),
            (rtp, "gst_rtp_buffer_add_extension_onebyte_header", C.c_int, [C.c_void_p, C.c_uint8, C.c_char_p, C.c_uint])):
        function = getattr(lib, name)
        function.restype, function.argtypes = result, args
    return gst, rtp


def _mark(_pad, info, _data) -> int:
    try:
        gst, rtp = _lib
        found = info.contents
        if not found.data:
            return OK
        found.data = gst.gst_mini_object_make_writable(found.data)
        packet = found.data
        if found.type & BUFFER_LIST:
            if not gst.gst_buffer_list_length(packet):
                return OK
            packet = gst.gst_buffer_list_get_writable(packet, 0)
        view = C.create_string_buffer(1024)  # GstRTPBuffer, plus petit que cela
        if gst and rtp.gst_rtp_buffer_map(packet, READ_WRITE, view):
            rtp.gst_rtp_buffer_add_extension_onebyte_header(view, IDENT, b"\0\0\0", 3)
            rtp.gst_rtp_buffer_unmap(view)
    except Exception:  # un paquet sans l'extension reste un bon paquet
        pass
    return OK


_callback = _CALL(_mark)  # gardé en vie : GStreamer l'appelle


def no_wait(pad) -> bool:
    """Marque les paquets qui passent par ce point de branchement."""
    global _lib
    try:
        _lib = _lib or _load()
        return bool(_lib[0].gst_pad_add_probe(hash(pad), BUFFER | BUFFER_LIST, _callback, None, None))
    except (OSError, AttributeError):
        return False


def announce(sdp: str) -> str:
    """Ajoute l'extension à l'offre, pour chaque image."""
    if _lib is None or re.search(rf"a=extmap:{IDENT}\b", sdp):
        return sdp
    return re.sub(r"(m=video [^\r\n]*(\r?\n))", rf"\1a=extmap:{IDENT} {URI}\2", sdp)


def forget(sdp: str) -> str:
    """La retire de la réponse : GStreamer ne saurait pas quoi en faire."""
    return re.sub(rf"a=extmap:\d+(/\w+)? {re.escape(URI)}\r?\n", "", sdp)
