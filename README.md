# AETHERFALL: Das Flüstern des Waldes

AETHERFALL is a fullscreen 2D forest-adventure built with **Python + pygame-ce**. Version 4.6 turns the forest into a living mystery-survival expedition: a day/night cycle, dynamic weather, NPC routines and contracts, limited-focus exploration, and temporary world events build on the caves, wildlife and secrets from 4.5.

## Start the game

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-aetherfall.txt
python AETHERFALL.py
```

The game starts in fullscreen automatically. Press **F11** to switch between fullscreen and a resizable window.

Keep the `assets/` directory beside `AETHERFALL.py` so the credited music and effects can be loaded.

## The new adventure — A living mystery expedition

AETHERFALL is no longer a simple checklist of echoes followed by three memory tests. Each region is a small expedition with an NPC contract, clues to uncover, supplies to manage, a cave to explore and a resonance challenge to prepare for. Weather, time and short-lived events change what is happening while you explore.

### Phase 3 — the living world (4.6)
- The in-game day lasts six real minutes. The HUD shows the current time and weather; light changes through dawn, daylight, dusk and night.
- Weather changes dynamically between clear skies, rain, fog and thunderstorms. Rain and storms slow movement; harsh weather also affects stamina recovery and wildlife behavior.
- Mira, Elian and the Waldhüter follow daily routes, visit local landmarks and return home at night or during storms. Animals now also stop to forage or rest, flee from the explorer, and react to rain, storms and night. Birds move between distant perches faster than ground animals.
- Three regional contracts now gate the shrines: Mira asks for 2 wood and 3 herbs; Elian asks for 3 stones and 2 light seeds; the Waldhüter asks for 2 echoes and at least one solved cave. Complete the matching contract before attempting that region's resonance trial.
- The Echosucher consumes 22 focus. Focus regenerates over time, more slowly in bad weather. Q briefly reveals echoes and hidden caches, and can reveal a temporary forest event.
- Weather-linked forest events appear for a limited time and fade if ignored. Find the signal with Q and reach it before it disappears; collecting it grants a light seed, herb and focus. At night, a separate secret called NACHTFLÜSTERN can appear.
- NPC dialogue now appears one character at a time. Press E/Enter/Space once to reveal the current line, again to advance to the next line, and again to close the conversation.

- Explore three connected forest regions: Dämmerhain, Moosruinen and Nebelsee.
- Use the Echosucher to reveal four hidden memory fragments. The fragments are placed regionally: one in Dämmerhain, two in Moosruinen and one at Nebelsee.
- Bring each region's echoes to its Resonance Shrine. The shrines no longer require piles of gathered materials.
- Each shrine starts a harder rune-memory challenge: watch the glowing sequence, then repeat it with the arrow keys or by clicking the rune stones. The sequences now grow from four to six to eight symbols.
- Discover three hand-crafted Dämmerhain landmarks: Mondquell, Wurzelbogen and Flüsterlichtung. Each has its own artwork, short lore reveal and a small seed reward.
- Enter the Wurzelgrotte in Dämmerhain and the Halle der Echos in Moosruinen. Each cave is a separate explorable room with glowing minerals, four rune stones, a readable wall clue and a sealed reward chest.
- Solve cave mechanisms by activating the runes in the exact order described by the inscription. A wrong rune resets that cave's longer four-symbol sequence; the completed mechanism unlocks its chest.
- Find deer, foxes, rabbits, birds and moths roaming the three regions. Their idle movement is independent, and they flee when the explorer comes close.
- Use Q, the Echosucher, to reveal three hidden caches across the regions. Each cache gives one light seed and one herb; cache discoveries are saved.
- The Atlas and minimap mark cave entrances, discovered cave names and revealed/collected hidden caches. The journal and six-page tutorial explain the exploration loop.
- Explore the new Dämmerhain brook, wildflower clearings, ferns, mushrooms, fallen leaves and drifting canopy particles.
- Moosruinen and Nebelsee now have their own ground dressing too: moss/lichen and ruin spores in the ruins, reeds/pebbles and slow shoreline fog at the lake.
- The full map now has a subtle camera look-ahead that responds to player movement.
- The Atlas and minimap mark discovery sites; click an Atlas marker for its status and story once found.
- Player movement now eases into motion and slows down naturally, with footstep effects tied to actual movement.
- The HUD identifies the current region and tracks its discoveries.
- Speak with Mira, Elian and the Waldhüter for clues.
- Restore all three shrines to wake the Heart Tree.
- Wood, stone, herbs and light seeds now support regional contracts rather than an open-ended crafting grind. The player must decide which supplies to gather before each shrine can be restored.

## Interface and presentation

- Fullscreen by default, with a smoother camera, acceleration/deceleration and more detailed biome-specific ground textures.
- New studio ident: **NORTHSTAR INTERACTIVE** appears in a large animated logo reveal with an original cinematic intro theme before the AETHERFALL title.
- Expanded topographic Atlas with both waterways, region names, footpaths, shrine/NPC/landmark markers, player direction, discovery progress and selectable points of interest.
- The in-game minimap now follows the same river and route layout.
- Six-page onboarding explains the story, echo scanner, rune trials, Atlas, optional discoveries, caves, animals and hidden caches.
- Rune-trial screen with four distinct symbols, sequence playback, keyboard and mouse input, and retry after a mistake.
- Visible character faces and large NPC dialogue panels with portraits.
- Soft landmark lighting, glowing echo crystals and temporary scanner reveals.
- Living-world atmosphere: gradual night shading, rain streaks, drifting fog, lightning flashes, canopy light and animated water ripples.

## Audio

The game generates an original 24-second forest score locally, using a gently shifting Am–F–C–G progression, warm low-register pads and a restrained melody inspired by the earlier forest-game soundtrack. It loops continuously and requires no download. Music and sound effects have separate draggable volume sliders. The settings screen includes a test-tone button and reports whether the Pygame mixer initialized. The generated 24-second forest score is used by default; an optional `forest_theme.ogg` or `forest_theme.wav` in `assets/audio/music/` takes priority. The older MP3 is only a final fallback. On Ubuntu/Linux the game prefers the PulseAudio-compatible interface used by standard PipeWire setups and falls back to ALSA if initialization fails. It uses the system's default output; when the test tone is silent, select your headset/speakers under **Ubuntu Settings → Sound → Output** and restart the game.

See [AUDIO_CREDITS.md](AUDIO_CREDITS.md) for asset credits and licenses.

## Controls

| Key / action | Function |
|---|---|
| WASD / arrow keys | Move |
| Shift | Sprint |
| Q | Echosucher: spends 22 focus to reveal echoes, hidden caches and current forest events briefly |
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

The **Echosucher** is bound to **Q** (six seconds of reveal, eight-second cooldown, 22 focus). Focus recovers over time; weather affects its recovery rate. Temporary forest events remain available for about 48 seconds once they appear. In caves, use WASD/arrows to move; press **E** near each rune, the chest or the exit. Read the wall inscription to learn the correct rune order. Animals roam independently and flee when approached. At a shrine, press **E** after finding the required regional echoes. Memorise the lit rune sequence and repeat it with the arrow keys or mouse. **H does not open the main menu**; use the visible **HAUPTMENÜ** button in the pause screen.

## Saves

- Game progress: `~/.aetherfall_reforged.json` (version 10)
- Settings: `~/.aetherfall_settings.json`

The old 3.6 signal/memory format is not migrated. AETHERFALL 4.0–4.2 saves keep your player position and material stash, but the old shrine progression is restarted because the game now uses regional echoes and rune trials. New 4.5 saves store completed trials, echo progress, landmarks, cave discoveries/solutions/rewards and hidden cache discoveries as version 9. New 4.6 saves use version 10 and additionally store NPC contracts, the in-game clock, current weather, focus and collected world events. Version 9 shrine progress is carried into the matching regional contract flags; earlier compatible saves receive the new systems with their progress initialized safely.

## Automated checks and status

GitHub Actions runs a Python syntax check and a headless game smoke test. These verify the intro, menu navigation, Atlas/minimap and landmark/cave markers, tutorial, animated NPC dialogue, all three contracts, day/night clock, temporary world-event rewards, Echosucher, echo placement, longer shrine rune trials, cave entry/exit and rendering, longer cave rune puzzles/chest rewards, weather-aware foraging/resting wildlife, hidden cache reveal/rewards/save persistence, movement easing, migration and final unlock.

This is a growing playable foundation, not yet a finished commercial/Steam release. The automated test uses dummy video/audio; it cannot confirm the actual picture, frame rate or sound output. A real playtest on the target Ubuntu PC is still needed.
