#!/usr/bin/env bash
# Lancé SUR la Thor, en administrateur, par deploy.sh : installe une archive OmniThor.zip comme le bouton de mise à jour.
# Tout ou rien : l'archive est ouverte à côté, vérifiée, puis les deux dossiers sont échangés.
#   thor-install.sh ARCHIVE SHA256 [DOSSIER_DES_MODULES]
set -euo pipefail
zip="$1" sum="$2" plugins="${3:-/var/home/armada/homebrew/plugins}"
[ -d "$plugins" ] || { echo "ERROR: no Decky plugins folder ($plugins)." >&2; exit 3; }
# hors du dossier des modules : Decky y chargerait la copie comme un module de plus
parking="$(mktemp -d "$(dirname "$plugins")/.omnithor-XXXXXX")"
trap 'rm -rf "$parking"' EXIT
cp "$zip" "$parking/OmniThor.zip"
echo "$sum  $parking/OmniThor.zip" | sha256sum -c --quiet
python3 -I -m zipfile -e "$parking/OmniThor.zip" "$parking"
new="$parking/omnithor"
python3 -I - "$new" <<'PY'
import json, pathlib, sys
new = pathlib.Path(sys.argv[1])
for path in (new / "main.py", new / "debug_codes.py", *sorted((new / "driver/bin").glob("*.py"))):
    compile(path.read_bytes(), str(path), "exec")
json.loads((new / "plugin.json").read_text(encoding="utf-8"))
PY
chmod -R u=rwX,go=rX "$new"
sync
if [ -e "$plugins/omnithor" ]; then mv "$plugins/omnithor" "$parking/old"; fi
if ! mv "$new" "$plugins/omnithor"; then
    [ ! -e "$parking/old" ] || mv "$parking/old" "$plugins/omnithor"
    echo "ERROR: the plugin folder could not be replaced; the previous version is back." >&2
    exit 4
fi
systemctl restart plugin_loader.service
