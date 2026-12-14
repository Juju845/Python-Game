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

    def test_crafting_is_transactional(self):
        inv = game.Inventory()
        inv.capacity = 80
        for key, amount in {"branch": 3, "stone": 2, "fiber": 2}.items():
            inv.add(key, amount)
        self.assertTrue(inv.craft("stone_axe"))
        self.assertTrue(inv.has("stone_axe"))
        self.assertFalse(inv.craft("campfire"))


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
        self.assertTrue(g.save_game(quiet=True))
        g.player.x = 300.0
        self.assertTrue(g.load_game())
        self.assertAlmostEqual(g.player.x, 1800.0)
        self.assertAlmostEqual(g.player.y, 1400.0)

    def test_original_sprites_are_surfaces(self):
        self.assertIsInstance(game.make_tree("tree_oak", 2), pygame.Surface)
        self.assertIsInstance(game.make_creature("mist_stalker", 1), pygame.Surface)
        self.assertIsInstance(game.make_player_sprite("down", 2), pygame.Surface)

    def test_entry_point_is_preserved(self):
        with open("WILDSHIFT.py", "r", encoding="utf-8") as f:
            source = f.read()
        self.assertTrue(source.rstrip().endswith(
            'if __name__ == "__main__":\n    game = Game()\n    game.run()'
        ))


if __name__ == "__main__":
    unittest.main()
