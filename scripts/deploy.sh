#!/usr/bin/env bash
# Install this branch on a Thor over SSH: the archive of the last commit, put in place the way the update button does it.
#
#   scripts/deploy.sh [HOST]
#     HOST          or $THOR_HOST, or THOR_HOST=… in $THOR_ENV_FILE, local/thor.env or ../../local/thor.env
#                   (keep the address out of tracked files; template: scripts/thor.env.example)
#     THOR_SUDO     a program that runs the command given to it on the Thor as administrator. Without it, sudo asks for
#                   the Thor's password.
#     OMNITHOR_ZIP  install this archive instead of building one
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [ -z "${THOR_HOST:-}" ]; then
    for file in "${THOR_ENV_FILE:-}" "$root/local/thor.env" "$root/../../local/thor.env"; do
        if [ -n "$file" ] && [ -f "$file" ]; then THOR_HOST="$(sed -n 's/^THOR_HOST=//p' "$file" | head -1)"; break; fi
    done
fi
host="${1:-${THOR_HOST:-}}"
[ -n "$host" ] || { echo "ERROR: no Thor host. Pass it as arg 1, set THOR_HOST, or fill local/thor.env." >&2; exit 2; }

work="$(mktemp -d)"; there=""
clean() {
    rm -rf "$work"
    # shellcheck disable=SC2029  # le dossier est connu ici, pas sur la Thor
    [ -z "$there" ] || ssh "$host" "rm -rf '$there'" || true
}
trap clean EXIT
zip="${OMNITHOR_ZIP:-}"
if [ -z "$zip" ]; then
    zip="$work/OmniThor.zip"
    python3 "$root/scripts/build-zip.py" "$zip"
    [ -z "$(git -C "$root" status --porcelain --untracked-files=no)" ] ||
        echo "WARNING: some changes are not committed; they are not in the archive." >&2
fi
sum="$(sha256sum "$zip" | cut -d' ' -f1)"

echo "==> Copying to the Thor"
there="$(ssh "$host" 'mktemp -d /tmp/omnithor-deploy.XXXXXX')"
case "$there" in /tmp/omnithor-deploy.??????) ;; *) echo "ERROR: unexpected answer from the Thor." >&2; there=""; exit 3 ;; esac
scp -q "$zip" "$host:$there/OmniThor.zip"
scp -q "$root/scripts/thor-install.sh" "$host:$there/thor-install.sh"

echo "==> Installing, then restarting Decky"
install="bash '$there/thor-install.sh' '$there/OmniThor.zip' $sum"
if [ -n "${THOR_SUDO:-}" ]; then "$THOR_SUDO" "$install"; else ssh -t "$host" "sudo $install"; fi

echo "==> Checking, a minute at most"
ssh "$host" 'bash -s' <<'CHECK'
plugin="$HOME/homebrew/plugins/omnithor" app="$HOME/.local/share/omnithor"
same() {
    local file
    for file in "$plugin"/driver/bin/*.py; do cmp -s "$file" "$app/bin/$(basename "$file")" || return 1; done
}
for _ in $(seq 1 60); do
    if same && systemctl --user is-active --quiet omnithor.service; then
        echo "OmniThor $(cut -c1-7 "$plugin/VERSION" 2>/dev/null) is installed and running."
        exit 0
    fi
    sleep 1
done
if same; then echo "ERROR: installed, but omnithor.service is not running (turned off in the panel?)." >&2
else echo "ERROR: the bottom screen's files are not the new ones: is Decky running?" >&2; fi
exit 1
CHECK
