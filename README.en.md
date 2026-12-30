<div align="center">

# Clavithor

**Turns the AYN Thor's second screen into a keyboard, a trackpad and a control centre.**

For Armada OS, in both Game Mode and Desktop Mode.

[Français](README.md) · [Install](#install) · [Update](#update) · [Uninstall](#uninstall) · [Credits](#credits)

<img src="docs/images/keyboard.png" width="720" alt="Keyboard on the bottom screen">

</div>

## Features

- **Keyboard** in AZERTY (French), QWERTY (US, Spanish, Italian) or QWERTZ (German).
- **Trackpad** like a laptop's, including drag-to-scroll in Steam.
- **Quick access**: Steam menus, screenshot, copy and paste, media, volume and both brightness levels.
- **Game pages**: Armada's power modes and your own profiles, fan curves you draw yourself (no limits, only a warning), Lossless Scaling frame generation per game, an optional charge limit from 60 to 100 %, and a report after each session.
- **Dashboard**: CPU, GPU, frame rate, memory, battery, storage and temperatures.
- **Remote control (IPKVM)**: both screens and the sound in your PC's browser, with keyboard, mouse, text and files.
- **Settings** in categories, as a list you scroll with a finger: pointer, keyboard, screen, appearance (accent and menu colours, corners, your own shortcuts) and lights.
- **Stick lights**: set for one stick or both, each with sixteen effects: steady, zone by zone, two colours, gradient, breathing, crossfade, spinning, rainbow, colour cycle, heartbeat, blinking, sparkles, flame, temperature, battery and gauge. Until you hand them to Clavithor, Armada's colour stays.
- **Languages**: English, French, Spanish, German and Italian. The language follows Steam's, and the keyboard follows the language; both can be changed in Settings. After changing the keyboard layout, restart the console.

The screenshots show the French interface with sample values.

| Profiles | Fan curve |
|:---:|:---:|
| <img src="docs/images/game.png" width="400" alt="Profiles"> | <img src="docs/images/fan.png" width="400" alt="Fan curve"> |
| **LSFG profiles** | **Dashboard** |
| <img src="docs/images/lsfg.png" width="400" alt="LSFG profiles"> | <img src="docs/images/dashboard.png" width="400" alt="Dashboard"> |

## Frame generation (LSFG)

You need [Lossless Scaling](https://store.steampowered.com/app/993090/) on Steam. The Decky LSFG-VK plugin is not needed.

1. In Steam: Lossless Scaling → Properties → Game Versions & Betas → **lsfg-vk**.
2. On the bottom screen: **Game** → **LSFG** → **Install the engine**.
3. Pick a game → **Enable for this game**, then start it. The multiplier can then be changed while playing, except for turning generation back on once it is off (the game would freeze, so it applies at the next start); the model (3.1 or 4) and light mode, if changed while the game runs, apply the next time it starts. LSFG 4 has no light mode.

No launch options to type: Armada runs Clavithor's relay before each game. While the game runs, the page says whether the engine is loaded and shows its log. HDR and the gamescope WSI layer are turned off for those games, as Decky LSFG-VK does.

The engine is [lsfg-vk](https://lsfg-vk.dev/) 2.1.0 by PancakeTAS (CC BY-NC-ND 4.0). It is not in this repository: it is downloaded from [virtudude's ARM64 build](https://github.com/virtudude/decky-lsfg-vk/releases/tag/lsfg-vk-2.1.0-aarch64) and checked against its hash.

Coming from Decky LSFG-VK: install the engine in Clavithor first (your profiles are taken over), then remove that plugin.

## Install

You need an AYN Thor running Armada OS, Decky Loader and an internet connection. In a terminal on the Thor (Konsole in Desktop Mode, or SSH):

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/Clavithor/main/install.sh | bash
```

Type your password when asked, then restart the console. The installer's messages are in French.

## Update

From the console: Steam quick menu → Decky → Clavithor → **Update**. Or run the install line again, then restart. Your settings are kept.

The plugin runs with administrator rights and installs whatever is on this repository's `main` branch.

## Uninstall

```bash
curl -fsSL https://raw.githubusercontent.com/BakaPute/Clavithor/main/uninstall.sh | bash
```

Add `-s -- --tout` after `bash` to erase your settings too.

## Remote control

1. On the bottom screen: **Quick → IPKVM → Start remote control**.
2. On a PC on the same network, open the address shown. The certificate warning is expected: the Thor made that certificate.
3. Type the 6-digit code.

It is off by default, limited to your local network, and stops after 5 minutes without anyone connected. Whoever gets in controls the whole console, so do not use it on public Wi-Fi and do not forward the port on your router.

## Credits

Clavithor is a project of its own, built from [Ratatoskr](https://github.com/venatrix-ritz/Ratatoskr), the keyboard and trackpad by Ven ([venatrix-ritz](https://github.com/venatrix-ritz)): touch reading, the virtual keyboard and mouse and the base of the Decky plugin are Ven's work. It has since gone its own way. The charge limit is Ven's [Gleipnir](https://github.com/venatrix-ritz/Gleipnir), adapted from MgeeeeK's work, included in `gleipnir/` under GPL-2.0-or-later and modified so the limit is adjustable. Everything else is MIT, see [LICENSE](LICENSE). Clavithor's additions were written with Claude (Anthropic).

Tried on an AYN Thor Max running Armada OS. Not affiliated with AYN or Armada.
