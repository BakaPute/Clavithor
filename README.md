<div align="center">

# Clavithor

**Le second écran de l'AYN Thor devient un clavier AZERTY, un pavé tactile et un centre de commandes.**

Pour Armada OS, en mode jeu comme en mode bureau.

[English](README.en.md) · [Installer](#installer) · [Mettre à jour](#mettre-à-jour) · [Désinstaller](#désinstaller) · [Origine du projet](#origine-du-projet)

<img src="docs/images/keyboard.png" width="720" alt="Clavier AZERTY sur l'écran du bas">

</div>

## Ce qu'il fait

- **Clavier complet** avec AltGr, chiffres, accents et flèches : AZERTY, ou QWERTY / QWERTZ au choix.
- **Langues** : français, anglais, espagnol, allemand, italien. La langue suit celle de Steam et le clavier suit la langue ; les deux se changent dans les réglages (redémarrer après un changement de clavier).
- **Pavé tactile** comme sur un portable : toucher pour cliquer, deux doigts pour le clic droit et le défilement, toucher puis glisser pour déplacer une fenêtre, ou pour faire défiler les listes de Steam en mode jeu.
- **Accès rapide** : menus Steam, capture, copier-coller, lecture, volume et luminosité des deux écrans.
- **Page « Jeu »** :
  - **Profils** : les modes Éco / Équilibré / Performance d'Armada, tes propres profils (processeur, puce graphique, ventilateur) et le bilan de la dernière partie.
  - **Ventilo** : dessine tes courbes de ventilateur, indépendantes du mode de puissance, sans limite (une alerte s'affiche sous les vitesses conseillées).
  - **LSFG** : la génération d'images de Lossless Scaling, jeu par jeu (×2, ×3, ×4, qualité, mode léger, LSFG 3.1 ou 4). [Mode d'emploi](#génération-dimages-lsfg).
  - **Batterie** : limite de charge réglable de 60 à 100 % (Gleipnir), active seulement après un test réussi sur ta console.
- **Tableau de bord** : processeur, puce graphique, images par seconde, mémoire, batterie, stockage et températures. C'est la première page au réveil après un démarrage.
- **Réglages**, rangés en catégories dans une liste qui défile au doigt : pointeur et gestes, clavier et langue, écran et veille, apparence (couleurs, thème des menus, coins, raccourcis au choix) et lumières.
- **Lumières des sticks** : réglées stick par stick ou les deux ensemble, avec seize effets : fixe, zone par zone, deux couleurs, dégradé, respiration, fondu, rotation, arc-en-ciel, cycle, battement, clignotant, étincelles, flamme, température, batterie et jauge. Tant que tu ne les confies pas à Clavithor, la couleur reste celle d'Armada.
- **Écran économe** : éteint au démarrage de la console, puis après 30 s sans toucher (10 s une fois masqué) et se rallume au toucher.
- **Mode jeu et mode bureau**, avec le même fonctionnement.
- **Contrôle à distance (IPKVM)** : les deux écrans et le son dans le navigateur de ton PC. [Mode d'emploi](#contrôle-à-distance-ipkvm).

| Pavé tactile | Mixte |
|:---:|:---:|
| <img src="docs/images/trackpad.png" width="400" alt="Pavé tactile"> | <img src="docs/images/split.png" width="400" alt="Pavé et clavier"> |
| **Accès rapide** | **Réglages** |
| <img src="docs/images/quick.png" width="400" alt="Accès rapide"> | <img src="docs/images/settings.png" width="400" alt="Réglages"> |
| **Contrôle à distance** | **Tableau de bord** |
| <img src="docs/images/ipkvm.png" width="400" alt="Contrôle à distance"> | <img src="docs/images/dashboard.png" width="400" alt="Tableau de bord"> |
| <img src="docs/images/game.png" width="400" alt="Profils"> | <img src="docs/images/fan.png" width="400" alt="Courbe du ventilateur"> |
| <img src="docs/images/lsfg.png" width="400" alt="Profils LSFG"> | |

*Captures générées par le programme, avec des valeurs d'exemple.*

## Génération d'images (LSFG)

Il faut posséder [Lossless Scaling](https://store.steampowered.com/app/993090/) sur Steam. Clavithor n'a pas besoin du module Decky LSFG-VK.

1. Dans Steam : Lossless Scaling → Propriétés → Versions du jeu et bêtas → **lsfg-vk**.
2. Sur l'écran du bas : **Jeu** → **LSFG** → **Installer le moteur**.
3. Choisis un jeu → **Activer pour ce jeu**, puis lance-le. Le multiplicateur change ensuite en pleine partie, sauf pour réactiver une génération désactivée (le jeu se figerait : c'est pris au lancement suivant) ; le modèle (3.1 ou 4) et le mode léger, changés pendant que le jeu tourne, sont pris à son prochain lancement. LSFG 4 n'a pas de mode léger.

Aucune option de lancement à écrire : Armada lance le relais de Clavithor devant chaque jeu. Pendant le jeu, la page dit si le moteur est chargé et montre ce qu'il a écrit dans son journal. Pour les jeux concernés, le HDR et la couche gamescope WSI sont coupés, comme le fait Decky LSFG-VK.

Le moteur est [lsfg-vk](https://lsfg-vk.dev/) 2.1.0 de PancakeTAS (CC BY-NC-ND 4.0). Il n'est pas dans ce dépôt : il est téléchargé depuis la [compilation ARM64 de virtudude](https://github.com/virtudude/decky-lsfg-vk/releases/tag/lsfg-vk-2.1.0-aarch64), et vérifié par son empreinte.

Si tu avais Decky LSFG-VK : installe d'abord le moteur dans Clavithor (tes profils sont repris), puis désinstalle le module.

## Contrôle à distance (IPKVM)

1. Sur l'écran du bas : onglet **Accès → IPKVM → Activer**. La première fois, un petit module de capture est téléchargé (internet requis).
2. Sur un PC du même réseau, ouvre l'adresse affichée (`https://…:8443`). Le navigateur signale un certificat inconnu, fabriqué par ta Thor : accepte-le.
3. Tape le code à 6 chiffres affiché sur la Thor.

| Tu veux | Comment |
|---|---|
| Cliquer sur l'écran du haut | directement sur sa vue (bouton **Souris** pour rester dedans ; **Souris de jeu**, dans les réglages, pour viser) |
| Toucher l'écran du bas | clique sur sa vue |
| Voir un seul écran, ou changer leur taille | boutons **Haut / Les deux / Bas** en haut de page, et la barre entre les deux (double clic pour revenir) |
| Entendre le son | bouton **Son** |
| Envoyer du texte | colle-le, puis **Taper sur la Thor** (ou copie dans le presse-papiers en mode bureau) |
| Envoyer un fichier | glisse-le sur la page ; il arrive dans `Téléchargements/Clavithor` |
| Photo ou film de la console | bouton **Capture** ; le fichier arrive dans les téléchargements du PC |
| Récupérer un fichier | place-le dans ce dossier, puis clique son nom |

En mode bureau, KDE demande sur la Thor l'autorisation de partager l'écran : **choisis les deux écrans**.

**Sécurité.** Éteint par défaut. Réseau local uniquement, connexion chiffrée, un nouveau code à chaque activation, une seule personne à la fois. Blocage après 5 codes faux, arrêt après 20, ou après 5 minutes sans personne. Fermer la page arrête la capture ; **Arrêter l'IPKVM**, dans les réglages de la page, ferme tout. Qui entre contrôle toute la console : ne l'active pas sur un Wi-Fi public, et ne redirige pas le port sur ta box.

## Installer

**Il faut** : une AYN Thor sous Armada OS, avec Decky Loader et une connexion internet.

1. Ouvre un terminal sur la Thor : **Konsole** en mode bureau, ou SSH depuis un PC (à activer dans Armada Control, puis `ssh armada@ADRESSE-DE-LA-THOR`). Si tu n'as jamais changé le mot de passe, fais-le avec `passwd`.
2. Colle cette ligne :

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/Clavithor/main/install.sh | bash
```

3. Tape ton mot de passe quand il est demandé, puis **redémarre la Thor**.

Le module apparaît dans Decky (menu rapide de Steam) sous le nom **Clavithor**.

<details>
<summary>Ce que le script change sur la console</summary>

| Élément | Emplacement |
|---|---|
| Module Decky | `~/homebrew/plugins/thor-input/` |
| Programme | `~/.local/share/thor-input/` |
| Service | `~/.config/systemd/user/touch-master.service` (et `.d/reveil.conf`) |
| Clavier français | `~/.config/environment.d/90-clavier-fr.conf` |
| Mode bureau | `~/.config/autostart/ratatoskr-bureau.desktop` |
| Luminosité du bas | propriétaire de `/etc/armada/bottom-screen-brightness` |

Le service `armada-bottom-screen` d'origine est désactivé tant que Clavithor est actif. Les noms internes (`thor-input`, `touch-master`) viennent du projet d'origine et sont gardés exprès.
</details>

## Mettre à jour

**La même ligne que pour installer**, puis redémarre. Tes réglages sont conservés.

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/Clavithor/main/install.sh | bash
```

- **Après une mise à jour d'Armada OS**, rien à faire en principe : tout est dans les dossiers conservés. Si l'écran du bas ne répond plus, relance la ligne.
- **N'installe pas de mise à jour « Ratatoskr »** depuis un magasin de modules : elle remplacerait Clavithor. Si c'est arrivé, relance la ligne.
- **Pour récupérer les nouveautés de Ratatoskr** (côté dépôt), il faut les fusionner avec celles de Clavithor. Sur GitHub, ne clique **jamais** sur « Discard commits » dans « Sync fork » : cela effacerait Clavithor.

Depuis la console, **sans ligne de commande** : menu rapide → Decky → Clavithor → **Mise à jour**. Pour le permettre, le module tourne avec les droits administrateur et installe ce qui se trouve sur la branche `main` de ce dépôt.

## Désinstaller

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/Clavithor/main/uninstall.sh | bash
```

Puis redémarre. L'écran du bas d'origine d'Armada est réactivé. Tes réglages sont gardés ; pour les effacer aussi :

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/Clavithor/main/uninstall.sh | bash -s -- --tout
```

## En cas de problème

| Symptôme | À essayer |
|---|---|
| Écran du bas noir | redémarre ; sinon `armada-run-bottom -- gamescopectl drm_sleep_internal_screen 0` |
| Mauvaise disposition des touches | **Réglages → Clavier**, puis redémarre |
| Rien en mode bureau | repasse par le mode jeu, puis retourne au bureau |
| Autre | bouton **Run Diagnostics** dans Decky ; journal dans `/tmp/thor-input-debug.log` |

## Origine du projet

Clavithor est un fork de **[Ratatoskr](https://github.com/venatrix-ritz/Ratatoskr)**, créé par **Ven ([venatrix-ritz](https://github.com/venatrix-ritz))**. Le cœur du projet (lecture du tactile, clavier et souris virtuels, module Decky) est son travail. Merci à lui.

Clavithor y ajoute : l'AZERTY français, la nouvelle interface, l'extinction automatique de l'écran, le mode bureau, le toucher-glisser et les scripts d'installation. Ces changements ont été écrits avec Claude (Anthropic).

Essayé sur une AYN Thor Max sous Armada OS. Projet non affilié à AYN ni à Armada. Voir aussi [CREDITS.md](CREDITS.md) ; la [documentation d'origine](docs/) (en anglais) décrit le fonctionnement interne.

## Licence

MIT, comme le projet d'origine : voir [LICENSE](LICENSE).

La limite de charge utilise le script [Gleipnir](https://github.com/venatrix-ritz/Gleipnir) de Ven (venatrix-ritz), lui-même adapté du travail de MgeeeeK. Il est dans `gleipnir/`, modifié pour que la limite soit réglable, sous licence GPL-2.0-or-later (`LICENSES/GPL-2.0.txt`).
