#!/usr/bin/env bash
# Clavithor : installation ET mise a jour. A lancer SUR la Thor (Terminal ou SSH), avec l'utilisateur armada.
#   curl -fsSL https://raw.githubusercontent.com/BakaPute/Clavithor/main/install.sh | bash
set -euo pipefail

main() {
    local repo="${CLAVITHOR_REPO:-BakaPute/Clavithor}" branch="${CLAVITHOR_BRANCH:-main}"
    local plugins="${CLAVITHOR_PLUGINS:-$HOME/homebrew/plugins}"
    local brightness="${CLAVITHOR_BRIGHTNESS:-/etc/armada/bottom-screen-brightness}"

    [ "$(id -u)" -ne 0 ] || { echo "Lance ce script sans sudo (utilisateur armada)." >&2; exit 1; }
    [ -d "$plugins" ] || { echo "Dossier Decky introuvable : $plugins. Decky Loader est-il installe ?" >&2; exit 1; }

    tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
    echo "==> Telechargement de $repo ($branch)"
    if [ -n "${CLAVITHOR_ARCHIVE:-}" ]; then cp "$CLAVITHOR_ARCHIVE" "$tmp/src.tar.gz"
    else curl -fsSL "https://codeload.github.com/$repo/tar.gz/refs/heads/$branch" -o "$tmp/src.tar.gz"; fi
    mkdir "$tmp/src"; tar -xzf "$tmp/src.tar.gz" -C "$tmp/src" --strip-components=1
    python3 -B "$tmp/src/scripts/build-release.py" "$tmp/Clavithor.zip"

    echo "==> Installation du module (ton mot de passe peut etre demande)"
    sudo rm -rf "$plugins/thor-input/driver"
    sudo python3 -I -m zipfile -e "$tmp/Clavithor.zip" "$plugins/"
    # version installée, pour le bouton de mise à jour du module
    if sha="$(curl -fsSL -H 'Accept: application/vnd.github.sha' "https://api.github.com/repos/$repo/commits/$branch" 2>/dev/null)"; then
        echo "$sha" | sudo tee "$plugins/thor-input/VERSION" >/dev/null
    fi

    echo "==> Clavier francais"
    mkdir -p "$HOME/.config/environment.d"
    echo "XKB_DEFAULT_LAYOUT=fr" > "$HOME/.config/environment.d/90-clavier-fr.conf"

    echo "==> Reveil de l'ecran du bas au demarrage"
    mkdir -p "$HOME/.config/systemd/user/touch-master.service.d"
    cat > "$HOME/.config/systemd/user/touch-master.service.d/reveil.conf" <<'UNIT'
[Service]
ExecStartPost=-/bin/sh -c 'sleep 5; armada-run-bottom -- gamescopectl drm_sleep_internal_screen 0'
UNIT

    echo "==> Demarrage automatique en mode bureau"
    mkdir -p "$HOME/.config/autostart"
    cat > "$HOME/.config/autostart/ratatoskr-bureau.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Clavithor (bureau)
Exec=/usr/bin/python3 $HOME/.local/share/thor-input/bin/desktop_start.py
OnlyShowIn=KDE;
DESKTOP

    if [ -e "$brightness" ]; then
        echo "==> Droit de regler la luminosite du bas"
        sudo chown "$(id -un)" "$brightness"
    fi

    echo "==> Redemarrage de Decky"
    systemctl --user daemon-reload || true
    sudo systemctl restart plugin_loader.service
    echo
    echo "Clavithor est installe. Redemarre la Thor pour tout appliquer."
}

main "$@"
