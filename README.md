# AETHERFALL: Das Flüstern des Waldes

AETHERFALL is a fullscreen 2D forest-adventure built with **Python + pygame-ce**. Version 4.2 expands the forest expedition: gather materials, restore three ancient shrines, uncover four hidden echo fragments and awaken the Heart Tree.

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
- Repair the Wurzelquelle, Mondhain-Schrein and Sonnenhain-Altar using increasingly demanding material offerings.
- Search for four hidden echo fragments scattered across all three regions.
- Use the Echosucher to reveal nearby echo locations for a few seconds; it has a cooldown.
- Meet Mira, Elian and the Waldhüter for clues about the forest.
- Awaken the Heart Tree only after restoring all three shrines and recovering all four echoes.
- Explore with sprint stamina, narrower trunk collision, clearer routes, collectible materials and a resource pouch.

## Interface and presentation

- Fullscreen by default, with a smoother camera and a more natural forest palette.
- Cinematic intro with larger story text, a pulsing forest-heart sigil and a clearer title reveal.
- Visible character faces and larger NPC dialogue panels with portraits and wrapped text.
- Softer landmark lighting, glowing echo crystals and a timed scanner reveal.
- Clearer paths and small collision shapes at tree trunks rather than invisible blocks around the whole canopy.
- Reworked title screen with mouse-hover and clickable buttons.
- Clickable pause screen, settings screen and tutorial cards.
- Four-page guided tutorial with next/skip controls.
- Compact HUD with shrine and echo progress, stamina, material counts, interaction prompts and minimap.
- Drawn world map and expedition journal.

## Audio

Music and sound effects have separate draggable volume sliders. The settings screen includes a test-tone button and reports whether the Pygame mixer initialized. The game now uses a built-in, fuller forest theme by default; an optional `forest_theme.ogg` or `forest_theme.wav` in `assets/audio/music/` takes priority. The older MP3 is only a final fallback. On Ubuntu/Linux the game prefers the PulseAudio-compatible interface used by standard PipeWire setups and falls back to ALSA if initialization fails. It uses the system's default output; when the test tone is silent, select your headset/speakers under **Ubuntu Settings → Sound → Output** and restart the game.

See [AUDIO_CREDITS.md](AUDIO_CREDITS.md) for asset credits and licenses.

## Controls

| Key / action | Function |
|---|---|
| WASD / arrow keys | Move |
| Shift | Sprint |
| Q | Echosucher: reveal hidden echoes briefly |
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

The **Echosucher** is bound to **Q** (six seconds of reveal, fourteen-second cooldown). **H does not open the main menu**; use the visible **HAUPTMENÜ** button in the pause screen.

## Saves

- Game progress: `~/.aetherfall_reforged.json` (version 6)
- Settings: `~/.aetherfall_settings.json`

The old 3.6 signal/memory format is not migrated. AETHERFALL 4.0 (save version 5) keeps restored shrines and your material stash, but resets old collected-node IDs because the forest layout and gathering points changed. New 4.2 saves store echo progress as version 6.

## Automated checks and status

GitHub Actions runs a Python syntax check and a headless game smoke test. These verify startup, screen rendering, mouse navigation, the NPC dialogue panel, Echosucher reveal, audio-slider values, gathering, echo collection, shrine repair, save/load and the final unlock sequence.

This is a new playable foundation, not yet a finished commercial/Steam release. It still needs a real playtest on the target Ubuntu PC, visual tuning on the actual display, and confirmation that the selected Linux audio output is audible.
