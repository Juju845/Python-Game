# AETHERFALL: Das Flüstern des Waldes

AETHERFALL is a fullscreen 2D forest-adventure built with **Python + pygame-ce**. Version 4.4 rebuilds the forest presentation and exploration loop: follow the new Dämmerhain brook, discover three hidden landmarks, trace four echoes, master three rune sequences and restore the Heart Tree.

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
- Use the Echosucher to reveal four hidden memory fragments. The fragments are placed regionally: one in Dämmerhain, two in Moosruinen and one at Nebelsee.
- Bring each region's echoes to its Resonance Shrine. The shrines no longer require piles of gathered materials.
- Each shrine starts a rune-memory challenge: watch the glowing sequence, then repeat it with the arrow keys or by clicking the rune stones. The sequences grow from three to four to five symbols.
- Discover three hand-crafted Dämmerhain landmarks: Mondquell, Wurzelbogen and Flüsterlichtung. Each has its own artwork, short lore reveal and a small seed reward.
- Explore the new Dämmerhain brook, wildflower clearings, ferns, mushrooms, fallen leaves and drifting canopy particles.
- Moosruinen and Nebelsee now have their own ground dressing too: moss/lichen and ruin spores in the ruins, reeds/pebbles and slow shoreline fog at the lake.
- The full map now has a subtle camera look-ahead that responds to player movement.
- The Atlas and minimap mark discovery sites; click an Atlas marker for its status and story once found.
- Player movement now eases into motion and slows down naturally, with footstep effects tied to actual movement.
- The HUD identifies the current region and tracks its discoveries.
- Speak with Mira, Elian and the Waldhüter for clues.
- Restore all three shrines to wake the Heart Tree.
- Wood, stone, herbs and light seeds remain as optional discoveries, not mandatory crafting chores.

## Interface and presentation

- Fullscreen by default, with a smoother camera, acceleration/deceleration and more detailed biome-specific ground textures.
- New studio ident: **NORTHSTAR INTERACTIVE** appears in a large animated logo reveal with an original cinematic intro theme before the AETHERFALL title.
- Expanded topographic Atlas with both waterways, region names, footpaths, shrine/NPC/landmark markers, player direction, discovery progress and selectable points of interest.
- The in-game minimap now follows the same river and route layout.
- Five-page onboarding explains the story, echo scanner, rune trials, Atlas and optional discoveries.
- Rune-trial screen with four distinct symbols, sequence playback, keyboard and mouse input, and retry after a mistake.
- Visible character faces and large NPC dialogue panels with portraits.
- Soft landmark lighting, glowing echo crystals and temporary scanner reveals.

## Audio

Music and sound effects have separate draggable volume sliders. The settings screen includes a test-tone button and reports whether the Pygame mixer initialized. The game now uses a built-in, fuller forest theme by default; an optional `forest_theme.ogg` or `forest_theme.wav` in `assets/audio/music/` takes priority. The older MP3 is only a final fallback. On Ubuntu/Linux the game prefers the PulseAudio-compatible interface used by standard PipeWire setups and falls back to ALSA if initialization fails. It uses the system's default output; when the test tone is silent, select your headset/speakers under **Ubuntu Settings → Sound → Output** and restart the game.

See [AUDIO_CREDITS.md](AUDIO_CREDITS.md) for asset credits and licenses.

## Controls

| Key / action | Function |
|---|---|
| WASD / arrow keys | Move |
| Shift | Sprint |
| Q | Echosucher: reveal hidden echoes briefly |
| E | Gather, talk, discover landmarks or start a shrine trial |
| Arrow keys | Repeat the rune sequence during shrine trials |
| Tab | Inventory |
| M | Open the Atlas |
| J | Forest journal |
| F5 | Save |
| F3 | FPS counter |
| T | Replay tutorial |
| Esc | Pause / close panel |
| F11 | Toggle fullscreen / windowed mode |
| Mouse | Click menu, pause and tutorial buttons; drag audio sliders |

The **Echosucher** is bound to **Q** (six seconds of reveal, fourteen-second cooldown). At a shrine, press **E** after finding the required regional echoes. Memorise the lit rune sequence and repeat it with the arrow keys or mouse. **H does not open the main menu**; use the visible **HAUPTMENÜ** button in the pause screen.

## Saves

- Game progress: `~/.aetherfall_reforged.json` (version 8)
- Settings: `~/.aetherfall_settings.json`

The old 3.6 signal/memory format is not migrated. AETHERFALL 4.0–4.2 saves keep your player position and material stash, but the old shrine progression is restarted because the game now uses regional echoes and rune trials. New 4.4 saves store completed trials, echo progress and discovered landmarks as version 8. Existing version 7 saves keep their echoes, shrines and supplies; landmark discoveries start fresh.

## Automated checks and status

GitHub Actions runs a Python syntax check and a headless game smoke test. These verify the intro, menu navigation, Atlas/minimap and landmark markers, tutorial, NPC dialogue, Echosucher, echo placement, rune-trial playback and input, movement easing, landmark discovery/save persistence, migration and final unlock.

This is a new playable foundation, not yet a finished commercial/Steam release. It still needs a real playtest on the target Ubuntu PC, visual tuning on the actual display, and confirmation that the selected Linux audio output is audible.
