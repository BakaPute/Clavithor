# OmniThor

Plugin Decky pour l'AYN Thor (deux écrans, Snapdragon 8 Gen 2) sous Armada OS (Fedora aarch64, gamescope, KDE).
Il gère l'écran du bas : clavier, trackpad, cases tactiles, macros, carte, IPKVM par navigateur, LSFG, ventilateur, charge, lumières.
Le propriétaire débute : parle-lui en français simple. Pièces et rôles : `docs/architecture.md`, `docs/development.md`.

## Règles
- `main` et `decky` sont installés directement par les consoles, et une partie tourne en administrateur. Travaille dans une branche.
  Pousser sur ces deux branches, lancer `scripts/publish-zip.sh` ou changer de version : seulement si le propriétaire le demande.
- Pas de réécriture générale, pas de changement d'apparence ni de comportement sans son accord.
- Garde `bin/legacy.py`, `scripts/build-release.py` (mise à jour depuis la 1.1.0) et la reprise de `pads.json` et `maps.json`.
- L'IPKVM reste limité au réseau local et protégé par son code. N'affaiblis aucune protection.
- Dépôt public : aucune adresse, aucun mot de passe, aucune donnée personnelle, ni dans les fichiers ni dans les commits.
  `local/` est ignoré par git.
- Rien sur les dépôts d'Armada : ni issue, ni pull request, ni commentaire.
- Tout nouveau texte affiché est traduit en en, es, de et it (`bin/i18n.py`, `bin/i18n_web.py`).
- Une correction : d'abord un test qui échoue, puis la correction, un commit par problème.

## Pièges
- **Manette** (`docs/gamepad.md`) : `SendEvent` d'InputPlumber plante, on écrit donc dans la manette physique. Elle se dit USB alors
  qu'elle est soudée : on la reconnaît par `phys` (`rsinput…`), jamais par son bus. Un stick tenu (« fuzz ») et une écoute de macro
  (EVIOCGRAB) sont toujours rendus au jeu, même si le programme est tué.
- **Capture** (`bin/top_feed.py`, `bin/capture_stall.py`, `bin/mirror.py`, `bin/kvm_media.py`) : gamescope n'a que quatre tampons
  partagés. Quand l'IPKVM filme, lui seul filme et donne ses images aux cases. Il peut se figer en gardant son verrou : d'où la preuve
  de vie. Un flux PipeWire de gamescope n'a qu'un format à la fois, et n'envoie une image que si l'écran change : une image immobile
  n'est pas une panne.
- **Menus Steam** : ouverts par le panneau Decky (`dist/index.js`, sans étape de compilation), pas par des raccourcis que le jeu recevrait.
- **Decky** embarque son propre Python et ses bibliothèques : les outils du système se lancent sans ses variables `LD_*` et `PYTHON*`.

## Commandes
```bash
scripts/test.sh                                 # tous les tests, en parallèle (une dizaine de secondes)
python3 -m pytest -q tests/test_pads.py         # un seul fichier
pyflakes3 main.py debug_codes.py bin/*.py && shellcheck -S warning scripts/*.sh install.sh uninstall.sh
python3 scripts/build-zip.py /tmp/OmniThor.zip  # l'archive du dernier commit (pas des fichiers en cours)
```
Un test ignoré n'est pas un test réussi. Ce qui touche au vrai gamescope, à l'encodeur vidéo ou à la manette se vérifie sur la console.
