"""Headless smoke test for AETHERFALL 4.6 living-world systems."""
import json
import os
import random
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
from AETHERFALL import Game, SAVE

game = Game()

def finish_dialogue():
    while game.state == "dialogue":
        game.dialogue_chars = 100000
        game.advance_dialogue()

assert len(game.beacons) == 3
assert len(game.landmarks) == 3
assert len(game.caves) == 2
assert len(game.secret_caches) == 3
assert len(game.animals) >= 15
assert game.caves[0]["sequence"] == (1, 0, 3, 2)
assert game.caves[1]["sequence"] == (2, 3, 0, 1)
assert len([m for m in game.ground_marks if m['zone'] == 0]) == 120
assert len([m for m in game.ground_marks if m['zone'] == 1]) == 120
assert len([m for m in game.ground_marks if m['zone'] == 2]) == 120
assert len(game.gather_nodes) >= 30
echo_nodes = [node for node in game.gather_nodes if node["type"] == "echo"]
assert len(echo_nodes) == 4
assert sorted(node["zone"] for node in echo_nodes) == [0, 1, 1, 2]
assert [len(shrine["trial"]) for shrine in game.beacons] == [4, 6, 8]
assert set(game.resources) == {"wood", "stone", "herb", "seed"}
assert hasattr(game.audio, "set_music_volume")
assert hasattr(game.audio, "set_sfx_volume")
assert hasattr(game, "update_world_clock")
assert hasattr(game, "update_npc_routines")
assert hasattr(game, "update_world_event")
assert game.clock_label().count(":") == 1
assert game.audio.generated_music is not None

# Render the complete navigation flow and every major gameplay overlay.
for screen in ("intro", "menu", "settings", "controls", "credits",
               "loading", "playing", "paused", "tutorial",
               "inventory", "archive", "map", "trial", "victory"):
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

# The NPC now opens a readable dialogue panel instead of a tiny status line.
game.state = "playing"
game.player["x"], game.player["y"] = game.npcs[0]["pos"]
game.interact()
assert game.state == "dialogue"
game.render()
game.update(.5)
assert game.dialogue_chars > 0
first_line = game.dialogue_lines[0]
game.event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
assert game.dialogue_chars == len(first_line)
game.event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
assert game.dialogue_index == 1
finish_dialogue()
assert game.state == "playing"

# Mira's first contract is a resource objective that unlocks her shrine.
game.resources["wood"] = 2
game.resources["herb"] = 3
game.player["x"], game.player["y"] = game.npcs[0]["pos"]
game.interact()
assert game.quest_state["mira"] == 2
assert 0 in game.quest_marks
finish_dialogue()

# Elian's materials contract unlocks the Moosruinen resonance.
game.player["x"], game.player["y"] = game.npcs[1]["pos"]
game.interact()
assert game.quest_state["elian"] == 1
finish_dialogue()
game.resources["stone"] = 3
game.resources["seed"] = 2
game.interact()
assert game.quest_state["elian"] == 2
assert 1 in game.quest_marks
finish_dialogue()

# The world clock advances and its formatted time remains valid.
clock_before = game.world_clock
game.update_world_clock(30.0)
assert game.world_clock != clock_before
assert game.clock_label().count(":") == 1

# Revealed limited-time forest events reward supplies and restore focus.
game.player["x"], game.player["y"] = (1000.0, 2150.0)
game.world_event = {"name": "TESTLICHT", "pos": (1000.0, 2150.0),
                    "zone": 0, "time_left": 20.0, "pulse": 0.0}
game.scan_t = 3.0
events_before = game.world_events_found
seeds_before = game.resources["seed"]
game.interact()
assert game.world_event is None
assert game.world_events_found == events_before + 1
assert game.resources["seed"] == seeds_before + 1

# Night carries a separate, rare-feeling forest signal.
game.world_clock = 22.0
game.world_event = None
game.world_event_timer = 0.0
game.update_world_event(.1)
assert game.world_event["name"] == "NACHTFLÜSTERN"
assert game.world_event["time_left"] == 48.0
game.world_event = None

# Verify the Echosucher reveals hidden memories for a limited time.
game.scan()
assert game.scan_t == 6.0
game.render()

