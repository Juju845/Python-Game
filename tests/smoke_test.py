"""Headless smoke test for AETHERFALL 4.0."""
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
assert len(game.beacons) == 3
assert len(game.gather_nodes) >= 30
assert set(game.resources) == {"wood", "stone", "herb", "seed"}
assert hasattr(game.audio, "set_music_volume")
assert hasattr(game.audio, "set_sfx_volume")

# Render the complete navigation flow and every major gameplay overlay.
for screen in ("intro", "menu", "settings", "controls", "credits",
               "loading", "playing", "paused", "tutorial",
               "inventory", "archive", "map", "victory"):
    game.state = screen
    game.render()

# Verify the menu has real clickable rectangles.
game.state = "menu"
game.render()
assert "new" in game.menu_button_rects
game.click_menu(game.menu_button_rects["new"].center)
assert game.state == "loading"
game.finish_loading()
assert game.state == "tutorial"
game.render()
game.click_tutorial(game.tutorial_widgets["skip"].center)
assert game.state == "playing"

# Verify separate audio slider values and settings persistence.
game.state = "settings"
game.render()
game.set_audio_slider("music", game.settings_widgets["music"].right)
game.set_audio_slider("sfx", game.settings_widgets["sfx"].x)
assert game.audio.music_volume > 0.9
assert game.audio.sfx_volume < 0.1
game.save_settings()

# Gather a material and verify resource progression is saved.
node = game.gather_nodes[0]
game.player["x"], game.player["y"] = node["pos"]
game.interact()
assert node["id"] in game.collected
assert game.resources[node["type"]] == 1
game.save(quiet=True)
game.load(quiet=True)
assert node["id"] in game.collected
assert game.resources[node["type"]] == 1

# Repair a shrine after supplying its materials.
game.player["x"], game.player["y"] = game.beacons[0]["pos"]
game.resources.update({"wood": 2, "stone": 1, "herb": 1, "seed": 0})
game.interact()
assert 0 in game.activated
game.save(quiet=True)
game.load(quiet=True)
assert 0 in game.activated

# The final tree only opens after all three shrines are restored.
game.activated = {0, 1, 2}
game.player["x"], game.player["y"] = (3100, 1150)
game.interact()
assert game.state == "victory"
game.render()

# Pause actions are mouse-clickable; H is no longer a main-menu shortcut.
game.state = "paused"
game.render()
game.click_pause(game.pause_widgets["resume"].center)
assert game.state == "playing"
game.event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_h))
assert game.state == "playing"

pygame.quit()
print("AETHERFALL 4.0 smoke test: OK")
