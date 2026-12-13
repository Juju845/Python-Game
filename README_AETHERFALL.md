# AETHERFALL: THE LAST SIGNAL — Reforged 2D

Version 3.0.0 · Python + pygame-ce · Top-down exploration adventure

## Ubuntu setup
1. Open a terminal in the project folder.
2. Run: python3 -m pip install --user pygame-ce
3. Run: python3 AETHERFALL.py

If using a virtual environment, activate it first and install pygame-ce there.

## Controls
- WASD / arrow keys: move
- Shift: sprint and regenerate stamina
- E: interact with beacons, memory fragments and characters
- Q: pulse scanner
- Tab: expedition log
- M: map
- J: archive
- F5: save
- F3: FPS counter
- ESC: pause / close panels
- F11: fullscreen
- In settings: arrow keys change volume, M mutes audio

## Game
Explore three connected biomes, restore six energy beacons, discover eight memory fragments and reach the portal at the far east. The game focuses on exploration, environmental storytelling and discovery rather than combat. Progress is saved automatically and after major discoveries.

## Audio
Existing CC0 audio assets in assets/audio are used when present. If the mixer or audio device cannot initialize, the game continues silently. See AUDIO_CREDITS.md.

## Save
Stored locally at ~/.aetherfall_reforged.json.
