# AETHERFALL: THE LAST SIGNAL

AETHERFALL is a cinematic 2D exploration adventure built with **Python + pygame-ce**. The refreshed 3.5 build starts in fullscreen and features a newly drawn world, characters, signal structures and interface.

## Start the game

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-aetherfall.txt
python AETHERFALL.py
```

The game opens in fullscreen automatically. Press **F11** to switch to a resizable window.

Keep the `assets/` directory beside `AETHERFALL.py` so music and sound effects can be loaded.

## Game features

- Three connected biomes with layered terrain, detailed procedural scenery and environmental props
- Animated expedition character and distinct NPC designs
- Atmospheric lighting, glowing signal structures, floating memories and ambient fireflies
- Responsive fullscreen interface, minimap and drawn world map
- Six signal beacons and eight memory fragments
- Three characters with dialogue
- Intro, main menu, tutorial, pause screen and settings
- Pulse scanner, sprint stamina, particle effects and a final portal
- Expedition log, memory archive, automatic and manual saves
- Existing credited music, interface sounds and footsteps
- GitHub Actions syntax check and headless smoke test

## Controls

WASD / arrow keys to move · Shift to sprint · E interact · Q scanner · Tab log · M map · J archive · F5 save · F3 FPS · T tutorial · ESC pause · F11 toggle fullscreen / windowed mode.

See [README_AETHERFALL.md](README_AETHERFALL.md) for the full guide and [AUDIO_CREDITS.md](AUDIO_CREDITS.md) for asset licenses.

**Development status:** playable rebuild in progress. Automated smoke tests pass, but desktop graphics/audio playtesting and further content work are still needed before a Steam release.
