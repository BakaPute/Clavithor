#!/usr/bin/env bash
# OmniThor : désinstallation, SUR la Thor avec l'utilisateur armada. / Uninstall, ON the Thor as the user armada.
#   curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/uninstall.sh | bash
# Ajouter "-s -- --tout" après "bash" pour effacer aussi les réglages. / Add "-s -- --tout" after "bash" to erase the settings too.
set -uo pipefail

say() { printf '\n==> %s\n    %s\n' "$1" "$2"; }

# Les noms des versions 1.1.0 et antérieures. À retirer dans quelques versions.
old_versions() {
    systemctl --user disable --now touch-master.service 2>/dev/null
    pkill -u "$(id -u)" -f '/.local/share/thor-input/bin/'
    rm -rf "$HOME/.local/share/clavithor-lsfg" "$HOME/.local/share/thor-input" "$HOME/.local/share/clavithor" \
           "$HOME/.config/systemd/user/touch-master.service.d" "$HOME/.config/thor-input/kvm"
    rm -f "$HOME/.local/share/vulkan/implicit_layer.d/VkLayer_CLAVITHOR_frame_generation.json" "$HOME/.clavithor-lsfg" \
          "$HOME/.config/thor-input/lsfg/games/"*.env "$HOME/.config/systemd/user/touch-master.service" \
          "$HOME/.config/autostart/ratatoskr-bureau.desktop" "$HOME/.config/environment.d/50-ratatoskr-cursor.conf" \
          "$HOME/.local/share/applications/touch-master.desktop" "$HOME/.local/share/applications/touch-master-stop.desktop" \
          "$HOME/.local/share/icons/hicolor/scalable/apps/touch-master.svg"
    [ "$1" = "--tout" ] && rm -rf "$HOME/.config/thor-input"
}

main() {
    local plugins="${OMNITHOR_PLUGINS:-$HOME/homebrew/plugins}"
    local brightness="${OMNITHOR_BRIGHTNESS:-/etc/armada/bottom-screen-brightness}"
    [ "$(id -u)" -ne 0 ] || { echo "Lance ce script sans sudo (utilisateur armada). / Run this without sudo." >&2; exit 1; }

    say "Arrêt. Tape le mot de passe de la Thor s'il est demandé." "Stopping. Type the Thor's password if asked."
    sudo -v || exit 1
    # les courbes de ventilateur et les limites d'Armada, avant de retirer de quoi les remettre
    if [ -f "$plugins/omnithor/driver/bin/tuning.py" ]; then
        sudo /usr/bin/python3 -I -B -c "import sys; sys.path.insert(0, sys.argv[1]); import tuning; tuning.give_back()" "$plugins/omnithor/driver/bin"
    fi
    sudo rm -rf "$plugins/omnithor" "$plugins/thor-input"
    sudo systemctl restart plugin_loader.service
    # limite de charge installée par OmniThor (on la laisse si le module Gleipnir est là)
    if [ -e /var/local/bin/gleipnir ] && [ ! -d "$plugins/gleipnir" ]; then
        sudo systemctl disable --now gleipnir.service gleipnir-sleep.service
        sudo /var/local/bin/gleipnir --restore
        sudo rm -f /var/local/bin/gleipnir /etc/systemd/system/gleipnir.service /etc/systemd/system/gleipnir-sleep.service
        sudo rm -rf /var/lib/gleipnir
        sudo systemctl daemon-reload
    fi
    # génération d'images : moteur, couche Vulkan et relais de lancement
    rm -rf "$HOME/.local/share/omnithor-lsfg"
    rm -f "$HOME/.local/share/vulkan/implicit_layer.d/VkLayer_OMNITHOR_frame_generation.json" "$HOME/.omnithor-lsfg" \
          "$HOME/.config/omnithor/lsfg/games/"*.env
    systemctl --user disable --now omnithor.service
    pkill -u "$(id -u)" -f '/.local/share/omnithor/bin/'

    say "Suppression des fichiers" "Removing files"
    rm -rf "$HOME/.local/share/omnithor" "$HOME/.local/share/omnithor-gst" "$HOME/.config/omnithor/kvm" \
           "$HOME/.config/systemd/user/omnithor.service.d"
    rm -f "$HOME/.config/systemd/user/omnithor.service" \
          "$HOME/.config/autostart/omnithor-bureau.desktop" \
          "$HOME/.config/environment.d/90-clavier-fr.conf" \
          "$HOME/.config/environment.d/50-omnithor-cursor.conf" \
          "$HOME/.local/share/applications/omnithor.desktop" \
          "$HOME/.local/share/applications/omnithor-stop.desktop" \
          "$HOME/.local/share/icons/hicolor/scalable/apps/omnithor.svg"
    [ "${1:-}" = "--tout" ] && rm -rf "$HOME/.config/omnithor"
    old_versions "${1:-}"
    for file in "$brightness" "$brightness-sync"; do [ -e "$file" ] && sudo chown root "$file"; done

    say "Retour à l'écran du bas d'origine d'Armada" "Back to Armada's own bottom screen"
    systemctl --user daemon-reload
    systemctl --user enable --now armada-bottom-screen.service
    say "OmniThor est désinstallé. Redémarre la Thor." "OmniThor is uninstalled. Restart the Thor."
    echo
}

main "$@"
