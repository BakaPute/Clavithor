#!/usr/bin/env bash
# Clavithor : desinstallation. A lancer SUR la Thor avec l'utilisateur armada.
#   curl -fsSL https://raw.githubusercontent.com/BakaPute/Clavithor/main/uninstall.sh | bash
# Ajouter "-s -- --tout" apres "bash" pour effacer aussi les reglages.
set -uo pipefail

main() {
    local plugins="${CLAVITHOR_PLUGINS:-$HOME/homebrew/plugins}"
    local brightness="${CLAVITHOR_BRIGHTNESS:-/etc/armada/bottom-screen-brightness}"
    [ "$(id -u)" -ne 0 ] || { echo "Lance ce script sans sudo (utilisateur armada)." >&2; exit 1; }

    echo "==> Arret (ton mot de passe peut etre demande)"
    sudo -v || exit 1
    sudo rm -rf "$plugins/thor-input"
    sudo systemctl restart plugin_loader.service
    # limite de charge installee par Clavithor (on la laisse si le module Gleipnir est la)
    if [ -e /var/local/bin/gleipnir ] && [ ! -d "$plugins/gleipnir" ]; then
        sudo systemctl disable --now gleipnir.service gleipnir-sleep.service
        sudo /var/local/bin/gleipnir --restore
        sudo rm -f /var/local/bin/gleipnir /etc/systemd/system/gleipnir.service /etc/systemd/system/gleipnir-sleep.service
        sudo rm -rf /var/lib/gleipnir
        sudo systemctl daemon-reload
    fi
    # generation d'images : moteur, couche Vulkan et relais de lancement
    rm -rf "$HOME/.local/share/clavithor-lsfg"
    rm -f "$HOME/.local/share/vulkan/implicit_layer.d/VkLayer_CLAVITHOR_frame_generation.json" "$HOME/.clavithor-lsfg" \
          "$HOME/.config/thor-input/lsfg/games/"*.env
    systemctl --user disable --now touch-master.service
    pkill -u "$(id -u)" -f 'thor-input/bin/thor_app.py'

    echo "==> Suppression des fichiers"
    rm -rf "$HOME/.local/share/thor-input" "$HOME/.config/systemd/user/touch-master.service.d" \
           "$HOME/.local/share/clavithor" "$HOME/.config/thor-input/kvm"
    rm -f "$HOME/.config/systemd/user/touch-master.service" \
          "$HOME/.config/autostart/ratatoskr-bureau.desktop" \
          "$HOME/.config/environment.d/90-clavier-fr.conf" \
          "$HOME/.local/share/applications/touch-master.desktop" \
          "$HOME/.local/share/applications/touch-master-stop.desktop" \
          "$HOME/.local/share/icons/hicolor/scalable/apps/touch-master.svg"
    [ "${1:-}" = "--tout" ] && rm -rf "$HOME/.config/thor-input"
    [ -e "$brightness" ] && sudo chown root "$brightness"

    echo "==> Retour a l'ecran du bas d'origine d'Armada"
    systemctl --user daemon-reload
    systemctl --user enable --now armada-bottom-screen.service
    echo
    echo "Clavithor est desinstalle. Redemarre la Thor."
}

main "$@"
