#!/usr/bin/env bash
# Build OmniThor.zip from HEAD and push it to the "decky" branch, which holds nothing else.
# Decky installs it from https://github.com/BakaPute/OmniThor/raw/decky/OmniThor.zip (or .../bakapute/omnithor/raw/decky/omnithor.zip)
# Run it after pushing main: the zip carries HEAD's hash, so a fresh install is not offered an update.
set -euo pipefail
cd "$(dirname "$0")/.."
git fetch -q origin main
[ "$(git rev-parse HEAD)" = "$(git rev-parse FETCH_HEAD)" ] || { echo "HEAD is not origin/main: push first." >&2; exit 1; }
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
python3 -B scripts/build-release.py "$tmp/OmniThor.zip"
blob="$(git hash-object -w "$tmp/OmniThor.zip")"
# the same file under a second, lower-case name: easier to type on the console
tree="$(printf '100644 blob %s\tOmniThor.zip\n100644 blob %s\tomnithor.zip\n' "$blob" "$blob" | git mktree)"
parent=(); if git fetch -q origin decky 2>/dev/null; then parent=(-p "$(git rev-parse FETCH_HEAD)"); fi
commit="$(git commit-tree "$tree" "${parent[@]}" -m "OmniThor.zip ($(git rev-parse --short HEAD))")"
git push -q origin "$commit:refs/heads/decky"
echo "published $(git rev-parse --short HEAD)"
