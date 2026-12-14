import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import WILDSHIFT as game


class InventoryTests(unittest.TestCase):
    def test_stack_capacity_and_remove(self):
        inv = game.Inventory()
        inv.capacity = 3.0
        self.assertEqual(inv.add("stone", 5), 2)
        self.assertTrue(inv.has("stone", 2))
        self.assertFalse(inv.remove("stone", 3))
        self.assertTrue(inv.remove("stone", 1))
        self.assertEqual(inv.items["stone"], 1)

    def test_crafting_is_transactional_and_buildings_are_separate(self):
        inv = game.Inventory()
        inv.capacity = 80
        for key, amount in {"branch": 3, "stone": 2, "fiber": 2}.items():
            inv.add(key, amount)
        self.assertTrue(inv.craft("stone_axe"))
        self.assertTrue(inv.has("stone_axe"))
        self.assertFalse(inv.craft("campfire"))

    def test_crafting_accounts_for_materials_freed_by_recipe(self):
        inv = game.Inventory()
        inv.capacity = 4.2
        for key, amount in {"branch": 3, "stone": 2, "fiber": 2}.items():
            self.assertEqual(inv.add(key, amount), amount)
        self.assertTrue(inv.craft("stone_axe"))
        self.assertAlmostEqual(inv.weight(), game.ITEMS["stone_axe"][3])

    def test_recipe_catalog_has_no_missing_items(self):
        for result, recipe in game.RECIPES.items():
            self.assertTrue(set(recipe["cost"]).issubset(game.ITEMS), result)
            if result not in game.BUILDINGS:
                self.assertIn(result, game.ITEMS)


class WorldTests(unittest.TestCase):
    def test_seeded_map_is_repeatable(self):
        a = game.World(481516)
        b = game.World(481516)
        self.assertEqual(a.tiles, b.tiles)
        self.assertEqual(a.regions, b.regions)
        self.assertGreater(len(a.props), 250)
        self.assertGreater(len(a.creatures), 10)

    def test_five_regions_and_landmarks_exist(self):
        world = game.World(17)
        self.assertEqual(set(world.REGION_CENTERS), {
            "Herzwiese", "Altforst", "Moorgrund", "Graukamm", "Dämmerstrand"
        })
        self.assertEqual(len(game.SITES), 4)
        self.assertTrue(any(p.kind == "site" for p in world.props))

    def test_material_sources_exist(self):
        kinds = {prop.kind for prop in game.World(481516).props}
        self.assertTrue({"tree_oak", "branch", "stone", "fiber", "fur",
                         "herb", "reed", "resin", "crystal", "driftwood",
                         "flint"}.issubset(kinds))

    def test_solid_props_are_indexed_for_fast_collision_checks(self):
        world = game.World(481516)
        indexed = [prop for group in world.prop_grid.values() for prop in group]
        self.assertTrue(indexed)
        self.assertTrue(all(prop.solid for prop in indexed))
        self.assertEqual({prop.uid for prop in indexed}, {prop.uid for prop in world.props if prop.solid})

    def test_map_boundaries_are_blocked(self):
        world = game.World(23)
        self.assertTrue(world.blocked(-10, 100))
        self.assertTrue(world.blocked(game.MAP_W * game.TILE + 10, 100))


class GameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.game = game.Game()
        cls.game.new_game(tutorial=True, seed=123456)

    @classmethod
    def tearDownClass(cls):
        try:
            cls.game.save_game(quiet=True)
        finally:
            pygame.quit()

    def test_campfire_cooks_fish(self):
        g = self.game
        p = g.player
        p.inventory.capacity = 100
        p.inventory.add("fish", 1)
        fire = game.Building("campfire", 2000, 1500, 50)
        g.world.buildings.append(fire)
        p.x, p.y = fire.x, fire.y
        before = p.inventory.items["cooked_fish"]
        g.interact()
        self.assertEqual(p.inventory.items["fish"], 0)
        self.assertEqual(p.inventory.items["cooked_fish"], before + 1)
        self.assertLess(fire.fuel, 50)
        g.world.buildings.remove(fire)
        p.x, p.y = 74 * game.TILE + 16, 55 * game.TILE + 16

    def test_waterskin_consumes_a_charge(self):
        p = self.game.player
        p.inventory.add("waterskin", 1)
        p.waterskin_water = 2
        p.thirst = 10
        self.game.use_item("waterskin")
        self.assertEqual(p.waterskin_water, 1)
        self.assertEqual(p.thirst, 45)

    def test_restoring_all_sites_unlocks_root_heart(self):
        g = self.game
        previous = set(g.world.completed_sites)
        g.world.completed_sites = {site["id"] for site in game.SITES}
        g.player.x = 74 * game.TILE + 16
        g.player.y = 55 * game.TILE + 16
        g.mode = "play"
        g.interact()
        self.assertEqual(g.mode, "victory")
        g.world.completed_sites = previous
        g.mode = "play"

    def test_site_restoration_consumes_exact_cost(self):
        g = self.game
        site = game.SITES[0]
        g.player.inventory.capacity = 100
        for key, amount in site["cost"].items():
            g.player.inventory.add(key, amount)
        before = dict(g.player.inventory.items)
        g.restore_site(site)
        self.assertIn(site["id"], g.world.completed_sites)
        for key, amount in site["cost"].items():
            self.assertEqual(g.player.inventory.items[key], before[key] - amount)

    def test_save_and_load_round_trip(self):
        g = self.game
        g.player.x = 1800.0
        g.player.y = 1400.0
        g.player.waterskin_water = 2
        self.assertTrue(g.save_game(quiet=True))
        g.player.x = 300.0
        g.player.waterskin_water = 0
        self.assertTrue(g.load_game())
        self.assertAlmostEqual(g.player.x, 1800.0)
        self.assertAlmostEqual(g.player.y, 1400.0)
        self.assertEqual(g.player.waterskin_water, 2)

    def test_major_screens_render_headlessly(self):
        g = self.game
        for mode in ("intro", "menu", "settings", "play", "inventory",
                     "craft", "build", "journal", "map", "pause", "credits", "victory"):
            with self.subTest(mode=mode):
                g.mode = mode
                g.render()
        g.mode = "play"

    def test_original_sprites_are_surfaces(self):
        self.assertIsInstance(game.make_tree("tree_oak", 2), pygame.Surface)
        self.assertIsInstance(game.make_creature("mist_stalker", 1), pygame.Surface)
        self.assertIsInstance(game.make_creature("root_guardian", 2), pygame.Surface)
        self.assertIsInstance(game.make_player_sprite("down", 2), pygame.Surface)

    def test_entry_point_is_preserved(self):
        with open("WILDSHIFT.py", "r", encoding="utf-8") as f:
            source = f.read()
        self.assertTrue(source.rstrip().endswith(
            'if __name__ == "__main__":\n    game = Game()\n    game.run()'
        ))


if __name__ == "__main__":
    unittest.main()
