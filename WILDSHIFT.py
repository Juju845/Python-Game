# -*- coding: utf-8 -*-
"""WILDSHIFT – Jenseits des Nebels | MOSSBOUND INTERACTIVE

Eigenständiges 2D-Survival-Abenteuer. Alle Grafiken und Klänge werden zur
Laufzeit erzeugt; benötigt wird nur pygame-ce (oder pygame 2.x).
"""
from __future__ import annotations

import array
import json
import math
import os
import random
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import pygame

TITLE = "WILDSHIFT"
SUBTITLE = "JENSEITS DES NEBELS"
STUDIO = "MOSSBOUND INTERACTIVE"
VERSION = "1.0.0"
BASE_W, BASE_H = 1440, 810
TILE = 32
MAP_W, MAP_H = 150, 112
FPS = 60
SAVE_DIR = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "wildshift"
SAVE_FILE = SAVE_DIR / "expedition.json"
SETTINGS_FILE = SAVE_DIR / "settings.json"

PALETTE = {
    "ink": (10, 18, 15), "panel": (18, 30, 25), "panel_hi": (29, 47, 37),
    "line": (91, 123, 86), "cream": (238, 231, 205), "muted": (164, 174, 151),
    "gold": (226, 190, 113), "mint": (150, 195, 139), "red": (194, 106, 88),
    "blue": (116, 164, 189), "shadow": (5, 12, 9)
}

ITEMS = {
    "wood": ("Hartholz", "Trockenes Holz für Werkzeuge und Lagerbauten.", "material", 1.0, (151, 100, 58)),
    "branch": ("Ast", "Leichtes Holz. Ideal für den Anfang.", "material", 0.3, (162, 119, 72)),
    "stone": ("Stein", "Robuster Stein aus dem Tal.", "material", 1.4, (139, 145, 137)),
    "flint": ("Feuerstein", "Schlägt Funken und schärft Werkzeuge.", "material", 0.5, (184, 177, 154)),
    "fiber": ("Pflanzenfaser", "Zähe Fasern aus Gras und Rinde.", "material", 0.2, (173, 174, 111)),
    "herb": ("Waldkraut", "Duftendes Kraut für Salben und Tee.", "nature", 0.1, (99, 164, 88)),
    "berries": ("Waldbeeren", "Süße Beeren. Stillen den kleinen Hunger.", "food", 0.1, (181, 74, 83)),
    "mushroom": ("Waldpilz", "Ein essbarer Pilz aus feuchten Wäldern.", "food", 0.2, (193, 148, 105)),
    "reed": ("Schilf", "Wächst an stillen Gewässern.", "material", 0.2, (157, 167, 93)),
    "resin": ("Baumharz", "Klebriges Harz, das lange und warm brennt.", "material", 0.2, (204, 139, 57)),
    "crystal": ("Nebelglas", "Ein seltenes Mineral, das im Dunst schimmert.", "rare", 0.6, (116, 190, 183)),
    "driftwood": ("Treibholz", "Vom Wasser geglättetes Holz.", "material", 0.7, (166, 132, 91)),
    "fish": ("Bachforelle", "Frischer Fang aus dem klaren Fluss.", "food", 0.8, (125, 166, 175)),
    "hide": ("Fellstück", "Von natürlich verlorenen Haaren und Fasern gesammelt.", "nature", 0.4, (142, 106, 77)),
    "cooked_fish": ("Gebratene Forelle", "Eine nahrhafte Mahlzeit vom Lagerfeuer.", "food", 0.6, (191, 142, 91)),
    "poultice": ("Kräuterwickel", "Ein einfacher Wickel, der die Gesundheit stärkt.", "medicine", 0.2, (127, 170, 105)),
    "stone_axe": ("Steinbeil", "Zum Fällen kleiner Bäume und Sammeln von Holz.", "tool", 1.8, (155, 124, 92)),
    "stone_pick": ("Steinspitzhacke", "Zum Lösen von Stein und Nebelglas.", "tool", 2.0, (141, 147, 140)),
    "lantern": ("Wanderlaterne", "Ihr warmes Licht hält den Nebel auf Abstand.", "tool", 1.0, (224, 172, 82)),
    "waterskin": ("Feldflasche", "Gesammeltes Wasser für lange Wege.", "tool", 0.5, (106, 146, 156)),
    "backpack": ("Waldläuferrucksack", "Mehr Platz für deine Funde.", "tool", 1.0, (139, 99, 66)),
}

RECIPES = {
    "stone_axe": {"cost": {"branch": 3, "stone": 2, "fiber": 2}, "desc": "Ein zuverlässiges Steinbeil."},
    "stone_pick": {"cost": {"branch": 3, "stone": 3, "fiber": 1}, "desc": "Für Felsen und seltene Mineralien."},
    "lantern": {"cost": {"wood": 2, "flint": 1, "resin": 2}, "desc": "Eine tragbare Lichtquelle gegen den Dunst."},
    "waterskin": {"cost": {"fiber": 4, "hide": 2}, "desc": "Speichert Wasser für unterwegs."},
    "backpack": {"cost": {"fiber": 6, "hide": 3}, "desc": "Erhöht die Tragkapazität."},
    "poultice": {"cost": {"herb": 3, "fiber": 1}, "desc": "Stellt einen Teil deiner Gesundheit wieder her."},
    "campfire": {"cost": {"wood": 5, "stone": 3, "flint": 1}, "desc": "Wärme, Licht und ein sicherer Rastplatz."},
    "workbench": {"cost": {"wood": 8, "stone": 3, "fiber": 4}, "desc": "Ein Platz für fortgeschrittenes Handwerk."},
    "shelter": {"cost": {"wood": 10, "fiber": 6, "reed": 2}, "desc": "Schützt vor Regen und lässt dich schlafen."},
    "ward_lamp": {"cost": {"wood": 4, "crystal": 2, "resin": 2}, "desc": "Ein dauerhaftes Licht gegen Nebelwesen."},
}
BUILDINGS = ("campfire", "workbench", "shelter", "ward_lamp")
BUILD_NAMES = {"campfire": "Lagerfeuer", "workbench": "Werkbank", "shelter": "Unterstand", "ward_lamp": "Bannlaterne"}

SITES = [
    {"id": "elderroot", "name": "Elderroot-Hain", "region": "Altforst",
     "x": 29, "y": 23, "desc": "Der alte Hain braucht neues Leben. Entferne den Dunst aus seinen Wurzeln.",
     "cost": {"wood": 5, "herb": 3, "crystal": 1}},
    {"id": "mirewell", "name": "Moorquell", "region": "Moorgrund",
     "x": 28, "y": 88, "desc": "Die Quelle ist versiegt. Bringe Schilf, Kräuter und Harz zurück.",
     "cost": {"reed": 4, "herb": 3, "resin": 2}},
    {"id": "stonewatch", "name": "Steinwacht", "region": "Graukamm",
     "x": 121, "y": 23, "desc": "Die alte Höhenwarte muss wieder leuchten.",
     "cost": {"stone": 6, "flint": 2, "wood": 2}},
    {"id": "tideglass", "name": "Tideglas-Küste", "region": "Dämmerstrand",
     "x": 123, "y": 88, "desc": "Erneuere das Küstenfeuer und gib den Zugvögeln Orientierung.",
     "cost": {"driftwood": 4, "stone": 3, "fish": 2}},
]


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(t):
    return t * t * (3.0 - 2.0 * t)


def distance(x1, y1, x2, y2):
    return math.hypot(x2 - x1, y2 - y1)


def smooth_noise(width, height, step, seed):
    """Deterministisches, weich interpoliertes Rauschfeld für die Weltkarte."""
    rng = random.Random(seed)
    gw, gh = width // step + 2, height // step + 2
    grid = [[rng.random() for _ in range(gw)] for _ in range(gh)]
    out = [[0.0] * width for _ in range(height)]
    for y in range(height):
        gy, fy = divmod(y, step)
        fy = smoothstep(fy / step)
        for x in range(width):
            gx, fx = divmod(x, step)
            fx = smoothstep(fx / step)
            a = lerp(grid[gy][gx], grid[gy][gx + 1], fx)
            b = lerp(grid[gy + 1][gx], grid[gy + 1][gx + 1], fx)
            out[y][x] = lerp(a, b, fy)
    return out


class Inventory:
    """Inventar mit Stapelgrenzen, Traglast und nachvollziehbaren Transaktionen."""
    def __init__(self):
        self.items = {key: 0 for key in ITEMS}
        self.capacity = 30.0

    def add(self, key, amount=1):
        if key not in ITEMS or amount <= 0:
            return 0
        weight = ITEMS[key][3]
        room = max(0.0, self.capacity - self.weight())
        accepted = min(int(amount), int((room + 1e-8) / weight)) if weight else int(amount)
        self.items[key] += accepted
        return accepted

    def remove(self, key, amount=1):
        if key not in self.items or amount <= 0 or self.items[key] < amount:
            return False
        self.items[key] -= amount
        return True

    def has(self, key, amount=1):
        return self.items.get(key, 0) >= amount

    def weight(self):
        return sum(self.items[k] * ITEMS[k][3] for k in ITEMS)

    def total_items(self):
        return sum(self.items.values())

    def can_craft(self, recipe):
        return all(self.has(k, n) for k, n in RECIPES[recipe]["cost"].items())

    def craft(self, recipe):
        if recipe not in RECIPES or recipe in BUILDINGS or not self.can_craft(recipe):
            return False
        materials_weight = sum(ITEMS[key][3] * amount for key, amount in RECIPES[recipe]["cost"].items())
        if recipe not in ITEMS or self.weight() - materials_weight + ITEMS[recipe][3] > self.capacity:
            return False
        for key, amount in RECIPES[recipe]["cost"].items():
            self.remove(key, amount)
        self.add(recipe, 1)
        return True


@dataclass
class WorldProp:
    uid: str
    kind: str
    x: float
    y: float
    amount: int = 1
    radius: float = 0.0
    solid: bool = False
    depleted: bool = False


@dataclass
class Creature:
    kind: str
    x: float
    y: float
    home_x: float
    home_y: float
    phase: float = 0.0
    vx: float = 0.0
    vy: float = 0.0
    mood: str = "wander"
    cooldown: float = 0.0
    discovered: bool = False


@dataclass
class Building:
    kind: str
    x: float
    y: float
    fuel: float = 0.0


@dataclass
class Player:
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    direction: str = "down"
    walk: float = 0.0
    health: float = 100.0
    stamina: float = 100.0
    hunger: float = 92.0
    thirst: float = 88.0
    warmth: float = 92.0
    lantern_fuel: float = 100.0
    waterskin_water: int = 0
    lantern_on: bool = False
    inventory: Inventory = field(default_factory=Inventory)


