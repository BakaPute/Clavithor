<div align="center">

<img src="docs/images/banner.jpg" width="100%" alt="OmniThor : tout ce que ton AYN Thor sait faire, sur son deuxième écran">

### Un seul module. Ton deuxième écran devient le poste de commande de la console.

Clavier, tableau de bord, génération d'images, ventilateur, batterie, lumières, et ta Thor jouable depuis un PC.<br>
Pour Armada OS, en mode jeu comme en mode bureau. Gratuit et open source.

**[⚡ Installer depuis Decky](#installer)** · [Mettre à jour](#mettre-à-jour) · [🇬🇧 English](README.en.md)

</div>

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash
```

<div align="center">

| 📊 | 👆 | 🚀 | 🌀 | 💡 | 🎮 | 🔋 | 🎨 |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| [Tableau<br>de bord](#-tout-voir-dun-coup-dœil) | [Clavier<br>et pavé](#-un-vrai-clavier-sous-tes-pouces) | [LSFG<br>×2 ×3 ×4](#-plus-dimages-par-seconde) | [Profils et<br>ventilateur](#-silence-ou-pleine-puissance) | [16 effets<br>RGB](#-des-sticks-qui-te-ressemblent) | [Jouer<br>sur PC](#-ta-thor-dans-un-navigateur) | [Limite de<br>charge](#-une-batterie-qui-dure) | [Thèmes](#-à-tes-couleurs) |

</div>

---

## 💡 Des sticks qui te ressemblent

**Seize effets, quatre zones par stick, et chaque stick fait ce qu'il veut.** Arc-en-ciel à gauche, niveau de batterie à droite ? Deux touches et c'est réglé.

<table>
<tr><td align="center"><img src="docs/images/fx/rainbow.gif" width="200" alt="Arc-en-ciel"><br><b>Arc-en-ciel</b></td><td align="center"><img src="docs/images/fx/rotate.gif" width="200" alt="Rotation"><br><b>Rotation</b></td><td align="center"><img src="docs/images/fx/fire.gif" width="200" alt="Flamme"><br><b>Flamme</b></td><td align="center"><img src="docs/images/fx/blink.gif" width="200" alt="Clignotant"><br><b>Clignotant</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/gradient.gif" width="200" alt="Dégradé"><br><b>Dégradé</b></td><td align="center"><img src="docs/images/fx/duo.gif" width="200" alt="Deux couleurs"><br><b>Deux couleurs</b></td><td align="center"><img src="docs/images/fx/zones.gif" width="200" alt="Zone par zone"><br><b>Zone par zone</b></td><td align="center"><img src="docs/images/fx/sparkle.gif" width="200" alt="Étincelles"><br><b>Étincelles</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/breathe.gif" width="200" alt="Respiration"><br><b>Respiration</b></td><td align="center"><img src="docs/images/fx/heartbeat.gif" width="200" alt="Battement de cœur"><br><b>Battement de cœur</b></td><td align="center"><img src="docs/images/fx/fade.gif" width="200" alt="Fondu"><br><b>Fondu</b></td><td align="center"><img src="docs/images/fx/spectrum.gif" width="200" alt="Cycle de couleurs"><br><b>Cycle de couleurs</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/temperature.gif" width="200" alt="Selon la température"><br><b>Selon la température</b></td><td align="center"><img src="docs/images/fx/battery.gif" width="200" alt="Selon la batterie"><br><b>Selon la batterie</b></td><td align="center"><img src="docs/images/fx/gauge.gif" width="200" alt="Jauge de batterie"><br><b>Jauge de batterie</b></td><td align="center"><img src="docs/images/fx/static.gif" width="200" alt="Fixe"><br><b>Fixe</b></td></tr>
</table>

<sub>Animations calculées par le code qui pilote les LED, appliquées à une photo des sticks.</sub>

<img src="docs/images/anim-lights.gif" width="430" align="right" alt="Réglage des lumières">

**Tout se règle au doigt**
- une ou deux couleurs, ou une par zone
- luminosité, vitesse, sens de rotation
- tes propres paliers de température et de batterie
- les deux sticks ensemble ou chacun le sien

Dans **Réglages → Lumières**, confie les lumières à OmniThor. Tu changes d'avis ? Armada les reprend, avec ton ancien réglage.

<br clear="both">

## 📊 Tout voir d'un coup d'œil

<img src="docs/images/anim-dashboard.gif" width="430" align="right" alt="Tableau de bord en direct">

**Ce que fait ta console, sans superposition sur le jeu.**

- images par seconde et charge de chaque cœur
- puce graphique, mémoire, stockage
- températures et vitesse du ventilateur
- autonomie restante, et une flèche qui dit si la batterie se charge ou se vide

C'est la première page au réveil de l'écran. Tu peux en choisir une autre.

<br clear="both">

## 🚀 Plus d'images par seconde

<img src="docs/images/anim-lsfg.gif" width="430" align="right" alt="Réglage LSFG en direct">

**La génération d'images de [Lossless Scaling](https://store.steampowered.com/app/993090/), intégrée.** ×2, ×3 ou ×4, réglée jeu par jeu, et changée **pendant la partie**.

Aucun autre module à installer, aucune option de lancement à écrire.

1. Sur Steam, il faut posséder Lossless Scaling : Propriétés → Versions du jeu et bêtas → **lsfg-vk**.
2. Sur l'écran du bas : **Jeu → LSFG → Installer le moteur**.
3. Choisis un jeu → **Activer pour ce jeu**, puis lance-le.

<br clear="both">

<details>
<summary>Bon à savoir sur LSFG</summary>

- Réactiver une génération désactivée attend le lancement suivant (sinon le jeu se fige), comme le changement de modèle ou de mode léger. LSFG 4 n'a pas de mode léger.
- Pour les jeux concernés, le HDR et la couche gamescope WSI sont coupés.
- Le moteur est [lsfg-vk](https://lsfg-vk.dev/) 2.1.0 de PancakeTAS (CC BY-NC-ND 4.0). Il n'est pas dans ce dépôt : il est téléchargé depuis la [compilation ARM64 de virtudude](https://github.com/virtudude/decky-lsfg-vk/releases/tag/lsfg-vk-2.1.0-aarch64) et vérifié par son empreinte.
- Un jeu a déjà des options de lancement ? Elles sont gardées. Si tu en colles pendant que Steam tourne, redémarre la console : Armada y remet son lanceur, dont OmniThor a besoin. Pour un jeu qui a un profil, un appel à un ancien outil LSFG désinstallé (`~/.lsfg`) est retiré des options.
- Tu avais Decky LSFG-VK ? Installe d'abord le moteur dans OmniThor (tes profils sont repris), puis désinstalle le module.
</details>

## 🌀 Silence ou pleine puissance

<img src="docs/images/anim-fan.gif" width="430" align="right" alt="Courbe de ventilateur tirée au doigt">

**Dessine ta courbe de ventilateur avec le doigt.** Elle est à toi, sans limite : une alerte s'affiche si tu passes sous les vitesses conseillées.

- plusieurs courbes, indépendantes du mode de puissance
- tes profils : processeur, puce graphique, ventilateur
- les modes d'Armada (Éco, Équilibré, Performance) en un toucher

<br clear="both">

<img src="docs/images/game.png" width="430" align="right" alt="Profils et bilan de partie">

**Et après la partie, le bilan** : durée, FPS moyens et bas, températures maximales, batterie consommée, puissance.

Des **alertes** te préviennent si la batterie est faible ou si la console chauffe.

<br clear="both">

## 🎮 Ta Thor dans un navigateur

<div align="center"><img src="docs/images/web-game.jpg" width="860" alt="Le mode jeu dans le navigateur (image d'exemple)"></div>

**Ouvre une adresse sur ton PC, tape un code, et la console est là** : les deux écrans, le son, ton clavier, ta souris. Rien à installer sur le PC.

### Mode jeu : joue au clavier et à la souris 🆕

Le bouton **Jouer** passe la page sur une liaison réglée pour le retard le plus court, dans la fenêtre ou en plein écran :

- **jusqu'à 1080p et 120 images par seconde**, encodage matériel de la Thor
- **curseur toujours visible**, et la visée s'active toute seule quand le jeu cache le sien : souris brute, sans l'accélération du PC
- **test de débit** qui mesure ta liaison et applique les réglages adaptés
- **débit automatique** quand le Wi-Fi faiblit, et retard affiché en direct

| Réglage | Débit conseillé | Liaison mesurée, au moins |
|---|:---:|:---:|
| 720p, 30 i/s | 2 à 8 Mb/s | 5 Mb/s |
| 720p, 60 i/s | 8 à 12 Mb/s | 16 Mb/s |
| 900p, 60 i/s | 14 Mb/s | 28 Mb/s |
| 1080p, 60 i/s | 20 à 30 Mb/s | 40 Mb/s |

`Ctrl+Alt+Maj+Q` pour quitter, `+M` pour passer du curseur à la visée, `+S` pour l'affichage du retard. Chrome ou Edge conseillés. Disponible quand la Thor est en mode jeu, pas en mode bureau.

### Contrôle à distance (IPKVM)

<img src="docs/images/ipkvm.png" width="300" align="right" alt="Adresse et code sur la Thor">

1. Sur la Thor : **Accès → IPKVM → Activer le contrôle à distance**. La première fois, un petit module de capture est téléchargé (internet requis).
2. Sur un PC du même réseau, ouvre l'adresse affichée. Le navigateur signale un certificat inconnu, fabriqué par ta Thor : accepte-le.
3. Tape le code à 6 chiffres.

<br clear="both">

| Tu veux | Comment |
|---|---|
| Cliquer en haut, toucher en bas | directement sur les vues |
| Voir un seul écran, changer leur taille | **Haut / Les deux / Bas**, et la barre entre les deux |
| Entendre le son | bouton **Son** |
| Envoyer du texte | colle-le, puis **Taper sur la Thor** |
| Échanger des fichiers | glisse-les sur la page ; ils arrivent dans `Téléchargements/OmniThor` |
| Photo ou film de la console | bouton **Capture** ; le fichier arrive sur le PC |

En mode bureau, KDE demande sur la Thor l'autorisation de partager l'écran : **choisis les deux écrans**.

> **Sécurité.** Éteint par défaut. Réseau local uniquement, connexion chiffrée, un nouveau code à chaque activation, une seule personne à la fois. Blocage après 5 codes faux, arrêt après 20, ou après 5 minutes sans personne. Qui entre contrôle toute la console : ne l'active pas sur un Wi-Fi public, et ne redirige pas le port sur ta box.

## 👆 Un vrai clavier sous tes pouces

<img src="docs/images/anim-keyboard.gif" width="430" align="right" alt="Frappe sur le clavier">

**AZERTY, QWERTY ou QWERTZ, avec AltGr, accents et flèches**, dans tous les jeux et sur le bureau.

- **pavé tactile** comme sur un portable : toucher, clic droit à deux doigts, défilement, glisser
- **mixte** : clavier et pavé ensemble
- mode stylet, pavé PS avec Chiaki, vibrations

<br clear="both">

| Pavé tactile | Pavé et clavier | Raccourcis, volume, luminosité |
|:---:|:---:|:---:|
| <img src="docs/images/trackpad.png" width="270" alt="Pavé tactile"> | <img src="docs/images/split.png" width="270" alt="Pavé et clavier"> | <img src="docs/images/quick.png" width="270" alt="Accès rapide"> |

## 🎨 À tes couleurs

<img src="docs/images/anim-look.gif" width="430" align="right" alt="Changement de thème en direct">

**Dix couleurs, sept thèmes, des coins droits ou très ronds.** Et les raccourcis que tu veux au-dessus du pavé.

- cinq langues : français, anglais, espagnol, allemand, italien, choisies d'après Steam
- écran éteint au démarrage et après 30 s sans toucher, rallumé d'un doigt (durées réglables)

<br clear="both">

## 🔋 Une batterie qui dure

<img src="docs/images/charge.png" width="430" align="right" alt="Limite de charge">

**Arrête la charge où tu veux, entre 60 et 100 %.** Une batterie qui ne reste pas pleine s'use moins vite.

1. **Jeu → Batterie → Installer la limite**
2. Chargeur branché, batterie entre 10 et 90 % : **Lancer le test (5 min)**

Rien n'est limité tant que le test n'a pas réussi sur ta console. Après une mise à jour d'Armada, refais-le.

<br clear="both">

<div align="center">
<img src="docs/images/photo-rainbow.jpg" width="47%" alt="OmniThor sur une AYN Thor Max, sticks en arc-en-ciel"> <img src="docs/images/photo-violet.jpg" width="50%" alt="OmniThor sur une AYN Thor Max, sticks violets">

<sub>En vrai, sur une AYN Thor Max. Les captures d'interface sont générées par le programme, avec des valeurs d'exemple.</sub>
</div>

---

## Installer

**Il faut** : une AYN Thor sous Armada OS, avec Decky Loader et une connexion internet.

### Depuis Decky, sans terminal

1. Menu rapide → **Decky** → roue dentée → **Général** → active **Mode développeur**.
2. Dans l'onglet **Développeur** qui vient d'apparaître, à **Installer le plugin à partir d'une URL**, mets cette adresse puis **Installer** :

```text
https://github.com/BakaPute/OmniThor/raw/decky/OmniThor.zip
```

3. Confirme, attends que **OmniThor** apparaisse dans Decky, puis **redémarre la Thor**.

L'adresse est longue à taper ? Télécharge [OmniThor.zip](https://github.com/BakaPute/OmniThor/raw/decky/OmniThor.zip) avec le navigateur du mode bureau, puis choisis **Installer le plugin à partir d'un fichier ZIP** au même endroit.

### En une ligne, depuis un terminal

1. Ouvre un terminal sur la Thor : **Konsole** en mode bureau, ou SSH depuis un PC (à activer dans Armada Control, puis `ssh armada@ADRESSE-DE-LA-THOR`). Si tu n'as jamais changé le mot de passe, fais-le avec `passwd`.
2. Colle cette ligne :

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash
```

3. Tape ton mot de passe quand il est demandé, puis **redémarre la Thor**.

Le module apparaît dans Decky (menu rapide de Steam) sous le nom **OmniThor**.

<details>
<summary>Ce que l'installation change sur la console</summary>

| Élément | Emplacement |
|---|---|
| Module Decky | `~/homebrew/plugins/thor-input/` |
| Programme | `~/.local/share/thor-input/` |
| Service | `~/.config/systemd/user/touch-master.service` (et `.d/reveil.conf`) |
| Disposition du clavier | `~/.config/environment.d/90-clavier-fr.conf` (selon ta langue depuis Decky, française avec le terminal) |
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

**Depuis Decky** : roue dentée → **Plugins** → **⋯** à côté d'OmniThor → **Désinstaller**. L'écran du bas d'origine revient au bout d'une demi-minute, et tes réglages sont gardés.

**Depuis un terminal** :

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

Essayé sur une AYN Thor Max sous Armada OS. La limite de charge, les langues autres que le français et le nouveau mode jeu dans le navigateur ont été peu ou pas essayés sur une vraie console. Projet non affilié à AYN ni à Armada. Voir aussi [CREDITS.md](CREDITS.md) ; la [documentation d'origine](docs/) (en anglais) décrit le fonctionnement interne.

## Licence

MIT, comme le projet d'origine : voir [LICENSE](LICENSE).

La limite de charge utilise le script [Gleipnir](https://github.com/venatrix-ritz/Gleipnir) de Ven (venatrix-ritz), lui-même adapté du travail de MgeeeeK. Il est dans `gleipnir/`, modifié pour que la limite soit réglable, sous licence GPL-2.0-or-later (`LICENSES/GPL-2.0.txt`).
