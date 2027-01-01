<div align="center">

<img src="docs/images/en/banner.jpg" width="100%" alt="OmniThor: everything your AYN Thor can do, on its second screen">

### Your second screen becomes the console's control room.

[![Version](https://img.shields.io/github/v/release/BakaPute/OmniThor?label=version&color=8b5cff)](https://github.com/BakaPute/OmniThor/releases/latest)
[![MIT licence](https://img.shields.io/badge/licence-MIT-2fa37a)](LICENSE)
[![For Armada OS](https://img.shields.io/badge/for-Armada%20OS-d14b8f)](#install)

<a href="#install"><img src="docs/images/en/btn-install.svg" height="46" alt="Install"></a>
<a href="#update"><img src="docs/images/en/btn-update.svg" height="46" alt="Update"></a>
<a href="README.md"><img src="docs/images/en/btn-lang.svg" height="46" alt="Français"></a>

</div>

**Already know Decky?** Developer mode → **Install Plugin from URL**:

```text
https://github.com/bakapute/omnithor/raw/decky/omnithor.zip
```

<div align="center">

### New in 1.7.0

<a href="#-a-screen-that-is-off-and-still-tells-the-time"><img src="docs/images/en/card-always-on.png" width="262" alt="Always-on display: time, battery and temperatures, in grey on black"></a>
<a href="#-the-consoles-readings-in-your-tiles"><img src="docs/images/en/card-stats.png" width="262" alt="Stats tiles: up to twelve readings of the console in one tile"></a>
<a href="#-the-same-brightness-everywhere"><img src="docs/images/en/card-brightness.png" width="262" alt="Brightness that stays: the same as in Steam, kept after sleep"></a>

### Everything it can do

<table>
<tr>
<td align="center">🌙<br><a href="#-a-screen-that-is-off-and-still-tells-the-time">Always-on<br>display</a></td>
<td align="center">📊<br><a href="#-everything-at-a-glance">Dash-<br>board</a></td>
<td align="center">👆<br><a href="#-a-real-keyboard-under-your-thumbs">Keyboard,<br>trackpad</a></td>
<td align="center">🔆<br><a href="#-the-same-brightness-everywhere">Bright-<br>ness</a></td>
<td align="center">🎨<br><a href="#-your-colours">Themes,<br>languages</a></td>
<td align="center">🎯<br><a href="#-your-buttons-game-by-game">Keys and<br>macros</a></td>
<td align="center">🧩<br><a href="#-the-consoles-readings-in-your-tiles">Stats<br>tiles</a></td>
<td align="center">🧭<br><a href="#-the-minimap-on-the-bottom-screen">Live<br>map</a></td>
</tr>
<tr>
<td align="center">🚀<br><a href="#-more-frames-per-second">LSFG<br>×2 ×3 ×4</a></td>
<td align="center">🏆<br><a href="#-each-game-keeps-its-settings">Settings<br>per game</a></td>
<td align="center">🌀<br><a href="#-silent-or-full-power">Profiles<br>and fan</a></td>
<td align="center">🔋<br><a href="#-a-battery-that-lasts">Charge<br>limit</a></td>
<td align="center">💡<br><a href="#-sticks-with-your-own-style">16 RGB<br>effects</a></td>
<td align="center">🎮<br><a href="#-your-thor-in-a-browser">Play<br>on PC</a></td>
<td align="center">💻<br><a href="#-the-whole-console-from-afar">Remote<br>control</a></td>
<td align="center">💾<br><a href="#-your-saves-kept-safe">Game<br>saves</a></td>
</tr>
</table>

</div>

---

## The bottom screen

### 🌙 A screen that is off and still tells the time

**The bottom screen is off, yet the essentials stay readable: this is the always-on display.** A glance for the time or the battery, without lighting the whole page.

<p align="center"><img src="docs/images/en/anim-always-on.gif" width="396" alt="The Stats page fades out, then the time, battery and temperatures appear in grey on black and move to another place">&nbsp; <img src="docs/images/en/always-on-settings.png" width="396" alt="Settings, Screen: the preview, the brightness of the information and one switch for each"></p>

- **The information you want**: time, date, battery, temperatures, fan, loads, FPS, current game… and its brightness
- **The panel is spared**: thin strokes, in grey on black, moving to another place every minute
- **The first touch lights the screen again**, and presses nothing
- **Off at first**: choose it in **Settings → Screen**, with a preview

Power: about 0.03 W more on my Thor, too little to be measured with certainty.

#### And to keep it on or turn it off

- **Keep on**: the sun at the top of every page stops the bottom screen from turning off by itself. Left alone, the page dims to spare the panel
- **Fade to black**: the screen turns off in half a second. A touch meanwhile keeps it on, and presses nothing

<details>
<summary>Good to know about turning off</summary>
<br>

- The bottom screen is off at boot, then after 30 s without a touch. The delays are in **Settings → Screen**.
- The sun is remembered after a restart. The off button still works, and the console can still go to sleep.
</details>

### 📊 Everything at a glance

**What your console is doing, with nothing drawn over the game.** It is the first page when the screen wakes up; you can pick another one.

<p align="center"><img src="docs/images/en/anim-dashboard.gif" width="480" alt="The live dashboard"></p>

- frame rate and load of each core
- GPU, memory, storage
- temperatures, fan speed and power
- remaining battery time, and an arrow telling whether it charges or drains

### 👆 A real keyboard under your thumbs

**QWERTY, AZERTY or QWERTZ, with AltGr, accents and arrows**, in every game and on the desktop.

<p align="center"><img src="docs/images/en/anim-keyboard.gif" width="480" alt="Typing on the keyboard"></p>

- **trackpad** like a laptop's: tap, two-finger right click, scroll, drag
- **split**: keyboard and trackpad together
- **the shortcuts you want** above the trackpad
- pen mode, PS touchpad with Chiaki, vibration

<details>
<summary>See the trackpad and the split page</summary>
<br>

<p align="center"><img src="docs/images/en/input.png" width="820" alt="Left, the trackpad and its shortcuts; right, the trackpad and keyboard together"></p>
</details>

### 🔆 The same brightness everywhere

**OmniThor, Steam and Armada Control show the same brightness**, and it is kept after sleep or a restart.

<p align="center"><img src="docs/images/en/quick.png" width="480" alt="Quick, Shortcuts: shortcuts, volume, top and bottom brightness, and the Sync switch"></p>

- one slider for each screen, in **Quick → Shortcuts**
- **Sync**: the bottom follows the top. It is Armada's own setting, both ways
- you set the bottom one apart? The sync turns itself off, with a message
- on the same page: the volume and sixteen shortcuts, from the Steam menu to screenshots

### 🎨 Your colours

**Ten colours, seven themes, square or very round corners.** Everything changes before your eyes.

<p align="center"><img src="docs/images/en/anim-look.gif" width="480" alt="Changing colour, theme and corners live"></p>

- five languages: English, French, Spanish, German and Italian, following Steam's
- the page that opens at the first touch, for you to choose

---

## In game

### 🎯 Your buttons, game by game

**Place your own tiles on the bottom screen: keys, sticks, macros, pieces of the game.** Each game has its own.

<p align="center"><img src="docs/images/en/pads.png" width="820" alt="Left, tiles placed on the grid; right, choosing the type of a tile"></p>

- **Quick → Keys → Edit**, then tap where you want a tile
- drag it to move it, **pull its corner to resize it**, rename or duplicate it
- everything combines: `Ctrl + A`, or left stick up + X
- **Copy from a game** takes the tiles of another game. During a game the page stays lit

<details>
<summary>Every type of tile</summary>
<br>

- **Keyboard, numpad, mouse**
- **Controller**: buttons, D-pad, triggers, sticks. The Thor's own controller answers, so the game sees no second player
- **Touch**: a mini trackpad, a point or an area of the top screen
- **Map**: the minimap already cut out in **Quick → Map**; if there is none yet, you cut it out and it is kept in both places
- **Top screen**: any other part of the game, live, and touchable if you like
- **Stats**: [the console's readings](#-the-consoles-readings-in-your-tiles)
- **Macro**: see just below
- **Other**: Steam menu, quick menu, sound, OmniThor pages
</details>

<details>
<summary>The controller and macros</summary>
<br>

<p align="center"><img src="docs/images/en/pads-macro.png" width="820" alt="Left, choosing the controller's buttons; right, the steps of a macro"></p>

Record your sequence **on screen** or **with the Thor's real buttons** (the game does not get them meanwhile, unless you ask), then adjust each step and each delay. The macro plays once, while you hold the tile, or in a loop.
</details>

<details>
<summary>A background behind your tiles</summary>
<br>

<p align="center"><img src="docs/images/en/pads-back.png" width="820" alt="Left, choosing the background; right, tiles placed on an inventory picture"></p>

Open the game's inventory, **Background and look → Capture the top screen**, and place your tiles on it. A Steam screenshot or a picture sent from the web page works too.
</details>

### 🧩 The console's readings in your tiles

**A Stats tile shows up to twelve readings, as large as the tile allows.** Keep them in sight next to your map and your buttons.

<p align="center"><img src="docs/images/en/stats-tiles.png" width="480" alt="A game page: minimap, FPS, battery, temperatures, fan, time, stick and buttons"></p>

- **24 readings to choose from**: FPS, temperatures, loads, fan, memory, battery, time, play time…
- it moves, resizes and takes a name like the other tiles
- only the readings on screen are measured

<details>
<summary>See the choice of readings</summary>
<br>

<p align="center"><img src="docs/images/en/stats-choice.png" width="480" alt="Choosing the readings of a tile, with the preview"></p>

**Quick → Keys → Edit**, tap a free spot, then **Stats**. They are shown in the order you tap them.
</details>

### 🧭 The minimap on the bottom screen

**OmniThor copies a piece of the top screen live**: the minimap, the inventory, your health, anything. Nothing to change in the game.

<p align="center"><img src="docs/images/en/map.png" width="820" alt="Left, choosing the area on the game's picture; right, the minimap in large on the bottom screen"></p>

1. Start your game, then **Quick → Map → Choose the area**.
2. Pick a corner, move the frame or pull its corners. **Round map** cuts out a circle. **OK**.
3. **Fullscreen** gives it the whole bottom screen; a tap leaves it.

<details>
<summary>Good to know about the map</summary>
<br>

- The picture zooms in on the corner you pick. **Pinch to zoom** up to 8 times, and finish with the arrows, to the pixel.
- The area is remembered for each game.
- The capture only runs while the page is shown, in Game Mode.
</details>

### 🚀 More frames per second

**Frame generation from [Lossless Scaling](https://store.steampowered.com/app/993090/), built in.** ×2, ×3 or ×4, set game by game, and changed **while playing**.

<p align="center"><img src="docs/images/en/anim-lsfg.gif" width="480" alt="Changing LSFG live"></p>

1. You need to own Lossless Scaling on Steam: Properties → Game Versions & Betas → **lsfg-vk**.
2. On the bottom screen: **Game → LSFG → Install the engine**.
3. Pick a game → **Enable for this game**, then start it.

No other plugin to install, no launch options to type.

<details>
<summary>Your game list, your way</summary>
<br>

<p align="center"><img src="docs/images/en/games.png" width="820" alt="The games as a list, a carousel and a grid"></p>

With the pictures from your Steam library: a list, a carousel, or a grid of 2 or 3 rows. Everything slides under your finger. Choose it in **Settings → Appearance → Game list (LSFG)**.
</details>

<details>
<summary>Good to know about LSFG</summary>
<br>

- Turning generation back on once it is off waits for the next start (the game would freeze otherwise), and so do the model and performance mode. LSFG 4 has no performance mode.
- HDR and the gamescope WSI layer are turned off for those games.
- The engine is [lsfg-vk](https://lsfg-vk.dev/) 2.1.0 by PancakeTAS (CC BY-NC-ND 4.0). It is not in this repository: it is downloaded from [virtudude's ARM64 build](https://github.com/virtudude/decky-lsfg-vk/releases/tag/lsfg-vk-2.1.0-aarch64) and checked against its hash.
- A game already has launch options? They are kept. If you paste some while Steam is running, restart the console: Armada puts its launcher back there, and OmniThor needs it. For a game with a profile, a call to an old, removed LSFG tool (`~/.lsfg`) is taken out of the options.
- Coming from Decky LSFG-VK? Install the engine in OmniThor first (your profiles are taken over), then remove that plugin.
</details>

### 🏆 Each game keeps its settings

**Power mode, fan, lights and the page shown are applied when the game starts**, and your usual settings come back when you close it.

<p align="center"><img src="docs/images/en/history.png" width="480" alt="Play time, FPS, temperatures and battery, game by game"></p>

- during a session: **Game → Profiles → Own settings for this game**
- **your play history** in **Game → Sessions**: play time, FPS, temperatures and battery per hour, game by game

---

## The console

### 🌀 Silent or full power

**Draw your fan curve with a finger.** It is yours, with no limits: a warning shows if you go below the recommended speeds.

<p align="center"><img src="docs/images/en/anim-fan.gif" width="480" alt="Fan curve drawn with a finger"></p>

- several curves, independent from the power mode
- your profiles: CPU, GPU, fan
- Armada's modes (Eco, Balanced, Performance) in one touch

<details>
<summary>Profiles, and the report after the game</summary>
<br>

<p align="center"><img src="docs/images/en/game.png" width="480" alt="Profiles and the last session's report"></p>

After the game, the report: length, average and low FPS, peak temperatures, battery used, power. **Alerts** warn you when the battery is low or the console runs hot.
</details>

### 🔋 A battery that lasts

**Stop charging wherever you like, from 60 to 100 %.** A battery that does not stay full wears more slowly.

<p align="center"><img src="docs/images/en/charge.png" width="480" alt="Charge limit set to 80 %"></p>

1. **Game → Battery → Install the limit**
2. Charger plugged in, battery between 10 and 90 %: **Run the test (5 min)**

Nothing is limited until the test has passed on your console. Run it again after an Armada update.

### 💡 Sticks with your own style

**Sixteen effects, four zones per stick, and each stick does its own thing.** Rainbow on the left, battery level on the right? Two taps.

<p align="center"><img src="docs/images/en/anim-lights.gif" width="480" alt="Setting the lights"></p>

- one or two colours, or one per zone
- brightness, speed, direction
- your own temperature and battery thresholds
- in **Settings → Lights**, hand the lights to OmniThor. Changed your mind? Armada takes them back, with your old setting

<details>
<summary><b>See the sixteen effects moving</b></summary>
<br>

<table>
<tr><td align="center"><img src="docs/images/fx/rainbow.gif" width="200" alt="Rainbow"><br><b>Rainbow</b></td><td align="center"><img src="docs/images/fx/rotate.gif" width="200" alt="Spinning"><br><b>Spinning</b></td><td align="center"><img src="docs/images/fx/fire.gif" width="200" alt="Flame"><br><b>Flame</b></td><td align="center"><img src="docs/images/fx/blink.gif" width="200" alt="Blinking"><br><b>Blinking</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/gradient.gif" width="200" alt="Gradient"><br><b>Gradient</b></td><td align="center"><img src="docs/images/fx/duo.gif" width="200" alt="Two colours"><br><b>Two colours</b></td><td align="center"><img src="docs/images/fx/zones.gif" width="200" alt="Zone by zone"><br><b>Zone by zone</b></td><td align="center"><img src="docs/images/fx/sparkle.gif" width="200" alt="Sparkles"><br><b>Sparkles</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/breathe.gif" width="200" alt="Breathing"><br><b>Breathing</b></td><td align="center"><img src="docs/images/fx/heartbeat.gif" width="200" alt="Heartbeat"><br><b>Heartbeat</b></td><td align="center"><img src="docs/images/fx/fade.gif" width="200" alt="Crossfade"><br><b>Crossfade</b></td><td align="center"><img src="docs/images/fx/spectrum.gif" width="200" alt="Colour cycle"><br><b>Colour cycle</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/temperature.gif" width="200" alt="By temperature"><br><b>By temperature</b></td><td align="center"><img src="docs/images/fx/battery.gif" width="200" alt="By battery"><br><b>By battery</b></td><td align="center"><img src="docs/images/fx/gauge.gif" width="200" alt="Battery gauge"><br><b>Battery gauge</b></td><td align="center"><img src="docs/images/fx/static.gif" width="200" alt="Steady"><br><b>Steady</b></td></tr>
</table>

<sub>Animations computed by the code that drives the LEDs, applied to a photo of the sticks.</sub>
</details>

---

## From afar

### 🎮 Your Thor in a browser

**Open an address on your PC, type a code, and play with keyboard and mouse.** Nothing to install on the PC.

<p align="center"><img src="docs/images/en/web-game.jpg" width="820" alt="The browser page: both screens and the game mode settings"></p>

- **up to 1080p and 120 frames per second**, with the Thor's hardware encoder, windowed or fullscreen
- **cursor always visible**, and aiming turns on by itself when the game hides its own: raw mouse, without the PC's acceleration
- a **connection test** that measures your link and applies matching settings
- **automatic bitrate** when the Wi-Fi weakens, and the delay shown live

<details>
<summary>Recommended bitrates and game mode shortcuts</summary>
<br>

| Setting | Recommended bitrate | Measured link, at least |
|---|:---:|:---:|
| 720p, 30 fps | 2 to 8 Mb/s | 5 Mb/s |
| 720p, 60 fps | 8 to 12 Mb/s | 16 Mb/s |
| 900p, 60 fps | 14 Mb/s | 28 Mb/s |
| 1080p, 60 fps | 20 to 30 Mb/s | 40 Mb/s |

**Esc goes to the game**, in a window as well as in fullscreen. Pressed twice, it releases the mouse and leaves fullscreen; a click in the picture resumes. In fullscreen, holding it works too.

`Ctrl+Alt+Shift+Q` to leave, `+M` to switch between cursor and aiming, `+S` for the delay readout. Chrome or Edge recommended. Available when the Thor is in Game Mode, not in Desktop Mode.
</details>

### 💻 The whole console, from afar

**Both screens, sound, your keyboard, your mouse, your text and your files**, from a PC on the same network. This is the IPKVM.

<p align="center"><img src="docs/images/en/ipkvm.png" width="480" alt="The address and code shown on the Thor"></p>

1. On the Thor: **Quick → IPKVM → Start remote control**. The first time, a small capture module is downloaded (internet needed).
2. On the PC, open the address shown. The browser reports an unknown certificate, made by your Thor: accept it.
3. Type the 6-digit code.

> **Security.** Off by default. Local network only, encrypted connection, a new code at each start, one person at a time. It blocks after 5 wrong codes, stops after 20, or after 5 minutes with nobody connected. Whoever gets in controls the whole console: do not turn it on over public Wi-Fi, and do not forward the port on your router.

<details>
<summary>Everything you can do from the page</summary>
<br>

| You want to | How |
|---|---|
| Click on the top, touch the bottom | straight on the views |
| See a single screen, change their size | **Top / Both / Bottom**, and the bar between the two |
| Hear the sound | the **Sound** button |
| Send text | paste it, then **Type on the Thor** |
| Send files | drop them on the page; they arrive in the folder shown, `Downloads/OmniThor` at first |
| Get a file from the Thor | **Share → Files**: choose a folder (downloads, Steam screenshots, SD card…) and click the file. A folder's arrow downloads all of it, as a zip |
| Take a photo or film the console | the **Capture** button; the file arrives on the PC |

In Desktop Mode, KDE asks on the Thor for permission to share the screen: **pick both screens**.
</details>

### 💾 Your saves, kept safe

**Copy a game's saves, keep them on your PC, and go back whenever you like.** Before each restore, the current state is copied aside.

<p align="center"><img src="docs/images/en/web-saves.jpg" width="820" alt="The browser page, Saves tab: the copies of a game's saves"></p>

- **your game saves**: on the browser page, **Share → Saves**
- **between two Thors**: **Settings → Sharing**, **Receive** on one, **Send** on the other, and a 6-digit code
- **Save all my settings** puts them in a single file, to restore later

<details>
<summary>Which games, and what can be sent?</summary>
<br>

- Windows games that save in Documents, Saved Games or AppData are covered, and Steam's cloud folder too. A game that saves next to its program is not.
- If a game uses Steam's cloud, Steam may ask which version to use when it starts: take the local one.
- Between two Thors, your settings, a screenshot, a file or your clipboard go straight over the Wi-Fi.

<p align="center"><img src="docs/images/en/share.png" width="480" alt="Settings, Sharing: save your settings, receive from another Thor or send to it"></p>
</details>

---

<div align="center">

### For real

<img src="docs/images/photo-rainbow.jpg" width="396" alt="OmniThor on an AYN Thor Max, rainbow sticks">&nbsp; <img src="docs/images/photo-violet.jpg" width="396" alt="OmniThor on an AYN Thor Max, purple sticks">

<sub>An AYN Thor Max, photographed before 1.7.0. Interface pictures are drawn by the program, with sample values and games.</sub>

</div>

---

## Install

**No technical knowledge needed.** Pick **one** of the two methods, the result is the same:

| | You need | Time |
|---|---|---|
| **[Method 1: directly on the Thor](#method-1-directly-on-the-thor)** | just the Thor | 5 minutes |
| **[Method 2: from a computer](#method-2-from-a-computer)** | a PC, Mac or Linux machine on the same Wi-Fi | 5 minutes, one line to paste |

**Before you start**: your Thor already runs Armada OS, it is connected to Wi-Fi, and you have started it at least once in Game Mode (the Steam interface).

### Method 1: directly on the Thor

1. Open Steam's **Quick Access Menu**: the Thor's **Back** button.
2. Go down the column of icons to **Decky** (a power plug).
3. Tap the **gear icon** at the top, then **General**. Scroll to **Developer mode** and turn it on.
4. A new **Developer** tab appears on the left: open it.
5. Under **Install Plugin from URL**, tap the field and type this address, **all in lower case**:

```text
https://github.com/bakapute/omnithor/raw/decky/omnithor.zip
```

6. Tap **Install**, then confirm. Decky warns that the plugin has no hash: that is normal.
7. When **OmniThor** shows up in Decky's list, **restart the Thor**.

Done: go to **[First start](#first-start)**.

<details>
<summary>Too long to type? Use a file</summary>

1. Steam menu → **Power** → **Switch to Desktop**.
2. Open **Firefox** and download [OmniThor.zip](https://github.com/BakaPute/OmniThor/raw/decky/OmniThor.zip) from this page.
3. Go back with the **Return to Gaming Mode** icon on the desktop.
4. In Decky's **Developer** tab, choose **Install Plugin from ZIP File** → **Browse** → **Downloads** → `OmniThor.zip`.
5. Restart the Thor.
</details>

### Method 2: from a computer

You will connect to the Thor from your computer (this is called **SSH**), then paste a single line.

#### Step 1: allow the connection, on the Thor

1. Open the **Quick Access Menu** (**Back** button) → **Decky** → **Armada Control**.
2. Go to the **Settings** tab.
3. Turn on **Enable SSH**.

#### Step 2: find the Thor's IP address

1. Steam menu → **Settings** → **Internet**.
2. Tap **the Wi-Fi network you are connected to**.
3. Scroll **to the very bottom** and note the **IP address**. It looks like `192.168.1.42`.

#### Step 3: open a terminal, on the computer

The computer must be on **the same network** as the Thor.

<details open>
<summary><b>Windows 10 or 11</b></summary>

1. Press the **Windows** key, type `powershell`, then **Enter**. A blue or black window opens.
2. To paste text into it: **right-click** in the window.

If Windows later says that `ssh` is not recognized: **Settings → System → Optional features → Add a feature → OpenSSH Client**, then open PowerShell again. (On Windows 10 it is under **Settings → Apps**.)
</details>

<details>
<summary><b>Mac</b></summary>

1. Press **Cmd + Space**, type `Terminal`, then **Enter**.
2. To paste: **Cmd + V**.
</details>

<details>
<summary><b>Linux</b></summary>

1. **Ctrl + Alt + T**, or look for “Terminal” in your applications.
2. To paste: **Ctrl + Shift + V**.
</details>

#### Step 4: paste the line

Replace `192.168.1.42` with **your Thor's address** (step 2), paste the line and press **Enter**:

```bash
ssh -t armada@192.168.1.42 "curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash"
```

#### Step 5: answer the questions

| What you see | What you type, then Enter |
|---|---|
| `Are you sure you want to continue connecting (yes/no)?` | `yes` (only the first time) |
| `armada@192.168.1.42's password:` | `armada` |
| `[sudo] password for armada:` | `armada` |
| `Restart now? [o/N]` | `y` |

`armada` is the original password: if you changed it, type yours. **Nothing shows while you type a password**, not even stars: that is normal.

#### Step 6: close the door again

Every Armada starts with the same password: as long as SSH is on, anyone on your network can log in to your Thor. When you are done, **turn Enable SSH off** in Armada Control. To keep it on, choose your own password:

```bash
ssh -t armada@192.168.1.42 passwd
```

### First start

- **Is the bottom screen black? Touch it**, and it lights up on the dashboard. It always starts dark, on purpose.
- OmniThor is also in **Decky**, with the update button.
- The language follows Steam's; you can change it in **Settings**.
- The first time you turn on **remote control**, the Thor downloads a small module. This can take a few minutes, only once.

### Stuck?

| What you see | What to do |
|---|---|
| `Connection refused` | SSH is not on: do step 1 again |
| `Connection timed out` or `No route to host` | wrong IP address, the Thor is asleep, or the computer is on another network (guest Wi-Fi, VPN, phone hotspot) |
| `Permission denied` | wrong password: it is `armada` unless you changed it |
| `REMOTE HOST IDENTIFICATION HAS CHANGED` | the Thor was reinstalled since your last connection: type `ssh-keygen -R 192.168.1.42` (with its address), then try again |
| `ssh` is not recognized | install Windows' **OpenSSH Client** (step 3) |
| “Decky was not found” | start the Thor once in Game Mode, then try again |
| Decky installs nothing | the address is mistyped: it starts with `https://` and has no space and no capital letter |
| The bottom screen shows a desktop or a phone interface | that is Armada's own bottom screen: **Decky → Armada Control → Settings**, turn off **Bottom Screen**, then restart |
| The bottom brightness follows the top one | that is Armada's sync: **Quick → Shortcuts → Sync** turns it off. It also turns off as soon as you set the bottom one |
| None of these | [open an issue](https://github.com/BakaPute/OmniThor/issues) with a photo of the screen |

<details>
<summary>Install from the Thor's own terminal</summary>

In Desktop Mode, open **Konsole**, paste this line and follow the instructions:

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash
```
</details>

<details>
<summary>What the installation changes on the console</summary>

| Item | Place |
|---|---|
| Decky plugin | `~/homebrew/plugins/omnithor/` |
| Program | `~/.local/share/omnithor/` |
| Settings | `~/.config/omnithor/` |
| Service | `~/.config/systemd/user/omnithor.service` (and `.d/reveil.conf`) |
| Keyboard layout | `~/.config/environment.d/90-clavier-fr.conf` (it follows your language) |
| Desktop Mode | `~/.config/autostart/omnithor-bureau.desktop` |
| Bottom brightness | `/etc/armada/bottom-screen-brightness` and `…-sync`, handed to the `armada` user |

Armada's own `armada-bottom-screen` service is turned off as long as OmniThor is active.
</details>

## Update

From the console, **without any command line**: quick menu → Decky → OmniThor → **Check for updates**, then **Update**, and restart. The plugin runs with administrator rights and installs whatever is on this repository's `main` branch.

Or simply install again, with the method you like: your settings are kept.

- **Coming from 1.1.0 or earlier?** Updating from Decky is enough. On its first start, OmniThor moves everything under its own name (folders, service, settings, LSFG engine) and Decky restarts once more: your settings follow.
- **After an Armada OS update**, there is normally nothing to do. If the bottom screen no longer answers, run the line again.
- **Do not install Ratatoskr at the same time**: both would fight over the bottom screen.

## Uninstall

**From Decky**: gear icon → **Plugins** → **⋯** next to OmniThor → **Uninstall**. Armada's own bottom screen comes back after half a minute, and your settings are kept.

**In a terminal**:

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/uninstall.sh | bash
```

Then restart. Armada's own bottom screen is turned on again. Your settings are kept, and so are the copies of your game saves (`~/.local/share/omnithor-saves`); to erase the settings too:

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/uninstall.sh | bash -s -- --tout
```

## Troubleshooting

| What you see | What to try |
|---|---|
| Bottom screen black | touch it; otherwise restart |
| The remote-control page does not open | same Wi-Fi as the Thor, full address with `https://`, and accept the browser's warning (**Advanced → Continue**): the Thor makes its own certificate |
| The page says “Open elsewhere” | OmniThor is open in another window: open the page's **Settings** menu (top right) → **Reconnect** to take it back |
| No picture from afar | wait a few seconds, the Thor restarts its video by itself; otherwise turn the IPKVM off and on again on the bottom screen |
| Wrong key layout | **Settings → Keyboard**, then restart |
| Nothing in Desktop Mode | go back to Game Mode, then return to the desktop |
| Anything else | Decky → OmniThor → **Run diagnostics**; log in `/tmp/omnithor-debug.log` |

An installation problem? See **[Stuck?](#stuck)**

## Where it comes from

OmniThor is a project of its own, built from **[Ratatoskr](https://github.com/venatrix-ritz/Ratatoskr)**, the keyboard and trackpad created by **Ven ([venatrix-ritz](https://github.com/venatrix-ritz))**. Touch reading, the virtual keyboard and mouse and the base of the Decky plugin come from Ven's work. Thank you!

Since then, the project has gone its own way: dashboard, new interface, keyboards and languages, profiles and fan, frame generation, charge limit, lights, remote control, updates from Decky. These additions were written with Claude (Anthropic).

Tried on two AYN Thor consoles running Armada OS, one of them a Thor Max. The Thor Lite is taken into account, but nobody has tried it yet. The charge limit, the languages other than French and the new browser game mode have had little or no testing on a real console, and the translations have not been proofread by native speakers. Not affiliated with AYN or Armada. See also [CREDITS.md](CREDITS.md); the [original documentation](docs/) describes the inner workings.

## Licence

MIT, like the original project: see [LICENSE](LICENSE).

The charge limit uses the [Gleipnir](https://github.com/venatrix-ritz/Gleipnir) script by Ven (venatrix-ritz), itself adapted from MgeeeeK's work. It is in `gleipnir/`, modified so that the limit can be set, under GPL-2.0-or-later (`LICENSES/GPL-2.0.txt`).
