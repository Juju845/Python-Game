# AETHERFALL: Das Flüstern des Waldes

AETHERFALL is a fullscreen 2D forest-adventure built with **Python + pygame-ce**. Version 4.5 expands the living forest with two explorable caves, roaming wildlife, rune-mechanism puzzles and three Echosucher-only hidden caches.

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
- Enter the Wurzelgrotte in Dämmerhain and the Halle der Echos in Moosruinen. Each cave is a separate explorable room with glowing minerals, four rune stones, a readable wall clue and a sealed reward chest.
- Solve cave mechanisms by activating the runes in the exact order described by the inscription. A wrong rune resets that cave's sequence; the completed mechanism unlocks its chest.
- Find deer, foxes, rabbits, birds and moths roaming the three regions. Their idle movement is independent, and they flee when the explorer comes close.
- Use Q, the Echosucher, to reveal three hidden caches across the regions. Each cache gives one light seed and one herb; cache discoveries are saved.
- The Atlas and minimap mark cave entrances, discovered cave names and revealed/collected hidden caches. The journal and six-page tutorial explain the new exploration loop.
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
- Six-page onboarding explains the story, echo scanner, rune trials, Atlas, optional discoveries, caves, animals and hidden caches.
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
| Q | Echosucher: reveal hidden echoes and hidden caches briefly |
| E | Gather, talk, discover landmarks, enter caves or interact with runes and chests |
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

The **Echosucher** is bound to **Q** (six seconds of reveal, fourteen-second cooldown). It also reveals three hidden caches. In caves, use WASD/arrows to move; press **E** near each rune, the chest or the exit. Read the wall inscription to learn the correct rune order. Animals roam independently and flee when approached. At a shrine, press **E** after finding the required regional echoes. Memorise the lit rune sequence and repeat it with the arrow keys or mouse. **H does not open the main menu**; use the visible **HAUPTMENÜ** button in the pause screen.

## Saves

- Game progress: `~/.aetherfall_reforged.json` (version 9)
- Settings: `~/.aetherfall_settings.json`

The old 3.6 signal/memory format is not migrated. AETHERFALL 4.0–4.2 saves keep your player position and material stash, but the old shrine progression is restarted because the game now uses regional echoes and rune trials. New 4.5 saves store completed trials, echo progress, landmarks, cave discoveries/solutions/rewards and hidden cache discoveries as version 9. Existing version 8 saves keep all 4.4 progress; new cave and cache discoveries start fresh.

## Automated checks and status

GitHub Actions runs a Python syntax check and a headless game smoke test. These verify the intro, menu navigation, Atlas/minimap and landmark/cave markers, tutorial, NPC dialogue, Echosucher, echo placement, shrine rune trials, cave entry/exit and rendering, cave rune puzzles/chest rewards, roaming/fleeing animal logic, hidden cache reveal/rewards/save persistence, movement easing, migration and final unlock.

This is a new playable foundation, not yet a finished commercial/Steam release. It still needs a real playtest on the target Ubuntu PC, visual tuning on the actual display, and confirmation that the selected Linux audio output is audible.
