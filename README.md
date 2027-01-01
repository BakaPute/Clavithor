<div align="center">

<img src="docs/images/banner.jpg" width="100%" alt="OmniThor : tout ce que ton AYN Thor sait faire, sur son deuxième écran">

### Ton deuxième écran devient le poste de commande de la console.

Clavier, tableau de bord, touches sur mesure, génération d'images, ventilateur, batterie, lumières,<br>
et ta Thor jouable depuis un PC. Pour Armada OS, en mode jeu comme en mode bureau.

[![Version](https://img.shields.io/github/v/release/BakaPute/OmniThor?label=version&color=8b5cff)](https://github.com/BakaPute/OmniThor/releases/latest) [![Licence MIT](https://img.shields.io/badge/licence-MIT-2fa37a)](LICENSE) [![Armada OS](https://img.shields.io/badge/AYN%20Thor-Armada%20OS-d14b8f)](#installer)

**[⚡ Installer, pas à pas](#installer)** · [Mettre à jour](#mettre-à-jour) · [🇬🇧 English](README.en.md)

</div>

**Déjà à l'aise avec Decky ?** Mode développeur → **Installer le plugin à partir d'une URL** :

```text
https://github.com/bakapute/omnithor/raw/decky/omnithor.zip
```

<div align="center">

### ✨ Nouveau dans la 1.7.0

<table>
<tr>
<td align="center" valign="top" width="33%"><a href="#-un-écran-éteint-qui-donne-lheure"><img src="docs/images/vrai/carte-toujours.webp" width="260" alt="Sur une vraie Thor : l'heure, la date et la batterie en gris sur noir"></a><br><b>Écran toujours allumé</b><br>l'heure et la batterie, écran éteint</td>
<td align="center" valign="top" width="33%"><a href="#-tes-touches-jeu-par-jeu"><img src="docs/images/vrai/cases-infos.webp" width="260" alt="Sur une vraie Thor : des cases qui montrent les FPS, les températures et la batterie"></a><br><b>Cases Infos</b><br>FPS, températures, batterie… où tu veux</td>
<td align="center" valign="top" width="33%"><a href="#-la-même-luminosité-partout"><img src="docs/images/vrai/raccourcis.webp" width="260" alt="Sur une vraie Thor : le bouton soleil allumé et les réglages de luminosité"></a><br><b>Luminosité qui tient</b><br>et un bouton pour garder l'écran allumé</td>
</tr>
</table>

<table>
<tr><td align="center">🌙<br><a href="#-un-écran-éteint-qui-donne-lheure">Toujours<br>allumé</a></td><td align="center">📊<br><a href="#-tout-voir-dun-coup-dœil">Tableau<br>de bord</a></td><td align="center">🎯<br><a href="#-tes-touches-jeu-par-jeu">Touches et<br>macros</a></td><td align="center">🧭<br><a href="#-la-mini-carte-sur-lécran-du-bas">Carte<br>en direct</a></td><td align="center">👆<br><a href="#-un-vrai-clavier-sous-tes-pouces">Clavier<br>et pavé</a></td><td align="center">🔆<br><a href="#-la-même-luminosité-partout">Lumino-<br>sité</a></td></tr>
<tr><td align="center">🚀<br><a href="#-plus-dimages-par-seconde">LSFG<br>×2 ×3 ×4</a></td><td align="center">🏆<br><a href="#-chaque-jeu-a-ses-réglages">Réglages<br>par jeu</a></td><td align="center">🌀<br><a href="#-silence-ou-pleine-puissance">Ventilo et<br>profils</a></td><td align="center">🔋<br><a href="#-une-batterie-qui-dure">Limite de<br>charge</a></td><td align="center">💡<br><a href="#-des-sticks-qui-te-ressemblent">16 effets<br>RGB</a></td><td align="center">🎮<br><a href="#-ta-thor-dans-un-navigateur">Jouer<br>sur PC</a></td></tr>
</table>

</div>

---

## 🌙 Un écran éteint qui donne l'heure

<img src="docs/images/vrai/anim-toujours-allume.webp" width="430" align="right" vspace="8" alt="Captures d'une vraie Thor : la page Infos s'éteint en fondu, l'heure et la batterie apparaissent en gris sur noir, puis changent de place">

**L'écran du bas s'éteint, l'essentiel reste.** C'est l'écran toujours allumé (*always-on display*) : un coup d'œil suffit, sans rien toucher.

- **Tu choisis quoi afficher** : heure, date, batterie, températures, ventilateur, charges, FPS, jeu en cours, temps de jeu…
- **Et sa luminosité**, pour qu'il reste discret la nuit
- **La dalle OLED est ménagée** : un trait fin, peu de points allumés, et tout change de place chaque minute
- **Presque rien sur la batterie** : environ 0,03 W de plus sur ma Thor, trop peu pour être mesuré avec certitude
- **Le premier toucher rallume l'écran**, sans appuyer sur rien

<br clear="both"><br>

<img src="docs/images/vrai/reglages-ecran.webp" width="430" align="right" vspace="8" alt="Sur une vraie Thor : Réglages, Écran, avec l'aperçu, la luminosité et un interrupteur par information">

**Pour l'activer : Réglages → Écran.** Il est désactivé au départ. Un aperçu montre le résultat pendant que tu choisis.

Et pour allumer ou éteindre l'écran du bas :

- **☀️ Garder allumé** : le soleil en haut de chaque page l'empêche de s'éteindre tout seul. Sans toucher, la page s'assombrit pour ménager la dalle
- **Fondu au noir** : il s'éteint en douceur, en une demi-seconde. Un toucher pendant ce temps le garde allumé
- éteint au démarrage, puis après 30 s sans toucher. Toutes les durées se règlent

<br clear="both">

## 📊 Tout voir d'un coup d'œil

<img src="docs/images/vrai/infos.webp" width="430" align="right" vspace="8" alt="Sur une vraie Thor, pendant un jeu : processeur, puce graphique, images par seconde, mémoire, batterie, stockage, températures">

**Ce que fait ta console, sans superposition sur le jeu.**

- images par seconde et charge de chaque cœur
- puce graphique, mémoire, stockage
- températures, vitesse et puissance du ventilateur
- autonomie restante, et une flèche qui dit si la batterie se charge ou se vide

C'est la première page au réveil de l'écran. Tu peux en choisir une autre.

<br clear="both">

## 🎯 Tes touches, jeu par jeu

<img src="docs/images/vrai/anim-touches.webp" width="400" align="right" vspace="8" alt="Filmé sur une vraie Thor : en bas, la mini-carte en direct, des mesures, un bouton et une macro ; la macro déclenche le parachute dans le jeu en haut">

**Pose ce que tu veux sur l'écran du bas** : des boutons, des macros, des mesures, et des morceaux du jeu en direct. Ici dans Just Cause 2, un seul toucher sur **Macro** et le parachute s'ouvre.

**Accès → Touches → Modifier**, puis touche l'endroit où tu veux une case.

- **fais-la glisser** pour la déplacer, **tire son coin** pour l'agrandir, renomme-la ou duplique-la
- **tout se combine** : `Ctrl + A`, ou stick gauche vers le haut + X
- **chaque jeu a ses cases** ; **Modifier → Reprendre d'un jeu** copie celles d'un autre
- **la manette de la Thor elle-même répond** : le jeu ne voit pas de deuxième joueur
- pendant une partie, la page reste allumée

<br clear="both">

<details>
<summary><b>Tous les types de cases</b></summary>
<br>

- **Clavier, pavé numérique, souris**
- **Manette** : boutons, croix, gâchettes, sticks
- **Tactile** : un mini pavé, un point ou une zone de l'écran du haut
- **Carte** : la mini-carte déjà découpée dans **Accès → Carte** ; si elle n'existe pas encore, tu la découpes et elle est retenue aux deux endroits
- **Écran du haut** : n'importe quel autre morceau du jeu, en direct, et touchable si tu veux
- **Infos** : jusqu'à douze mesures de la console dans une case
- **Macro** : enregistre ta suite **à l'écran** ou **avec les vrais boutons** de la Thor (le jeu ne les reçoit pas pendant ce temps, sauf si tu le demandes), puis retouche chaque étape et chaque délai. Une fois, tant que tu tiens, ou en boucle
- **Autre** : menu Steam, menu rapide, son, pages d'OmniThor
</details>

### Les cases Infos

**Les mesures de la console à côté de tes boutons.** Vingt-quatre au choix, jusqu'à douze par case, écrites aussi grand que la case le permet.

<p align="center"><img src="docs/images/vrai/cases-infos.webp" width="425" alt="Sur une vraie Thor : des cases Infos de toutes les tailles"> <img src="docs/images/vrai/choix-des-mesures.webp" width="425" alt="Sur une vraie Thor : le choix des mesures d'une case"></p>

### Un fond derrière tes cases

<img src="docs/images/vrai/fond-en-jeu.webp" width="400" align="right" vspace="8" alt="Sur une vraie Thor, dans Just Cause 2 : mini-carte, mesures, bouton et macro transparents sur une image de fond">

**Choisis une image, et tes cases se posent dessus.** Ici elles sont transparentes, avec la mini-carte et le nom du lieu recopiés en direct.

Tu peux aussi ouvrir l'inventaire du jeu, **Fond et aspect → Prendre l'écran du haut**, et poser tes cases dessus. Une capture Steam ou une image envoyée depuis la page web marchent aussi.

Les cases peuvent être pleines, transparentes, en contours, ou réduites à leur texte.

<br clear="both">

## 🧭 La mini-carte sur l'écran du bas

<p align="center"><img src="docs/images/map.jpg" width="860" alt="Sur une vraie Thor. À gauche, le choix de la zone sur l'image du jeu ; à droite, la mini-carte en grand"></p>

**OmniThor recopie en direct un morceau de l'écran du haut** : la mini-carte, l'inventaire, la vie, ce que tu veux. Aucun réglage du jeu à toucher.

1. Lance ton jeu, puis **Accès → Carte → Choisir la zone**.
2. Choisis un coin : l'image zoome dessus. Déplace le cadre ou tire ses coins, **pince pour zoomer** jusqu'à 8 fois, et finis aux flèches, au pixel près. **Carte ronde** découpe un cercle. **Valider**.
3. **Plein écran** lui donne tout l'écran du bas ; un toucher en sort.

La zone est retenue pour chaque jeu. La capture ne tourne que lorsque la page est affichée, en mode jeu.

## 👆 Un vrai clavier sous tes pouces

<img src="docs/images/anim-keyboard.gif" width="430" align="right" vspace="8" alt="Frappe sur le clavier">

**AZERTY, QWERTY ou QWERTZ, avec AltGr, accents et flèches**, dans tous les jeux et sur le bureau.

- **pavé tactile** comme sur un portable : toucher, clic droit à deux doigts, défilement, glisser
- **mixte** : clavier et pavé ensemble
- les raccourcis que tu veux au-dessus du pavé
- mode stylet, pavé PS avec Chiaki, vibrations

<br clear="both">

## 🔆 La même luminosité partout

**OmniThor, Steam et Armada Control affichent la même chose**, et ton réglage reste après une veille ou un redémarrage.

<p align="center"><img src="docs/images/vrai/luminosite.webp" width="720" alt="Sur une vraie Thor : le volume, la luminosité du haut à 74 %, celle du bas à 35 %, et l'interrupteur Synchroniser"></p>

- un curseur pour chaque écran, dans **Accès → Raccourcis**, avec le volume et seize raccourcis
- **Synchroniser** : le bas suit le haut. C'est le réglage d'Armada, dans les deux sens
- tu règles le bas à part ? La synchronisation se coupe toute seule, avec un message

---

## 🚀 Plus d'images par seconde

**La génération d'images de [Lossless Scaling](https://store.steampowered.com/app/993090/), intégrée.** ×2, ×3 ou ×4, réglée jeu par jeu, et changée **pendant la partie**. Aucun autre module à installer, aucune option de lancement à écrire.

<p align="center"><img src="docs/images/games.jpg" width="860" alt="Sur une vraie Thor : la liste des jeux en liste, en carrousel et en grille, et les réglages LSFG de Just Cause 2"></p>

1. Sur Steam, il faut posséder Lossless Scaling : Propriétés → Versions du jeu et bêtas → **lsfg-vk**.
2. Sur l'écran du bas : **Jeu → LSFG → Installer le moteur**.
3. Choisis un jeu → **Activer pour ce jeu**, puis lance-le.

**Ta liste de jeux, à ta façon**, avec les images de ta bibliothèque Steam : une liste, un carrousel, ou une grille sur 2 ou 3 lignes. Ça se choisit dans **Réglages → Apparence → Liste des jeux (LSFG)**.

<details>
<summary>Bon à savoir sur LSFG</summary>

- Réactiver une génération désactivée attend le lancement suivant (sinon le jeu se fige), comme le changement de modèle ou de mode léger. LSFG 4 n'a pas de mode léger.
- Pour les jeux concernés, le HDR et la couche gamescope WSI sont coupés.
- Le moteur est [lsfg-vk](https://lsfg-vk.dev/) 2.1.0 de PancakeTAS (CC BY-NC-ND 4.0). Il n'est pas dans ce dépôt : il est téléchargé depuis la [compilation ARM64 de virtudude](https://github.com/virtudude/decky-lsfg-vk/releases/tag/lsfg-vk-2.1.0-aarch64) et vérifié par son empreinte.
- Un jeu a déjà des options de lancement ? Elles sont gardées. Si tu en colles pendant que Steam tourne, redémarre la console : Armada y remet son lanceur, dont OmniThor a besoin. Pour un jeu qui a un profil, un appel à un ancien outil LSFG désinstallé (`~/.lsfg`) est retiré des options.
- Tu avais Decky LSFG-VK ? Installe d'abord le moteur dans OmniThor (tes profils sont repris), puis désinstalle le module.
</details>

## 🏆 Chaque jeu a ses réglages

<img src="docs/images/history.jpg" width="380" align="right" vspace="8" alt="Sur une vraie Thor : Distance en haut ; en bas, son temps de jeu, ses FPS et ses températures">

**Mode d'énergie, ventilateur, lumières et page affichée** sont retenus pour chaque jeu, repris à son lancement, et tes réglages habituels reviennent quand tu le fermes.

Pendant une partie : **Jeu → Profils → Réglages propres à ce jeu**.

**L'historique de tes parties** (**Jeu → Parties**) : temps de jeu, FPS, températures et batterie par heure, jeu par jeu.

**Après chaque partie, le bilan** : durée, FPS moyens et bas, températures maximales, batterie consommée, puissance.

Des **alertes** te préviennent si la batterie est faible ou si la console chauffe.

<br clear="both">

## 🌀 Silence ou pleine puissance

<img src="docs/images/anim-fan.gif" width="430" align="right" vspace="8" alt="Courbe de ventilateur tirée au doigt">

**Dessine ta courbe de ventilateur avec le doigt.** Elle est à toi, sans limite : une alerte s'affiche si tu passes sous les vitesses conseillées.

- plusieurs courbes, indépendantes du mode de puissance
- tes profils : processeur, puce graphique, ventilateur
- les modes d'Armada (Éco, Équilibré, Performance) en un toucher

<br clear="both">

## 🔋 Une batterie qui dure

<img src="docs/images/charge.png" width="430" align="right" vspace="8" alt="Limite de charge">

**Arrête la charge où tu veux, entre 60 et 100 %.** Une batterie qui ne reste pas pleine s'use moins vite.

1. **Jeu → Batterie → Installer la limite**
2. Chargeur branché, batterie entre 10 et 90 % : **Lancer le test (5 min)**

Rien n'est limité tant que le test n'a pas réussi sur ta console. Après une mise à jour d'Armada, refais-le.

<br clear="both">

---

## 💡 Des sticks qui te ressemblent

<p align="center"><img src="docs/images/photo-rainbow.jpg" width="47%" alt="Photo : OmniThor sur une AYN Thor Max, sticks en arc-en-ciel"> <img src="docs/images/photo-violet.jpg" width="50%" alt="Photo : OmniThor sur une AYN Thor Max, sticks violets"></p>

**Seize effets, quatre zones par stick, et chaque stick fait ce qu'il veut.** Arc-en-ciel à gauche, niveau de batterie à droite ? Deux touches et c'est réglé.

- une ou deux couleurs, ou une par zone ; luminosité, vitesse, sens de rotation
- tes propres paliers de température et de batterie
- dans **Réglages → Lumières**, confie les lumières à OmniThor. Tu changes d'avis ? Armada les reprend, avec ton ancien réglage

<table align="center">
<tr><td align="center"><img src="docs/images/fx/rainbow.gif" width="200" alt="Arc-en-ciel"><br><b>Arc-en-ciel</b></td><td align="center"><img src="docs/images/fx/rotate.gif" width="200" alt="Rotation"><br><b>Rotation</b></td><td align="center"><img src="docs/images/fx/fire.gif" width="200" alt="Flamme"><br><b>Flamme</b></td><td align="center"><img src="docs/images/fx/blink.gif" width="200" alt="Clignotant"><br><b>Clignotant</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/gradient.gif" width="200" alt="Dégradé"><br><b>Dégradé</b></td><td align="center"><img src="docs/images/fx/duo.gif" width="200" alt="Deux couleurs"><br><b>Deux couleurs</b></td><td align="center"><img src="docs/images/fx/zones.gif" width="200" alt="Zone par zone"><br><b>Zone par zone</b></td><td align="center"><img src="docs/images/fx/sparkle.gif" width="200" alt="Étincelles"><br><b>Étincelles</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/breathe.gif" width="200" alt="Respiration"><br><b>Respiration</b></td><td align="center"><img src="docs/images/fx/heartbeat.gif" width="200" alt="Battement de cœur"><br><b>Battement de cœur</b></td><td align="center"><img src="docs/images/fx/fade.gif" width="200" alt="Fondu"><br><b>Fondu</b></td><td align="center"><img src="docs/images/fx/spectrum.gif" width="200" alt="Cycle de couleurs"><br><b>Cycle de couleurs</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/temperature.gif" width="200" alt="Selon la température"><br><b>Selon la température</b></td><td align="center"><img src="docs/images/fx/battery.gif" width="200" alt="Selon la batterie"><br><b>Selon la batterie</b></td><td align="center"><img src="docs/images/fx/gauge.gif" width="200" alt="Jauge de batterie"><br><b>Jauge de batterie</b></td><td align="center"><img src="docs/images/fx/static.gif" width="200" alt="Fixe"><br><b>Fixe</b></td></tr>
</table>

<sub>Animations calculées par le code qui pilote les LED, appliquées à une photo des sticks.</sub>

## 🎨 À tes couleurs

<img src="docs/images/anim-look.gif" width="430" align="right" vspace="8" alt="Changement de couleur et de thème en direct">

**Dix couleurs, sept thèmes, des coins droits ou très ronds.** Tout change sous tes yeux.

- cinq langues : français, anglais, espagnol, allemand, italien, choisies d'après Steam
- la page qui s'ouvre au premier toucher, à choisir

<br clear="both">

---

## 🎮 Ta Thor dans un navigateur

<p align="center"><img src="docs/images/web-game.jpg" width="860" alt="Sur un PC, la page de contrôle d'une vraie Thor : Distance en haut, le tableau de bord en bas, et les réglages du mode jeu"></p>

**Ouvre une adresse sur ton PC, tape un code, et la console est là** : les deux écrans, le son, ton clavier, ta souris. Rien à installer sur le PC.

### Mode jeu : joue au clavier et à la souris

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

**Échap va au jeu**, dans une fenêtre comme en plein écran. Deux fois de suite, il libère la souris et quitte le plein écran ; un clic dans l'image reprend la partie. En plein écran, le maintenir marche aussi.

`Ctrl+Alt+Maj+Q` pour quitter, `+M` pour passer du curseur à la visée, `+S` pour l'affichage du retard. Chrome ou Edge conseillés. Disponible quand la Thor est en mode jeu, pas en mode bureau.

### Contrôle à distance (IPKVM)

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
| Envoyer des fichiers | glisse-les sur la page ; ils arrivent dans le dossier affiché, `Téléchargements/OmniThor` au départ |
| Récupérer un fichier de la Thor | **Partage → Fichiers** : choisis un dossier (téléchargements, captures Steam, carte SD…) et clique sur le fichier. La flèche d'un dossier le télécharge en entier, en zip |
| Photo ou film de la console | bouton **Capture** ; le fichier arrive sur le PC |

En mode bureau, KDE demande sur la Thor l'autorisation de partager l'écran : **choisis les deux écrans**.

> **Sécurité.** Éteint par défaut. Réseau local uniquement, connexion chiffrée, un nouveau code à chaque activation, une seule personne à la fois. Blocage après 5 codes faux, arrêt après 20, ou après 5 minutes sans personne. Qui entre contrôle toute la console : ne l'active pas sur un Wi-Fi public, et ne redirige pas le port sur ta box.

### Tes sauvegardes de jeux

Sur la page, **Partage → Parties** : copie les sauvegardes d'un jeu, garde-les sur ton PC, et **reviens en arrière** quand tu veux. Avant chaque retour, l'état actuel est copié à part.

Les jeux Windows qui enregistrent dans Documents, Saved Games ou AppData sont couverts, ainsi que le dossier du cloud de Steam. Un jeu qui enregistre à côté de son programme ne l'est pas. Si un jeu utilise le cloud de Steam, celui-ci peut proposer de choisir une version au lancement : prends la locale.

### Entre deux Thor

**Réglages → Partage** : **Recevoir** sur l'une, **Envoyer** sur l'autre, un code à 6 chiffres, et tes réglages, une capture d'écran, un fichier ou ton presse-papiers passent directement par le Wi-Fi.

Au même endroit, **Enregistrer tous mes réglages** les met dans un seul fichier, à remettre plus tard.

<div align="center"><sub>Photos et captures prises sur de vraies AYN Thor ; l'adresse réseau y est remplacée par un exemple.<br>Le clavier, la courbe de ventilateur, la limite de charge et les thèmes sont dessinés par le programme.</sub></div>

---

## Installer

**Pas besoin de s'y connaître.** Choisis **une seule** des deux méthodes, elles donnent le même résultat :

| | Il te faut | Durée |
|---|---|---|
| **[Méthode 1 : directement sur la Thor](#méthode-1--directement-sur-la-thor)** | juste la Thor | 5 minutes |
| **[Méthode 2 : depuis un ordinateur](#méthode-2--depuis-un-ordinateur)** | un PC, un Mac ou un Linux sur le même Wi-Fi | 5 minutes, une ligne à coller |

**Avant de commencer** : ta Thor démarre déjà sous Armada OS, elle est connectée au Wi-Fi, et tu l'as lancée au moins une fois en mode jeu (l'interface de Steam).

### Méthode 1 : directement sur la Thor

1. Ouvre le **menu rapide** de Steam : bouton **Retour** de la Thor.
2. Descends dans la colonne d'icônes jusqu'à **Decky** (une prise électrique).
3. Touche la **roue dentée** en haut, puis **Général**. Descends jusqu'à **Mode développeur** et active-le.
4. Un nouvel onglet **Développeur** apparaît à gauche : ouvre-le.
5. Sous **Installer le plugin à partir d'une URL**, touche le champ et tape cette adresse, **tout en minuscules** :

```text
https://github.com/bakapute/omnithor/raw/decky/omnithor.zip
```

6. Touche **Installer**, puis confirme. Decky prévient que le plugin n'a pas de somme de contrôle : c'est normal.
7. Quand **OmniThor** apparaît dans la liste de Decky, **redémarre la Thor**.

C'est fini : passe à **[Premier démarrage](#premier-démarrage)**.

<details>
<summary>L'adresse est trop longue à taper ? Passe par un fichier</summary>

1. Menu Steam → **Marche/Arrêt** → passe au **bureau** (*Switch to Desktop*).
2. Ouvre **Firefox** et télécharge [OmniThor.zip](https://github.com/BakaPute/OmniThor/raw/decky/OmniThor.zip) depuis cette page.
3. Reviens en mode jeu avec l'icône **Return to Gaming Mode** du bureau.
4. Dans Decky, onglet **Développeur**, choisis **Installer le plugin à partir d'un fichier ZIP** → **Parcourir** → dossier **Downloads** ou **Téléchargements** → `OmniThor.zip`.
5. Redémarre la Thor.
</details>

### Méthode 2 : depuis un ordinateur

Tu vas te connecter à la Thor depuis ton ordinateur (cela s'appelle **SSH**), puis coller une seule ligne.

#### Étape 1 : autoriser la connexion, sur la Thor

1. Ouvre le **menu rapide** (bouton **Retour**) → **Decky** → **Armada Control**.
2. Va dans l'onglet **Settings** (la page est en anglais).
3. Active **Enable SSH**.

#### Étape 2 : trouver l'adresse IP de la Thor

1. Menu Steam → **Paramètres** → **Internet**.
2. Touche **le réseau Wi-Fi auquel tu es connecté**.
3. Descends **tout en bas** de la page : note l'**adresse IP**. Elle ressemble à `192.168.1.42`.

#### Étape 3 : ouvrir un terminal, sur l'ordinateur

L'ordinateur doit être sur **le même réseau** que la Thor (la même box).

<details open>
<summary><b>Windows 10 ou 11</b></summary>

1. Appuie sur la touche **Windows**, tape `powershell`, puis **Entrée**. Une fenêtre bleue ou noire s'ouvre.
2. Pour y coller du texte : **clic droit** dans la fenêtre.

Si Windows répond plus tard que `ssh` n'est pas reconnu : **Paramètres → Système → Fonctionnalités facultatives → Ajouter une fonctionnalité → Client OpenSSH**, puis rouvre PowerShell. (Sur Windows 10, c'est dans **Paramètres → Applications**.)
</details>

<details>
<summary><b>Mac</b></summary>

1. Appuie sur **Cmd + Espace**, tape `Terminal`, puis **Entrée**.
2. Pour coller : **Cmd + V**.
</details>

<details>
<summary><b>Linux</b></summary>

1. **Ctrl + Alt + T**, ou cherche « Terminal » dans tes applications.
2. Pour coller : **Ctrl + Maj + V**.
</details>

#### Étape 4 : coller la ligne

Remplace `192.168.1.42` par **l'adresse de ta Thor** (étape 2), colle la ligne et appuie sur **Entrée** :

```bash
ssh -t armada@192.168.1.42 "curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash"
```

#### Étape 5 : répondre aux questions

| Ce qui s'affiche | Ce que tu tapes, puis Entrée |
|---|---|
| `Are you sure you want to continue connecting (yes/no)?` | `yes` (seulement la première fois) |
| `armada@192.168.1.42's password:` | `armada` |
| `[sudo] password for armada:` | `armada` |
| `Redémarrer maintenant ? [o/N]` | `o` |

`armada` est le mot de passe d'origine : si tu l'as changé, tape le tien. **Rien ne s'affiche pendant que tu tapes un mot de passe**, même pas des étoiles : c'est normal.

#### Étape 6 : refermer la porte

Tous les Armada ont le même mot de passe au départ : tant que SSH est actif, n'importe qui sur ton réseau peut se connecter à ta Thor. Quand tu as fini, **désactive Enable SSH** dans Armada Control. Si tu préfères le garder, choisis ton propre mot de passe :

```bash
ssh -t armada@192.168.1.42 passwd
```

### Premier démarrage

- **L'écran du bas est noir ? Touche-le**, il s'allume sur le tableau de bord. Il démarre toujours éteint, exprès.
- OmniThor est aussi dans **Decky**, avec le bouton de mise à jour.
- La langue suit celle de Steam ; elle se change dans **Réglages**.
- La première fois que tu actives le **contrôle à distance**, la Thor télécharge un petit module. Cela peut prendre quelques minutes, une seule fois.

### Ça bloque ?

| Ce que tu vois | Ce qu'il faut faire |
|---|---|
| `Connection refused` | SSH n'est pas activé : refais l'étape 1 |
| `Connection timed out` ou `No route to host` | mauvaise adresse IP, Thor en veille, ou ordinateur sur un autre réseau (Wi-Fi « invité », VPN, partage de connexion) |
| `Permission denied` | mauvais mot de passe : c'est `armada`, sauf si tu l'as changé |
| `REMOTE HOST IDENTIFICATION HAS CHANGED` | la Thor a été réinstallée depuis ta dernière connexion : tape `ssh-keygen -R 192.168.1.42` (avec son adresse), puis recommence |
| `ssh` n'est pas reconnu | installe le **Client OpenSSH** de Windows (étape 3) |
| « Decky est introuvable » | démarre une fois la Thor en mode jeu, puis recommence |
| Decky n'installe rien | l'adresse est mal tapée : elle commence par `https://` et ne contient ni espace ni majuscule |
| L'écran du bas affiche un bureau ou un téléphone | c'est l'écran d'origine d'Armada : **Decky → Armada Control → Settings**, désactive **Bottom Screen**, puis redémarre |
| La luminosité du bas suit celle du haut | c'est la synchronisation d'Armada : **Accès → Raccourcis → Synchroniser** la coupe. Elle se coupe aussi dès que tu règles le bas |
| Rien de tout ça | [ouvre un ticket](https://github.com/BakaPute/OmniThor/issues) avec une photo de l'écran |

<details>
<summary>Installer depuis le terminal de la Thor</summary>

En mode bureau, ouvre **Konsole**, colle cette ligne et suis les indications :

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash
```
</details>

<details>
<summary>Ce que l'installation change sur la console</summary>

| Élément | Emplacement |
|---|---|
| Module Decky | `~/homebrew/plugins/omnithor/` |
| Programme | `~/.local/share/omnithor/` |
| Réglages | `~/.config/omnithor/` |
| Service | `~/.config/systemd/user/omnithor.service` (et `.d/reveil.conf`) |
| Disposition du clavier | `~/.config/environment.d/90-clavier-fr.conf` (elle suit ta langue) |
| Mode bureau | `~/.config/autostart/omnithor-bureau.desktop` |
| Luminosité du bas | `/etc/armada/bottom-screen-brightness` et `…-sync`, confiés à l'utilisateur `armada` |

Le service `armada-bottom-screen` d'origine est désactivé tant qu'OmniThor est actif.
</details>

## Mettre à jour

Depuis la console, **sans ligne de commande** : menu rapide → Decky → OmniThor → **Rechercher une mise à jour**, puis **Mettre à jour**, et redémarre. Le module tourne avec les droits administrateur et installe ce qui se trouve sur la branche `main` de ce dépôt.

Ou refais simplement l'installation, avec la méthode de ton choix : tes réglages sont gardés.

- **Tu viens de la 1.1.0 ou d'avant ?** La mise à jour depuis Decky suffit. Au premier démarrage, OmniThor range tout sous son nom (dossiers, service, réglages, moteur LSFG) et Decky redémarre une fois de plus : tes réglages suivent.
- **Après une mise à jour d'Armada OS**, rien à faire en principe. Si l'écran du bas ne répond plus, relance la ligne.
- **N'installe pas Ratatoskr en même temps** : les deux se disputeraient l'écran du bas.

## Désinstaller

**Depuis Decky** : roue dentée → **Plugins** → **⋯** à côté d'OmniThor → **Désinstaller**. L'écran du bas d'origine revient au bout d'une demi-minute, et tes réglages sont gardés.

**Depuis un terminal** :

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/uninstall.sh | bash
```

Puis redémarre. L'écran du bas d'origine d'Armada est réactivé. Tes réglages sont gardés, comme les copies de tes sauvegardes de jeux (`~/.local/share/omnithor-saves`) ; pour effacer aussi les réglages :

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/uninstall.sh | bash -s -- --tout
```

## En cas de problème

| Symptôme | À essayer |
|---|---|
| Écran du bas noir | touche-le ; sinon redémarre |
| La page web du contrôle à distance ne s'ouvre pas | même Wi-Fi que la Thor, adresse complète avec `https://`, et accepte l'avertissement du navigateur (**Paramètres avancés → Continuer**) : la Thor fabrique elle-même son certificat |
| La page dit « Ouvert ailleurs » | OmniThor est ouvert dans une autre fenêtre : ouvre le menu **Réglages** de la page (en haut à droite) → **Reconnecter** pour la reprendre |
| Pas d'image à distance | attends quelques secondes, la Thor relance sa vidéo toute seule ; sinon désactive puis réactive l'IPKVM sur l'écran du bas |
| Mauvaise disposition des touches | **Réglages → Clavier**, puis redémarre |
| Rien en mode bureau | repasse par le mode jeu, puis retourne au bureau |
| Autre | Decky → OmniThor → **Lancer le diagnostic** ; journal dans `/tmp/omnithor-debug.log` |

Un problème d'installation ? Voir **[Ça bloque ?](#ça-bloque-)**

## Origine du projet

OmniThor est un projet à part, construit à partir de **[Ratatoskr](https://github.com/venatrix-ritz/Ratatoskr)**, le clavier et pavé tactile créé par **Ven ([venatrix-ritz](https://github.com/venatrix-ritz))**. La lecture du tactile, le clavier et la souris virtuels et la base du module Decky viennent de son travail. Merci à lui.

Depuis, le projet a pris sa propre direction : tableau de bord, nouvelle interface, claviers et langues, profils et ventilateur, génération d'images, limite de charge, lumières, contrôle à distance, mise à jour depuis Decky. Ces ajouts ont été écrits avec Claude (Anthropic).

Essayé sur deux AYN Thor sous Armada OS, dont une Thor Max. La Thor Lite est prise en compte, mais personne ne l'a encore essayée. La limite de charge, les langues autres que le français et le nouveau mode jeu dans le navigateur ont été peu ou pas essayés sur une vraie console. Projet non affilié à AYN ni à Armada. Voir aussi [CREDITS.md](CREDITS.md) ; la [documentation d'origine](docs/) (en anglais) décrit le fonctionnement interne.

## Licence

MIT, comme le projet d'origine : voir [LICENSE](LICENSE).

La limite de charge utilise le script [Gleipnir](https://github.com/venatrix-ritz/Gleipnir) de Ven (venatrix-ritz), lui-même adapté du travail de MgeeeeK. Il est dans `gleipnir/`, modifié pour que la limite soit réglable, sous licence GPL-2.0-or-later (`LICENSES/GPL-2.0.txt`).
