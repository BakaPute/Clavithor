#!/usr/bin/env bash
# OmniThor : installation ET mise à jour. / Install AND update.
#   Sur la Thor (Terminal) / On the Thor:
#     curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash
#   Depuis un ordinateur / From a computer (192.168.1.XX : l'adresse IP de la Thor / the Thor's IP address):
#     ssh -t armada@192.168.1.XX "curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash"
set -euo pipefail

say() { printf '\n==> %s\n    %s\n' "$1" "$2"; }
stop() { printf '\n!! %s\n!! %s\n' "$1" "$2" >&2; exit 1; }

main() {
    local repo="${OMNITHOR_REPO:-BakaPute/OmniThor}" branch="${OMNITHOR_BRANCH:-main}"
    local plugins="${OMNITHOR_PLUGINS:-$HOME/homebrew/plugins}" model="${OMNITHOR_MODEL:-/sys/firmware/devicetree/base/model}"
    local name sha answer n

    [ "$(id -u)" -ne 0 ] || stop "Lance cette ligne sans sudo, avec l'utilisateur armada." "Run this line without sudo, as the user armada."
    name="$(tr -d '\0' < "$model" 2>/dev/null || true)"
    case "$name" in
        "AYN Thor"*) ;;
        *) stop "Cette machine n'est pas une AYN Thor (${name:-modèle inconnu}). Es-tu bien connecté à la Thor ?" \
                "This machine is not an AYN Thor (${name:-unknown model}). Are you really connected to the Thor?" ;;
    esac
    [ -d "$plugins" ] || stop "Decky est introuvable. Démarre une fois la Thor en mode jeu, puis recommence." \
                              "Decky was not found. Start the Thor once in Game Mode, then try again."

    tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
    say "1/4  Téléchargement d'OmniThor" "Downloading OmniThor"
    if [ -n "${OMNITHOR_ARCHIVE:-}" ]; then cp "$OMNITHOR_ARCHIVE" "$tmp/src.tar.gz"
    else
        curl -fsSL --retry 3 "https://codeload.github.com/$repo/tar.gz/refs/heads/$branch" -o "$tmp/src.tar.gz" ||
            stop "Téléchargement impossible : la Thor est-elle connectée à Internet ?" "Download failed: is the Thor connected to the internet?"
    fi
    mkdir "$tmp/src"; tar -xzf "$tmp/src.tar.gz" -C "$tmp/src" --strip-components=1
    python3 -B "$tmp/src/scripts/build-zip.py" "$tmp/OmniThor.zip" > /dev/null

    say "2/4  Installation. Tape le mot de passe de la Thor s'il est demandé (à l'origine : armada). Rien ne s'affiche pendant que tu tapes, c'est normal." \
        "Installing. Type the Thor's password if asked (originally: armada). Nothing shows while you type, that is normal."
    sudo -v || stop "Mot de passe refusé : relance la même ligne." "Wrong password: run the same line again."
    sudo rm -rf "$plugins/omnithor/driver" "$plugins/thor-input"  # thor-input : le dossier des versions 1.1.0 et antérieures
    sudo python3 -I -m zipfile -e "$tmp/OmniThor.zip" "$plugins/"
    # version installée, pour le bouton de mise à jour du module
    if sha="$(curl -fsSL -H 'Accept: application/vnd.github.sha' "https://api.github.com/repos/$repo/commits/$branch" 2>/dev/null)"; then
        echo "$sha" | sudo tee "$plugins/omnithor/VERSION" >/dev/null
    fi

    say "3/4  Démarrage (Decky redémarre, le module prépare le reste)" "Starting (Decky restarts, the plugin sets up the rest)"
    sudo systemctl restart plugin_loader.service

    say "4/4  Vérification, une demi-minute au plus" "Checking, half a minute at most"
    for n in $(seq 1 30); do
        if systemctl --user is-active --quiet omnithor.service 2>/dev/null; then n=ok; break; fi
        sleep 1
    done
    if [ "$n" = ok ]; then
        say "OmniThor est installé et tourne. Redémarre la Thor pour tout appliquer." "OmniThor is installed and running. Restart the Thor to apply everything."
    else
        say "OmniThor est installé. Il démarrera avec la Thor, en mode jeu : redémarre-la." "OmniThor is installed. It will start with the Thor, in Game Mode: restart it."
    fi
    echo "    Écran du bas noir au démarrage ? Touche-le, il s'allume. / Bottom screen black at start-up? Touch it."
    if { : < /dev/tty; } 2>/dev/null; then
        printf '\n    Redémarrer maintenant ? Restart now? [o/N] '
        read -r -t 120 answer < /dev/tty || answer=""
        case "$answer" in [oOyY]*) sudo systemctl reboot ;; esac
    fi
    echo
}

main "$@"
