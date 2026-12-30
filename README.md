<div align="center">

# OmniThor

**Le couteau suisse du second écran de l'AYN Thor.**

Clavier, tableau de bord, réglages de jeu, lumières des sticks et contrôle à distance.<br>
Pour Armada OS, en mode jeu comme en mode bureau. *Anciennement Clavithor.*

[English](README.en.md) · [Installer](#installer) · [Mettre à jour](#mettre-à-jour) · [Désinstaller](#désinstaller) · [Origine du projet](#origine-du-projet)

<img src="docs/images/banner.png" width="900" alt="Tableau de bord, clavier et page Jeu">

</div>

## Tout ce qu'il fait

| | |
|---|---|
| 📊 **[Tableau de bord](#tableau-de-bord-et-accès-rapide)** | processeur, puce graphique, FPS, mémoire, batterie, températures |
| ⌨️ **[Clavier et pavé tactile](#clavier-et-pavé-tactile)** | AZERTY, QWERTY, QWERTZ, gestes, mode stylet |
| 🎮 **[Profils et ventilateur](#profils-et-ventilateur)** | modes d'Armada, tes profils, tes courbes, bilan de partie |
| 🖼️ **[Génération d'images](#génération-dimages-lsfg)** | Lossless Scaling réglé jeu par jeu |
| 🔋 **[Limite de charge](#limite-de-charge)** | arrêt de la charge entre 60 et 100 % |
| 💡 **[Lumières des sticks](#lumières-des-sticks)** | seize effets, stick par stick |
| 🎨 **[Personnalisation](#réglages-et-apparence)** | couleurs, thèmes, raccourcis, langue |
| 🖥️ **[Contrôle à distance](#contrôle-à-distance-ipkvm)** | les deux écrans et le son dans le navigateur d'un PC |

*Les captures sont générées par le programme, avec des valeurs d'exemple.*

## Tableau de bord et accès rapide

Le **tableau de bord** s'affiche au premier toucher après un démarrage : charge de chaque cœur, fréquence de la puce graphique, images par seconde, mémoire, stockage, autonomie restante, températures, ventilateur et adresse réseau. En haut de chaque page, une flèche indique si la batterie se charge ou se vide.

L'**accès rapide** réunit menus Steam, capture, copier-coller, lecture, volume et luminosité des deux écrans.

| Tableau de bord | Accès rapide |
|:---:|:---:|
| <img src="docs/images/dashboard.png" width="400" alt="Tableau de bord"> | <img src="docs/images/quick.png" width="400" alt="Accès rapide"> |

## Clavier et pavé tactile

- **Clavier complet** avec AltGr, chiffres, accents et flèches.
- **Pavé tactile** comme sur un portable : toucher pour cliquer, deux doigts pour le clic droit et le défilement, toucher puis glisser pour déplacer une fenêtre ou faire défiler les listes de Steam.
- **Mixte** : les deux à la fois.
- Aussi : raccourcis au choix au-dessus du pavé, mode stylet et pavé PS avec Chiaki.

| Clavier | Pavé tactile | Mixte |
|:---:|:---:|:---:|
| <img src="docs/images/keyboard.png" width="270" alt="Clavier"> | <img src="docs/images/trackpad.png" width="270" alt="Pavé tactile"> | <img src="docs/images/split.png" width="270" alt="Pavé et clavier"> |

## Profils et ventilateur

- **Modes d'Armada** (Éco, Équilibré, Performance) en un toucher.
- **Tes profils** : processeur plus ou moins bridé, plafond de la puce graphique, ventilateur.
- **Tes courbes de ventilateur**, dessinées au doigt et indépendantes du mode de puissance. Aucune limite : une alerte s'affiche sous les vitesses conseillées.
- **Bilan de la dernière partie** : durée, FPS moyens et bas, températures maximales, batterie et puissance.
- **Alertes** de batterie faible et de surchauffe.

| Profils | Courbe du ventilateur |
|:---:|:---:|
| <img src="docs/images/game.png" width="400" alt="Profils"> | <img src="docs/images/fan.png" width="400" alt="Courbe du ventilateur"> |

## Génération d'images (LSFG)

<img src="docs/images/lsfg.png" width="400" align="right" alt="Profils LSFG">

La génération d'images de [Lossless Scaling](https://store.steampowered.com/app/993090/), qu'il faut posséder sur Steam. Le module Decky LSFG-VK n'est pas nécessaire.

1. Dans Steam : Lossless Scaling → Propriétés → Versions du jeu et bêtas → **lsfg-vk**.
2. Sur l'écran du bas : **Jeu** → **LSFG** → **Installer le moteur**.
3. Choisis un jeu → **Activer pour ce jeu**, puis lance-le.

Chaque jeu a ses réglages : ×2, ×3, ×4, qualité du flux, mode léger, LSFG 3.1 ou 4.

**En cours de partie** : le multiplicateur change en direct. Réactiver une génération désactivée attend le lancement suivant (sinon le jeu se fige), comme le modèle et le mode léger. LSFG 4 n'a pas de mode léger.

Aucune option de lancement à écrire : Armada lance le relais d'OmniThor devant chaque jeu. Pour les jeux concernés, le HDR et la couche gamescope WSI sont coupés.

Le moteur est [lsfg-vk](https://lsfg-vk.dev/) 2.1.0 de PancakeTAS (CC BY-NC-ND 4.0). Il n'est pas dans ce dépôt : il est téléchargé depuis la [compilation ARM64 de virtudude](https://github.com/virtudude/decky-lsfg-vk/releases/tag/lsfg-vk-2.1.0-aarch64), et vérifié par son empreinte.

Tu avais Decky LSFG-VK ? Installe d'abord le moteur dans OmniThor (tes profils sont repris), puis désinstalle le module.

<br clear="right">

## Limite de charge

<img src="docs/images/charge.png" width="400" align="right" alt="Limite de charge">

Pour ménager la batterie, la charge peut s'arrêter entre **60 et 100 %**, avec ou sans recharge pendant la veille.

1. **Jeu** → **Batterie** → **Installer la limite**.
2. Branche le chargeur, batterie entre 10 et 90 %, puis **Lancer le test (5 min)**.

Rien n'est limité tant que le test n'a pas réussi sur ta console. Après une mise à jour d'Armada, refais-le.

<br clear="right">

## Lumières des sticks

Dans **Réglages → Lumières**, confie les lumières à OmniThor, puis règle les deux sticks ensemble ou chacun de son côté : effet, couleurs, luminosité, vitesse et sens.

| Famille | Effets |
|---|---|
| Couleurs | fixe, zone par zone (4 zones par stick), deux couleurs, dégradé |
| Animés | respiration, fondu, rotation, arc-en-ciel, cycle de couleurs, battement de cœur, clignotant, étincelles, flamme |
| Selon la console | température, batterie, jauge de batterie (avec tes propres paliers) |

Tant que tu ne les confies pas à OmniThor, le réglage d'Armada reste en place.

| Réglage d'un effet | Liste des effets |
|:---:|:---:|
| <img src="docs/images/lights.png" width="400" alt="Lumières des sticks"> | <img src="docs/images/lights-effects.png" width="400" alt="Liste des effets"> |

## Réglages et apparence

Des catégories à gauche, une liste qui défile au doigt à droite.

- **Apparence** : couleur principale, couleur des menus, coins, boutons de raccourci.
- **Langue** : français, anglais, espagnol, allemand, italien. Elle suit celle de Steam, et le clavier suit la langue ; les deux se choisissent aussi à la main (redémarrer après un changement de clavier).
- **Écran économe** : éteint au démarrage, puis après 30 s sans toucher (10 s une fois masqué), et rallumé au toucher. Les durées se règlent.

| Pointeur | Apparence |
|:---:|:---:|
| <img src="docs/images/settings.png" width="400" alt="Réglages du pointeur"> | <img src="docs/images/look.png" width="400" alt="Apparence"> |

## Contrôle à distance (IPKVM)

<div align="center">
<img src="docs/images/web.png" width="820" alt="La Thor dans le navigateur d'un PC (images d'exemple)">
</div>

1. Sur l'écran du bas : **Accès → IPKVM → Activer le contrôle à distance**. La première fois, un petit module de capture est téléchargé (internet requis).
2. Sur un PC du même réseau, ouvre l'adresse affichée (`https://…:8443`). Le navigateur signale un certificat inconnu, fabriqué par ta Thor : accepte-le.
3. Tape le code à 6 chiffres affiché sur la Thor.

<img src="docs/images/ipkvm.png" width="300" align="right" alt="Adresse et code sur la Thor">

| Tu veux | Comment |
|---|---|
| Cliquer sur l'écran du haut | directement sur sa vue (bouton **Souris** pour rester dedans ; **Souris de jeu**, dans les réglages, pour viser) |
| Toucher l'écran du bas | clique sur sa vue |
| Voir un seul écran, ou changer leur taille | boutons **Haut / Les deux / Bas**, et la barre entre les deux (double clic pour revenir) |
| Entendre le son | bouton **Son** |
| Envoyer du texte | colle-le, puis **Taper sur la Thor** (ou copie dans le presse-papiers en mode bureau) |
| Envoyer un fichier | glisse-le sur la page ; il arrive dans `Téléchargements/OmniThor` |
| Photo ou film de la console | bouton **Capture** ; le fichier arrive dans les téléchargements du PC |
| Récupérer un fichier | place-le dans ce dossier, puis clique son nom |

En mode bureau, KDE demande sur la Thor l'autorisation de partager l'écran : **choisis les deux écrans**.

<br clear="right">

**Sécurité.** Éteint par défaut. Réseau local uniquement, connexion chiffrée, un nouveau code à chaque activation, une seule personne à la fois. Blocage après 5 codes faux, arrêt après 20, ou après 5 minutes sans personne. Fermer la page arrête la capture ; **Arrêter l'IPKVM**, dans les réglages de la page, ferme tout. Qui entre contrôle toute la console : ne l'active pas sur un Wi-Fi public, et ne redirige pas le port sur ta box.

## Installer

**Il faut** : une AYN Thor sous Armada OS, avec Decky Loader et une connexion internet.

1. Ouvre un terminal sur la Thor : **Konsole** en mode bureau, ou SSH depuis un PC (à activer dans Armada Control, puis `ssh armada@ADRESSE-DE-LA-THOR`). Si tu n'as jamais changé le mot de passe, fais-le avec `passwd`.
2. Colle cette ligne :

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash
```

3. Tape ton mot de passe quand il est demandé, puis **redémarre la Thor**.

Le module apparaît dans Decky (menu rapide de Steam) sous le nom **OmniThor**.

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

Le service `armada-bottom-screen` d'origine est désactivé tant qu'OmniThor est actif. Certains noms internes viennent du projet d'origine (`thor-input`, `touch-master`) ou de l'ancien nom (`clavithor-lsfg`) : ils sont gardés exprès, pour ne pas perdre les réglages.
</details>

## Mettre à jour

Depuis la console, **sans ligne de commande** : menu rapide → Decky → OmniThor → **Rechercher une mise à jour**, puis **Mettre à jour**, et redémarre. Le module tourne avec les droits administrateur et installe ce qui se trouve sur la branche `main` de ce dépôt.

Ou relance **la même ligne que pour installer** :

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash
```

- **Tu avais Clavithor ?** La mise à jour depuis Decky suffit, réglages compris.
- **Après une mise à jour d'Armada OS**, rien à faire en principe. Si l'écran du bas ne répond plus, relance la ligne.
- **N'installe pas de mise à jour « Ratatoskr »** depuis un magasin de modules : elle remplacerait OmniThor. Si c'est arrivé, relance la ligne.

## Désinstaller

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/uninstall.sh | bash
```

Puis redémarre. L'écran du bas d'origine d'Armada est réactivé. Tes réglages sont gardés ; pour les effacer aussi :

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/uninstall.sh | bash -s -- --tout
```

## En cas de problème

| Symptôme | À essayer |
|---|---|
| Écran du bas noir | redémarre ; sinon `armada-run-bottom -- gamescopectl drm_sleep_internal_screen 0` |
| Mauvaise disposition des touches | **Réglages → Clavier**, puis redémarre |
| Rien en mode bureau | repasse par le mode jeu, puis retourne au bureau |
| Autre | Decky → OmniThor → **Lancer le diagnostic** ; journal dans `/tmp/thor-input-debug.log` |

## Origine du projet

OmniThor est un projet à part, construit à partir de **[Ratatoskr](https://github.com/venatrix-ritz/Ratatoskr)**, le clavier et pavé tactile créé par **Ven ([venatrix-ritz](https://github.com/venatrix-ritz))**. La lecture du tactile, le clavier et la souris virtuels et la base du module Decky viennent de son travail. Merci à lui.

Depuis, le projet a pris sa propre direction : tableau de bord, nouvelle interface, claviers et langues, profils et ventilateur, génération d'images, limite de charge, lumières, contrôle à distance, mise à jour depuis Decky. Ces ajouts ont été écrits avec Claude (Anthropic).

Essayé sur une AYN Thor Max sous Armada OS. La limite de charge et les langues autres que le français ont été peu ou pas essayées sur une vraie console. Projet non affilié à AYN ni à Armada. Voir aussi [CREDITS.md](CREDITS.md) ; la [documentation d'origine](docs/) (en anglais) décrit le fonctionnement interne.

## Licence

MIT, comme le projet d'origine : voir [LICENSE](LICENSE).

La limite de charge utilise le script [Gleipnir](https://github.com/venatrix-ritz/Gleipnir) de Ven (venatrix-ritz), lui-même adapté du travail de MgeeeeK. Il est dans `gleipnir/`, modifié pour que la limite soit réglable, sous licence GPL-2.0-or-later (`LICENSES/GPL-2.0.txt`).
