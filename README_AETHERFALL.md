# AETHERFALL: THE LAST SIGNAL — Reforged 2D

**Version 3.5.0** · Python 3 · pygame-ce · cinematic top-down 2D exploration adventure

## Install on Ubuntu

Open a terminal in the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-aetherfall.txt
python AETHERFALL.py
```

The game now starts in **fullscreen mode** automatically. Press **F11** to switch between fullscreen and a resizable window.

If you use Thonny, select the Python interpreter inside this project's `.venv` and install `pygame-ce` into that environment. Keep the `assets` folder next to `AETHERFALL.py`.

## Controls

| Key | Action |
|---|---|
| WASD / arrow keys | Move |
| Shift | Sprint |
| E | Interact |
| Q | Pulse scanner |
| Tab | Expedition log |
| M | World overview |
| J | Memory archive |
| F5 | Save |
| F3 | FPS counter |
| T | Toggle tutorial |
| ESC | Pause / close panel |
| F11 | Toggle fullscreen / windowed mode |
| Settings: arrow keys | Change volume |
| Settings: M | Mute / unmute |
| Settings: T | Toggle tutorial |

## Expedition

Explore three connected regions — the Luminous Forest, Sunken City and Ashen Plain. Restore six signal beacons, recover eight memory fragments and then return to the portal in the east. Meet three characters and piece together the story through environmental clues and archived memories. There is no combat: the focus is exploration, discovery and atmosphere.

## Visual presentation

The 3.5 rebuild adds a larger-resolution fullscreen presentation, layered biome terrain, hand-drawn environmental props, animated expedition characters, luminous signal structures, floating memory fragments, cached light effects, ambient fireflies, a live minimap and a drawn world map. Interface panels adapt to the current display size. The art is rendered procedurally by the game and does not require external graphics downloads.

## Audio and accessibility

The game uses the repository's credited audio assets in `assets/audio`. If audio hardware or a codec is unavailable, the game still runs silently. Volume, mute, tutorial and FPS preferences are stored separately. See [AUDIO_CREDITS.md](AUDIO_CREDITS.md) for asset credits and licenses.

## Saves

- Game progress: `~/.aetherfall_reforged.json`
- Settings: `~/.aetherfall_settings.json`

Saves are written atomically and automatically after discoveries and periodically during play.

## Automated checks

GitHub Actions runs a Python syntax check and a headless smoke test on pushes to the development branch. This verifies startup, drawing, a beacon interaction, saving/loading and the final objective flow. It does not replace testing on a real desktop with real audio hardware.

## Current scope

This is a more developed playable 2D rebuild, but it is not yet a finished commercial/Steam release. It still needs hands-on testing on the target PC, deeper animation and story work, audio balancing and release packaging.
