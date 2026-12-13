"""Headless smoke test for AETHERFALL."""
import os
import tempfile
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
_home = tempfile.mkdtemp(prefix="aetherfall-test-")
os.environ["HOME"] = _home
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pygame
from AETHERFALL import Game

game = Game()
assert len(game.beacons) == 6
assert len(game.memories) == 8

# Render every major screen once to catch layout/rendering regressions.
for screen in ("intro", "menu", "settings", "controls", "credits",
               "playing", "paused", "inventory", "archive", "map", "victory"):
    game.state = screen
    game.draw()

game.state = "memory"
game.active_memory = game.memories[0]
game.draw()

game.state = "playing"
game.draw()
game.update(1 / 60)

# Interact with a nearby beacon and verify persistence.
game.player["x"], game.player["y"] = game.beacons[0]["pos"]
game.interact()
assert 0 in game.activated
game.save(quiet=True)
game.load(quiet=True)
assert 0 in game.activated

# The ending requires all signals and all memory fragments.
game.activated = set(range(6))
game.collected = set(range(8))
game.player["x"], game.player["y"] = (3100, 1150)
game.interact()
assert game.state == "victory"
game.draw()

pygame.quit()
print("AETHERFALL smoke test: OK")
