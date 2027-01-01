<div align="center">

<img src="docs/images/banner.jpg" width="100%" alt="OmniThor : tout ce que ton AYN Thor sait faire, sur son deuxième écran">

### Ton deuxième écran devient le poste de commande de la console.

[![Version](https://img.shields.io/github/v/release/BakaPute/OmniThor?label=version&color=8b5cff)](https://github.com/BakaPute/OmniThor/releases/latest)
[![Licence MIT](https://img.shields.io/badge/licence-MIT-2fa37a)](LICENSE)
[![Pour Armada OS](https://img.shields.io/badge/pour-Armada%20OS-d14b8f)](#installer)

<a href="#installer"><img src="docs/images/btn-install.svg" height="46" alt="Installer"></a>
<a href="#mettre-à-jour"><img src="docs/images/btn-update.svg" height="46" alt="Mettre à jour"></a>
<a href="README.en.md"><img src="docs/images/btn-lang.svg" height="46" alt="English"></a>

</div>

**Déjà à l'aise avec Decky ?** Mode développeur → **Installer le plugin à partir d'une URL** :

```text
https://github.com/bakapute/omnithor/raw/decky/omnithor.zip
```

<div align="center">

### Nouveau dans la 1.7.0

<a href="#-un-écran-éteint-qui-donne-lheure"><img src="docs/images/card-always-on.png" width="262" alt="Écran toujours allumé : l'heure, la batterie et les températures, en gris sur noir"></a>
<a href="#-les-mesures-de-la-console-dans-tes-cases"><img src="docs/images/card-stats.png" width="262" alt="Cases Infos : jusqu'à douze mesures de la console dans une case"></a>
<a href="#-la-même-luminosité-partout"><img src="docs/images/card-brightness.png" width="262" alt="Luminosité qui tient : la même que dans Steam, gardée après une veille"></a>

### Tout ce qu'il sait faire

<table>
<tr>
<td align="center">🌙<br><a href="#-un-écran-éteint-qui-donne-lheure">Toujours<br>allumé</a></td>
<td align="center">📊<br><a href="#-tout-voir-dun-coup-dœil">Tableau<br>de bord</a></td>
<td align="center">👆<br><a href="#-un-vrai-clavier-sous-tes-pouces">Clavier<br>et pavé</a></td>
<td align="center">🔆<br><a href="#-la-même-luminosité-partout">Lumino-<br>sité</a></td>
<td align="center">🎨<br><a href="#-à-tes-couleurs">Thèmes<br>et langues</a></td>
<td align="center">🎯<br><a href="#-tes-boutons-jeu-par-jeu">Touches<br>et macros</a></td>
<td align="center">🧩<br><a href="#-les-mesures-de-la-console-dans-tes-cases">Cases<br>Infos</a></td>
<td align="center">🧭<br><a href="#-la-mini-carte-sur-lécran-du-bas">Carte<br>en direct</a></td>
</tr>
<tr>
<td align="center">🚀<br><a href="#-plus-dimages-par-seconde">LSFG<br>×2 ×3 ×4</a></td>
<td align="center">🏆<br><a href="#-chaque-jeu-retient-ses-réglages">Réglages<br>par jeu</a></td>
<td align="center">🌀<br><a href="#-silence-ou-pleine-puissance">Profils et<br>ventilateur</a></td>
<td align="center">🔋<br><a href="#-une-batterie-qui-dure">Limite de<br>charge</a></td>
<td align="center">💡<br><a href="#-des-sticks-qui-te-ressemblent">16 effets<br>RGB</a></td>
<td align="center">🎮<br><a href="#-ta-thor-dans-un-navigateur">Jouer<br>sur PC</a></td>
<td align="center">💻<br><a href="#-la-console-entière-à-distance">Contrôle à<br>distance</a></td>
<td align="center">💾<br><a href="#-tes-sauvegardes-à-labri">Sauve-<br>gardes</a></td>
</tr>
</table>

</div>

---

## L'écran du bas

### 🌙 Un écran éteint qui donne l'heure

**L'écran du bas est éteint, mais l'essentiel reste lisible : c'est l'écran toujours allumé.** Un coup d'œil pour l'heure ou la batterie, sans rallumer toute la page.

<p align="center"><img src="docs/images/anim-always-on.gif" width="396" alt="La page Infos s'éteint en fondu, puis l'heure, la batterie et les températures apparaissent en gris sur noir et changent de place">&nbsp; <img src="docs/images/always-on-settings.png" width="396" alt="Réglages, Écran : l'aperçu, la luminosité des infos et un interrupteur par information"></p>

- **Les informations que tu veux** : heure, date, batterie, températures, ventilateur, charges, FPS, jeu en cours… et leur luminosité
- **La dalle est ménagée** : un trait fin, en gris sur noir, qui change de place chaque minute
- **Le premier toucher rallume l'écran**, sans rien appuyer
- **Désactivé au départ** : ça se choisit dans **Réglages → Écran**, avec un aperçu

Consommation : environ 0,03 W de plus sur ma Thor, trop peu pour être mesuré avec certitude.

#### Et pour l'allumer ou l'éteindre

- **Garder allumé** : le soleil en haut de chaque page empêche l'écran du bas de s'éteindre tout seul. Sans toucher, la page s'assombrit pour ménager la dalle
- **Fondu au noir** : l'écran s'éteint en une demi-seconde. Un toucher pendant ce temps le garde allumé, et n'appuie sur rien

<details>
<summary>Bon à savoir sur l'extinction</summary>
<br>

- L'écran du bas est éteint au démarrage, puis après 30 s sans toucher. Les durées se règlent dans **Réglages → Écran**.
- Le soleil est retenu après un redémarrage. Le bouton d'extinction marche toujours, et la console peut quand même se mettre en veille.
</details>

### 📊 Tout voir d'un coup d'œil

**Ce que fait ta console, sans superposition sur le jeu.** C'est la première page au réveil de l'écran ; tu peux en choisir une autre.

<p align="center"><img src="docs/images/anim-dashboard.gif" width="480" alt="Le tableau de bord en direct"></p>

- images par seconde et charge de chaque cœur
- puce graphique, mémoire, stockage
- températures, vitesse et puissance du ventilateur
- autonomie restante, et une flèche qui dit si la batterie se charge ou se vide

### 👆 Un vrai clavier sous tes pouces

**AZERTY, QWERTY ou QWERTZ, avec AltGr, accents et flèches**, dans tous les jeux et sur le bureau.

<p align="center"><img src="docs/images/anim-keyboard.gif" width="480" alt="Frappe sur le clavier"></p>

- **pavé tactile** comme sur un portable : toucher, clic droit à deux doigts, défilement, glisser
- **mixte** : clavier et pavé ensemble
- **les raccourcis que tu veux** au-dessus du pavé
- mode stylet, pavé PS avec Chiaki, vibrations

<details>
<summary>Voir le pavé et la page mixte</summary>
<br>

<p align="center"><img src="docs/images/input.png" width="820" alt="À gauche, le pavé tactile et ses raccourcis ; à droite, le pavé et le clavier ensemble"></p>
</details>

### 🔆 La même luminosité partout

**OmniThor, Steam et Armada Control affichent la même luminosité**, et elle est gardée après une veille ou un redémarrage.

<p align="center"><img src="docs/images/quick.png" width="480" alt="Accès, Raccourcis : raccourcis, volume, luminosité du haut et du bas, et l'interrupteur Synchroniser"></p>

- un curseur pour chaque écran, dans **Accès → Raccourcis**
- **Synchroniser** : le bas suit le haut. C'est le réglage d'Armada, dans les deux sens
- tu règles le bas à part ? La synchronisation se coupe toute seule, avec un message
- sur la même page : le volume et seize raccourcis, du menu Steam à la capture d'écran

### 🎨 À tes couleurs

**Dix couleurs, sept thèmes, des coins droits ou très ronds.** Tout change sous tes yeux.

<p align="center"><img src="docs/images/anim-look.gif" width="480" alt="Changement de couleur, de thème et de coins en direct"></p>

- cinq langues : français, anglais, espagnol, allemand, italien, choisies d'après Steam
- la page qui s'ouvre au premier toucher, à choisir

---

## En jeu

### 🎯 Tes boutons, jeu par jeu

**Pose tes propres cases sur l'écran du bas : touches, sticks, macros, morceaux du jeu.** Chaque jeu a les siennes.

<p align="center"><img src="docs/images/pads.png" width="820" alt="À gauche, des cases posées sur la grille ; à droite, le choix du type de case"></p>

- **Accès → Touches → Modifier**, puis touche l'endroit où tu veux une case
- fais-la glisser pour la déplacer, **tire son coin pour l'agrandir**, renomme-la ou duplique-la
- tout se combine : `Ctrl + A`, ou stick gauche vers le haut + X
- **Reprendre d'un jeu** copie les cases d'un autre jeu. Pendant une partie, la page reste allumée

<details>
<summary>Tous les types de cases</summary>
<br>

- **Clavier, pavé numérique, souris**
- **Manette** : boutons, croix, gâchettes, sticks. C'est la manette de la Thor elle-même qui répond, le jeu ne voit pas de deuxième joueur
- **Tactile** : un mini pavé, un point ou une zone de l'écran du haut
- **Carte** : la mini-carte déjà découpée dans **Accès → Carte** ; si elle n'existe pas encore, tu la découpes et elle est retenue aux deux endroits
- **Écran du haut** : n'importe quel autre morceau du jeu, en direct, et touchable si tu veux
- **Infos** : [les mesures de la console](#-les-mesures-de-la-console-dans-tes-cases)
- **Macro** : voir juste en dessous
- **Autre** : menu Steam, menu rapide, son, pages d'OmniThor
</details>

<details>
<summary>La manette et les macros</summary>
<br>

<p align="center"><img src="docs/images/pads-macro.png" width="820" alt="À gauche, le choix des boutons de la manette ; à droite, les étapes d'une macro"></p>

Enregistre ta suite **à l'écran** ou **avec les vrais boutons** de la Thor (le jeu ne les reçoit pas pendant ce temps, sauf si tu le demandes), puis retouche chaque étape et chaque délai. La macro se joue une fois, tant que tu tiens la case, ou en boucle.
</details>

<details>
<summary>Un fond derrière tes cases</summary>
<br>

<p align="center"><img src="docs/images/pads-back.png" width="820" alt="À gauche, le choix du fond ; à droite, des cases posées sur une image d'inventaire"></p>

Ouvre l'inventaire du jeu, **Fond et aspect → Prendre l'écran du haut**, et pose tes cases dessus. Une capture Steam ou une image envoyée depuis la page web marchent aussi.
</details>

### 🧩 Les mesures de la console dans tes cases

**Une case Infos montre jusqu'à douze mesures, aussi grandes que la case le permet.** Tu les gardes sous les yeux à côté de ta carte et de tes boutons.

<p align="center"><img src="docs/images/stats-tiles.png" width="480" alt="Une page de jeu : mini-carte, FPS, batterie, températures, ventilateur, heure, stick et boutons"></p>

- **24 mesures au choix** : FPS, températures, charges, ventilateur, mémoire, batterie, heure, temps de jeu…
- elle se déplace, s'agrandit et se nomme comme les autres cases
- seules les mesures affichées sont prises

<details>
<summary>Voir le choix des mesures</summary>
<br>

<p align="center"><img src="docs/images/stats-choice.png" width="480" alt="Le choix des mesures d'une case, avec l'aperçu"></p>

**Accès → Touches → Modifier**, touche une place libre, puis **Infos**. Elles s'affichent dans l'ordre où tu les touches.
</details>

### 🧭 La mini-carte sur l'écran du bas

**OmniThor recopie en direct un morceau de l'écran du haut** : la mini-carte, l'inventaire, la vie, ce que tu veux. Aucun réglage du jeu à toucher.

<p align="center"><img src="docs/images/map.png" width="820" alt="À gauche, le choix de la zone sur l'image du jeu ; à droite, la mini-carte en grand sur l'écran du bas"></p>

1. Lance ton jeu, puis **Accès → Carte → Choisir la zone**.
2. Choisis un coin, déplace le cadre ou tire ses coins. **Carte ronde** découpe un cercle. **Valider**.
3. **Plein écran** lui donne tout l'écran du bas ; un toucher en sort.

<details>
<summary>Bon à savoir sur la carte</summary>
<br>

- L'image zoome sur le coin choisi. **Pince pour zoomer** jusqu'à 8 fois, et finis aux flèches, au pixel près.
- La zone est retenue pour chaque jeu.
- La capture ne tourne que lorsque la page est affichée, en mode jeu.
</details>

### 🚀 Plus d'images par seconde

**La génération d'images de [Lossless Scaling](https://store.steampowered.com/app/993090/), intégrée.** ×2, ×3 ou ×4, réglée jeu par jeu, et changée **pendant la partie**.

<p align="center"><img src="docs/images/anim-lsfg.gif" width="480" alt="Réglage de LSFG en direct"></p>

1. Sur Steam, il faut posséder Lossless Scaling : Propriétés → Versions du jeu et bêtas → **lsfg-vk**.
2. Sur l'écran du bas : **Jeu → LSFG → Installer le moteur**.
3. Choisis un jeu → **Activer pour ce jeu**, puis lance-le.

Aucun autre module à installer, aucune option de lancement à écrire.

<details>
<summary>Ta liste de jeux, à ta façon</summary>
<br>

<p align="center"><img src="docs/images/games.png" width="820" alt="Les jeux en liste, en carrousel et en grille"></p>

Avec les images de ta bibliothèque Steam : une liste, un carrousel, ou une grille sur 2 ou 3 lignes. Tout se fait glisser au doigt. Ça se choisit dans **Réglages → Apparence → Liste des jeux (LSFG)**.
</details>

<details>
<summary>Bon à savoir sur LSFG</summary>
<br>

- Réactiver une génération désactivée attend le lancement suivant (sinon le jeu se fige), comme le changement de modèle ou de mode léger. LSFG 4 n'a pas de mode léger.
- Pour les jeux concernés, le HDR et la couche gamescope WSI sont coupés.
- Le moteur est [lsfg-vk](https://lsfg-vk.dev/) 2.1.0 de PancakeTAS (CC BY-NC-ND 4.0). Il n'est pas dans ce dépôt : il est téléchargé depuis la [compilation ARM64 de virtudude](https://github.com/virtudude/decky-lsfg-vk/releases/tag/lsfg-vk-2.1.0-aarch64) et vérifié par son empreinte.
- Un jeu a déjà des options de lancement ? Elles sont gardées. Si tu en colles pendant que Steam tourne, redémarre la console : Armada y remet son lanceur, dont OmniThor a besoin. Pour un jeu qui a un profil, un appel à un ancien outil LSFG désinstallé (`~/.lsfg`) est retiré des options.
- Tu avais Decky LSFG-VK ? Installe d'abord le moteur dans OmniThor (tes profils sont repris), puis désinstalle le module.
</details>

### 🏆 Chaque jeu retient ses réglages

**Mode d'énergie, ventilateur, lumières et page affichée sont repris au lancement du jeu**, et tes réglages habituels reviennent quand tu le fermes.

<p align="center"><img src="docs/images/history.png" width="480" alt="Temps de jeu, FPS, températures et batterie, jeu par jeu"></p>

- pendant une partie : **Jeu → Profils → Réglages propres à ce jeu**
- **l'historique de tes parties** dans **Jeu → Parties** : temps de jeu, FPS, températures et batterie par heure, jeu par jeu

---

## La console

### 🌀 Silence ou pleine puissance

**Dessine ta courbe de ventilateur avec le doigt.** Elle est à toi, sans limite : une alerte s'affiche si tu passes sous les vitesses conseillées.

<p align="center"><img src="docs/images/anim-fan.gif" width="480" alt="Courbe de ventilateur tirée au doigt"></p>

- plusieurs courbes, indépendantes du mode de puissance
- tes profils : processeur, puce graphique, ventilateur
- les modes d'Armada (Éco, Équilibré, Performance) en un toucher

<details>
<summary>Les profils, et le bilan après la partie</summary>
<br>

<p align="center"><img src="docs/images/game.png" width="480" alt="Profils et bilan de la dernière partie"></p>

Après la partie, le bilan : durée, FPS moyens et bas, températures maximales, batterie consommée, puissance. Des **alertes** te préviennent si la batterie est faible ou si la console chauffe.
</details>

### 🔋 Une batterie qui dure

**Arrête la charge où tu veux, entre 60 et 100 %.** Une batterie qui ne reste pas pleine s'use moins vite.

<p align="center"><img src="docs/images/charge.png" width="480" alt="Limite de charge réglée à 80 %"></p>

1. **Jeu → Batterie → Installer la limite**
2. Chargeur branché, batterie entre 10 et 90 % : **Lancer le test (5 min)**

Rien n'est limité tant que le test n'a pas réussi sur ta console. Après une mise à jour d'Armada, refais-le.

### 💡 Des sticks qui te ressemblent

**Seize effets, quatre zones par stick, et chaque stick fait ce qu'il veut.** Arc-en-ciel à gauche, niveau de batterie à droite ? Deux touches et c'est réglé.

<p align="center"><img src="docs/images/anim-lights.gif" width="480" alt="Réglage des lumières"></p>

- une ou deux couleurs, ou une par zone
- luminosité, vitesse, sens de rotation
- tes propres paliers de température et de batterie
- dans **Réglages → Lumières**, confie les lumières à OmniThor. Tu changes d'avis ? Armada les reprend, avec ton ancien réglage

<details>
<summary><b>Voir les seize effets en mouvement</b></summary>
<br>

<table>
<tr><td align="center"><img src="docs/images/fx/rainbow.gif" width="200" alt="Arc-en-ciel"><br><b>Arc-en-ciel</b></td><td align="center"><img src="docs/images/fx/rotate.gif" width="200" alt="Rotation"><br><b>Rotation</b></td><td align="center"><img src="docs/images/fx/fire.gif" width="200" alt="Flamme"><br><b>Flamme</b></td><td align="center"><img src="docs/images/fx/blink.gif" width="200" alt="Clignotant"><br><b>Clignotant</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/gradient.gif" width="200" alt="Dégradé"><br><b>Dégradé</b></td><td align="center"><img src="docs/images/fx/duo.gif" width="200" alt="Deux couleurs"><br><b>Deux couleurs</b></td><td align="center"><img src="docs/images/fx/zones.gif" width="200" alt="Zone par zone"><br><b>Zone par zone</b></td><td align="center"><img src="docs/images/fx/sparkle.gif" width="200" alt="Étincelles"><br><b>Étincelles</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/breathe.gif" width="200" alt="Respiration"><br><b>Respiration</b></td><td align="center"><img src="docs/images/fx/heartbeat.gif" width="200" alt="Battement de cœur"><br><b>Battement de cœur</b></td><td align="center"><img src="docs/images/fx/fade.gif" width="200" alt="Fondu"><br><b>Fondu</b></td><td align="center"><img src="docs/images/fx/spectrum.gif" width="200" alt="Cycle de couleurs"><br><b>Cycle de couleurs</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/temperature.gif" width="200" alt="Selon la température"><br><b>Selon la température</b></td><td align="center"><img src="docs/images/fx/battery.gif" width="200" alt="Selon la batterie"><br><b>Selon la batterie</b></td><td align="center"><img src="docs/images/fx/gauge.gif" width="200" alt="Jauge de batterie"><br><b>Jauge de batterie</b></td><td align="center"><img src="docs/images/fx/static.gif" width="200" alt="Fixe"><br><b>Fixe</b></td></tr>
</table>

<sub>Animations calculées par le code qui pilote les LED, appliquées à une photo des sticks.</sub>
</details>

---

## À distance

### 🎮 Ta Thor dans un navigateur

**Ouvre une adresse sur ton PC, tape un code, et joue au clavier et à la souris.** Rien à installer sur le PC.

<p align="center"><img src="docs/images/web-game.jpg" width="820" alt="La page du navigateur : les deux écrans et les réglages du mode jeu"></p>

- **jusqu'à 1080p et 120 images par seconde**, encodage matériel de la Thor, dans la fenêtre ou en plein écran
- **curseur toujours visible**, et la visée s'active toute seule quand le jeu cache le sien : souris brute, sans l'accélération du PC
- **test de débit** qui mesure ta liaison et applique les réglages adaptés
- **débit automatique** quand le Wi-Fi faiblit, et retard affiché en direct

<details>
<summary>Débits conseillés et raccourcis du mode jeu</summary>
<br>

| Réglage | Débit conseillé | Liaison mesurée, au moins |
|---|:---:|:---:|
| 720p, 30 i/s | 2 à 8 Mb/s | 5 Mb/s |
| 720p, 60 i/s | 8 à 12 Mb/s | 16 Mb/s |
| 900p, 60 i/s | 14 Mb/s | 28 Mb/s |
| 1080p, 60 i/s | 20 à 30 Mb/s | 40 Mb/s |

**Échap va au jeu**, dans une fenêtre comme en plein écran. Deux fois de suite, il libère la souris et quitte le plein écran ; un clic dans l'image reprend la partie. En plein écran, le maintenir marche aussi.

`Ctrl+Alt+Maj+Q` pour quitter, `+M` pour passer du curseur à la visée, `+S` pour l'affichage du retard. Chrome ou Edge conseillés. Disponible quand la Thor est en mode jeu, pas en mode bureau.
</details>

### 💻 La console entière, à distance

**Les deux écrans, le son, ton clavier, ta souris, tes textes et tes fichiers**, depuis un PC du même réseau. C'est l'IPKVM.

<p align="center"><img src="docs/images/ipkvm.png" width="480" alt="L'adresse et le code affichés sur la Thor"></p>

1. Sur la Thor : **Accès → IPKVM → Activer le contrôle à distance**. La première fois, un petit module de capture est téléchargé (internet requis).
2. Sur le PC, ouvre l'adresse affichée. Le navigateur signale un certificat inconnu, fabriqué par ta Thor : accepte-le.
3. Tape le code à 6 chiffres.

> **Sécurité.** Éteint par défaut. Réseau local uniquement, connexion chiffrée, un nouveau code à chaque activation, une seule personne à la fois. Blocage après 5 codes faux, arrêt après 20, ou après 5 minutes sans personne. Qui entre contrôle toute la console : ne l'active pas sur un Wi-Fi public, et ne redirige pas le port sur ta box.

<details>
<summary>Tout ce que tu peux faire depuis la page</summary>
<br>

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
</details>

### 💾 Tes sauvegardes à l'abri

**Copie les sauvegardes d'un jeu, garde-les sur ton PC, et reviens en arrière quand tu veux.** Avant chaque retour, l'état actuel est copié à part.

<p align="center"><img src="docs/images/web-saves.jpg" width="820" alt="La page du navigateur, onglet Parties : les copies des sauvegardes d'un jeu"></p>

- **tes sauvegardes de jeux** : sur la page du navigateur, **Partage → Parties**
- **entre deux Thor** : **Réglages → Partage**, **Recevoir** sur l'une, **Envoyer** sur l'autre, et un code à 6 chiffres
- **Enregistrer tous mes réglages** les met dans un seul fichier, à remettre plus tard

<details>
<summary>Quels jeux, et quoi envoyer ?</summary>
<br>

- Les jeux Windows qui enregistrent dans Documents, Saved Games ou AppData sont couverts, ainsi que le dossier du cloud de Steam. Un jeu qui enregistre à côté de son programme ne l'est pas.
- Si un jeu utilise le cloud de Steam, celui-ci peut proposer de choisir une version au lancement : prends la locale.
- Entre deux Thor, tes réglages, une capture d'écran, un fichier ou ton presse-papiers passent directement par le Wi-Fi.

<p align="center"><img src="docs/images/share.png" width="480" alt="Réglages, Partage : enregistrer ses réglages, recevoir d'une autre Thor ou lui envoyer"></p>
</details>

---

<div align="center">

### En vrai

<img src="docs/images/photo-rainbow.jpg" width="396" alt="OmniThor sur une AYN Thor Max, sticks en arc-en-ciel">&nbsp; <img src="docs/images/photo-violet.jpg" width="396" alt="OmniThor sur une AYN Thor Max, sticks violets">

<sub>Une AYN Thor Max, photographiée avant la 1.7.0. Les captures d'interface sont dessinées par le programme, avec des valeurs et des jeux d'exemple.</sub>

</div>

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
