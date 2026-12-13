# AETHERFALL 4.0 — Das Flüstern des Waldes

**Python 3 · pygame-ce · fullscreen 2D forest adventure**

AETHERFALL 4.0 is a fresh game concept. The player explores three connected forest regions, gathers natural materials, repairs three ancient shrines and awakens the Heart Tree. The earlier six-beacon/eight-memory objective has been removed.

## Install on Ubuntu

Open a terminal in the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-aetherfall.txt
python AETHERFALL.py
```

The game starts in **fullscreen mode** automatically. Press **F11** to switch between fullscreen and a resizable window. Keep the `assets` folder next to `AETHERFALL.py`.

## Controls

| Key / action | Function |
|---|---|
| WASD / arrow keys | Move |
| Shift | Sprint |
| E | Gather resources, repair shrines, speak to NPCs |
| Tab | Inventory |
| M | World map |
| J | Forest journal / quest details |
| F5 | Save |
| F3 | FPS counter |
| T | Replay the guided tutorial |
| ESC | Pause / close an overlay |
| F11 | Toggle fullscreen / windowed mode |
| Mouse | Click title-menu, pause and tutorial buttons; drag audio sliders |

The pause screen has a visible **HAUPTMENÜ** button. H is not a main-menu shortcut.

## The new game loop

1. Explore Dämmerhain, Moosruinen and Nebelsee.
2. Collect wood, stone, herbs and light seeds from the forest.
3. Bring the required materials to the Wurzelquelle, Mondhain-Schrein and Sonnenhain-Altar.
4. Repair each shrine by approaching it and pressing **E**.
5. After all three are restored, travel east to the Heart Tree and interact with it.

Each shrine needs a different combination of materials. The journal (**J**) lists the requirements; the inventory (**Tab**) shows your current amounts. Three NPCs provide story hints.

## Visual presentation

Version 4.0 removes the old full-screen pulse-scanner overlay and oversized additive light circles. It replaces the blue/cyan interface palette with forest, moss, stone and wood colours, removes hard vertical biome borders, and adds distinct material pickup sprites and natural shrine/Heart Tree silhouettes.

The menu uses the moving in-game forest as its backdrop and provides mouse-hover feedback, clickable menu entries and a story panel. The intro uses several narrative stages; new expeditions pass through a short chapter transition. The HUD has a small objective tracker, stamina bar, resource pouch, contextual interaction prompt and minimap.

## Tutorial and settings

The first expedition opens a four-page guided tutorial. It covers movement, gathering, shrine restoration and the Heart Tree. Choose **WEITER** or **ÜBERSPRINGEN** with the mouse, or advance using Enter/Space.

The settings screen has separate draggable sliders for music and sound effects, a mute toggle, fullscreen and tutorial toggles, and a **TESTTON** button. It also reports whether the Pygame mixer initialized and which music source is active. If the credited MP3 cannot be decoded, the game uses a generated ambient-loop fallback. On Ubuntu/Linux the game prefers the PulseAudio-compatible interface used by standard PipeWire setups and falls back to ALSA if initialization fails. It uses the system's current default output. The game still requires a working Ubuntu audio output device; the test tone is intended to help distinguish an in-game audio issue from an operating-system output selection issue. When the test tone is silent, open Ubuntu **Settings → Sound → Output**, select the headset or speakers you actually use, and restart the game.

## Saves

- Progress: `~/.aetherfall_reforged.json` (version 5)
- Settings: `~/.aetherfall_settings.json`

Saves are written atomically, after interactions and periodically during play. The previous version used an incompatible signal/memory progression model, so version 3.6 saves are intentionally not migrated. Start a new expedition in version 4.0.

## Automated checks

GitHub Actions checks Python syntax and runs the game with dummy video/audio drivers. The smoke test exercises:
- All major screen renders.
- Menu and pause mouse clicks.
- Tutorial next/skip flow.
- Independent audio slider values.
- Material gathering and persistence.
- Shrine repair and final Heart Tree interaction.

The automated test cannot replace a real desktop playtest on the target Ubuntu PC with the real display and audio hardware.