# The atlas draws clickable shrine pins and a separate mission sidebar.
game.state = "map"
game.render()
assert set(game.map_pin_rects) == {0, 1, 2}
assert set(game.map_row_rects) == {0, 1, 2}
assert set(game.map_landmark_rects) == {0, 1, 2}
assert set(game.map_cave_rects) == {0, 1}
game.click_map(game.map_row_rects[1].center)
assert game.map_focus == 1
game.click_map(game.map_landmark_rects[0].center)
assert game.map_landmark_focus == 0
game.state = "playing"

# Discover a handcrafted Dämmerhain landmark and verify version-8 persistence.
landmark = game.landmarks[0]
seed_before_landmark = game.resources["seed"]
game.player["x"], game.player["y"] = landmark["pos"]
game.interact()
assert landmark["id"] in game.discovered_landmarks
assert game.resources["seed"] == seed_before_landmark + 1
game.save(quiet=True)
game.load(quiet=True)
assert landmark["id"] in game.discovered_landmarks


# Phase 2: discover a cave, solve its rune order, open the chest and save progress.
cave = game.caves[0]
game.state = "playing"
game.player["x"], game.player["y"] = cave["pos"]
game.interact()
assert game.state == "cave"
assert cave["id"] in game.discovered_caves
game.render()
game.keys = {pygame.K_d}
before_cave_x = game.cave_player["x"]
game.move_cave(.1)
assert game.cave_player["x"] > before_cave_x
game.keys.clear()
glyph_positions = dict(game.cave_glyphs)
for rune in cave["sequence"]:
    game.cave_player["x"], game.cave_player["y"] = glyph_positions[rune]
    game.interact_cave()
assert cave["id"] in game.solved_caves
seed_before = game.resources["seed"]
herb_before = game.resources["herb"]
game.cave_player["x"], game.cave_player["y"] = (1135, 555)
game.interact_cave()
assert cave["id"] in game.cave_rewards_claimed
assert game.resources["seed"] == seed_before + 2
assert game.resources["herb"] == herb_before + 1
game.save(quiet=True)
game.load(quiet=True)
assert cave["id"] in game.discovered_caves
assert cave["id"] in game.solved_caves
assert cave["id"] in game.cave_rewards_claimed
game.cave_player["x"], game.cave_player["y"] = (120, 555)
game.interact_cave()
assert game.state == "playing"

# The Waldhüter asks for two echoes and one solved cave before unlocking the final shrine.
warden_echoes = {node["id"] for node in echo_nodes[:2]}
game.echoes.update(warden_echoes)
game.collected.update(warden_echoes)
game.player["x"], game.player["y"] = game.npcs[2]["pos"]
game.interact()
assert game.quest_state["warden"] == 1
finish_dialogue()
game.interact()
assert game.quest_state["warden"] == 2
assert 2 in game.quest_marks
finish_dialogue()

# The Echosucher reveals a hidden cache, and the cache reward is persistent.
cache = game.secret_caches[0]
game.scan_cd = 0.0
game.player["x"], game.player["y"] = cache["pos"]
game.scan()
assert game.scan_t == 6.0
target = game.nearest()
assert target is not None and target[1] == "secret"
seed_before = game.resources["seed"]
herb_before = game.resources["herb"]
game.interact()
assert cache["id"] in game.found_secrets
assert game.resources["seed"] == seed_before + 1
assert game.resources["herb"] == herb_before + 1
game.save(quiet=True)
game.load(quiet=True)
assert cache["id"] in game.found_secrets

# Wildlife wanders on its own and flees when the player approaches.
animal = game.animals[0]
animal["mode"] = "roam"
animal["timer"] = 10.0
animal["target"] = ((animal["home_left"] + animal["home_right"]) / 2, animal["y"])
animal_before = (animal["x"], animal["y"])
game.player["x"], game.player["y"] = (5000.0, 5000.0)
game.update_animals(.25)
assert (animal["x"], animal["y"]) != animal_before
animal["x"], animal["y"] = 500.0, 500.0
animal["target"] = (500.0, 500.0)
animal["timer"] = 0.0
animal["mode"] = "roam"
game.player["x"], game.player["y"] = (500.0, 500.0)
game.update_animals(.1)
assert animal["mode"] == "flee"

