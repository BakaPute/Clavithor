<div align="center">

# OmniThor

**The Swiss army knife for the AYN Thor's second screen.**

Keyboard, dashboard, game settings, stick lights and remote control.<br>
For Armada OS, in both Game Mode and Desktop Mode. *Formerly Clavithor.*

[Français](README.md) · [Install](#install) · [Update](#update) · [Uninstall](#uninstall) · [Credits](#credits)

<img src="docs/images/en/banner.png" width="900" alt="Dashboard, keyboard and Game page">

</div>

## What it does

| | |
|---|---|
| 📊 **[Dashboard](#dashboard-and-quick-access)** | CPU, GPU, frame rate, memory, battery, temperatures |
| ⌨️ **[Keyboard and trackpad](#keyboard-and-trackpad)** | AZERTY, QWERTY, QWERTZ, gestures, pen mode |
| 🎮 **[Profiles and fan](#profiles-and-fan)** | Armada's modes, your profiles, your curves, session report |
| 🖼️ **[Frame generation](#frame-generation-lsfg)** | Lossless Scaling, set game by game |
| 🔋 **[Charge limit](#charge-limit)** | stop charging anywhere from 60 to 100 % |
| 💡 **[Stick lights](#stick-lights)** | sixteen effects, stick by stick |
| 🎨 **[Personalisation](#settings-and-appearance)** | colours, themes, shortcuts, language |
| 🖥️ **[Remote control](#remote-control-ipkvm)** | both screens and the sound in a PC's browser |

*The screenshots are rendered by the program, with sample values.*

## Dashboard and quick access

The **dashboard** shows up on the first touch after a boot: load of each core, GPU clock, frame rate, memory, storage, remaining battery time, temperatures, fan and network address. At the top of every page, an arrow tells whether the battery charges or drains.

**Quick access** gathers Steam menus, screenshot, copy and paste, media, volume and both brightness levels.

| Dashboard | Quick access |
|:---:|:---:|
| <img src="docs/images/en/dashboard.png" width="400" alt="Dashboard"> | <img src="docs/images/en/quick.png" width="400" alt="Quick access"> |

## Keyboard and trackpad

- **Full keyboard**: AZERTY (French), QWERTY (US, Spanish, Italian) or QWERTZ (German).
- **Trackpad** like a laptop's: tap to click, two fingers to right-click and scroll, tap then drag to move a window or scroll Steam's lists.
- **Split**: both at once.
- Also: your choice of shortcuts above the trackpad, pen mode, and a PS touchpad with Chiaki.

| Keyboard | Trackpad | Split |
|:---:|:---:|:---:|
| <img src="docs/images/en/keyboard.png" width="270" alt="Keyboard"> | <img src="docs/images/en/trackpad.png" width="270" alt="Trackpad"> | <img src="docs/images/en/split.png" width="270" alt="Trackpad and keyboard"> |

## Profiles and fan

- **Armada's modes** (Eco, Balanced, Performance) in one touch.
- **Your profiles**: CPU limit, GPU ceiling, fan.
- **Your fan curves**, drawn with a finger and independent from the power mode. No limits: a warning shows below the recommended speeds.
- **Last session report**: length, average and low FPS, peak temperatures, battery and power.
- **Alerts** for low battery and overheating.

| Profiles | Fan curve |
|:---:|:---:|
| <img src="docs/images/en/game.png" width="400" alt="Profiles"> | <img src="docs/images/en/fan.png" width="400" alt="Fan curve"> |

## Frame generation (LSFG)

<img src="docs/images/en/lsfg.png" width="400" align="right" alt="LSFG profiles">

Frame generation from [Lossless Scaling](https://store.steampowered.com/app/993090/), which you need to own on Steam. The Decky LSFG-VK plugin is not needed.

1. In Steam: Lossless Scaling → Properties → Game Versions & Betas → **lsfg-vk**.
2. On the bottom screen: **Game** → **LSFG** → **Install the engine**.
3. Pick a game → **Enable for this game**, then start it.

Each game has its own settings: ×2, ×3, ×4, flow scale, performance mode, LSFG 3.1 or 4.

**While playing**, the multiplier changes live. Turning generation back on once it is off waits for the next start (the game would freeze otherwise), and so do the model and performance mode. LSFG 4 has no performance mode.

No launch options to type: Armada runs OmniThor's relay before each game. HDR and the gamescope WSI layer are turned off for those games.

The engine is [lsfg-vk](https://lsfg-vk.dev/) 2.1.0 by PancakeTAS (CC BY-NC-ND 4.0). It is not in this repository: it is downloaded from [virtudude's ARM64 build](https://github.com/virtudude/decky-lsfg-vk/releases/tag/lsfg-vk-2.1.0-aarch64) and checked against its hash.

Coming from Decky LSFG-VK? Install the engine in OmniThor first (your profiles are taken over), then remove that plugin.

<br clear="right">

## Charge limit

<img src="docs/images/en/charge.png" width="400" align="right" alt="Charge limit">

To go easy on the battery, charging can stop anywhere from **60 to 100 %**, with or without charging during sleep.

1. **Game** → **Battery** → **Install the limit**.
2. Plug in the charger, battery between 10 and 90 %, then **Run the test (5 min)**.

Nothing is limited until the test has passed on your console. Run it again after an Armada update.

<br clear="right">

## Stick lights

In **Settings → Lights**, hand the lights to OmniThor, then set both sticks together or each on its own: effect, colours, brightness, speed and direction.

| Family | Effects |
|---|---|
| Colours | steady, zone by zone (4 zones per stick), two colours, gradient |
| Animated | breathing, crossfade, spinning, rainbow, colour cycle, heartbeat, blinking, sparkles, flame |
| Following the console | temperature, battery, battery gauge (with your own thresholds) |

Until you hand them to OmniThor, Armada's setting stays.

| Setting an effect | Effect list |
|:---:|:---:|
| <img src="docs/images/en/lights.png" width="400" alt="Stick lights"> | <img src="docs/images/en/lights-effects.png" width="400" alt="Effect list"> |

## Settings and appearance

Categories on the left, a list you scroll with a finger on the right.

- **Appearance**: accent colour, menu colour, corners, shortcut buttons.
- **Language**: English, French, Spanish, German and Italian. It follows Steam's, and the keyboard follows the language; both can also be picked by hand (restart after changing the keyboard).
- **Screen saving**: off at boot, then after 30 s without a touch (10 s once hidden), and back on touch. The delays can be changed.

| Pointer | Appearance |
|:---:|:---:|
| <img src="docs/images/en/settings.png" width="400" alt="Pointer settings"> | <img src="docs/images/en/look.png" width="400" alt="Appearance"> |

## Remote control (IPKVM)

<div align="center">
<img src="docs/images/en/web.png" width="820" alt="The Thor in a PC's browser (sample pictures)">
</div>

1. On the bottom screen: **Quick → IPKVM → Start remote control**. The first time, a small capture module is downloaded (internet needed).
2. On a PC on the same network, open the address shown (`https://…:8443`). The certificate warning is expected: the Thor made that certificate.
3. Type the 6-digit code shown on the Thor.

From the page you control both screens with mouse and keyboard, hear the sound, resize the views, send text and files, and take screenshots or videos. Files sent to the console arrive in `Downloads/OmniThor`. In Desktop Mode, KDE asks on the Thor to share the screen: **pick both screens**.

**Security.** Off by default. Local network only, encrypted, a new code at each start, one person at a time. It blocks after 5 wrong codes, stops after 20, or after 5 minutes with nobody connected. Whoever gets in controls the whole console, so do not use it on public Wi-Fi and do not forward the port on your router.

## Install

You need an AYN Thor running Armada OS, Decky Loader and an internet connection. In a terminal on the Thor (Konsole in Desktop Mode, or SSH):

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/install.sh | bash
```

Type your password when asked, then restart the console. The installer's messages are in French.

## Update

From the console: Steam quick menu → Decky → OmniThor → **Check for updates**, then **Update**, and restart. Or run the install line again. Your settings are kept, including when coming from Clavithor.

The plugin runs with administrator rights and installs whatever is on this repository's `main` branch.

## Uninstall

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/OmniThor/main/uninstall.sh | bash
```

Add `-s -- --tout` after `bash` to erase your settings too.

## Credits

OmniThor is a project of its own, built from [Ratatoskr](https://github.com/venatrix-ritz/Ratatoskr), the keyboard and trackpad by Ven ([venatrix-ritz](https://github.com/venatrix-ritz)): touch reading, the virtual keyboard and mouse and the base of the Decky plugin are Ven's work. It has since gone its own way, and those additions were written with Claude (Anthropic).

The charge limit is Ven's [Gleipnir](https://github.com/venatrix-ritz/Gleipnir), adapted from MgeeeeK's work, included in `gleipnir/` under GPL-2.0-or-later and modified so the limit is adjustable. Everything else is MIT, see [LICENSE](LICENSE). See also [CREDITS.md](CREDITS.md).

Tried on an AYN Thor Max running Armada OS. The charge limit and the languages other than French have had little or no testing on a real console, and the translations have not been proofread by native speakers. Not affiliated with AYN or Armada.
