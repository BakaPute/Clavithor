#!/usr/bin/env python3
"""Mode jeu : vérifie où gamescope pose réellement le curseur quand l'IPKVM le place."""
import ctypes as C
import glob
import os
import time

import displays
import kvm_gamescope as g


def main() -> None:
    runtime = os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000")
    print("sockets:", [os.path.basename(p) for p in sorted(glob.glob(runtime + "/gamescope*"))])
    print("choisi:", os.path.basename(g.top_socket(runtime) or "aucun"))
    print("affichages:", displays.running(), "· écran du haut:", displays.top())
    size = g.SurfaceSize()
    if not size.x:
        print("libX11 absente")
        return
    x = size.x

    def look(name: str):
        d = size._open(name)
        if not d:
            return None
        root, child = C.c_ulong(), C.c_ulong()
        a, b, c, e, mask = C.c_int(), C.c_int(), C.c_int(), C.c_int(), C.c_uint()
        top = x.XDefaultRootWindow(d)
        x.XQueryPointer(d, top, C.byref(root), C.byref(child), C.byref(a), C.byref(b), C.byref(c), C.byref(e), C.byref(mask))

        def geometry(window):
            gx, gy, w, h, border, depth = C.c_int(), C.c_int(), C.c_uint(), C.c_uint(), C.c_uint(), C.c_uint()
            x.XGetGeometry(d, window, C.byref(root), C.byref(gx), C.byref(gy), C.byref(w), C.byref(h), C.byref(border), C.byref(depth))
            return f"{w.value}x{h.value}+{gx.value}+{gy.value}"

        return f"écran {geometry(top)} · curseur {a.value},{b.value} · fenêtre {geometry(child.value) if child.value else 'aucune'}"

    print("fenêtres:", size.layout())
    try:
        warp = g.Warp()
    except Exception as err:
        print("pointeur gamescope:", err)
        return
    for fx, fy in ((0.25, 0.25), (0.75, 0.75), (1.0, 1.0)):
        warp.move(fx, fy)
        time.sleep(0.8)
        print(f"demandé {fx:.2f},{fy:.2f} ({warp.describe()})")
        for name in displays.running():
            if state := look(name):
                print(f"   {name} {state}")


if __name__ == "__main__":
    main()
