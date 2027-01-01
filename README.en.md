<div align="center">

<img src="docs/images/en/banner.jpg" width="100%" alt="OmniThor: everything your AYN Thor can do, on its second screen">

### One plugin. Your second screen becomes the console's control room.

Keyboard, dashboard, frame generation, fan, battery, lights, and your Thor playable from a PC.<br>
For Armada OS, in both Game Mode and Desktop Mode. Free and open source.

**[⚡ Install, step by step](#install)** · [Update](#update) · [🇫🇷 Français](README.md)

</div>

**Already know Decky?** Developer mode → **Install Plugin from URL**:

```text
https://github.com/bakapute/omnithor/raw/decky/omnithor.zip
```

---

## 💡 Sticks with your own style

**Sixteen effects, four zones per stick, and each stick does its own thing.** Rainbow on the left, battery level on the right? Two taps.

<table>
<tr><td align="center"><img src="docs/images/fx/rainbow.gif" width="200" alt="Rainbow"><br><b>Rainbow</b></td><td align="center"><img src="docs/images/fx/rotate.gif" width="200" alt="Spinning"><br><b>Spinning</b></td><td align="center"><img src="docs/images/fx/fire.gif" width="200" alt="Flame"><br><b>Flame</b></td><td align="center"><img src="docs/images/fx/blink.gif" width="200" alt="Blinking"><br><b>Blinking</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/gradient.gif" width="200" alt="Gradient"><br><b>Gradient</b></td><td align="center"><img src="docs/images/fx/duo.gif" width="200" alt="Two colours"><br><b>Two colours</b></td><td align="center"><img src="docs/images/fx/zones.gif" width="200" alt="Zone by zone"><br><b>Zone by zone</b></td><td align="center"><img src="docs/images/fx/sparkle.gif" width="200" alt="Sparkles"><br><b>Sparkles</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/breathe.gif" width="200" alt="Breathing"><br><b>Breathing</b></td><td align="center"><img src="docs/images/fx/heartbeat.gif" width="200" alt="Heartbeat"><br><b>Heartbeat</b></td><td align="center"><img src="docs/images/fx/fade.gif" width="200" alt="Crossfade"><br><b>Crossfade</b></td><td align="center"><img src="docs/images/fx/spectrum.gif" width="200" alt="Colour cycle"><br><b>Colour cycle</b></td></tr>
<tr><td align="center"><img src="docs/images/fx/temperature.gif" width="200" alt="By temperature"><br><b>By temperature</b></td><td align="center"><img src="docs/images/fx/battery.gif" width="200" alt="By battery"><br><b>By battery</b></td><td align="center"><img src="docs/images/fx/gauge.gif" width="200" alt="Battery gauge"><br><b>Battery gauge</b></td><td align="center"><img src="docs/images/fx/static.gif" width="200" alt="Steady"><br><b>Steady</b></td></tr>
</table>

<sub>Animations computed by the code that drives the LEDs, applied to a photo of the sticks.</sub>

<img src="docs/images/en/anim-lights.gif" width="430" align="right" alt="Setting the lights">

**All set with a finger**
- one or two colours, or one per zone
- brightness, speed, direction
- your own temperature and battery thresholds
- both sticks together, or each on its own

In **Settings → Lights**, hand the lights to OmniThor. Changed your mind? Armada takes them back, with your old setting.

<br clear="both">

## 📊 Everything at a glance

<img src="docs/images/en/anim-dashboard.gif" width="430" align="right" alt="Live dashboard">

**What your console is doing, with nothing drawn over the game.**

- frame rate and load of each core
- GPU, memory, storage
- temperatures, fan speed and power
- remaining battery time, and an arrow telling whether it charges or drains

It is the first page when the screen wakes up. You can pick another one.

<br clear="both">

## 🚀 More frames per second

<img src="docs/images/en/anim-lsfg.gif" width="430" align="right" alt="Changing LSFG live">

**Frame generation from [Lossless Scaling](https://store.steampowered.com/app/993090/), built in.** ×2, ×3 or ×4, set game by game, and changed **while playing**.

No other plugin to install, no launch options to type.

1. You need to own Lossless Scaling on Steam: Properties → Game Versions & Betas → **lsfg-vk**.
2. On the bottom screen: **Game → LSFG → Install the engine**.
3. Pick a game → **Enable for this game**, then start it.

<br clear="both">

**Your game list, your way**, with the pictures from your Steam library: a list, a carousel, or a grid of 2 or 3 rows. Everything slides under your finger. Choose it in **Settings → Appearance → Game list (LSFG)**.

<div align="center"><img src="docs/images/games.jpg" width="860" alt="The game list as a list, a carousel and a grid, on a real Thor (interface in French)"></div>

<details>
<summary>Good to know about LSFG</summary>

- Turning generation back on once it is off waits for the next start (the game would freeze otherwise), and so do the model and performance mode. LSFG 4 has no performance mode.
- HDR and the gamescope WSI layer are turned off for those games.
- The engine is [lsfg-vk](https://lsfg-vk.dev/) 2.1.0 by PancakeTAS (CC BY-NC-ND 4.0). It is not in this repository: it is downloaded from [virtudude's ARM64 build](https://github.com/virtudude/decky-lsfg-vk/releases/tag/lsfg-vk-2.1.0-aarch64) and checked against its hash.
- Coming from Decky LSFG-VK? Install the engine in OmniThor first (your profiles are taken over), then remove that plugin.
</details>

## 🗺️ The minimap on the bottom screen

<div align="center"><img src="docs/images/map.jpg" width="860" alt="On a real Thor (interface in French). Left, choosing the area on the game's picture; right, the minimap in large"></div>

**OmniThor copies a piece of the top screen live**: the minimap, the inventory, your health, anything. Nothing to change in the game.

1. Start your game, then **Quick → Map → Choose the area**.
2. Pick a corner: the picture zooms in on it. Move the frame or pull its corners, **pinch to zoom** up to 8 times, and finish with the arrows, to the pixel. **Round map** cuts out a circle. **OK**.
3. **Fullscreen** gives it the whole bottom screen; a tap leaves it.

The area is remembered for each game. The capture only runs while the page is shown, in Game Mode.

## 🎛️ Your buttons and settings, game by game

<div align="center"><img src="docs/images/en/pads.png" width="860" alt="Buttons placed on a grid, and the choice of their keys"></div>

**Quick → Keys → Edit**, then tap where you want a tile. You choose **the type** first, and only then its keys:

- **Keyboard, numpad, mouse**
- **Controller**: buttons, D-pad, triggers, sticks. The Thor's own controller answers, so the game sees no second player
- **Touch**: a mini trackpad, a point or an area of the top screen
- **Map**: the minimap already cut out in **Quick → Map**; if there is none yet, you cut it out and it is kept in both places
- **Top screen**: any other part of the game, live, and touchable if you like
- **Stats** 🆕: up to twelve readings of the console in one tile (temperatures, FPS, battery, fan, time…), as large as the tile allows
- **Macro**: record your sequence **on screen** or **with the Thor's real buttons** (the game does not get them meanwhile, unless you ask), then adjust each step and each delay. Once, while held, or in a loop
- **Other**: Steam menu, quick menu, sound, OmniThor pages

Everything combines: `Ctrl + A`, or left stick up + X. On the page, **drag a tile to move it, pull its corner to resize it**, rename or duplicate it. **Each game has its own tiles**; **Edit → Copy from a game** takes those of another. During a game the page stays lit.

<div align="center"><img src="docs/images/stats-tiles.png" width="600" alt="On a real Thor set to French: Stats tiles of every size, with temperatures, fan, FPS, battery and time"></div>

<div align="center"><img src="docs/images/en/pads-back.png" width="860" alt="Choosing a background, and tiles placed on an inventory picture"></div>

**A background behind your tiles**: open the game's inventory, **Background and look → Capture the top screen**, and place your tiles on it. A Steam screenshot or a picture sent from the web page works too.

<img src="docs/images/en/history.png" width="430" align="right" alt="Play time, FPS, temperatures and battery per game">

**Own settings for each game**: during a session, **Game → Profiles → Own settings for this game**. Power mode, fan, lights and the page shown are kept for it, applied when it starts, and your usual settings come back when you close it.

**Your play history** (**Game → Sessions**): play time, FPS, temperatures and battery per hour, game by game.

<br clear="both">

## 🌀 Silent or full power

<img src="docs/images/en/anim-fan.gif" width="430" align="right" alt="Fan curve drawn with a finger">

**Draw your fan curve with a finger.** It is yours, with no limits: a warning shows if you go below the recommended speeds.

- several curves, independent from the power mode
- your profiles: CPU, GPU, fan
- Armada's modes (Eco, Balanced, Performance) in one touch

<br clear="both">

<img src="docs/images/en/game.png" width="430" align="right" alt="Profiles and session report">

**And after the game, the report**: length, average and low FPS, peak temperatures, battery used, power.

**Alerts** warn you when the battery is low or the console runs hot.

<br clear="both">

## 🎮 Your Thor in a browser

<div align="center"><img src="docs/images/en/web-game.jpg" width="860" alt="Game mode in the browser (sample picture)"></div>

**Open an address on your PC, type a code, and the console is there**: both screens, sound, your keyboard, your mouse. Nothing to install on the PC.

### Game mode: play with keyboard and mouse 🆕

The **Play** button switches the page to a link tuned for the shortest delay, windowed or fullscreen:

- **up to 1080p and 120 frames per second**, with the Thor's hardware encoder
- **cursor always visible**, and aiming turns on by itself when the game hides its own: raw mouse, without the PC's acceleration
- a **connection test** that measures your link and applies matching settings
- **automatic bitrate** when the Wi-Fi weakens, and the delay shown live

| Setting | Recommended bitrate | Measured link, at least |
|---|:---:|:---:|
| 720p, 30 fps | 2 to 8 Mb/s | 5 Mb/s |
| 720p, 60 fps | 8 to 12 Mb/s | 16 Mb/s |
| 900p, 60 fps | 14 Mb/s | 28 Mb/s |
| 1080p, 60 fps | 20 to 30 Mb/s | 40 Mb/s |

**Esc goes to the game**, in a window as well as in fullscreen. Pressed twice, it releases the mouse and leaves fullscreen; a click in the picture resumes. In fullscreen, holding it works too.

`Ctrl+Alt+Shift+Q` to leave, `+M` to switch between cursor and aiming, `+S` for the delay readout. Chrome or Edge recommended. Available when the Thor is in Game Mode, not in Desktop Mode.

### Remote control (IPKVM)

<img src="docs/images/en/ipkvm.png" width="300" align="right" alt="Address and code on the Thor">

1. On the Thor: **Quick → IPKVM → Start remote control**. The first time, a small capture module is downloaded (internet needed).
2. On a PC on the same network, open the address shown. The certificate warning is expected: the Thor made that certificate.
3. Type the 6-digit code.

<br clear="both">

From the page you control both screens, hear the sound, resize the views, send text and files, and take screenshots or videos. Files sent to the console arrive in the folder shown, `Downloads/OmniThor` at first; click a file of the Thor to download it, or a folder's arrow to get it as a zip. In Desktop Mode, KDE asks on the Thor to share the screen: **pick both screens**.

> **Security.** Off by default. Local network only, encrypted, a new code at each start, one person at a time. It blocks after 5 wrong codes, stops after 20, or after 5 minutes with nobody connected. Whoever gets in controls the whole console, so do not use it on public Wi-Fi and do not forward the port on your router.

### Your game saves 🆕

On the page, **Share → Saves**: copy a game's saves, keep them on your PC, and **go back** whenever you like. The current state is copied aside before each restore. Windows games that save in Documents, Saved Games or AppData are covered, and Steam's cloud folder too; a game that saves next to its program is not.

### Between two Thors 🆕

**Settings → Sharing**: **Receive** on one, **Send** on the other, a 6-digit code, and your settings, a screenshot, a file or your clipboard go straight over the Wi-Fi. In the same place, **Save all my settings** puts them in a single file to restore later.

## 👆 A real keyboard under your thumbs

<img src="docs/images/en/anim-keyboard.gif" width="430" align="right" alt="Typing on the keyboard">

**QWERTY, AZERTY or QWERTZ, with AltGr, accents and arrows**, in every game and on the desktop.

- **trackpad** like a laptop's: tap, two-finger right click, scroll, drag
- **split**: keyboard and trackpad together
- pen mode, PS touchpad with Chiaki, vibration

<br clear="both">

| Trackpad | Split | Shortcuts, volume, brightness |
|:---:|:---:|:---:|
| <img src="docs/images/en/trackpad.png" width="270" alt="Trackpad"> | <img src="docs/images/en/split.png" width="270" alt="Trackpad and keyboard"> | <img src="docs/images/en/quick.png" width="270" alt="Quick access"> |

## 🎨 Your colours

<img src="docs/images/en/anim-look.gif" width="430" align="right" alt="Changing the theme live">

**Ten colours, seven themes, square or very round corners.** And the shortcuts you want above the trackpad.

- five languages: English, French, Spanish, German and Italian, following Steam's
- screen off at boot and after 30 s without a touch, with a fade, back with a finger (delays can be changed)
- **keep on** 🆕: the sun at the top of every page stops the bottom screen from turning off by itself. Left alone, the page dims to spare the panel
- **always-on display** 🆕 (**Settings → Screen**): time, battery, temperatures, FPS, current game… in grey on black while the screen is off. Off at first
- brightness of both screens, the same as in Steam and Armada Control 🆕

<br clear="both">

<div align="center"><img src="docs/images/always-on.png" width="600" alt="On a real Thor set to French: the always-on display, with the time, date and battery in grey on black"></div>

<br clear="both">

## 🔋 A battery that lasts

<img src="docs/images/en/charge.png" width="430" align="right" alt="Charge limit">

**Stop charging wherever you like, from 60 to 100 %.** A battery that does not stay full wears more slowly.

1. **Game → Battery → Install the limit**
2. Charger plugged in, battery between 10 and 90 %: **Run the test (5 min)**

Nothing is limited until the test has passed on your console. Run it again after an Armada update.

<br clear="both">

<div align="center">
<img src="docs/images/photo-rainbow.jpg" width="47%" alt="OmniThor on an AYN Thor Max, rainbow sticks"> <img src="docs/images/photo-violet.jpg" width="50%" alt="OmniThor on an AYN Thor Max, purple sticks">

<sub>For real, on an AYN Thor Max. Interface pictures are rendered by the program, with sample values.</sub>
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
| The remote-control page does not open | same Wi-Fi as the Thor, full address with `https://`, and accept the browser's warning (**Advanced → Continue**): the Thor makes its own certificate |
| None of these | [open an issue](https://github.com/BakaPute/OmniThor/issues) with a photo of the screen |

<details>
<summary>Install from the Thor's own terminal</summary>

In Desktop Mode, open **Konsole**, paste this line and follow the instructions:

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash
```
</details>

## Update

From the console: Steam quick menu → Decky → OmniThor → **Check for updates**, then **Update**, and restart. Or run the install line again. Your settings are kept, including when coming from 1.1.0 or earlier: on its first start OmniThor moves its old files under its own name, and Decky restarts once more.

The plugin runs with administrator rights and installs whatever is on this repository's `main` branch.

## Uninstall

**From Decky**: gear icon → **Plugins** → **⋯** next to OmniThor → **Uninstall**. Armada's own bottom screen comes back after half a minute, and your settings are kept.

**In a terminal**:

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/uninstall.sh | bash
```

Add `-s -- --tout` after `bash` to erase your settings too.

## Credits

OmniThor is a project of its own, built from [Ratatoskr](https://github.com/venatrix-ritz/Ratatoskr), the keyboard and trackpad by Ven ([venatrix-ritz](https://github.com/venatrix-ritz)): touch reading, the virtual keyboard and mouse and the base of the Decky plugin are Ven's work. It has since gone its own way, and those additions were written with Claude (Anthropic).

The charge limit is Ven's [Gleipnir](https://github.com/venatrix-ritz/Gleipnir), adapted from MgeeeeK's work, included in `gleipnir/` under GPL-2.0-or-later and modified so the limit is adjustable. Everything else is MIT, see [LICENSE](LICENSE). See also [CREDITS.md](CREDITS.md).

Tried on an AYN Thor Max running Armada OS. The charge limit, the languages other than French and the new browser game mode have had little or no testing on a real console, and the translations have not been proofread by native speakers. Not affiliated with AYN or Armada.
