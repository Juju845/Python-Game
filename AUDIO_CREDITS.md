# AETHERFALL - Audio asset credits

All third-party audio assets in this folder are used under their stated CC0 1.0 / CC0-1.0 public-domain dedication.

## Background music
- `music/sector.mp3` - "Sector", from **Dark Sci-Fi Audio Pack** by SRG774.
- Source: https://opengameart.org/content/dark-sci-fi-audio-pack
- License: CC0 1.0.

## Interface and interaction sound effects
- `sfx/button1.ogg`, `sfx/on.ogg`, `sfx/complete.ogg` - UI Sounds by StumpyStrust.
- `sfx/beep_02.ogg` - 50 CC0 Sci-Fi SFX by rubberduck.
- `sfx/terminal_se.wav`, `sfx/shield_regen_se.wav`, `sfx/mission_clear_se.wav` - additional UI/system effects credited in the same source project's third-party notices.
- Source files mirrored from https://github.com/S-H-GAMELINKS/termfront/tree/master/data/audio
- The source repository's third-party notices identify these packs as CC0.

## Footsteps
- `footsteps/footstep00.ogg`, `footsteps/footstep02.ogg`, `footsteps/footstep06.ogg`, `footsteps/footstep09.ogg` - Kenney RPG Audio 1.0 by Kenney.
- Source files mirrored from https://github.com/euuuuuuan/moonshard-warden-public/tree/main/src/assets/kenney-rpg-audio
- License: CC0-1.0, as stated in the source project's credits.

## Notes
The game attempts to load the MP3 music through Panda3D's MP3 decoder plugin. If the MP3 cannot be decoded, the script falls back to its built-in generated ambience so the game still starts. OGG sound effects use Panda3D's regular audio loader.
