#!/usr/bin/env python3
"""Pour le bouton de mise à jour des versions 1.1.0 et antérieures, qui lance ce script et attend l'ancien dossier.
main.py renomme ensuite ce dossier. À retirer avec bin/legacy.py, dans quelques versions."""
import runpy
import sys
from pathlib import Path

build = runpy.run_path(str(Path(__file__).with_name("build-zip.py")))
build["main"].__globals__["TOP"] = "thor-input"
sys.exit(build["main"]())
