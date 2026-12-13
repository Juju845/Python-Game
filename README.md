# AETHERFALL: THE LAST SIGNAL

AETHERFALL is being rebuilt as a 2D exploration adventure using **Python + pygame-ce**.

## Start the game

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-aetherfall.txt
python AETHERFALL.py
```

Keep the `assets/` directory beside `AETHERFALL.py` so music and sound effects can be loaded.

## Game features

- Three connected regions with procedural scenery and obstacles
- Six signal beacons and eight memory fragments
- Three characters with dialogue
- Intro, main menu, tutorial, pause screen and settings
- Pulse scanner, sprint stamina, particle effects and a final portal
- Expedition log, memory archive, automatic and manual saves
- Existing credited music, interface sounds and footsteps
- GitHub Actions syntax check and headless smoke test

## Controls

WASD / arrow keys to move · Shift to sprint · E interact · Q scanner · Tab log · M map · J archive · F5 save · F3 FPS · T tutorial · ESC pause · F11 fullscreen.

See [README_AETHERFALL.md](README_AETHERFALL.md) for the full guide and [AUDIO_CREDITS.md](AUDIO_CREDITS.md) for asset licenses.

**Development status:** playable rebuild in progress. Automated smoke tests pass, but desktop graphics/audio playtesting and further content work are still needed before a Steam release.
