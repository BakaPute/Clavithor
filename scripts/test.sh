#!/usr/bin/env bash
# Tous les tests, en parallèle : chaque fichier de tests est indépendant des autres. / Every test, in parallel.
# Affiche le résumé de chaque paquet, puis les échecs en entier. Code 1 si un test échoue.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
jobs="${JOBS:-6}"
logs="$(mktemp -d)"; trap 'rm -rf "$logs"' EXIT
pids=()
for ((n = 0; n < jobs; n++)); do
    files=(); i=0
    for f in tests/test_*.py; do [ $((i++ % jobs)) -eq "$n" ] && files+=("$f"); done
    [ ${#files[@]} -gt 0 ] || continue
    python3 -m pytest -q -rs -p no:cacheprovider "${files[@]}" > "$logs/$n.log" 2>&1 & pids+=($!)
done
node tests/test_panel_logic.cjs > "$logs/panel.log" 2>&1 & pids+=($!)
bad=0
for p in "${pids[@]}"; do wait "$p" || bad=1; done
[ "$bad" -eq 0 ] || cat "$logs"/*.log
grep -hE '^SKIPPED|(passed|failed|error).* in |panel checks' "$logs"/*.log
awk '/ passed/ { for (i = 2; i <= NF; i++) if ($i ~ /^passed/) t += $(i-1) } END { print "total Python : " t " réussis" }' "$logs"/[0-9]*.log
exit "$bad"
