#!/usr/bin/env python3
"""Build OmniThor.zip, the Decky plugin archive that Decky ("Install plugin from URL") and the Armada Store install.

One top-level folder, thor-input/ (the name existing installs use, so a Store install replaces a deploy.sh install
instead of loading a second copy). It holds the plugin files plus the driver under driver/, which main.py copies into
the user's home on first load (see _sync_driver). Files come from git (committed content, LF), not the working tree.

Usage: python scripts/build-release.py [OUT.zip]      default: release/OmniThor.zip
"""
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOP = "thor-input"
# source path in the repo -> path inside the archive (below thor-input/)
MAP = {
    "plugin.json": "plugin.json", "package.json": "package.json", "main.py": "main.py", "debug_codes.py": "debug_codes.py",
    "dist/index.js": "dist/index.js", "LICENSE": "LICENSE",
    "gleipnir/gleipnir": "gleipnir/gleipnir", "gleipnir/gleipnir.service": "gleipnir/gleipnir.service",
    "gleipnir/gleipnir-sleep.service": "gleipnir/gleipnir-sleep.service",
    "LICENSES/GPL-2.0.txt": "gleipnir/GPL-2.0.txt",
    "systemd/touch-master.service": "driver/systemd/touch-master.service",
    "touch-master.desktop": "driver/share/touch-master.desktop",
    "touch-master-stop.desktop": "driver/share/touch-master-stop.desktop",
    "touch-master.svg": "driver/share/touch-master.svg",
}


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "release" / "OmniThor.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    from_git = (ROOT / ".git").exists()  # a downloaded source archive has no .git: read the files themselves
    if from_git:
        tracked = set(git("ls-files").decode().split("\n"))
    else:
        tracked = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()}
    files = dict(MAP)
    for name in sorted(tracked):
        if name.startswith("bin/") and name.endswith(".py"):
            files[name] = "driver/" + name
    missing = [s for s in files if s not in tracked]
    if missing:
        sys.exit("not tracked by git: " + ", ".join(missing))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for src, dst in sorted(files.items(), key=lambda kv: kv[1]):
            data = git("show", f"HEAD:{src}") if from_git else (ROOT / src).read_bytes()
            info = zipfile.ZipInfo(f"{TOP}/{dst}", date_time=(2026, 1, 1, 0, 0, 0))
            info.external_attr = (0o755 if src.endswith((".desktop",)) else 0o644) << 16
            z.writestr(info, data, zipfile.ZIP_DEFLATED)
        if from_git:  # la version installée, pour le bouton de mise à jour du module
            info = zipfile.ZipInfo(f"{TOP}/VERSION", date_time=(2026, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            z.writestr(info, git("rev-parse", "HEAD"))
    print(f"{out}: {len(files)} files, top-level folder {TOP}/")


if __name__ == "__main__":
    main()