class World:
    """Seed-basierte, neu entworfene Karte mit fünf Biomen und handgesetzten Orten."""
    REGION_CENTERS = {
        "Herzwiese": (74, 55),
        "Altforst": (29, 23),
        "Moorgrund": (28, 88),
        "Graukamm": (121, 23),
        "Dämmerstrand": (123, 88),
    }

    def __init__(self, seed):
        self.seed = int(seed)
        self.rng = random.Random(seed)
        self.tiles = []
        self.regions = []
        self.props = []
        self.creatures = []
        self.buildings = []
        self.discovered = set()
        self.completed_sites = set()
        self.depleted = set()
        self.generate()

    def region_at(self, x, y):
        return min(self.REGION_CENTERS, key=lambda n: distance(x, y, *self.REGION_CENTERS[n]))

    def generate(self):
        n1 = smooth_noise(MAP_W, MAP_H, 17, self.seed)
        n2 = smooth_noise(MAP_W, MAP_H, 8, self.seed + 11)
        n3 = smooth_noise(MAP_W, MAP_H, 4, self.seed + 29)
        self.tiles, self.regions = [], []
        for y in range(MAP_H):
            trow, rrow = [], []
            for x in range(MAP_W):
                region = self.region_at(x, y)
                e = n1[y][x] * .53 + n2[y][x] * .31 + n3[y][x] * .16
                edge = min(x, y, MAP_W - 1 - x, MAP_H - 1 - y)
                if edge < 3 or (e < .17 and distance(x, y, 72, 53) > 15):
                    tile = "water"
                elif region == "Graukamm":
                    tile = "rock" if e > .48 else ("dirt" if e > .37 else "moss")
                elif region == "Moorgrund":
                    tile = "mud" if e > .43 else ("water" if e < .24 and distance(x, y, 27, 88) > 10 else "moss")
                elif region == "Dämmerstrand":
                    tile = "sand" if e > .24 else "water"
                elif region == "Altforst":
                    tile = "dark" if e > .29 else "moss"
                else:
                    tile = "grass" if e > .24 else "dirt"
                # Ein mäandernder Bach verbindet die Lichtungen; der alte Steinbogen ist eine Furt.
                river_x = 74 + int(13 * math.sin(y / 11.5)) + int(4 * math.sin(y / 4.7))
                if abs(x - river_x) <= 1 and not (49 <= y <= 59):
                    tile = "water"
                trow.append(tile)
                rrow.append(region)
            self.tiles.append(trow)
            self.regions.append(rrow)

        # Wege werden als kleine, organische Pfade zwischen Lager und den vier Außenregionen angelegt.
        hub = (74, 55)
        for site in SITES:
            self._paint_path(hub, (site["x"], site["y"]))
        # Die Furt verbindet beide Ufer sicher.
        for yy in range(48, 62):
            for xx in range(70, 79):
                if 0 <= yy < MAP_H and 0 <= xx < MAP_W:
                    self.tiles[yy][xx] = "dirt"

        self.spawn_props()
        self.prop_grid = {}
        for prop in self.props:
            if prop.solid:
                cell = (int(prop.x // TILE), int(prop.y // TILE))
                self.prop_grid.setdefault(cell, []).append(prop)
        self.spawn_creatures()

    def _paint_path(self, start, end):
        steps = int(distance(*start, *end) * 2)
        for i in range(steps + 1):
            t = i / max(1, steps)
            x = int(lerp(start[0], end[0], t))
            y = int(lerp(start[1], end[1], t))
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    xx, yy = x + ox, y + oy
                    if 1 <= xx < MAP_W - 1 and 1 <= yy < MAP_H - 1:
                        if self.tiles[yy][xx] != "water" or (ox == 0 and oy == 0):
                            self.tiles[yy][xx] = "dirt"

    def spawn_props(self):
        rng = self.rng
        for y in range(3, MAP_H - 3):
            for x in range(3, MAP_W - 3):
                region = self.regions[y][x]
                tile = self.tiles[y][x]
                if tile == "water" or rng.random() > .052:
                    continue
                roll = rng.random()
                kind = None
                if region == "Altforst":
                    kind = "tree_pine" if roll < .35 else ("tree_oak" if roll < .64 else
                           ("berry" if roll < .76 else ("herb" if roll < .86 else ("branch" if roll < .96 else "fur"))))
                elif region == "Moorgrund":
                    kind = "reed" if roll < .31 else ("tree_willow" if roll < .47 else
                           ("mushroom" if roll < .68 else ("herb" if roll < .86 else "resin")))
                elif region == "Graukamm":
                    kind = "stone" if roll < .09 else ("fiber" if roll < .15 else ("rock" if roll < .48 else ("crystal" if roll < .57 else
                           ("tree_pine" if roll < .77 else ("branch" if roll < .88 else "flint")))))
                elif region == "Dämmerstrand":
                    kind = "stone" if roll < .08 else ("fiber" if roll < .15 else ("driftwood" if roll < .42 else ("rock" if roll < .65 else
                           ("reed" if roll < .8 else ("herb" if roll < .92 else "flint")))))
                else:
                    kind = "stone" if roll < .08 else ("fiber" if roll < .16 else ("tree_oak" if roll < .31 else ("berry" if roll < .48 else
                           ("herb" if roll < .68 else ("branch" if roll < .84 else "rock")))))
                if not kind:
                    continue
                # Kein dichter Bewuchs direkt an Wegen, Orten oder am Startlager.
                if tile == "dirt" and rng.random() < .76:
                    continue
                if distance(x, y, 74, 55) < 5:
                    continue
                solid = kind.startswith("tree_") or kind == "rock"
                radius = 23 if kind.startswith("tree_") else (17 if kind == "rock" else 0)
                amount = {"tree_oak": 1, "tree_pine": 1, "tree_willow": 1, "rock": 2,
                          "berry": 3, "herb": 2, "mushroom": 2, "reed": 3,
                          "branch": 2, "fiber": 3, "stone": 1, "resin": 2, "crystal": 1, "driftwood": 2, "flint": 1, "fur": 2}.get(kind, 1)
                uid = f"{x}:{y}:{kind}"
                self.props.append(WorldProp(uid, kind, x * TILE + 16, y * TILE + 16, amount, radius, solid))
        # Een paar klare landmarks voor herkenning und Orientierung.
        for site in SITES:
            sx, sy = site["x"] * TILE + 16, site["y"] * TILE + 16
            self.props.append(WorldProp("site:" + site["id"], "site", sx, sy, 0, 0, False))
        self.props.append(WorldProp("hub:camp", "old_camp", 74 * TILE + 16, 55 * TILE + 16, 0, 0, False))

    def spawn_creatures(self):
        rng = self.rng
        packs = [
            ("deer", "Altforst", 5), ("fox", "Altforst", 3), ("rabbit", "Herzwiese", 5),
            ("boar", "Moorgrund", 3), ("owl", "Graukamm", 3), ("wolf", "Altforst", 2),
            ("rabbit", "Dämmerstrand", 2), ("deer", "Dämmerstrand", 2),
        ]
        for kind, region, count in packs:
            cx, cy = self.REGION_CENTERS[region]
            for i in range(count):
                x = (cx + rng.randint(-10, 10)) * TILE + 16
                y = (cy + rng.randint(-9, 9)) * TILE + 16
                self.creatures.append(Creature(kind, x, y, x, y, rng.random() * 6.28))

    def tile_at(self, px, py):
        tx, ty = int(px // TILE), int(py // TILE)
        if tx < 0 or ty < 0 or tx >= MAP_W or ty >= MAP_H:
            return "water"
        return self.tiles[ty][tx]

    def blocked(self, px, py, radius=11):
        points = ((px - radius, py), (px + radius, py), (px, py - radius), (px, py + radius))
        if any(self.tile_at(x, y) == "water" for x, y in points):
            return True
        cell_x, cell_y = int(px // TILE), int(py // TILE)
        for cy in range(cell_y - 2, cell_y + 3):
            for cx in range(cell_x - 2, cell_x + 3):
                for prop in self.prop_grid.get((cx, cy), ()):
                    if not prop.depleted and distance(px, py, prop.x, prop.y) < prop.radius + radius:
                        return True
        for b in self.buildings:
            if b.kind in ("workbench", "shelter") and distance(px, py, b.x, b.y) < 27 + radius:
                return True
        return False

    def discover_near(self, px, py, radius=9):
        tx, ty = int(px // TILE), int(py // TILE)
        for y in range(max(0, ty - radius), min(MAP_H, ty + radius + 1)):
            for x in range(max(0, tx - radius), min(MAP_W, tx + radius + 1)):
                if (x - tx) ** 2 + (y - ty) ** 2 <= radius * radius:
                    self.discovered.add((x, y))


def make_tile(kind, variant=0):
    """Kleine handgemalte Bodenkacheln mit Lichtflecken, Halmen und Steindetails."""
    rng = random.Random((hash(kind) & 0xFFFF) + variant * 151)
    s = pygame.Surface((TILE, TILE))
    colors = {
        "grass": [(53, 91, 48), (58, 96, 51), (49, 85, 45)],
        "dark": [(30, 67, 45), (34, 73, 47), (28, 61, 43)],
        "dirt": [(111, 91, 62), (119, 97, 65), (104, 85, 59)],
        "sand": [(174, 157, 111), (184, 166, 118), (166, 149, 105)],
        "moss": [(63, 83, 55), (68, 89, 58), (58, 77, 52)],
        "mud": [(83, 83, 61), (91, 88, 65), (76, 77, 58)],
        "rock": [(90, 99, 91), (98, 106, 97), (83, 92, 85)],
        "water": [(40, 88, 100), (43, 96, 107), (36, 80, 95)],
    }
    base = colors[kind][variant % len(colors[kind])]
    s.fill(base)
    for _ in range(34):
        x, y = rng.randrange(TILE), rng.randrange(TILE)
        if kind == "water":
            col = rng.choice([(57, 118, 126), (31, 74, 91), (84, 139, 139)])
            pygame.draw.line(s, col, (x, y), (min(31, x + rng.randrange(2, 8)), y), 1)
        elif kind in ("rock", "dirt", "sand", "mud"):
            col = tuple(clamp(c + rng.randint(-18, 18), 0, 255) for c in base)
            pygame.draw.circle(s, col, (x, y), rng.choice((1, 1, 2)))
        else:
            col = rng.choice([(86, 126, 67), (39, 78, 45), (119, 145, 78), (35, 75, 43)])
            pygame.draw.line(s, col, (x, y), (x + rng.choice((-2, -1, 1, 2)), y - rng.randrange(2, 6)), 1)
    if kind == "water":
        pygame.draw.line(s, (113, 162, 163), (4, 8 + variant % 4), (13, 8 + variant % 4), 1)
        pygame.draw.line(s, (92, 146, 151), (20, 23), (28, 23), 1)
    if kind == "grass":
        for x, y in ((5, 21), (24, 7), (15, 29)):
            pygame.draw.line(s, (122, 155, 86), (x, y), (x + 2, y - 5), 1)
    if kind == "moss":
        pygame.draw.circle(s, (89, 117, 68), (8 + variant * 3 % 16, 10 + variant * 5 % 13), 4, 1)
    return s


def make_tree(kind, variant=0):
    """Mehrschichtige Baumkrone, sichtbarer Stamm und seitliches Abendlicht."""
    rng = random.Random(variant + len(kind) * 97)
    s = pygame.Surface((92, 116), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (2, 12, 7, 95), (9, 100, 74, 13))
    pygame.draw.line(s, (81, 52, 33), (45, 70), (39, 105), 11)
    pygame.draw.line(s, (151, 102, 57), (42, 75), (39, 101), 3)
    pygame.draw.line(s, (102, 66, 39), (46, 89), (58, 104), 4)
    if kind == "tree_pine":
        for i, (cy, half, col) in enumerate(((15, 29, (24, 74, 52)), (36, 37, (29, 91, 59)), (59, 43, (37, 108, 65)))):
            pygame.draw.polygon(s, (15, 49, 40), [(46, cy - 15), (46-half, cy+35), (46+half, cy+35)])
            pygame.draw.polygon(s, col, [(44, cy - 10), (46-half+8, cy+27), (48+half-8, cy+27)])
            pygame.draw.line(s, (112, 159, 93), (43, cy), (46-half+13, cy+25), 2)
        for _ in range(25):
            x, y = rng.randrange(16, 78), rng.randrange(7, 88)
            pygame.draw.line(s, rng.choice([(83, 141, 81), (46, 119, 75)]), (x, y), (x-3, y+5), 1)
    else:
        palette = ([(97, 68, 43), (136, 91, 49), (177, 121, 59), (207, 151, 77)] if kind == "tree_autumn"
                   else ([(37, 74, 45), (45, 101, 55), (68, 131, 67), (113, 157, 84)] if kind != "tree_willow"
                         else [(40, 78, 55), (58, 108, 70), (83, 133, 80), (132, 164, 105)]))
        clusters = [(44, 34, 25), (22, 50, 20), (67, 50, 22), (33, 68, 21), (57, 69, 22), (46, 53, 26)]
        for cx, cy, r in clusters:
            pygame.draw.circle(s, (14, 43, 29), (cx+3, cy+4), r)
        for cx, cy, r in clusters:
            pygame.draw.circle(s, palette[0], (cx, cy), r)
        for cx, cy, r in clusters:
            pygame.draw.circle(s, palette[1], (cx-3, cy-4), int(r*.78))
            pygame.draw.circle(s, palette[2], (cx-6, cy-7), int(r*.48))
        for _ in range(85):
            cx, cy, r = rng.choice(clusters)
            x, y = cx + rng.randint(-r//2, r//2), cy + rng.randint(-r//2, r//2)
            pygame.draw.ellipse(s, rng.choice(palette[1:]), (x, y, rng.choice((2, 3, 4)), 2))
        if kind == "tree_willow":
            for x in (13, 26, 66, 78):
                pygame.draw.line(s, (104, 143, 82), (x, 43), (x-4, 91), 3)
    return s


def make_rock(variant=0):
    s = pygame.Surface((58, 46), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (0, 0, 0, 70), (5, 35, 49, 9))
    pygame.draw.polygon(s, (56, 67, 65), [(5, 32), (9, 17), (23, 5), (42, 9), (54, 25), (48, 37), (15, 39)])
    pygame.draw.polygon(s, (129, 139, 128), [(10, 27), (14, 17), (24, 8), (40, 12), (31, 26)])
    pygame.draw.polygon(s, (91, 104, 98), [(31, 26), (40, 12), (52, 25), (46, 35), (23, 37)])
    pygame.draw.line(s, (178, 181, 153), (17, 18), (26, 10), 2)
    if variant % 2:
        pygame.draw.line(s, (56, 93, 88), (29, 15), (39, 29), 2)
    return s


def make_player_sprite(direction="down", frame=0):
    s = pygame.Surface((46, 62), pygame.SRCALPHA)
    bob = (0, 1, 0, -1)[frame % 4]
    pygame.draw.ellipse(s, (0, 0, 0, 80), (6, 51, 34, 9))
    # Beine und Stiefel
    for i, x in enumerate((16, 27)):
        swing = (2, -1, -2, 1)[(frame + i * 2) % 4]
        pygame.draw.line(s, (51, 57, 49), (x, 39+bob), (x+swing, 53+bob), 6)
        pygame.draw.line(s, (105, 76, 52), (x+swing, 51+bob), (x+swing+2, 56+bob), 5)
    # Rucksack und Mantel
    pygame.draw.ellipse(s, (103, 70, 45), (9, 20+bob, 28, 28))
    pygame.draw.ellipse(s, (60, 99, 72), (10, 19+bob, 26, 25))
    pygame.draw.polygon(s, (115, 153, 99), [(14, 22+bob), (31, 21+bob), (34, 39+bob), (13, 40+bob)])
    pygame.draw.line(s, (207, 178, 116), (22, 23+bob), (22, 42+bob), 2)
    pygame.draw.rect(s, (120, 81, 51), (7, 27+bob, 7, 15), border_radius=3)
    # Kopf, Haare und Gesicht
    pygame.draw.circle(s, (218, 179, 143), (23, 14+bob), 9)
    pygame.draw.arc(s, (65, 45, 31), (13, 5+bob, 20, 17), math.pi, math.tau, 5)
    if direction == "down":
        pygame.draw.circle(s, (42, 36, 30), (19, 15+bob), 1)
        pygame.draw.circle(s, (42, 36, 30), (27, 15+bob), 1)
    elif direction == "left":
        pygame.draw.circle(s, (42, 36, 30), (18, 15+bob), 1)
    elif direction == "right":
        pygame.draw.circle(s, (42, 36, 30), (28, 15+bob), 1)
    else:
        pygame.draw.ellipse(s, (82, 55, 37), (14, 6+bob, 18, 16))
    # Kleine Umhängetasche
    pygame.draw.rect(s, (155, 106, 59), (30, 31+bob, 8, 10), border_radius=2)
    pygame.draw.line(s, (231, 191, 124), (31, 31+bob), (37, 31+bob), 1)
    return s


def make_creature(kind, frame=0):
    sizes = {"deer": (68, 58), "fox": (58, 42), "rabbit": (42, 34), "boar": (60, 46),
             "owl": (42, 46), "wolf": (62, 44), "mist_stalker": (66, 82), "root_guardian": (104, 124)}
    w, h = sizes.get(kind, (52, 44))
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    bob = (0, 1, 2, 1)[frame % 4]
    if kind in ("deer", "fox", "rabbit", "boar", "wolf"):
        if kind == "deer":
            body, shade = (151, 104, 63), (91, 61, 43)
            pygame.draw.ellipse(s, shade, (8, h-13, w-15, 9))
            for x in (17, 28, 44, 53):
                pygame.draw.line(s, shade, (x, 32+bob), (x+(frame%3-1), h-10), 4)
                pygame.draw.line(s, (200, 159, 111), (x-1, 37+bob), (x-1, h-13), 1)
            pygame.draw.ellipse(s, body, (8, 17+bob, 43, 23))
            pygame.draw.ellipse(s, (207, 166, 113), (14, 20+bob, 29, 13))
            pygame.draw.polygon(s, body, [(39, 25+bob), (48, 4+bob), (57, 8+bob), (54, 31+bob)])
            pygame.draw.circle(s, (180, 129, 82), (56, 9+bob), 8)
            pygame.draw.ellipse(s, (237, 211, 170), (55, 12+bob, 11, 5))
            pygame.draw.line(s, (105, 78, 50), (53, 4+bob), (48, -1+bob), 2)
            pygame.draw.line(s, (105, 78, 50), (55, 4+bob), (61, -2+bob), 2)
            for x, y in ((18, 23), (26, 21), (34, 25), (22, 31)):
                pygame.draw.circle(s, (245, 220, 182), (x, y+bob), 2)
            pygame.draw.circle(s, (26, 23, 19), (58, 8+bob), 1)
        elif kind == "fox":
            pygame.draw.ellipse(s, (0,0,0,70), (4,31,49,7))
            pygame.draw.ellipse(s, (171, 83, 43), (7, 13+bob, 39, 20))
            pygame.draw.ellipse(s, (233, 139, 65), (10, 14+bob, 31, 13))
            pygame.draw.ellipse(s, (232, 224, 201), (17, 24+bob, 24, 7))
            pygame.draw.ellipse(s, (191, 85, 43), (1, 16+bob, 18, 12))
            pygame.draw.polygon(s, (213, 106, 48), [(42,19+bob),(50,7+bob),(56,21+bob)])
            pygame.draw.polygon(s, (239, 177, 120), [(47,18+bob),(54,14+bob),(56,22+bob)])
            pygame.draw.circle(s, (245, 238, 221), (55, 23+bob), 3)
            pygame.draw.circle(s, (26, 23, 20), (49, 17+bob), 1)
            pygame.draw.ellipse(s, (238, 222, 194), (0, 15+bob, 14, 12))
            pygame.draw.ellipse(s, (120, 57, 42), (1, 20+bob, 8, 6))
            for x in (15, 23, 36, 43):
                pygame.draw.line(s, (100, 57, 38), (x, 28+bob), (x, 35+bob), 3)
        elif kind == "rabbit":
            pygame.draw.ellipse(s, (0,0,0,60), (3,25,36,6))
            pygame.draw.ellipse(s, (150,145,131), (4,12+bob,25,17))
            pygame.draw.ellipse(s, (216,210,193), (7,10+bob,20,13))
            pygame.draw.circle(s, (201,194,177), (29,16+bob), 7)
            pygame.draw.ellipse(s, (198,187,172), (25,0+bob,5,15))
            pygame.draw.ellipse(s, (229,211,197), (30,2+bob,5,13))
            pygame.draw.circle(s, (248,246,233), (11,18+bob), 4)
            pygame.draw.circle(s, (35,30,27), (31,15+bob), 1)
            pygame.draw.circle(s, (192,111,118), (35,18+bob), 2)
        elif kind == "boar":
            pygame.draw.ellipse(s, (0,0,0,70), (4,34,52,7))
            pygame.draw.ellipse(s, (76,61,51), (6,11+bob,43,27))
            pygame.draw.ellipse(s, (129,95,67), (9,12+bob,35,18))
            pygame.draw.ellipse(s, (152,118,86), (37,18+bob,21,15))
            pygame.draw.polygon(s, (76,61,51), [(43,13+bob),(44,5+bob),(51,14+bob)])
            pygame.draw.polygon(s, (76,61,51), [(52,15+bob),(59,9+bob),(59,20+bob)])
            pygame.draw.ellipse(s, (204,181,154), (51,25+bob,9,6))
            pygame.draw.circle(s, (31,25,22), (51,19+bob), 2)
            for x in (15,25,40,49):
                pygame.draw.line(s, (67,52,43), (x,32+bob), (x,41), 4)
        else:  # wolf
            pygame.draw.ellipse(s, (0,0,0,70), (4,33,53,7))
            pygame.draw.polygon(s, (57,66,71), [(2,14),(14,17),(10,32),(0,32)])
            pygame.draw.ellipse(s, (77,87,91), (8,13+bob,37,22))
            pygame.draw.ellipse(s, (151,157,151), (14,18+bob,25,11))
            pygame.draw.circle(s, (104,113,115), (46,18+bob), 9)
            pygame.draw.polygon(s, (55,63,69), [(41,13+bob),(42,3+bob),(48,12+bob)])
            pygame.draw.polygon(s, (55,63,69), [(49,13+bob),(57,5+bob),(57,18+bob)])
            pygame.draw.polygon(s, (172,166,148), [(49,22+bob),(61,25+bob),(51,29+bob)])
            pygame.draw.circle(s, (228,190,97), (48,17+bob), 2)
            for x in (13,22,36,43):
                pygame.draw.line(s, (54,62,68), (x,30+bob), (x,40), 4)
    elif kind == "owl":
        pygame.draw.ellipse(s, (0,0,0,55), (4,38,34,6))
        pygame.draw.ellipse(s, (85,67,52), (5,8,32,34))
        pygame.draw.ellipse(s, (151,116,79), (10,15,22,23))
        pygame.draw.polygon(s, (102,75,52), [(7,13),(6,2),(17,10)])
        pygame.draw.polygon(s, (102,75,52), [(25,10),(36,2),(33,15)])
        for x in (15,27):
            pygame.draw.circle(s, (237,210,144), (x,20), 6)
            pygame.draw.circle(s, (31,29,25), (x,20), 2)
        pygame.draw.polygon(s, (224,167,78), [(19,25),(23,31),(26,25)])
        pygame.draw.line(s, (174,139,92), (9,32), (2,37), 3)
        pygame.draw.line(s, (174,139,92), (31,32), (38,37), 3)
    elif kind == "mist_stalker":
        pygame.draw.ellipse(s, (68,91,99,110), (7,53,52,20))
        pygame.draw.polygon(s, (30,47,51,230), [(13,63),(18,28),(22,18),(33,8),(47,16),(55,38),(61,66),(49,58),(43,75),(32,64),(23,79)])
        pygame.draw.ellipse(s, (71,106,108,210), (16,20,37,42))
        pygame.draw.polygon(s, (43,67,70), [(22,26),(12,4),(30,17)])
        pygame.draw.polygon(s, (43,67,70), [(45,18),(57,2),(52,30)])
        pygame.draw.circle(s, (194,204,154), (29,34), 3)
        pygame.draw.circle(s, (194,204,154), (43,34), 3)
        pygame.draw.line(s, (108,151,143), (31,47), (42,47), 1)
    else:  # Wurzelhüter
        pygame.draw.ellipse(s, (0,0,0,75), (9,108,86,13))
        pygame.draw.polygon(s, (58,74,46), [(35,100),(22,73),(29,49),(39,25),(57,14),(75,33),(83,68),(70,101)])
        pygame.draw.polygon(s, (103,118,70), [(40,91),(34,56),(45,33),(58,24),(69,41),(72,76),(63,100)])
        pygame.draw.line(s, (79,52,34), (45,76), (24,110), 9)
        pygame.draw.line(s, (79,52,34), (67,76), (88,110), 9)
        pygame.draw.polygon(s, (45,65,48), [(38,33),(23,5),(43,21),(56,2),(66,24),(84,9),(73,39)])
        pygame.draw.circle(s, (217,183,103), (48,48), 4)
        pygame.draw.circle(s, (217,183,103), (66,48), 4)
        for x,y in ((42,66),(57,76),(70,62),(35,88)):
            pygame.draw.line(s, (143,155,91), (x,y), (x+7,y-5), 2)
    return s


def make_icon(key, size=34):
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    color = ITEMS.get(key, ("", "", "", 1, (180,180,180)))[4]
    pygame.draw.ellipse(s, (0,0,0,65), (4,size-9,size-8,7))
    if key in ("wood", "branch", "driftwood"):
        pygame.draw.line(s, (88,57,38), (7,size-9), (size-8,8), 8)
        pygame.draw.line(s, color, (8,size-10), (size-9,7), 4)
        pygame.draw.circle(s, (220,181,116), (size-10,9), 3)
    elif key in ("stone","flint","crystal"):
        pygame.draw.polygon(s, color, [(5,size-8),(9,12),(18,4),(size-5,10),(size-8,size-10)])
        pygame.draw.polygon(s, tuple(min(255,c+38) for c in color), [(9,13),(18,5),(18,19),(8,25)])
        if key=="crystal":
            pygame.draw.line(s,(211,246,226),(18,5),(18,size-8),2)
    elif key in ("herb","fiber","reed","resin"):
        for i in range(3):
            x=10+i*7
            pygame.draw.line(s, color, (x,size-7),(x-3-i*2,8+i*2),3)
            pygame.draw.ellipse(s, tuple(min(255,c+25) for c in color),(x-9,10+i*4,11,6))
    elif key in ("berries","mushroom"):
        if key=="berries":
            for p in ((11,19),(20,12),(25,23),(15,26)):
                pygame.draw.circle(s,color,p,5)
                pygame.draw.circle(s,(240,162,149),(p[0]-2,p[1]-2),1)
            pygame.draw.line(s,(79,132,64),(17,16),(21,7),2)
        else:
            pygame.draw.ellipse(s,(224,209,176),(8,17,19,12))
            pygame.draw.arc(s,color,(4,4,27,24),math.pi,math.tau,8)
            pygame.draw.circle(s,(245,231,211),(12,13),2)
    elif key=="fish" or key=="cooked_fish":
        pygame.draw.ellipse(s,color,(4,10,26,15))
        pygame.draw.polygon(s,color,[(25,17),(33,9),(33,25)])
        pygame.draw.circle(s,(24,29,26),(10,16),2)
        pygame.draw.line(s,(229,216,184),(12,12),(25,22),1)
    elif key in ("stone_axe","stone_pick"):
        pygame.draw.line(s,(105,69,42),(17,10),(17,30),5)
        if key=="stone_axe":
            pygame.draw.polygon(s,color,[(16,8),(28,5),(30,16),(17,17)])
        else:
            pygame.draw.line(s,color,(10,10),(26,10),5)
    elif key in ("lantern","waterskin","backpack"):
        pygame.draw.rect(s,color,(9,7,17,22),border_radius=5)
        pygame.draw.rect(s,(226,206,149),(13,11,9,13),border_radius=3)
        pygame.draw.arc(s,(229,204,147),(12,2,12,12),math.pi,math.tau,2)
    else:
        pygame.draw.circle(s,color,(size//2,size//2),11)
    return s


class Audio:
    """Eigenständiger, zurückhaltender Ambient-Sound und kurze synthetische Effekte."""
    RATE = 22050

    def __init__(self, settings):
        self.enabled = True
        self.settings = settings
        self.ok = False
        self.sounds = {}
        self.music = None
        self.channel = None
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(frequency=self.RATE, size=-16, channels=1, buffer=512)
            self.ok = pygame.mixer.get_init() is not None
            if self.ok:
                self.build()
                self.apply()
        except pygame.error:
            self.ok = False

    def make_tone(self, f0, f1, duration, volume=.3, noise=0.0):
        n = max(1, int(self.RATE * duration))
        buf = array.array("h")
        phase = 0.0
        rng = random.Random(int(f0 * 100 + duration * 17))
        for i in range(n):
            p = i / n
            freq = f0 + (f1 - f0) * p
            phase += 2 * math.pi * max(1, freq) / self.RATE
            env = min(1.0, i / 180) * (1.0 - p) ** 1.35
            v = math.sin(phase) * (1-noise) + rng.uniform(-1,1)*noise
            buf.append(int(clamp(v * volume * env, -1, 1) * 32767))
        return buf

    def build(self):
        specs = {
            "pickup": self.make_tone(420, 680, .15, .22),
            "craft": self.make_tone(190, 330, .28, .25) + self.make_tone(330, 470, .18, .18),
            "step": self.make_tone(90, 50, .07, .14, .7),
            "click": self.make_tone(360, 290, .055, .15),
            "warn": self.make_tone(115, 75, .42, .20, .15),
            "site": self.make_tone(180, 260, .32, .20) + self.make_tone(260, 360, .34, .18),
            "hurt": self.make_tone(130, 65, .22, .24, .45),
        }
        for key, samples in specs.items():
            try:
                self.sounds[key] = pygame.mixer.Sound(buffer=samples.tobytes())
            except pygame.error:
                pass
        # Tiefer, langsamer Akkordteppich – keine schrillen hohen Töne.
        n = self.RATE * 8
        chord = (55.0, 65.4, 82.4, 110.0)
        data = array.array("h")
        for i in range(n):
            t = i / self.RATE
            fade = min(1.0, t * 1.4, (8.0-t) * 1.4)
            val = sum(math.sin(2*math.pi*f*t + j*.12) for j,f in enumerate(chord)) / 9.0
            val += .035 * math.sin(2*math.pi*27.5*t)
            data.append(int(clamp(val * fade * .20, -1, 1) * 32767))
        try:
            self.music = pygame.mixer.Sound(buffer=data.tobytes())
            self.channel = pygame.mixer.Channel(0)
            self.channel.play(self.music, loops=-1)
        except pygame.error:
            self.music = None

    def apply(self):
        if not self.ok:
            return
        master = self.settings.get("master", .72)
        enabled = self.settings.get("sound", True)
        for name, sound in self.sounds.items():
            sound.set_volume(master * self.settings.get("sfx", .75) if enabled else 0.0)
        if self.music and self.channel:
            self.channel.set_volume(master * self.settings.get("music", .38) if enabled else 0.0)

    def play(self, name):
        if self.ok and self.settings.get("sound", True):
            sound = self.sounds.get(name)
            if sound:
                sound.play()


class Game:
    def __init__(self):
        pygame.init()
        self.settings = self.load_settings()
        flags = pygame.FULLSCREEN if self.settings.get("fullscreen") else 0
        size = tuple(self.settings.get("resolution", [BASE_W, BASE_H]))
        try:
            self.screen = pygame.display.set_mode(size, flags)
        except pygame.error:
            self.screen = pygame.display.set_mode((BASE_W, BASE_H))
        pygame.display.set_caption(f"{TITLE} – {SUBTITLE}")
        self.clock = pygame.time.Clock()
        self.fonts = {
            "xs": pygame.font.SysFont("dejavusans", 13),
            "s": pygame.font.SysFont("dejavusans", 16),
            "m": pygame.font.SysFont("dejavusans", 20),
            "l": pygame.font.SysFont("dejavusans", 30, bold=True),
            "xl": pygame.font.SysFont("dejavuserif", 60, bold=True),
        }
        self.audio = Audio(self.settings)
        self.running = True
        self.mode = "intro"
        self.mode_time = 0.0
        self.menu_selection = 0
        self.settings_selection = 0
        self.message = ""
        self.message_time = 0.0
        self.world = None
        self.player = None
        self.seed = None
        self.camera = [0.0, 0.0]
        self.day = 1
        self.time_of_day = .34
        self.weather = "Klar"
        self.weather_time = 0.0
        self.rain_particles = []
        self.fog_particles = []
        self.anim_time = 0.0
        self.autosave_time = 0.0
        self.last_step = 0.0
        self.lantern_glow = self.make_glow(260)
        self.fire_glow = self.make_glow(190)
        self.art = self.build_art()
        self.tile_art = {(kind, v): make_tile(kind, v) for kind in
                         ("grass","dark","dirt","sand","moss","mud","rock","water") for v in range(3)}
        self.inventory_tab = "Alle"
        self.inventory_selected = "berries"
        self.recipe_index = 0
        self.build_index = 0
        self.map_zoom = 1.0
        self.tutorial_active = False
        self.tutorial_step = 0
        self.tutorial_flags = set()
        self.journal_tab = "Auftrag"
        self.settings_return_mode = "menu"
        self.last_save_text = ""

    def load_settings(self):
        defaults = {"sound": True, "master": .72, "music": .38, "sfx": .75, "fullscreen": False,
                    "show_fps": False, "quality": "Hoch", "difficulty": "Normal",
                    "camera_shake": True, "resolution": [BASE_W, BASE_H]}
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            for k, v in defaults.items():
                if k in data and isinstance(data[k], type(v)):
                    defaults[k] = data[k]
        except (OSError, ValueError, TypeError):
            pass
        return defaults

    def save_settings(self):
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            SETTINGS_FILE.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")
        except OSError:
            self.toast("Einstellungen konnten nicht gespeichert werden.")

    def make_glow(self, radius):
        s = pygame.Surface((radius*2, radius*2), pygame.SRCALPHA)
        center = radius
        for r in range(radius, 0, -4):
            a = int(2 + 28 * (1-r/radius)**2)
            pygame.draw.circle(s, (239, 176, 88, a), (center,center), r)
        return s

    def build_art(self):
        art = {
            "player": {d: [make_player_sprite(d, f) for f in range(4)] for d in ("up","down","left","right")},
            "tree_oak": [make_tree("tree_oak", i) for i in range(3)],
            "tree_pine": [make_tree("tree_pine", i) for i in range(3)],
            "tree_willow": [make_tree("tree_willow", i) for i in range(3)],
            "rock": [make_rock(i) for i in range(3)],
        }
        for kind in ("deer","fox","rabbit","boar","owl","wolf","mist_stalker","root_guardian"):
            art[kind] = [make_creature(kind, i) for i in range(4)]
        art["icons"] = {key: make_icon(key) for key in ITEMS}
        return art

    def new_game(self, tutorial=False, seed=None):
        self.seed = seed if seed is not None else random.randrange(1, 2**31)
        self.world = World(self.seed)
        sx, sy = 74*TILE+16, 55*TILE+16
        self.player = Player(sx, sy)
        self.player.inventory.capacity = 30.0
        for k, n in {"branch":4,"stone":3,"berries":4,"herb":1,"fiber":2,"flint":1}.items():
            self.player.inventory.add(k,n)
        self.day, self.time_of_day = 1, .34
        self.weather, self.weather_time = "Klar", 130.0
        self.discovered_species = set()
        self.site_progress = set()
        self.monsters = []
        self.particles = []
        self.floating_text = []
        self.tutorial_flags = set()
        self.tutorial_step = 0
        self.tutorial_active = tutorial
        self.autosave_time = 0.0
        self.camera = [sx-BASE_W/2, sy-BASE_H/2]
        self.mode = "play"
        self.toast("Ein neuer Morgen in Hainmark. Folge den alten Pfaden.")
        self.save_game(quiet=True)

    def load_game(self):
        try:
            data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
            self.new_game(False, data.get("seed"))
            self.player.x = float(data.get("x", self.player.x))
            self.player.y = float(data.get("y", self.player.y))
            for key in ("health","stamina","hunger","thirst","warmth","lantern_fuel"):
                setattr(self.player, key, float(data.get(key, getattr(self.player,key))))
            self.player.inventory.items.update({k:int(v) for k,v in data.get("items",{}).items() if k in ITEMS})
            self.player.inventory.capacity = float(data.get("capacity", 30.0))
            self.player.waterskin_water = int(clamp(data.get("waterskin_water", 0), 0, 3))
            self.world.completed_sites = set(data.get("completed_sites", []))
            self.world.depleted = set(data.get("depleted", []))
            for p in self.world.props:
                if p.uid in self.world.depleted:
                    p.depleted = True
            self.world.discovered = {tuple(p) for p in data.get("discovered", [])}
            self.discovered_species = set(data.get("species", []))
            self.day = int(data.get("day", 1))
            self.time_of_day = float(data.get("time", .34))
            self.weather = data.get("weather", "Klar")
            self.world.buildings = [Building(**b) for b in data.get("buildings", [])]
            self.tutorial_active = False
            self.toast("Expedition geladen.")
            return True
        except (OSError, ValueError, TypeError, KeyError):
            self.toast("Kein gültiger Spielstand gefunden.")
            return False

    def save_game(self, quiet=False):
        if not self.world or not self.player:
            return False
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            p = self.player
            data = {
                "version": VERSION, "seed": self.seed, "x": p.x, "y": p.y,
                "health": p.health, "stamina": p.stamina, "hunger": p.hunger,
                "thirst": p.thirst, "warmth": p.warmth, "lantern_fuel": p.lantern_fuel, "waterskin_water": p.waterskin_water,
                "items": p.inventory.items, "capacity": p.inventory.capacity,
                "completed_sites": sorted(self.world.completed_sites),
                "depleted": sorted(self.world.depleted),
                "discovered": [list(q) for q in self.world.discovered],
                "species": sorted(self.discovered_species), "day": self.day,
                "time": self.time_of_day, "weather": self.weather,
                "buildings": [b.__dict__ for b in self.world.buildings],
            }
            temp = SAVE_FILE.with_suffix(".tmp")
            temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            temp.replace(SAVE_FILE)
            if not quiet:
                self.toast("Spielstand gespeichert.")
            return True
        except (OSError, TypeError, ValueError):
            if not quiet:
                self.toast("Speichern fehlgeschlagen.")
            return False

    def toast(self, message, duration=3.0):
        self.message, self.message_time = message, duration

    def mark_tutorial(self, flag):
        self.tutorial_flags.add(flag)
        sequence = (("move","Bewege dich mit WASD oder den Pfeiltasten."),
                    ("gather","Sammle mit E einen Ast oder eine Pflanze."),
                    ("craft","Öffne C und stelle ein Steinbeil her."),
                    ("observe","Beobachte ein Tier mit E aus kurzer Entfernung."),
                    ("camp","Baue ein Lagerfeuer mit B und kehre danach zum Hain zurück."))
        while self.tutorial_step < len(sequence) and sequence[self.tutorial_step][0] in self.tutorial_flags:
            self.tutorial_step += 1
            if self.tutorial_step == len(sequence):
                self.tutorial_active = False
                self.toast("Einweisung abgeschlossen. Die Wildnis liegt vor dir.")
            elif self.tutorial_active:
                self.toast("Einweisung: " + sequence[self.tutorial_step][1], 4.0)

    def update(self, dt):
        self.anim_time += dt
        if self.mode == "intro":
            self.mode_time += dt
            if self.mode_time > 3.6:
                self.mode = "menu"
        elif self.mode == "play":
            self.update_world(dt)
        if self.message_time > 0:
            self.message_time = max(0, self.message_time - dt)

    def update_world(self, dt):
        if not self.world or not self.player:
            return
        p = self.player
        self.time_of_day += dt / 780.0
        if self.time_of_day >= 1.0:
            self.time_of_day -= 1.0
            self.day += 1
            self.toast(f"Tag {self.day} beginnt.")
        self.weather_time -= dt
        if self.weather_time <= 0:
            self.weather = random.choices(["Klar","Regen","Nebel","Sturm"], [48,24,22,6])[0]
            self.weather_time = random.uniform(115, 230)
            if self.weather != "Klar":
                self.toast("Wetterwechsel: " + self.weather)
        self.move_player(dt)
        self.update_creatures(dt)
        self.update_monsters(dt)
        self.update_particles(dt)
        self.world.discover_near(p.x,p.y,10)
        # Überleben ist ein ruhiger Druck, kein permanenter Balken-Stress.
        difficulty = {"Entspannt": .65, "Normal": 1.0, "Anspruchsvoll": 1.35}.get(self.settings["difficulty"], 1.0)
        p.hunger = max(0, p.hunger - dt * .018 * difficulty)
        p.thirst = max(0, p.thirst - dt * (.026 if self.weather=="Sturm" else .021) * difficulty)
        cold = ((1.0 - self.daylight()) * .018 + (.045 if self.weather in ("Regen","Sturm") else 0)) * difficulty
        if self.near_warmth():
            cold *= .20
        p.warmth = clamp(p.warmth - dt*cold + (dt*.025 if self.near_warmth() else 0), 0, 100)
        if p.hunger < 12 or p.thirst < 12 or p.warmth < 10:
            p.health = max(0, p.health - dt * .65)
        if p.lantern_on:
            p.lantern_fuel = max(0, p.lantern_fuel - dt*.12)
            if p.lantern_fuel <= 0:
                p.lantern_on = False
                self.toast("Die Laterne ist erloschen.")
        self.camera[0] = lerp(self.camera[0], p.x - self.screen.get_width()/2, min(1,dt*5.5))
        self.camera[1] = lerp(self.camera[1], p.y - self.screen.get_height()/2, min(1,dt*5.5))
        max_x, max_y = MAP_W*TILE-self.screen.get_width(), MAP_H*TILE-self.screen.get_height()
        self.camera[0] = clamp(self.camera[0],0,max(0,max_x))
        self.camera[1] = clamp(self.camera[1],0,max(0,max_y))
        self.autosave_time += dt
        if self.autosave_time >= 80:
            self.autosave_time = 0
            self.save_game(quiet=True)
        if p.health <= 0:
            self.recover_at_camp()

    def daylight(self):
        return clamp((math.sin((self.time_of_day-.25)*math.tau)+.22)/1.22,0,1)

    def is_night(self):
        return self.daylight() < .22

    def near_warmth(self):
        p = self.player
        if not p:
            return False
        for b in self.world.buildings:
            if b.kind in ("campfire","ward_lamp") and b.fuel > 0 and distance(p.x,p.y,b.x,b.y) < 145:
                return True
        return False

    def move_player(self, dt):
        p = self.player
        keys = pygame.key.get_pressed()
        dx = float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP])
        moving = bool(dx or dy)
        if moving:
            length = math.hypot(dx,dy)
            dx,dy = dx/length,dy/length
        sprint = moving and (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) and p.stamina > 1
        base_speed = 175 if not sprint else 268
        if self.weather == "Regen" and self.world.tile_at(p.x,p.y) in ("mud","moss"):
            base_speed *= .84
        if p.inventory.weight() > p.inventory.capacity*.8:
            base_speed *= .82
        target_vx, target_vy = dx*base_speed, dy*base_speed
        accel = min(1,dt*(12 if moving else 10))
        p.vx = lerp(p.vx,target_vx,accel)
        p.vy = lerp(p.vy,target_vy,accel)
        if sprint:
            p.stamina = max(0,p.stamina-dt*17)
        else:
            p.stamina = min(100,p.stamina+dt*(13 if not moving else 7))
        nx,ny = p.x+p.vx*dt,p.y+p.vy*dt
        if not self.world.blocked(nx,p.y,10):
            p.x = nx
        else:
            p.vx *= -.08
        if not self.world.blocked(p.x,ny,10):
            p.y = ny
        else:
            p.vy *= -.08
        if moving:
            if abs(dx)>abs(dy):
                p.direction = "right" if dx>0 else "left"
            else:
                p.direction = "down" if dy>0 else "up"
            p.walk += dt*(14 if sprint else 10)
            self.mark_tutorial("move")
            self.last_step += dt
            if self.last_step > (.25 if sprint else .38):
                self.last_step = 0
                self.audio.play("step")
        else:
            p.vx *= max(0,1-dt*8)
            p.vy *= max(0,1-dt*8)

    def update_creatures(self, dt):
        p = self.player
        for a in self.world.creatures:
            a.phase += dt
            a.cooldown = max(0,a.cooldown-dt)
            d = distance(a.x,a.y,p.x,p.y)
            tx,ty = a.home_x + math.sin(a.phase*.45)*70, a.home_y + math.cos(a.phase*.38)*55
            if a.kind=="owl":
                # Eulen ruhen tagsüber in ihrem Gebiet und werden nachts aktiver.
                if not self.is_night():
                    tx,ty=a.home_x,a.home_y
                else:
                    tx,ty=a.home_x+math.sin(a.phase*.8)*125,a.home_y+math.cos(a.phase*.7)*95
            if self.weather=="Sturm" and a.kind in ("deer","rabbit","fox"):
                tx,ty=a.home_x,a.home_y
            if a.kind in ("deer","rabbit","fox","owl") and d < (180 if a.kind=="deer" else 115):
                a.mood = "flee"
                ang = math.atan2(a.y-p.y,a.x-p.x)
                tx,ty = a.x+math.cos(ang)*180,a.y+math.sin(ang)*180
            elif a.kind == "boar" and d < 105:
                a.mood = "charge"
                ang = math.atan2(p.y-a.y,p.x-a.x)
                a.vx, a.vy = math.cos(ang)*130, math.sin(ang)*130
                if d < 24 and a.cooldown <= 0:
                    self.damage_player(9,a.x,a.y)
                    a.cooldown = 2.2
            elif a.kind == "wolf" and d < 210 and not p.lantern_on:
                a.mood = "hunt"
                ang = math.atan2(p.y-a.y,p.x-a.x)
                a.vx, a.vy = math.cos(ang)*92, math.sin(ang)*92
                if d < 25 and a.cooldown <= 0:
                    self.damage_player(8,a.x,a.y)
                    a.cooldown = 2.0
            else:
                a.mood = "wander"
                if a.kind not in ("boar","wolf"):
                    a.vx = lerp(a.vx, (tx-a.x)*.22, min(1,dt*1.6))
                    a.vy = lerp(a.vy, (ty-a.y)*.22, min(1,dt*1.6))
                else:
                    a.vx = lerp(a.vx, (tx-a.x)*.12, min(1,dt))
                    a.vy = lerp(a.vy, (ty-a.y)*.12, min(1,dt))
            nx,ny = a.x+a.vx*dt,a.y+a.vy*dt
            if not self.world.blocked(nx,ny,8):
                a.x,a.y = nx,ny
            else:
                a.vx,a.vy = -a.vx*.5,-a.vy*.5
            a.vx *= max(0,1-dt*1.9)
            a.vy *= max(0,1-dt*1.9)

    def update_monsters(self, dt):
        p = self.player
        night = self.is_night()
        active = night and self.weather in ("Nebel", "Sturm", "Regen")
        if not active:
            self.monsters.clear()
            return
        # Nebelwesen erscheinen selten und nur in der Dunkelheit.
        if len(self.monsters) < 2 and random.random() < dt * .018:
            angle = random.random() * math.tau
            x = p.x + math.cos(angle) * random.randint(300, 470)
            y = p.y + math.sin(angle) * random.randint(300, 470)
            if 0 < x < MAP_W*TILE and 0 < y < MAP_H*TILE and self.world.tile_at(x, y) != "water":
                self.monsters.append(Creature("mist_stalker", x, y, x, y))
                self.toast("Etwas bewegt sich im Nebel ...", 3.2)
                self.audio.play("warn")
        for m in list(self.monsters):
            d = distance(m.x, m.y, p.x, p.y)
            safe = p.lantern_on and d < 255
            for b in self.world.buildings:
                if b.kind in ("campfire", "ward_lamp") and b.fuel > 0 and distance(m.x, m.y, b.x, b.y) < 190:
                    safe = True
            if safe:
                ang = math.atan2(m.y-p.y, m.x-p.x)
                m.vx, m.vy = math.cos(ang)*125, math.sin(ang)*125
                if d > 500:
                    self.monsters.remove(m)
                    continue
            else:
                ang = math.atan2(p.y-m.y, p.x-m.x)
                m.vx, m.vy = math.cos(ang)*68, math.sin(ang)*68
                if d < 27 and m.cooldown <= 0:
                    self.damage_player(10, m.x, m.y)
                    m.cooldown = 2.3
            m.x += m.vx * dt
            m.y += m.vy * dt
            m.cooldown = max(0, m.cooldown-dt)

    def damage_player(self, amount, source_x, source_y):
        p=self.player
        p.health=max(0,p.health-amount)
        ang=math.atan2(p.y-source_y,p.x-source_x)
        p.vx+=math.cos(ang)*180
        p.vy+=math.sin(ang)*180
        self.toast("Pass auf! Weiche zurück und nutze Licht.",2.2)
        self.audio.play("hurt")

    def recover_at_camp(self):
        p=self.player
        p.health=65
        p.stamina=65
        p.hunger=max(15,p.hunger-12)
        p.thirst=max(15,p.thirst-14)
        p.x,p.y=74*TILE+16,55*TILE+16
        p.vx=p.vy=0
        p.lantern_on=False
        self.toast("Du bist erschöpft am Lager aufgewacht. Ein Teil deiner Zeit ist vergangen.",4)
        self.time_of_day=(self.time_of_day+.12)%1
        self.save_game(quiet=True)

    def update_particles(self,dt):
        for part in self.particles[:]:
            part[0]+=part[2]*dt
            part[1]+=part[3]*dt
            part[4]-=dt
            if part[4]<=0:
                self.particles.remove(part)
        for part in self.floating_text[:]:
            part[1]-=22*dt
            part[3]-=dt
            if part[3]<=0:
                self.floating_text.remove(part)

    def add_burst(self,x,y,color=(230,206,142),count=8):
        for _ in range(count):
            a=random.random()*math.tau
            speed=random.uniform(20,80)
            self.particles.append([x,y,math.cos(a)*speed,math.sin(a)*speed,random.uniform(.35,.8),color])

    def add_float(self,text,x,y,color=None):
        self.floating_text.append([x,y,text,1.3,color or PALETTE["gold"]])

    def nearest_prop(self):
        p=self.player
        best=None
        bd=62
        for obj in self.world.props:
            if obj.depleted or obj.kind in ("site", "old_camp"):
                continue
            d=distance(p.x,p.y,obj.x,obj.y)
            if d<bd:
                best,bd=obj,d
        return best

    def interact(self):
        p = self.player
        # Lebensorte haben Vorrang, damit man an der Küste nicht versehentlich fischt.
        for site in SITES:
            sx, sy = site["x"] * TILE + 16, site["y"] * TILE + 16
            if distance(p.x, p.y, sx, sy) < 88:
                self.restore_site(site)
                return

        # Erst nach der Wiederherstellung aller vier Orte erwacht das Wurzelherz.
        heart_x, heart_y = 74 * TILE + 16, 55 * TILE + 16
        if distance(p.x, p.y, heart_x, heart_y) < 90:
            if len(self.world.completed_sites) == len(SITES):
                self.mode = "victory"
                self.save_game(quiet=True)
                self.audio.play("site")
                return
            self.toast("Das Wurzelherz ist noch still. Erneuere zuerst die vier Lebensorte.")
            return

        for building in self.world.buildings:
            if distance(p.x, p.y, building.x, building.y) >= 68:
                continue
            if building.kind == "campfire":
                if building.fuel > 0 and p.inventory.has("fish"):
                    if p.inventory.weight() + ITEMS["cooked_fish"][3] <= p.inventory.capacity:
                        p.inventory.remove("fish", 1)
                        p.inventory.add("cooked_fish", 1)
                        building.fuel = max(0, building.fuel - 5)
                        self.toast("Die Forelle brutzelt über dem Feuer. +1 gebratene Forelle.")
                        self.audio.play("craft")
                    else:
                        self.toast("Dein Rucksack ist zu schwer für die fertige Mahlzeit.")
                elif p.inventory.remove("wood", 2):
                    building.fuel = min(100, building.fuel + 30)
                    self.toast("Du legst zwei Scheite nach. Das Feuer knistert.")
                else:
                    self.toast("Zum Nachlegen brauchst du zwei Scheite Holz.")
            elif building.kind == "shelter":
                self.time_of_day = (.28 if self.time_of_day > .75 or self.time_of_day < .25 else self.time_of_day + .18) % 1
                p.health = min(100, p.health + 24)
                p.stamina = 100
                p.warmth = 100
                self.toast("Du ruhst dich im Unterstand aus.")
            elif building.kind == "workbench":
                self.mode = "craft"
            elif building.kind == "ward_lamp":
                if p.inventory.remove("resin", 1):
                    building.fuel = min(100, building.fuel + 28)
                    self.toast("Du füllst Harz nach. Die Bannlaterne leuchtet wieder.")
                else:
                    self.toast("Zum Nachfüllen brauchst du Baumharz.")
            return

        for creature in self.world.creatures:
            if distance(p.x, p.y, creature.x, creature.y) < 58:
                if creature.kind not in self.discovered_species:
                    self.discovered_species.add(creature.kind)
                    creature.discovered = True
                    self.add_float("Art entdeckt: " + creature.kind.replace("_", " "), creature.x, creature.y - 18, PALETTE["mint"])
                    self.toast("Beobachtung notiert: " + creature.kind.replace("_", " ").title())
                    self.mark_tutorial("observe")
                    self.audio.play("pickup")
                else:
                    self.toast("Du beobachtest das Tier aus respektvollem Abstand.")
                return

        obj = self.nearest_prop()
        if obj:
            if obj.kind.startswith("tree_"):
                if not p.inventory.has("stone_axe"):
                    self.toast("Für diesen Baum brauchst du ein Steinbeil.")
                    return
                amount = random.randint(2, 4)
                obj.depleted = True
                self.world.depleted.add(obj.uid)
                got = p.inventory.add("wood", amount)
                self.reward_text(obj.x, obj.y, "+" + str(got) + " Hartholz")
                return
            if obj.kind == "rock":
                if not p.inventory.has("stone_pick"):
                    self.toast("Felsen lassen sich mit einer Steinspitzhacke lösen.")
                    return
                got = p.inventory.add("stone", random.randint(2, 3))
                obj.depleted = True
                self.world.depleted.add(obj.uid)
                self.reward_text(obj.x, obj.y, "+" + str(got) + " Stein")
                return
            map_items = {
                "berry": "berries", "herb": "herb", "mushroom": "mushroom",
                "reed": "reed", "branch": "branch", "fiber": "fiber",
                "stone": "stone", "fur": "hide", "resin": "resin",
                "crystal": "crystal", "driftwood": "driftwood", "flint": "flint",
            }
            key = map_items.get(obj.kind)
            if key:
                if key == "crystal" and not p.inventory.has("stone_pick"):
                    self.toast("Nebelglas ist hart. Dafür brauchst du eine Spitzhacke.")
                    return
                got = p.inventory.add(key, obj.amount)
                if got:
                    obj.depleted = True
                    self.world.depleted.add(obj.uid)
                    if key == "resin" and p.inventory.has("lantern"):
                        p.lantern_fuel = min(100, p.lantern_fuel + got * 18)
                    self.reward_text(obj.x, obj.y, f"+{got} {ITEMS[key][0]}")
                    self.mark_tutorial("gather")
                else:
                    self.toast("Dein Rucksack ist zu schwer. Nutze etwas oder baue einen Rucksack.")
                return

        # Ufer-Aktionen kommen zuletzt: Sie blockieren keine Orte oder Sammelstellen.
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        near_water = any(
            self.world.tiles[yy][xx] == "water"
            and distance(p.x, p.y, xx * TILE + 16, yy * TILE + 16) < 58
            for yy in range(max(0, ty - 2), min(MAP_H, ty + 3))
            for xx in range(max(0, tx - 2), min(MAP_W, tx + 3))
        )
        if near_water and p.inventory.has("waterskin") and p.waterskin_water < 3:
            p.waterskin_water = 3
            self.toast("Die Feldflasche ist mit frischem Wasser gefüllt.")
            self.audio.play("pickup")
            return
        if near_water:
            got = p.inventory.add("fish", 1)
            if got:
                self.reward_text(p.x, p.y - 12, "+1 Bachforelle")
            else:
                self.toast("Dein Rucksack ist zu schwer.")
            return
        self.toast("Hier gibt es gerade nichts zum Untersuchen.")

    def reward_text(self,x,y,label):
        self.add_float(label,x,y-18)
        self.add_burst(x,y,(198,205,147),7)
        self.toast(label)
        self.audio.play("pickup")

    def restore_site(self,site):
        if site["id"] in self.world.completed_sites:
            self.toast(site["name"]+" ist bereits wiederhergestellt.")
            return
        p=self.player.inventory
        missing=[f"{n}× {ITEMS[k][0]}" for k,n in site["cost"].items() if not p.has(k,n)]
        if missing:
            self.toast("Es fehlt: "+", ".join(missing),4)
            return
        for k,n in site["cost"].items():
            p.remove(k,n)
        self.world.completed_sites.add(site["id"])
        self.add_burst(site["x"]*TILE+16,site["y"]*TILE+16,(177,218,156),30)
        self.audio.play("site")
        self.toast(site["name"]+" erwacht. Das Tal wird heller!",4)
        self.mark_tutorial("camp")
        if len(self.world.completed_sites)==4:
            self.toast("Alle vier Lebensorte sind zurück. Kehre zum Wurzelherz zurück.",5)

    def craft_selected(self):
        craftable=[key for key in RECIPES if key not in BUILDINGS]
        recipe=craftable[self.recipe_index%len(craftable)]
        if not self.player.inventory.craft(recipe):
            self.toast("Materialien fehlen oder dein Rucksack ist voll.")
            return
        if recipe=="backpack":
            self.player.inventory.capacity+=18
        if recipe=="poultice":
            self.player.health=min(100,self.player.health+35)
        self.audio.play("craft")
        self.toast(ITEMS[recipe][0]+" hergestellt.")
        self.mark_tutorial("craft")

    def place_building(self,kind):
        if kind not in BUILDINGS:
            return
        inv=self.player.inventory
        if not inv.can_craft(kind):
            self.toast("Materialien für "+BUILD_NAMES[kind]+" fehlen.")
            return
        for item,amount in RECIPES[kind]["cost"].items():
            inv.remove(item,amount)
        dx={"up":0,"down":0,"left":-1,"right":1}[self.player.direction]
        dy={"up":-1,"down":1,"left":0,"right":0}[self.player.direction]
        x=self.player.x+dx*64
        y=self.player.y+dy*64
        if self.world.blocked(x,y,24):
            self.toast("Dort ist kein Platz für einen Bau.")
            for item,amount in RECIPES[kind]["cost"].items():
                inv.add(item,amount)
            return
        fuel=65 if kind in ("campfire","ward_lamp") else 0
        self.world.buildings.append(Building(kind,x,y,fuel))
        self.add_burst(x,y,(223,174,94),12)
        self.toast(BUILD_NAMES[kind]+" aufgestellt.")
        self.mark_tutorial("camp")
        self.audio.play("craft")

    def use_item(self,key):
        p=self.player
        inv=p.inventory
        if key=="berries" and inv.remove("berries"):
            p.hunger=min(100,p.hunger+14);p.thirst=min(100,p.thirst+2);self.toast("Die Beeren schmecken süß.")
        elif key=="mushroom" and inv.remove("mushroom"):
            p.hunger=min(100,p.hunger+18);self.toast("Du isst einen Waldpilz.")
        elif key=="cooked_fish" and inv.remove("cooked_fish"):
            p.hunger=min(100,p.hunger+35);p.health=min(100,p.health+4);self.toast("Die warme Mahlzeit tut gut.")
        elif key=="poultice" and inv.remove("poultice"):
            p.health=min(100,p.health+35);self.toast("Der Kräuterwickel lindert deine Erschöpfung.")
        elif key=="waterskin" and inv.has("waterskin"):
            if p.waterskin_water>0:
                p.waterskin_water-=1
                p.thirst=min(100,p.thirst+35)
                self.toast(f"Du trinkst aus deiner Feldflasche. Noch {p.waterskin_water} Schluck.")
            else:
                self.toast("Die Feldflasche ist leer. Fülle sie an einem Ufer auf.")
        else:
            self.toast("Diesen Gegenstand kannst du gerade nicht verwenden.")

    def toggle_lantern(self):
        p=self.player
        if not p.inventory.has("lantern"):
            self.toast("Du brauchst zuerst eine Wanderlaterne.")
        elif p.lantern_fuel<=0:
            self.toast("Deine Laterne braucht Harz als Brennstoff.")
        else:
            p.lantern_on=not p.lantern_on
            self.toast("Laterne "+("an." if p.lantern_on else "aus."))
            self.audio.play("click")

    def update_build_fuel(self,dt):
        for b in self.world.buildings:
            if b.kind in ("campfire","ward_lamp"):
                b.fuel=max(0,b.fuel-dt*.035)

    def handle_event(self,event):
        if event.type==pygame.QUIT:
            self.running=False
        if self.mode=="victory":
            if event.type==pygame.KEYDOWN and event.key in (pygame.K_RETURN,pygame.K_ESCAPE,pygame.K_SPACE):
                self.mode="menu"
            elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                self.mode="menu"
            return
        if self.mode=="intro":
            if event.type in (pygame.KEYDOWN,pygame.MOUSEBUTTONDOWN):
                self.mode="menu";self.mode_time=4
            return
        if self.mode=="menu":
            if event.type==pygame.KEYDOWN:
                if event.key in (pygame.K_UP,pygame.K_w): self.menu_selection=(self.menu_selection-1)%6
                elif event.key in (pygame.K_DOWN,pygame.K_s): self.menu_selection=(self.menu_selection+1)%6
                elif event.key in (pygame.K_RETURN,pygame.K_SPACE): self.menu_action(self.menu_selection)
            elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                for i,r in enumerate(self.menu_rects()):
                    if r.collidepoint(event.pos): self.menu_selection=i;self.menu_action(i)
            return
        if self.mode=="settings":
            if event.type==pygame.KEYDOWN:
                if event.key==pygame.K_ESCAPE: self.mode=self.settings_return_mode
                elif event.key in (pygame.K_UP,pygame.K_w): self.settings_selection=(self.settings_selection-1)%8
                elif event.key in (pygame.K_DOWN,pygame.K_s): self.settings_selection=(self.settings_selection+1)%8
                elif event.key in (pygame.K_LEFT,pygame.K_RIGHT,pygame.K_RETURN,pygame.K_SPACE): self.change_setting(self.settings_selection,event.key)
            elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                for i,r in enumerate(self.settings_rects()):
                    if r.collidepoint(event.pos): self.settings_selection=i;self.change_setting(i,pygame.K_RIGHT)
            return
        if self.mode in ("inventory","craft","build","journal","map","pause","credits"):
            if event.type==pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE,pygame.K_TAB):
                    if self.mode=="credits": self.mode="menu"
                    elif self.mode=="pause": self.mode="play"
                    else: self.mode="play"
                elif event.key in (pygame.K_LEFT,pygame.K_a):
                    if self.mode=="craft": self.recipe_index=(self.recipe_index-1)%len([k for k in RECIPES if k not in BUILDINGS])
                elif event.key in (pygame.K_RIGHT,pygame.K_d):
                    if self.mode=="craft": self.recipe_index=(self.recipe_index+1)%len([k for k in RECIPES if k not in BUILDINGS])
                elif event.key in (pygame.K_UP,pygame.K_w) and self.mode=="build":
                    self.build_index=(self.build_index-1)%len(BUILDINGS)
                elif event.key in (pygame.K_DOWN,pygame.K_s) and self.mode=="build":
                    self.build_index=(self.build_index+1)%len(BUILDINGS)
                elif event.key in (pygame.K_RETURN,pygame.K_SPACE):
                    if self.mode=="craft": self.craft_selected()
                    elif self.mode=="inventory": self.use_item(self.inventory_selected)
                    elif self.mode=="build":
                        self.place_building(BUILDINGS[self.build_index])
                        self.mode="play"
                elif event.key==pygame.K_j: self.mode="journal"
                elif event.key==pygame.K_m: self.mode="map"
                elif event.key==pygame.K_c: self.mode="craft"
                elif event.key==pygame.K_b: self.mode="build"
            elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                if self.mode=="inventory":
                    self.click_inventory(event.pos)
                elif self.mode=="craft":
                    self.click_craft(event.pos)
                elif self.mode=="build":
                    self.click_build(event.pos)
                elif self.mode=="pause":
                    self.click_pause(event.pos)
            return
        if self.mode=="play" and event.type==pygame.KEYDOWN:
            if event.key==pygame.K_ESCAPE: self.mode="pause"
            elif event.key==pygame.K_TAB: self.mode="inventory"
            elif event.key==pygame.K_c: self.mode="craft"
            elif event.key==pygame.K_b: self.mode="build"
            elif event.key==pygame.K_j: self.mode="journal"
            elif event.key==pygame.K_m: self.mode="map"
            elif event.key==pygame.K_e: self.interact()
            elif event.key==pygame.K_f: self.toggle_lantern()
            elif event.key==pygame.K_F5: self.save_game()
            elif event.key==pygame.K_F9: self.load_game()
            elif event.key in (pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5,pygame.K_6):
                slot=event.key-pygame.K_1
                hot=["berries","mushroom","cooked_fish","poultice","waterskin","lantern"]
                key=hot[slot]
                if key=="lantern": self.toggle_lantern()
                else: self.use_item(key)

    def click_inventory(self,pos):
        x,y=pos
        tabs=["Alle","Ressourcen","Natur","Nahrung","Werkzeuge","Medizin"]
        for i,name in enumerate(tabs):
            if pygame.Rect(225+i*112,155,105,34).collidepoint(pos):
                self.inventory_tab=name
                return
        allowed={"Ressourcen":"material","Natur":"nature","Nahrung":"food","Werkzeuge":"tool","Medizin":"medicine"}
        keys=[key for key,(name,desc,cat,weight,col) in ITEMS.items()
              if self.inventory_tab=="Alle" or cat==allowed.get(self.inventory_tab)]
        for idx,key in enumerate(keys):
            col,row=idx%6,idx//6
            r=pygame.Rect(230+col*88,210+row*82,78,72)
            if r.collidepoint(pos):
                self.inventory_selected=key
                return
        w,h=self.screen.get_size()
        if pygame.Rect(w-675,h-135,205,45).collidepoint(pos):
            self.use_item(self.inventory_selected)
            return
        if pygame.Rect(w-435,h-135,205,45).collidepoint(pos):
            self.mode="craft"

    def click_craft(self,pos):
        if pygame.Rect(1010,605,310,50).collidepoint(pos):
            self.craft_selected()
        elif pygame.Rect(270,605,240,50).collidepoint(pos):
            self.mode="play"
        else:
            for i,key in enumerate(k for k in RECIPES if k not in BUILDINGS):
                r=pygame.Rect(265,185+i*51,690,44)
                if r.collidepoint(pos):
                    self.recipe_index=i
                    return

    def click_build(self,pos):
        for i,key in enumerate(BUILDINGS):
            r=pygame.Rect(420,230+i*75,600,58)
            if r.collidepoint(pos):
                self.place_building(key)
                self.mode="play"
                return

    def click_pause(self,pos):
        actions=[("Weiter",self.resume),("Spiel speichern",self.save_game),("Einstellungen",lambda:self.open_settings("pause")),
                 ("Hauptmenü",lambda:setattr(self,"mode","menu"))]
        for i,(label,action) in enumerate(actions):
            if pygame.Rect(530,300+i*68,380,54).collidepoint(pos):
                action()
                return

    def resume(self):
        self.mode="play"

    def open_settings(self, return_mode):
        self.settings_return_mode=return_mode
        self.mode="settings"

    def menu_action(self,index):
        if index==0: self.new_game(False)
        elif index==1:
            if not self.load_game(): self.new_game(False)
        elif index==2: self.new_game(True)
        elif index==3: self.settings_return_mode="menu";self.mode="settings"
        elif index==4: self.mode="credits"
        elif index==5: self.running=False

    def change_setting(self,index,key):
        right=key in (pygame.K_RIGHT,pygame.K_RETURN,pygame.K_SPACE)
        if index==0: self.settings["sound"]=not self.settings["sound"]
        elif index==1: self.settings["master"]=clamp(self.settings["master"]+(.05 if right else -.05),0,1)
        elif index==2: self.settings["music"]=clamp(self.settings["music"]+(.05 if right else -.05),0,1)
        elif index==3: self.settings["sfx"]=clamp(self.settings["sfx"]+(.05 if right else -.05),0,1)
        elif index==4: self.settings["fullscreen"]=not self.settings["fullscreen"]
        elif index==5: self.settings["show_fps"]=not self.settings["show_fps"]
        elif index==6: self.settings["quality"]="Hoch" if self.settings["quality"]=="Mittel" else "Mittel"
        elif index==7: self.settings["difficulty"]={"Entspannt":"Normal","Normal":"Anspruchsvoll","Anspruchsvoll":"Entspannt"}[self.settings["difficulty"]]
        self.audio.apply()
        self.save_settings()
        # Display-Modus ohne Neustart wechseln.
        if index==4:
            flags=pygame.FULLSCREEN if self.settings["fullscreen"] else 0
            self.screen=pygame.display.set_mode(tuple(self.settings["resolution"]),flags)

    def menu_rects(self):
        x=95; y=365
        return [pygame.Rect(x,y+i*58,340,46) for i in range(6)]

    def settings_rects(self):
        return [pygame.Rect(480,235+i*58,500,44) for i in range(8)]

    def draw_text(self,s,text,pos,font="s",color=None,anchor="topleft"):
        img=self.fonts[font].render(str(text),True,color or PALETTE["cream"])
        rect=img.get_rect()
        setattr(rect,anchor,pos)
        s.blit(img,rect)
        return rect

    def draw_panel(self,rect,fill=None,border=None,radius=14):
        s=pygame.Surface((rect.w,rect.h),pygame.SRCALPHA)
        pygame.draw.rect(s,fill or (*PALETTE["panel"],238),s.get_rect(),border_radius=radius)
        pygame.draw.rect(s,border or (*PALETTE["line"],190),s.get_rect(),1,border_radius=radius)
        self.screen.blit(s,rect)

    def draw_button(self,rect,label,selected=False,small=False):
        hover=rect.collidepoint(pygame.mouse.get_pos())
        fill=(52,77,55,245) if selected or hover else (23,39,31,235)
        self.draw_panel(rect,fill,(174,157,108,180) if selected else (87,119,84,180),10)
        self.draw_text(self.screen,label,(rect.centerx,rect.centery),"s" if small else "m",
                       PALETTE["gold"] if selected or hover else PALETTE["cream"],"center")

    def draw_menu_background(self):
        w,h=self.screen.get_size()
        # Sonnenuntergang, tiefe Waldsilhouetten und wandernde Lichtpunkte.
        for y in range(h):
            t=y/max(1,h)
            col=(int(15+80*(1-t)),int(28+46*(1-t)),int(27+25*(1-t)))
            pygame.draw.line(self.screen,col,(0,y),(w,y))
        sun=pygame.Rect(int(w*.59),int(h*.12),int(h*.42),int(h*.42))
        pygame.draw.circle(self.screen,(224,164,92),sun.center,sun.w//2)
        pygame.draw.circle(self.screen,(241,194,120),sun.center,int(sun.w*.38))
        rng=random.Random(44)
        for layer in range(3):
            pts=[(-20,h*.65+layer*50)]
            for x in range(-20,w+60,70):
                y=h*.64+layer*42+rng.randint(-38,38)
                pts.append((x,y))
            pts += [(w+20,h),( -20,h)]
            pygame.draw.polygon(self.screen,[(25,52,42),(16,39,35),(9,27,25)][layer],pts)
            for i in range(18):
                x=rng.randrange(w); y=rng.randrange(int(h*.43),h)
                col=[(53,92,57),(31,71,52),(18,47,39)][layer]
                pygame.draw.circle(self.screen,col,(x,y),rng.randrange(12,35))
        for i in range(45):
            x=(rng.randrange(w)+self.anim_time*(8+i%6))%w
            y=(rng.randrange(int(h*.35),h))
            pulse=2+int(2*(.5+.5*math.sin(self.anim_time*2+i)))
            pygame.draw.circle(self.screen,(195,194,122),(int(x),int(y)),pulse)
        shade=pygame.Surface((w,h),pygame.SRCALPHA);shade.fill((4,13,13,75));self.screen.blit(shade,(0,0))

    def draw_intro(self):
        self.draw_menu_background()
        w,h=self.screen.get_size()
        alpha=int(255*min(1,self.mode_time*1.2,(3.6-self.mode_time)*1.0))
        title=self.fonts["l"].render(STUDIO,True,PALETTE["gold"])
        title.set_alpha(max(0,alpha))
        self.screen.blit(title,title.get_rect(center=(w//2,h//2-10)))
        self.draw_text(self.screen,"EINE NEUE WILDNIS ERWACHT",(w//2,h//2+34),"s",PALETTE["muted"],"center")

    def draw_menu(self):
        self.draw_menu_background()
        w,h=self.screen.get_size()
        self.draw_text(self.screen,TITLE,(95,125),"xl",(236,229,199))
        self.draw_text(self.screen,SUBTITLE,(101,197),"l",PALETTE["gold"])
        pygame.draw.line(self.screen,(194,164,112),(98,250),(420,250),2)
        self.draw_text(self.screen,"Ein Tal. Fünf Regionen. Ein lebendiges Gleichgewicht.",(101,275),"m",(219,218,189))
        labels=["NEUE EXPEDITION","FORTSETZEN","TUTORIAL STARTEN","EINSTELLUNGEN","FELDHANDBUCH","BEENDEN"]
        for i,(label,rect) in enumerate(zip(labels,self.menu_rects())):
            self.draw_button(rect,label,i==self.menu_selection)
        self.draw_text(self.screen,"WASD bewegen  ·  E interagieren  ·  TAB Inventar",(100,h-58),"s",PALETTE["muted"])
        self.draw_text(self.screen,f"{STUDIO}  ·  VERSION {VERSION}",(w-30,h-30),"xs",PALETTE["muted"],"bottomright")
        self.draw_text(self.screen,"FORTSETZEN lädt deinen letzten Spielstand.",(98,725),"xs",PALETTE["muted"])

    def draw_settings(self):
        self.draw_menu_background()
        w,h=self.screen.get_size()
        self.draw_panel(pygame.Rect(350,120,740,600), (15,28,23,245))
        self.draw_text(self.screen,"EINSTELLUNGEN",(720,160),"l",PALETTE["gold"],"center")
        values=[
            ("Sound", "AN" if self.settings["sound"] else "AUS"),
            ("Gesamtlautstärke",f"{int(self.settings['master']*100)} %"),
            ("Musik",f"{int(self.settings['music']*100)} %"),
            ("Effekte",f"{int(self.settings['sfx']*100)} %"),
            ("Vollbild","AN" if self.settings["fullscreen"] else "AUS"),
            ("FPS-Anzeige","AN" if self.settings["show_fps"] else "AUS"),
            ("Grafikqualität",self.settings["quality"]),
            ("Schwierigkeit",self.settings["difficulty"]),
        ]
        for i,((name,value),rect) in enumerate(zip(values,self.settings_rects())):
            self.draw_button(rect,f"{name}     —     {value}",i==self.settings_selection)
            self.draw_text(self.screen,"◀ / ▶ oder anklicken",(rect.right-12,rect.centery),"xs",PALETTE["muted"],"midright")
        self.draw_text(self.screen,"ESC kehrt zum vorherigen Menü zurück",(720,690),"s",PALETTE["muted"],"center")

    def draw_hud(self):
        p=self.player
        w,h=self.screen.get_size()
        # Linkes Statusfeld
        self.draw_panel(pygame.Rect(20,18,330,92),(12,24,19,220))
        self.draw_text(self.screen,f"TAG {self.day}  ·  {self.clock_label()}",(38,32),"m",PALETTE["gold"])
        self.draw_text(self.screen,self.world.region_at(int(p.x//TILE),int(p.y//TILE)).upper(),(38,60),"xs",PALETTE["muted"])
        bars=[("LEBEN",p.health,(180,94,77)),("AUSDAUER",p.stamina,(207,177,105)),
              ("HUNGER",p.hunger,(176,139,83)),("DURST",p.thirst,(105,163,181)),("WÄRME",p.warmth,(198,136,82))]
        x0,y0=20,h-102
        self.draw_panel(pygame.Rect(x0,y0,430,82),(12,24,19,218))
        for i,(name,val,col) in enumerate(bars):
            x=x0+14+(i%3)*137;y=y0+12+(i//3)*32
            self.draw_text(self.screen,name,(x,y),"xs",PALETTE["muted"])
            pygame.draw.rect(self.screen,(43,54,44),(x,y+15,112,7),border_radius=3)
            pygame.draw.rect(self.screen,col,(x,y+15,int(112*val/100),7),border_radius=3)
        # Quickbar
        self.draw_panel(pygame.Rect(w//2-210,h-83,420,65),(12,24,19,225))
        hot=["berries","mushroom","cooked_fish","poultice","waterskin","lantern"]
        for i,key in enumerate(hot):
            x=w//2-198+i*67
            r=pygame.Rect(x,h-72,58,47)
            self.draw_panel(r,(39,55,42,235),(159,137,94,170),7)
            if key in self.art["icons"]:
                self.screen.blit(pygame.transform.smoothscale(self.art["icons"][key],(30,30)),(x+14,h-67))
            count=p.inventory.items.get(key,0) if key!="lantern" else (1 if p.inventory.has("lantern") else 0)
            self.draw_text(self.screen,str(count),(r.right-5,r.bottom-3),"xs",PALETTE["cream"],"bottomright")
            self.draw_text(self.screen,str(i+1),(x+4,h-68),"xs",PALETTE["gold"])
        # Wetter und Ziel
        self.draw_panel(pygame.Rect(w-285,20,265,80),(12,24,19,220))
        self.draw_text(self.screen,"WETTER  ·  "+self.weather.upper(),(w-265,37),"s",PALETTE["cream"])
        self.draw_text(self.screen,f"ORTE ERNEUERT  {len(self.world.completed_sites)}/4",(w-265,67),"xs",PALETTE["gold"])
        if self.settings["show_fps"]:
            self.draw_text(self.screen,f"{self.clock.get_fps():.0f} FPS",(w-20,h-14),"xs",PALETTE["muted"],"bottomright")

    def draw_minimap(self):
        """Kleine Nebelkarte mit nur bereits entdeckten Feldern."""
        p=self.player
        w,h=self.screen.get_size()
        rect=pygame.Rect(w-150,116,130,128)
        self.draw_panel(rect,(10,22,18,225),(111,145,104,180),9)
        tx,ty=int(p.x//TILE),int(p.y//TILE)
        cell=6
        for dy in range(-8,8):
            for dx in range(-8,8):
                x,y=tx+dx,ty+dy
                if (x,y) not in self.world.discovered or not (0<=x<MAP_W and 0<=y<MAP_H):
                    continue
                tile=self.world.tiles[y][x]
                color={"grass":(75,117,64),"dark":(34,75,53),"dirt":(134,111,76),
                       "sand":(192,174,128),"moss":(83,105,66),"mud":(110,106,76),
                       "rock":(132,142,129),"water":(50,108,124)}[tile]
                pygame.draw.rect(self.screen,color,(rect.x+10+(dx+8)*cell,rect.y+11+(dy+8)*cell,cell,cell))
        for site in SITES:
            dx=site["x"]-tx;dy=site["y"]-ty
            if -8<=dx<8 and -8<=dy<8:
                color=PALETTE["mint"] if site["id"] in self.world.completed_sites else PALETTE["gold"]
                pygame.draw.circle(self.screen,color,(rect.x+10+(dx+8)*cell+3,rect.y+11+(dy+8)*cell+3),3)
        pygame.draw.circle(self.screen,(250,235,191),(rect.x+10+8*cell+3,rect.y+11+8*cell+3),4)
        self.draw_text(self.screen,"KARTE",(rect.centerx,rect.bottom-5),"xs",PALETTE["cream"],"midbottom")

    def clock_label(self):
        total=int(self.time_of_day*24*60)
        hour=(total//60)%24;minute=total%60
        return f"{hour:02d}:{minute:02d}"

    def draw_prompt(self):
        obj=self.nearest_prop()
        p=self.player
        prompt=None
        for site in SITES:
            if distance(p.x,p.y,site["x"]*TILE+16,site["y"]*TILE+16)<94:
                prompt="E  ·  "+site["name"]+" untersuchen"
        if not prompt and distance(p.x,p.y,74*TILE+16,55*TILE+16)<94:
            prompt="E  ·  Wurzelherz untersuchen" if len(self.world.completed_sites)==len(SITES) else "E  ·  Altes Lager untersuchen"
        if obj and not prompt:
            labels={"tree_oak":"Baum","tree_pine":"Fichte","tree_willow":"Weide","rock":"Felsen","berry":"Beeren pflücken",
                    "herb":"Kräuter sammeln","mushroom":"Pilz sammeln","reed":"Schilf schneiden","branch":"Ast aufheben",
                    "resin":"Harz sammeln","crystal":"Nebelglas lösen","driftwood":"Treibholz aufnehmen","flint":"Feuerstein aufnehmen"}
            prompt="E  ·  "+labels.get(obj.kind,"Untersuchen")
        for a in self.world.creatures:
            if distance(p.x,p.y,a.x,a.y)<58:
                prompt="E  ·  Tier aus der Nähe beobachten"
        if prompt:
            w,h=self.screen.get_size()
            r=pygame.Rect(w//2-190,h-154,380,38)
            self.draw_panel(r,(14,27,20,225))
            self.draw_text(self.screen,prompt,(r.centerx,r.centery),"s",PALETTE["gold"],"center")

    def draw_world(self):
        p=self.player
        w,h=self.screen.get_size()
        cx,cy=self.camera
        self.screen.fill((18,35,29))
        left=max(0,int(cx//TILE)-1);top=max(0,int(cy//TILE)-1)
        right=min(MAP_W,int((cx+w)//TILE)+2);bottom=min(MAP_H,int((cy+h)//TILE)+2)
        for ty in range(top,bottom):
            for tx in range(left,right):
                kind=self.world.tiles[ty][tx]
                variant=(tx*13+ty*7+self.seed)%3
                self.screen.blit(self.tile_art[(kind,variant)],(int(tx*TILE-cx),int(ty*TILE-cy)))
        drawables=[]
        for prop in self.world.props:
            if prop.depleted: continue
            if cx-120<prop.x<cx+w+120 and cy-140<prop.y<cy+h+80:
                drawables.append((prop.y,0,prop))
        for a in self.world.creatures:
            if cx-100<a.x<cx+w+100 and cy-100<a.y<cy+h+100:
                drawables.append((a.y,1,a))
        for b in self.world.buildings:
            drawables.append((b.y,2,b))
        drawables.extend([(p.y,3,p)])
        for y,kind_order,obj in sorted(drawables,key=lambda q:q[0]):
            if isinstance(obj,WorldProp):
                self.draw_prop(obj,cx,cy)
            elif isinstance(obj,Creature):
                self.draw_actor(obj,cx,cy)
            elif isinstance(obj,Building):
                self.draw_building(obj,cx,cy)
            else:
                self.draw_player(cx,cy)
        for m in self.monsters:
            self.draw_actor(m,cx,cy)
        for part in self.particles:
            pygame.draw.circle(self.screen,part[5],(int(part[0]-cx),int(part[1]-cy)),2)
        for x,y,label,t,col in self.floating_text:
            self.draw_text(self.screen,label,(int(x-cx),int(y-cy)),"xs",col,"center")
        self.draw_weather()
        self.draw_lighting()
        self.draw_hud()
        self.draw_minimap()
        self.draw_prompt()
        if self.tutorial_active:
            self.draw_tutorial()

    def draw_prop(self,obj,cx,cy):
        x,y=int(obj.x-cx),int(obj.y-cy)
        if obj.kind.startswith("tree_"):
            arr=self.art[obj.kind]
            stable=sum((i+1)*ord(ch) for i,ch in enumerate(obj.uid))
            spr=arr[stable%len(arr)]
            self.screen.blit(spr,(x-spr.get_width()//2,y-spr.get_height()+14))
        elif obj.kind=="rock":
            stable=sum((i+1)*ord(ch) for i,ch in enumerate(obj.uid))
            spr=self.art["rock"][stable%3]
            self.screen.blit(spr,(x-spr.get_width()//2,y-spr.get_height()+12))
        elif obj.kind=="site":
            site=next((s for s in SITES if "site:"+s["id"]==obj.uid),None)
            if site:
                done=site["id"] in self.world.completed_sites
                pygame.draw.circle(self.screen,(112,174,131) if done else (192,155,97),(x,y),28,2)
                pygame.draw.circle(self.screen,(205,190,137),(x,y),13,1)
                pygame.draw.circle(self.screen,(225,211,160),(x,y),4)
                self.draw_text(self.screen,site["name"],(x,y-42),"xs",PALETTE["gold"] if not done else PALETTE["mint"],"center")
        elif obj.kind=="old_camp":
            pygame.draw.ellipse(self.screen,(0,0,0,75),(x-42,y+10,84,16))
            if len(self.world.completed_sites)==len(SITES):
                spr=self.art["root_guardian"][int(self.anim_time*3)%4]
                self.screen.blit(spr,(x-spr.get_width()//2,y-spr.get_height()+18))
                pygame.draw.circle(self.screen,(155,202,143),(x,y-38),66,2)
                self.draw_text(self.screen,"WURZELHERZ",(x,y-122),"xs",PALETTE["mint"],"center")
            else:
                pygame.draw.circle(self.screen,(79,82,73),(x,y),22)
                pygame.draw.circle(self.screen,(126,119,94),(x,y),14)
                pygame.draw.line(self.screen,(87,55,34),(x-13,y-5),(x+12,y+5),5)
                pygame.draw.line(self.screen,(132,85,43),(x-10,y+7),(x+12,y-7),4)
        else:
            colors={"berry":(111,153,75),"herb":(110,157,83),"mushroom":(178,132,97),
                    "reed":(135,154,87),"branch":(144,99,62),"fiber":(173,174,111),"stone":(139,145,137),"fur":(183,160,130),"resin":(180,132,67),
                    "crystal":(105,185,173),"driftwood":(158,122,81),"flint":(158,159,147)}
            col=colors.get(obj.kind,(150,150,130))
            pygame.draw.ellipse(self.screen,(0,0,0,55),(x-12,y+5,24,7))
            if obj.kind=="crystal":
                pygame.draw.polygon(self.screen,col,[(x,y-18),(x+8,y-5),(x+4,y+8),(x-5,y+9),(x-9,y-4)])
                pygame.draw.line(self.screen,(220,244,218),(x,y-16),(x-3,y+4),2)
            elif obj.kind=="fur":
                for i in range(5):
                    pygame.draw.ellipse(self.screen,(183+i*4,160+i*3,130+i*2),(x-9+i*3,y-5+(i%2)*3,8,7))
            elif obj.kind=="branch" or obj.kind=="driftwood":
                pygame.draw.line(self.screen,(77,52,35),(x-12,y+3),(x+12,y-4),5)
                pygame.draw.line(self.screen,col,(x-12,y+1),(x+12,y-6),2)
            elif obj.kind=="mushroom":
                pygame.draw.ellipse(self.screen,(223,208,174),(x-6,y-2,12,11))
                pygame.draw.ellipse(self.screen,col,(x-12,y-12,24,16))
                pygame.draw.circle(self.screen,(242,224,193),(x-5,y-6),2)
            else:
                for i in range(3):
                    a=i*math.tau/3
                    pygame.draw.ellipse(self.screen,col,(x+math.cos(a)*6-5,y+math.sin(a)*4-8,11,17))

    def draw_actor(self,a,cx,cy):
        x,y=int(a.x-cx),int(a.y-cy)
        frame=int(a.phase*5)%4
        spr=self.art[a.kind][frame]
        if a.vx<0:
            spr=pygame.transform.flip(spr,True,False)
        self.screen.blit(spr,(x-spr.get_width()//2,y-spr.get_height()+8))
        if a.kind=="mist_stalker":
            pygame.draw.ellipse(self.screen,(124,162,157,45),(x-35,y-16,70,30))

    def draw_player(self,cx,cy):
        p=self.player
        frame=int(p.walk)%4 if abs(p.vx)+abs(p.vy)>15 else 0
        spr=self.art["player"][p.direction][frame]
        x,y=int(p.x-cx),int(p.y-cy)
        self.screen.blit(spr,(x-spr.get_width()//2,y-spr.get_height()+12))
        if p.lantern_on:
            pygame.draw.circle(self.screen,(247,192,103),(x+19,y-27),5)

    def draw_building(self,b,cx,cy):
        x,y=int(b.x-cx),int(b.y-cy)
        pygame.draw.ellipse(self.screen,(0,0,0,85),(x-30,y+7,60,13))
        if b.kind=="campfire":
            for a in range(7):
                ang=a*math.tau/7
                pygame.draw.circle(self.screen,(95,101,91),(int(x+math.cos(ang)*19),int(y+math.sin(ang)*9)),5)
            if b.fuel>0:
                flick=math.sin(self.anim_time*9)*3
                pygame.draw.polygon(self.screen,(196,81,35),[(x-10,y+4),(x-5,y-15-flick),(x+2,y-6),(x+9,y-19+flick),(x+12,y+5)])
                pygame.draw.polygon(self.screen,(245,167,63),[(x-5,y+4),(x,y-11),(x+7,y+5)])
        elif b.kind=="workbench":
            pygame.draw.rect(self.screen,(99,67,42),(x-24,y-22,48,28),border_radius=3)
            pygame.draw.rect(self.screen,(173,121,67),(x-22,y-24,44,10),border_radius=3)
            pygame.draw.line(self.screen,(74,49,34),(x-17,y+5),(x-17,y+21),4)
            pygame.draw.line(self.screen,(74,49,34),(x+17,y+5),(x+17,y+21),4)
            pygame.draw.circle(self.screen,(188,188,166),(x+5,y-19),4)
        elif b.kind=="shelter":
            pygame.draw.polygon(self.screen,(105,81,56),[(x-35,y+7),(x,y-36),(x+35,y+7)])
            pygame.draw.polygon(self.screen,(67,80,54),[(x-28,y+4),(x,y-28),(x+28,y+4)])
            pygame.draw.rect(self.screen,(45,49,36),(x-8,y-2,16,16))
        else:
            pygame.draw.line(self.screen,(95,64,42),(x,y+8),(x,y-37),5)
            pygame.draw.rect(self.screen,(118,178,157),(x-11,y-40,22,25),border_radius=5)
            pygame.draw.circle(self.screen,(192,232,193),(x,y-28),5)
            if b.fuel>0:
                pygame.draw.circle(self.screen,(130,213,181),(x,y-28),16,2)

    def draw_weather(self):
        w,h=self.screen.get_size()
        if self.weather in ("Regen","Sturm"):
            count=90 if self.settings["quality"]=="Hoch" else 45
            rng=random.Random(int(self.anim_time*35))
            for _ in range(count):
                x=rng.randrange(w);y=rng.randrange(h)
                pygame.draw.line(self.screen,(135,164,164),(x,y),(x-5,y+15),1)
        elif self.weather=="Nebel":
            fog=pygame.Surface((w,h),pygame.SRCALPHA)
            for i in range(8):
                x=int((i*223+self.anim_time*13)%(w+180)-90)
                y=int(h*.25+(i*79)%int(h*.6))
                pygame.draw.ellipse(fog,(180,194,174,15),(x-100,y-24,210,55))
            self.screen.blit(fog,(0,0))

    def draw_lighting(self):
        night=1-self.daylight()
        if night>.18:
            overlay=pygame.Surface(self.screen.get_size(),pygame.SRCALPHA)
            overlay.fill((5,12,24,int(165*night)))
            self.screen.blit(overlay,(0,0))
        if self.player.lantern_on:
            x=int(self.player.x-self.camera[0]);y=int(self.player.y-self.camera[1]-20)
            glow=pygame.transform.smoothscale(self.lantern_glow,(self.lantern_glow.get_width(),self.lantern_glow.get_height()))
            glow.set_alpha(215)
            self.screen.blit(glow,(x-glow.get_width()//2,y-glow.get_height()//2),special_flags=pygame.BLEND_RGBA_ADD)
        for b in self.world.buildings:
            if b.kind in ("campfire","ward_lamp") and b.fuel>0:
                x=int(b.x-self.camera[0]);y=int(b.y-self.camera[1])
                glow=self.fire_glow.copy();glow.set_alpha(125)
                self.screen.blit(glow,(x-glow.get_width()//2,y-glow.get_height()//2),special_flags=pygame.BLEND_RGBA_ADD)

    def draw_tutorial(self):
        steps=[
            ("WILLKOMMEN IN HAINMARK","Du bist am alten Lager erwacht. Die Wildnis lebt – und sie braucht Hilfe."),
            ("BEWEGUNG","W A S D oder die Pfeiltasten. Halte SHIFT zum Sprinten, aber achte auf Ausdauer."),
            ("SAMMELN","Gehe zu einem Ast oder einer Pflanze und drücke E. Dein Rucksack hat begrenzten Platz."),
            ("HANDWERK","Drücke C, wähle ein Rezept und stelle Werkzeuge her. Ein Beil erschließt Holz."),
            ("TIERE BEOBACHTEN","Gehe nah genug an ein Tier heran und drücke E. Gewalt ist nicht nötig."),
            ("LAGER UND LICHT","Mit B baust du Lagerfeuer, Werkbank, Unterstand oder Bannlaterne."),
            ("DAS ZIEL","Erneuere vier Lebensorte. Nachts halten Licht und sichere Wege die Nebelwesen fern."),
        ]
        idx=min(self.tutorial_step,len(steps)-1)
        w,h=self.screen.get_size()
        r=pygame.Rect(w-440,h-250,410,178)
        self.draw_panel(r,(13,28,22,238),(178,153,98,170))
        self.draw_text(self.screen,steps[idx][0],(r.x+20,r.y+18),"m",PALETTE["gold"])
        self.draw_text(self.screen,steps[idx][1],(r.x+20,r.y+58),"s",PALETTE["cream"])
        self.draw_text(self.screen,"TAB Inventar  ·  C Handwerk  ·  J Journal",(r.x+20,r.bottom-24),"xs",PALETTE["muted"])

    def draw_inventory(self):
        w,h=self.screen.get_size()
        self.draw_panel(pygame.Rect(190,85,w-380,h-170),(12,24,19,248))
        self.draw_text(self.screen,"AUSRÜSTUNG & RUCKSACK",(230,112),"l",PALETTE["gold"])
        self.draw_text(self.screen,f"Traglast  {self.player.inventory.weight():.1f} / {self.player.inventory.capacity:.0f} kg",(w-225,124),"s",PALETTE["muted"],"topright")
        tabs=["Alle","Ressourcen","Natur","Nahrung","Werkzeuge","Medizin"]
        for i,name in enumerate(tabs):
            r=pygame.Rect(225+i*112,155,105,34)
            self.draw_button(r,name,self.inventory_tab==name,True)
        count=0
        for key,(name,desc,cat,weight,col) in ITEMS.items():
            if self.inventory_tab!="Alle":
                allowed={"Ressourcen":"material","Natur":"nature","Nahrung":"food","Werkzeuge":"tool","Medizin":"medicine"}
                if cat!=allowed.get(self.inventory_tab,cat):
                    continue
            count+=1
            idx=count-1
            coln,row=idx%6,idx//6
            x,y=230+coln*88,210+row*82
            r=pygame.Rect(x,y,78,72)
            selected=self.inventory_selected==key
            self.draw_panel(r,(43,65,47,245) if selected else (23,40,31,230),
                            (218,184,111,230) if selected else (75,104,75,180),8)
            self.screen.blit(self.art["icons"][key],(x+22,y+7))
            self.draw_text(self.screen,str(self.player.inventory.items[key]),(x+70,y+65),"xs",PALETTE["gold"],"bottomright")
            if selected:
                self.draw_text(self.screen,name,(x+39,y+78),"xs",PALETTE["cream"],"midtop")
        x=w-440
        self.draw_panel(pygame.Rect(x,205,220,300),(26,42,32,235))
        key=self.inventory_selected
        name,desc,cat,weight,col=ITEMS[key]
        self.screen.blit(pygame.transform.smoothscale(self.art["icons"][key],(74,74)),(x+73,225))
        self.draw_text(self.screen,name,(x+110,315),"m",PALETTE["gold"],"center")
        self.draw_text(self.screen,desc,(x+18,350),"xs",PALETTE["cream"])
        self.draw_text(self.screen,f"Gewicht: {weight:.1f} kg",(x+18,430),"xs",PALETTE["muted"])
        self.draw_text(self.screen,f"Anzahl: {self.player.inventory.items[key]}",(x+18,454),"xs",PALETTE["muted"])
        if key=="waterskin":
            self.draw_text(self.screen,f"Füllung: {self.player.waterskin_water}/3",(x+18,478),"xs",PALETTE["blue"])
        self.draw_panel(pygame.Rect(x,530,220,105),(26,42,32,235))
        self.draw_text(self.screen,"AUSRÜSTUNG",(x+18,546),"s",PALETTE["gold"])
        self.draw_text(self.screen,"Beil  ·  "+("bereit" if self.player.inventory.has("stone_axe") else "—"),(x+18,575),"xs")
        self.draw_text(self.screen,"Laterne  ·  "+("bereit" if self.player.inventory.has("lantern") else "—"),(x+18,598),"xs")
        self.draw_button(pygame.Rect(w-435,h-135,205,45),"HANDWERK ÖFFNEN",False,True)
        self.draw_button(pygame.Rect(w-675,h-135,205,45),"VERWENDEN",False,True)
        self.draw_text(self.screen,"TAB / ESC schließen",(230,h-112),"xs",PALETTE["muted"])

    def draw_craft(self):
        w,h=self.screen.get_size()
        self.draw_panel(pygame.Rect(230,85,w-460,h-170),(12,24,19,249))
        self.draw_text(self.screen,"WERKSTATT",(270,115),"l",PALETTE["gold"])
        keys=[key for key in RECIPES if key not in BUILDINGS]
        for i,key in enumerate(keys):
            y=185+i*51
            r=pygame.Rect(265,y,690,44)
            self.draw_panel(r,(38,59,43,240) if i==self.recipe_index else (22,38,30,225),
                            (211,177,108,190) if i==self.recipe_index else (76,100,72,150),8)
            self.draw_text(self.screen,ITEMS[key][0],(r.x+15,r.centery),"s",PALETTE["cream"],"midleft")
            cost="  ·  ".join(f"{n} {ITEMS[k][0]}" for k,n in RECIPES[key]["cost"].items())
            self.draw_text(self.screen,cost,(r.right-14,r.centery),"xs",PALETTE["muted"],"midright")
        key=keys[self.recipe_index]
        self.draw_panel(pygame.Rect(990,185,350,380),(26,42,32,236))
        self.screen.blit(pygame.transform.smoothscale(self.art["icons"][key],(84,84)),(1123,205))
        self.draw_text(self.screen,ITEMS[key][0],(1165,305),"m",PALETTE["gold"],"center")
        self.draw_text(self.screen,RECIPES[key]["desc"],(1018,345),"s",PALETTE["cream"])
        self.draw_text(self.screen,"BENÖTIGT",(1018,405),"s",PALETTE["gold"])
        for i,(item,n) in enumerate(RECIPES[key]["cost"].items()):
            have=self.player.inventory.items[item]
            col=PALETTE["mint"] if have>=n else PALETTE["red"]
            self.draw_text(self.screen,f"{ITEMS[item][0]}   {have} / {n}",(1018,435+i*25),"xs",col)
        self.draw_button(pygame.Rect(1010,605,310,50),"HERSTELLEN  [ENTER]",True)
        self.draw_button(pygame.Rect(270,605,240,50),"ZURÜCK  [ESC]",False,True)

    def draw_build(self):
        w,h=self.screen.get_size()
        self.draw_panel(pygame.Rect(300,130,w-600,h-260),(12,24,19,249))
        self.draw_text(self.screen,"LAGER & BAUWERKE",(w//2,165),"l",PALETTE["gold"],"center")
        for i,key in enumerate(BUILDINGS):
            y=230+i*75
            r=pygame.Rect(420,y,600,58)
            self.draw_panel(r,(37,58,41,235) if i==self.build_index else (22,39,30,225),
                            (212,177,107,180) if i==self.build_index else (76,103,73,170),9)
            self.draw_text(self.screen,BUILD_NAMES[key],(r.x+20,r.centery),"m",PALETTE["cream"],"midleft")
            cost=" · ".join(f"{n} {ITEMS[k][0]}" for k,n in RECIPES[key]["cost"].items())
            self.draw_text(self.screen,cost,(r.right-18,r.centery),"xs",PALETTE["muted"],"midright")
        self.draw_text(self.screen,"↑ / ↓ wählen  ·  ENTER bauen  ·  ESC schließen",(w//2,h-165),"s",PALETTE["muted"],"center")

    def draw_journal(self):
        w,h=self.screen.get_size()
        self.draw_panel(pygame.Rect(210,90,w-420,h-180),(13,26,21,248))
        self.draw_text(self.screen,"FELDTAGEBUCH",(250,120),"l",PALETTE["gold"])
        self.draw_text(self.screen,"DIE AUFGABE",(255,180),"m",PALETTE["mint"])
        self.draw_text(self.screen,"Der Grauschleier verändert die Wanderwege und lässt Quellen versiegen.",(255,220),"s")
        self.draw_text(self.screen,"Beobachte die Tiere, lerne die Regionen kennen und erneuere alle vier Lebensorte.",(255,250),"s")
        for i,site in enumerate(SITES):
            y=315+i*74
            done=site["id"] in self.world.completed_sites
            self.draw_panel(pygame.Rect(250,y,w-500,60),(37,57,42,220) if done else (23,40,31,225))
            self.draw_text(self.screen,("✓  " if done else "○  ")+site["name"],(270,y+10),"m",PALETTE["mint"] if done else PALETTE["cream"])
            self.draw_text(self.screen,site["desc"],(270,y+37),"xs",PALETTE["muted"])
        animals=", ".join(sorted(self.discovered_species)) or "Noch keine Arten beobachtet."
        self.draw_text(self.screen,"BEOBACHTETE ARTEN",(255,h-245),"s",PALETTE["gold"])
        self.draw_text(self.screen,animals,(255,h-215),"xs",PALETTE["cream"])
        self.draw_text(self.screen,"J / ESC schließen",(255,h-125),"xs",PALETTE["muted"])

    def draw_map(self):
        w,h=self.screen.get_size()
        self.draw_panel(pygame.Rect(135,60,w-270,h-120),(11,24,20,250))
        self.draw_text(self.screen,"KARTE VON HAINMARK",(170,85),"l",PALETTE["gold"])
        scale=min((w-360)/(MAP_W*TILE),(h-220)/(MAP_H*TILE))
        mw,mh=int(MAP_W*TILE*scale),int(MAP_H*TILE*scale)
        x0=(w-mw)//2;y0=(h-mh)//2+10
        sw=max(1,int(TILE*scale))
        for y in range(MAP_H):
            for x in range(MAP_W):
                if (x,y) not in self.world.discovered: continue
                kind=self.world.tiles[y][x]
                color={"grass":(68,104,58),"dark":(32,77,53),"dirt":(125,104,72),"sand":(183,167,120),
                       "moss":(70,91,58),"mud":(92,92,67),"rock":(111,121,111),"water":(50,101,114)}[kind]
                pygame.draw.rect(self.screen,color,(x0+x*scale*TILE,y0+y*scale*TILE,sw+1,sw+1))
        for site in SITES:
            x=x0+site["x"]*TILE*scale;y=y0+site["y"]*TILE*scale
            col=PALETTE["mint"] if site["id"] in self.world.completed_sites else PALETTE["gold"]
            pygame.draw.circle(self.screen,col,(int(x),int(y)),max(3,int(6*scale)))
        px=x0+self.player.x*scale;py=y0+self.player.y*scale
        pygame.draw.circle(self.screen,(245,232,189),(int(px),int(py)),max(3,int(5*scale)))
        self.draw_text(self.screen,"M / ESC schließen",(170,h-100),"xs",PALETTE["muted"])

    def draw_pause(self):
        self.draw_world()
        shade=pygame.Surface(self.screen.get_size(),pygame.SRCALPHA);shade.fill((0,0,0,135));self.screen.blit(shade,(0,0))
        self.draw_panel(pygame.Rect(470,220,500,430),(13,26,21,248))
        self.draw_text(self.screen,"PAUSE",(720,260),"l",PALETTE["gold"],"center")
        labels=["WEITER","SPIEL SPEICHERN","EINSTELLUNGEN","HAUPTMENÜ"]
        for i,label in enumerate(labels):
            self.draw_button(pygame.Rect(530,300+i*68,380,54),label,i==0)

    def draw_credits(self):
        self.draw_menu_background()
        w,h=self.screen.get_size()
        self.draw_panel(pygame.Rect(260,135,w-520,h-270),(14,28,22,242))
        self.draw_text(self.screen,"FELDHANDBUCH",(w//2,190),"l",PALETTE["gold"],"center")
        lines=["WILDSHIFT – Jenseits des Nebels","Ein Survival-Abenteuer über Natur, Beobachtung und Gleichgewicht.",
               "Konzept, Spielsysteme und prozedurale 2D-Grafik: MOSSBOUND INTERACTIVE",
               "Alle Grafiken und Klänge dieser Version werden direkt im Spiel erzeugt.",
               "Inspiration: die Waldspiel-Rendering- und Audioideen sowie AETHERFALLs",
               "dynamische Welt, Wetter-, Zeit- und Expeditionssysteme.",
               "ESC kehrt zurück."]
        for i,line in enumerate(lines):
            self.draw_text(self.screen,line,(w//2,280+i*48),"s",PALETTE["cream"] if i<4 else PALETTE["muted"],"center")

    def draw_victory(self):
        self.draw_menu_background()
        w,h=self.screen.get_size()
        self.draw_panel(pygame.Rect(210,145,w-420,h-290),(12,27,21,245),(170,197,135,190))
        self.draw_text(self.screen,"DAS WURZELHERZ ERWACHT",(w//2,220),"l",PALETTE["gold"],"center")
        self.draw_text(self.screen,"Vier Lebensorte sind wieder im Gleichgewicht.",(w//2,300),"m",PALETTE["cream"],"center")
        self.draw_text(self.screen,"Hainmarks Tiere finden ihre Wege zurück. Der Nebel zieht sich zurück.",(w//2,350),"s",PALETTE["muted"],"center")
        self.draw_text(self.screen,f"Deine Expedition: Tag {self.day}  ·  {len(self.discovered_species)} beobachtete Tierarten",(w//2,425),"s",PALETTE["mint"],"center")
        self.draw_button(pygame.Rect(w//2-170,520,340,56),"ZURÜCK ZUM HAUPTMENÜ",True)
        self.draw_text(self.screen,"ENTER / ESC",(w//2,610),"xs",PALETTE["muted"],"center")

    def render(self):
        if self.mode=="intro": self.draw_intro()
        elif self.mode=="menu": self.draw_menu()
        elif self.mode=="settings": self.draw_settings()
        elif self.mode=="play": self.draw_world()
        elif self.mode=="inventory": self.draw_world();self.draw_inventory()
        elif self.mode=="craft": self.draw_world();self.draw_craft()
        elif self.mode=="build": self.draw_world();self.draw_build()
        elif self.mode=="journal": self.draw_world();self.draw_journal()
        elif self.mode=="map": self.draw_world();self.draw_map()
        elif self.mode=="pause": self.draw_pause()
        elif self.mode=="credits": self.draw_credits()
        elif self.mode=="victory": self.draw_victory()
        pygame.display.flip()

    def run(self):
        while self.running:
            dt=min(self.clock.tick(FPS)/1000.0,.05)
            for event in pygame.event.get():
                self.handle_event(event)
            if self.mode=="play":
                self.update_build_fuel(dt)
            self.update(dt)
            self.render()
        if self.world:
            self.save_game(quiet=True)
        self.save_settings()
        pygame.quit()


if __name__ == "__main__":
    game = Game()
    game.run()