# Animals can enter natural foraging states and pause movement while feeding.
all_animals = game.animals
forage_animal = all_animals[1]
game.animals = [forage_animal]
forage_animal["mode"] = "roam"
forage_animal["timer"] = 0.0
forage_animal["target"] = (forage_animal["x"], forage_animal["y"])
game.player["x"], game.player["y"] = (5000.0, 5000.0)
game.weather = "clear"
game.world_clock = 8.0
random.seed(1)
game.update_animals(.01)
assert forage_animal["mode"] == "forage"
forage_pos = (forage_animal["x"], forage_animal["y"])
game.update_animals(.2)
assert (forage_animal["x"], forage_animal["y"]) == forage_pos
game.animals = all_animals

# Movement accelerates into motion and eases out when controls are released.
game.player["x"], game.player["y"] = (500.0, 1150.0)
game.player["vx"] = game.player["vy"] = 0.0
game.keys = {pygame.K_d}
start_x = game.player["x"]
game.move(.10)
first_velocity = game.player["vx"]
assert game.player["x"] > start_x
assert 0 < first_velocity < game.player["speed"]
game.keys.clear()
game.move(.10)
assert 0 < game.player["vx"] < first_velocity
for _ in range(20):
    game.move(.10)
assert abs(game.player["vx"]) < 1.0

# Exercise each regional atmosphere renderer, not just the starting forest.
game.state = "playing"
for region_x in (500, 1500, 2580):
    game.player['x'], game.player['y'] = region_x, 1150
    game.render()

# Verify separate audio slider values and settings persistence.
game.state = "settings"
game.render()
game.set_audio_slider("music", game.settings_widgets["music"].right)
game.set_audio_slider("sfx", game.settings_widgets["sfx"].x)
assert game.audio.music_volume > 0.9
assert game.audio.sfx_volume < 0.1
game.save_settings()

# Gather a material and verify resource progression is saved.
node = next(item for item in game.gather_nodes if item["type"] == "wood")
game.player["x"], game.player["y"] = node["pos"]
game.interact()
assert node["id"] in game.collected
assert game.resources["wood"] == 1

echo_node = next(item for item in game.gather_nodes if item["type"] == "echo")
game.player["x"], game.player["y"] = echo_node["pos"]
game.interact()
assert echo_node["id"] in game.echoes
game.save(quiet=True)
game.load(quiet=True)
assert node["id"] in game.collected
assert echo_node["id"] in game.echoes
assert game.resources["wood"] == 1

# A regional echo unlocks a shrine's short memory-sequence trial.
zone_zero_echo = next(node for node in echo_nodes if node["zone"] == 0)
game.player["x"], game.player["y"] = zone_zero_echo["pos"]
if zone_zero_echo["id"] not in game.echoes:
    game.interact()
assert zone_zero_echo["id"] in game.echoes
game.player["x"], game.player["y"] = game.beacons[0]["pos"]
game.interact()
assert game.state == "trial"
game.render()
game.update(len(game.beacons[0]["trial"]) * .82 + .3)
assert game.trial_phase == "input"
for rune in game.beacons[0]["trial"]:
    game.answer_trial(rune)
assert 0 in game.activated
assert game.state == "playing"
game.save(quiet=True)
game.load(quiet=True)
assert 0 in game.activated

# The final tree only opens after all three resonance trials are restored.
game.activated = {0, 1, 2}
game.echoes = {node["id"] for node in game.gather_nodes if node["type"] == "echo"}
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

# v4.0 save migration keeps supplies but restarts the replaced shrine mechanic.
SAVE.write_text(json.dumps({
    "version": 5,
    "player": {"x": 500, "y": 1150},
    "shrines": [0],
    "gathered": [0, 14, 30, 45],
    "resources": {"wood": 6, "stone": 4, "herb": 3, "seed": 1},
    "play_time": 120,
    "tutorial_done": True
}), encoding="utf-8")
game.load(quiet=True)
assert game.activated == set()
assert zone_zero_echo["id"] not in game.echoes
assert game.echoes == set()
assert set((0, 14, 30, 45)).issubset(game.collected)
assert game.resources["wood"] == 6

pygame.quit()
print("AETHERFALL 4.6 living-world smoke test: OK")
