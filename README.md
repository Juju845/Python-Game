# AETHERFALL: Das Flüstern des Waldes

AETHERFALL is a fullscreen 2D forest-adventure built with **Python + pygame-ce**. Version 4.0 replaces the old signal-hunt concept with a new expedition about gathering natural materials, restoring three ancient forest shrines and awakening the Heart Tree.

## Start the game

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-aetherfall.txt
python AETHERFALL.py
```

The game starts in fullscreen automatically. Press **F11** to switch between fullscreen and a resizable window.

Keep the `assets/` directory beside `AETHERFALL.py` so the credited music and effects can be loaded.

## The new adventure

- Explore three connected forest regions: Dämmerhain, Moosruinen and Nebelsee.
- Gather wood, stones, herbs and rare light seeds.
- Repair the Wurzelquelle, Mondhain-Schrein and Sonnenhain-Altar using the materials each one needs.
- Meet Mira, Elian and the Waldhüter for clues about the forest.
- Awaken the Heart Tree after all three shrines are restored.
- Explore with sprint stamina, natural environmental props, collectible materials and a new resource pouch.

## Interface and presentation

- Fullscreen by default, with a smoother camera and a more natural forest palette.
- The previous large cyan light discs and pulse-scanner overlay are removed.
- Reworked title screen with mouse-hover and clickable buttons.
- Clickable pause screen, settings screen and tutorial cards.
- Four-page guided tutorial with next/skip controls.
- New intro story sequence and short chapter-transition loading screens.
- Compact HUD with shrine progress, stamina, material counts, interaction prompts and minimap.
- Drawn world map and expedition journal.

## Audio

Music and sound effects have separate draggable volume sliders. The settings screen includes a test-tone button and reports whether the Pygame mixer initialized. If the MP3 decoder cannot load the repository track, the game falls back to a quiet generated forest-ambience loop. On Ubuntu/Linux the game prefers the PulseAudio-compatible interface used by standard PipeWire setups and falls back to ALSA if initialization fails. It uses the system's default output; when the test tone is silent, select your headset/speakers under **Ubuntu Settings → Sound → Output** and restart the game.

See [AUDIO_CREDITS.md](AUDIO_CREDITS.md) for asset credits and licenses.

## Controls

| Key / action | Function |
|---|---|
| WASD / arrow keys | Move |
| Shift | Sprint |
| E | Gather, repair or talk |
| Tab | Inventory |
| M | World map |
| J | Forest journal |
| F5 | Save |
| F3 | FPS counter |
| T | Replay tutorial |
| Esc | Pause / close panel |
| F11 | Toggle fullscreen / windowed mode |
| Mouse | Click menu, pause and tutorial buttons; drag audio sliders |

There is no longer a pulse scanner and **H does not open the main menu**. Use the visible **HAUPTMENÜ** button in the pause screen.

## Saves

- Game progress: `~/.aetherfall_reforged.json` (version 5)
- Settings: `~/.aetherfall_settings.json`

The new game concept uses a different progression format. Older 3.6 signal/memory saves are not migrated; the old file remains on disk, but the new game asks you to start a fresh expedition.

## Automated checks and status

GitHub Actions runs a Python syntax check and a headless game smoke test. These verify startup, screen rendering, mouse navigation, audio-slider values, gathering, shrine repair, save/load and the ending sequence.

This is a new playable foundation, not yet a finished commercial/Steam release. It still needs a real playtest on the target Ubuntu PC, visual tuning on the actual display, and confirmation that the selected Linux audio output is audible.
