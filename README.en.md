<div align="center">

<img src="docs/images/en/banner.jpg" width="100%" alt="OmniThor: everything your AYN Thor can do, on its second screen">

### One plugin. Your second screen becomes the console's control room.

Keyboard, dashboard, frame generation, fan, battery, lights, and your Thor playable from a PC.<br>
For Armada OS, in both Game Mode and Desktop Mode. Free and open source.

**[⚡ Install in one line](#install)** · [Update](#update) · [🇫🇷 Français](README.md)

</div>

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash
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
- temperatures and fan speed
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

<details>
<summary>Good to know about LSFG</summary>

- Turning generation back on once it is off waits for the next start (the game would freeze otherwise), and so do the model and performance mode. LSFG 4 has no performance mode.
- HDR and the gamescope WSI layer are turned off for those games.
- The engine is [lsfg-vk](https://lsfg-vk.dev/) 2.1.0 by PancakeTAS (CC BY-NC-ND 4.0). It is not in this repository: it is downloaded from [virtudude's ARM64 build](https://github.com/virtudude/decky-lsfg-vk/releases/tag/lsfg-vk-2.1.0-aarch64) and checked against its hash.
- Coming from Decky LSFG-VK? Install the engine in OmniThor first (your profiles are taken over), then remove that plugin.
</details>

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

`Ctrl+Alt+Shift+Q` to leave, `+M` to switch between cursor and aiming, `+S` for the delay readout. Chrome or Edge recommended. Available when the Thor is in Game Mode, not in Desktop Mode.

### Remote control (IPKVM)

<img src="docs/images/en/ipkvm.png" width="300" align="right" alt="Address and code on the Thor">

1. On the Thor: **Quick → IPKVM → Start remote control**. The first time, a small capture module is downloaded (internet needed).
2. On a PC on the same network, open the address shown. The certificate warning is expected: the Thor made that certificate.
3. Type the 6-digit code.

<br clear="both">

From the page you control both screens, hear the sound, resize the views, send text and files, and take screenshots or videos. Files sent to the console arrive in `Downloads/OmniThor`. In Desktop Mode, KDE asks on the Thor to share the screen: **pick both screens**.

> **Security.** Off by default. Local network only, encrypted, a new code at each start, one person at a time. It blocks after 5 wrong codes, stops after 20, or after 5 minutes with nobody connected. Whoever gets in controls the whole console, so do not use it on public Wi-Fi and do not forward the port on your router.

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
- screen off at boot and after 30 s without a touch, back with a finger (delays can be changed)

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

You need an AYN Thor running Armada OS, Decky Loader and an internet connection.

**From Decky, no terminal:**

1. Quick menu → **Decky** → gear icon → **General** → turn on **Developer mode**.
2. In the new **Developer** tab, under **Install Plugin from URL**, enter this address, then **Install**:

```text
https://github.com/BakaPute/OmniThor/releases/latest/download/OmniThor.zip
```

3. Confirm, wait for **OmniThor** to show up in Decky, then **restart the console**.

Too long to type? Download [OmniThor.zip](https://github.com/BakaPute/OmniThor/releases/latest/download/OmniThor.zip) with the Desktop Mode browser and use **Install Plugin from ZIP File** in the same place.

**Or in a terminal** on the Thor (Konsole in Desktop Mode, or SSH):

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash
```

Type your password when asked, then restart the console. The installer's messages are in French.

## Update

From the console: Steam quick menu → Decky → OmniThor → **Check for updates**, then **Update**, and restart. Or run the install line again. Your settings are kept, including when coming from Clavithor.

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
