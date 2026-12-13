# -*- coding: utf-8 -*-
"""AETHERFALL: THE LAST SIGNAL — cinematic 2D expedition (pygame-ce)."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

import pygame

TITLE = "AETHERFALL: THE LAST SIGNAL"
VERSION = "3.5.0"
BASE_W, BASE_H = 1600, 900
WORLD = (3200, 2300)
ROOT = Path(__file__).resolve().parent
AUDIO = ROOT / "assets" / "audio"
SAVE = Path.home() / ".aetherfall_reforged.json"
SETTINGS = Path.home() / ".aetherfall_settings.json"

C = {
    "bg": (5, 10, 21), "panel": (7, 19, 34), "panel2": (12, 31, 49),
    "white": (229, 243, 250), "muted": (123, 153, 171),
    "cyan": (82, 226, 255), "mint": (110, 246, 194),
    "gold": (255, 202, 119), "pink": (212, 139, 255),
    "line": (42, 91, 116), "dark": (3, 8, 16)
}

ZONES = [
    {"name": "LEUCHTWÄLDER", "x": 0, "w": 1080,
     "floor": (14, 37, 43), "deep": (10, 28, 35),
     "accent": (83, 239, 191)},
    {"name": "VERSUNKENE STADT", "x": 1080, "w": 1060,
     "floor": (15, 30, 48), "deep": (9, 21, 39),
     "accent": (103, 194, 255)},
    {"name": "ASCHEEBENE", "x": 2140, "w": 1060,
     "floor": (46, 34, 32), "deep": (30, 23, 26),
     "accent": (255, 181, 111)}
]


def clamp(value, low, high):
    return max(low, min(high, value))


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def rgba_surface(size):
    return pygame.Surface(size, pygame.SRCALPHA)


class Audio:
    def __init__(self):
        self.ok = False
        self.muted = False
        self.volume = 0.58
        self.sounds = {}
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self.ok = True
            names = ("button1", "on", "complete", "beep_02", "terminal_se",
                     "mission_clear_se", "shield_regen_se",
                     "footstep00", "footstep02", "footstep06", "footstep09")
            for name in names:
                folders = ("footsteps",) if name.startswith("footstep") else ("sfx",)
                extensions = (".ogg", ".wav")
                for folder in folders:
                    for ext in extensions:
                        path = AUDIO / folder / (name + ext)
                        if path.exists():
                            try:
                                self.sounds[name] = pygame.mixer.Sound(str(path))
                                break
                            except pygame.error:
                                pass
                    if name in self.sounds:
                        break
            music = AUDIO / "music" / "sector.mp3"
            if music.exists():
                try:
                    pygame.mixer.music.load(str(music))
                    pygame.mixer.music.set_volume(self.volume * 0.38)
                    pygame.mixer.music.play(-1)
                except pygame.error:
                    pass
        except pygame.error:
            self.ok = False

    def play(self, name):
        if self.ok and not self.muted and name in self.sounds:
            try:
                sound = self.sounds[name]
                sound.set_volume(self.volume)
                sound.play()
            except pygame.error:
                pass

    def set_volume(self, value):
        self.volume = clamp(float(value), 0.0, 1.0)
        if self.ok:
            try:
                pygame.mixer.music.set_volume(0 if self.muted else self.volume * 0.38)
            except pygame.error:
                pass

    def toggle(self):
        self.muted = not self.muted
        if self.ok:
            try:
                pygame.mixer.music.set_volume(0 if self.muted else self.volume * 0.38)
            except pygame.error:
                pass


class Particle:
    def __init__(self, x, y, colour, power=1.0):
        self.x, self.y = float(x), float(y)
        angle = random.random() * math.tau
        speed = random.uniform(25, 115) * power
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.life = random.uniform(0.55, 1.35)
        self.total = self.life
        self.radius = random.uniform(1.5, 4.2) * power
        self.colour = colour

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.985
        self.vy *= 0.985
        self.life -= dt

    def draw(self, surface, camera):
        if self.life <= 0:
            return
        alpha = int(220 * self.life / self.total)
        radius = max(1, int(self.radius * (0.45 + self.life / self.total)))
        stamp = rgba_surface((radius * 4 + 2, radius * 4 + 2))
        pygame.draw.circle(stamp, (*self.colour, alpha),
                           (stamp.get_width() // 2, stamp.get_height() // 2), radius)
        surface.blit(stamp, (int(self.x - camera[0] - stamp.get_width() // 2),
                             int(self.y - camera[1] - stamp.get_height() // 2)))


class Game:
    def __init__(self):
        pygame.init()
        self.windowed_size = (1600, 900)
        self.fullscreen = True
        try:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN | pygame.DOUBLEBUF)
        except pygame.error:
            self.fullscreen = False
            self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        pygame.display.set_caption(TITLE + "  |  " + VERSION)
        pygame.mouse.set_visible(True)
        self.clock = pygame.time.Clock()
        self.audio = Audio()
        self.fonts = {}
        self.running = True
        self.state = "intro"
        self.timer = 0.0
        self.elapsed = 0.0
        self.camera = [0.0, 0.0]
        self.keys = set()
        self.mouse = (0, 0)
        self.menu_selection = 0
        self.stars = [(random.randrange(2000), random.randrange(1200),
                       random.choice((1, 1, 1, 2, 2))) for _ in range(190)]
        self.player = {"x": 500.0, "y": 1150.0, "stamina": 100.0,
                       "speed": 245.0, "walk": 0.0, "face": (1.0, 0.0)}
        self.beacons = [
            {"id": 0, "name": "Wurzelkern", "pos": (440, 430), "zone": 0},
            {"id": 1, "name": "Mooswarte", "pos": (820, 1770), "zone": 0},
            {"id": 2, "name": "Tiefenarchiv", "pos": (1510, 580), "zone": 1},
            {"id": 3, "name": "Himmelsantenne", "pos": (1960, 1770), "zone": 1},
            {"id": 4, "name": "Sonnenreaktor", "pos": (2600, 620), "zone": 2},
            {"id": 5, "name": "Echo-Turm", "pos": (2860, 1780), "zone": 2},
        ]
        self.memories = [
            {"id": 0, "pos": (210, 850), "title": "Der erste Morgen",
             "text": "Als die Sterne näher kamen, verstummten die Maschinen."},
            {"id": 1, "pos": (760, 970), "title": "Eine leere Stadt",
             "text": "Niemand ging fort. Die Stadt vergaß nur, wie man aufwacht."},
            {"id": 2, "pos": (1240, 1260), "title": "Das Archiv",
             "text": "Die Erinnerung wurde in Licht gespeichert, damit sie nicht vergeht."},
            {"id": 3, "pos": (1850, 350), "title": "Die letzte Karte",
             "text": "Jenseits der Asche liegt kein Ende. Nur eine Entscheidung."},
            {"id": 4, "pos": (2320, 1120), "title": "Wärme",
             "text": "Ein kleines Licht kann eine ganze Welt verändern."},
            {"id": 5, "pos": (3020, 1020), "title": "Die Stimme",
             "text": "Wenn du das hörst, ist das Signal bei dir angekommen."},
            {"id": 6, "pos": (1130, 1960), "title": "Der Hüter",
             "text": "Wir haben nicht auf Rettung gewartet. Wir haben sie vorbereitet."},
            {"id": 7, "pos": (2710, 2030), "title": "Morgen",
             "text": "Manchmal beginnt ein neuer Anfang mit einem einzigen Schritt."},
        ]
        self.npcs = [
            {"pos": (590, 1290), "name": "ECHO",
             "line": "Ich habe auf jemanden gewartet, der das Licht zurückbringt.",
             "coat": (65, 155, 151), "hair": (36, 48, 62)},
            {"pos": (1710, 1060), "name": "ARCHIVIST",
             "line": "Jede Erinnerung ist ein Teil des Weges.",
             "coat": (94, 116, 190), "hair": (55, 57, 78)},
            {"pos": (2440, 1440), "name": "WÄCHTER",
             "line": "Das letzte Tor öffnet sich nur mit allen sechs Signalen.",
             "coat": (167, 104, 71), "hair": (47, 42, 42)},
        ]
        self.activated = set()
        self.collected = set()
        self.read = set()
        self.obstacles = []
        self.ground_marks = []
        self.ground_patches = []
        self.particles = []
        self.fireflies = []
        self.glows = {}
        self.glow_cache = {}
        self.gradient_cache = {}
        self.scan_t = 0.0
        self.banner = ""
        self.banner_t = 0.0
        self.tutorial_step = 0
        self.tutorial_done = False
        self.tutorial = True
        self.show_fps = False
        self.play_time = 0.0
        self.distance = 0.0
        self.footstep_t = 0.0
        self.autosave_timer = 0.0
        self.menu_camera = [0.0, 0.0]
        self.title_cache = {}
        self.menu_vignette = None
        self.make_art_assets()
        self.make_world()
        self.make_glows()
        self.load(quiet=True)
        self.load_settings()

    @property
    def ui_scale(self):
        w, h = self.screen.get_size()
        return clamp(min(w / BASE_W, h / BASE_H), 0.82, 1.5)

    def font(self, size, bold=False):
        actual = max(11, int(size * self.ui_scale))
        key = (actual, bold)
        if key not in self.fonts:
            self.fonts[key] = pygame.font.SysFont("dejavusans", actual, bold=bold)
        return self.fonts[key]

    def text(self, surface, value, position, size=18, colour=None,
             anchor="topleft", bold=False):
        image = self.font(size, bold).render(str(value), True, colour or C["white"])
        rect = image.get_rect()
        setattr(rect, anchor, position)
        surface.blit(image, rect)
        return rect

    def panel(self, rect, alpha=226, accent=None):
        x, y, w, h = [int(v) for v in rect]
        if w <= 0 or h <= 0:
            return
        layer = rgba_surface((w, h))
        pygame.draw.rect(layer, (*C["panel"], alpha), (0, 0, w, h),
                         border_radius=max(8, int(13 * self.ui_scale)))
        pygame.draw.rect(layer, (*C["line"], min(255, alpha + 15)),
                         (0, 0, w, h), max(1, int(self.ui_scale)),
                         border_radius=max(8, int(13 * self.ui_scale)))
        if accent:
            pygame.draw.rect(layer, (*accent, 230), (0, 0, max(3, int(4 * self.ui_scale)), h),
                             border_radius=4)
        self.screen.blit(layer, (x, y))

    def make_glows(self):
        palette = {
            "cyan": (74, 213, 255), "mint": (75, 235, 173),
            "gold": (255, 176, 79), "pink": (188, 112, 255),
            "blue": (70, 127, 255)
        }
        for name, colour in palette.items():
            side = 256
            glow = rgba_surface((side, side))
            centre = side // 2
            for radius in range(centre, 0, -3):
                t = 1.0 - radius / centre
                alpha = int(1 + 29 * t * t)
                pygame.draw.circle(glow, (*colour, alpha), (centre, centre), radius)
            self.glows[name] = glow

    def glow(self, point, name="cyan", scale=1.0):
        size = max(48, int(256 * scale))
        key = (name, size)
        if key not in self.glow_cache:
            self.glow_cache[key] = (self.glows[name] if size == 256 else
                                    pygame.transform.smoothscale(self.glows[name], (size, size)))
        surface = self.glow_cache[key]
        x = int(point[0] - surface.get_width() / 2)
        y = int(point[1] - surface.get_height() / 2)
        self.screen.blit(surface, (x, y), special_flags=pygame.BLEND_RGBA_ADD)

    def make_art_assets(self):
        """Create cached forest tiles and layered sprites before play begins."""
        self.tile_size=64
        self.tile_sprites={}
        tile_specs={
            "grass":((69,119,62),(44,91,48),(133,163,83)),
            "forest":((42,83,49),(25,59,38),(88,132,66)),
            "path":((128,111,77),(91,78,59),(179,155,108)),
            "stone":((82,105,107),(48,69,74),(140,153,139)),
            "wetstone":((48,84,89),(28,57,65),(95,140,139)),
            "ash":((91,73,60),(60,52,48),(139,103,75)),
            "sand":((167,146,104),(117,103,77),(208,186,133)),
            "water":((21,73,88),(12,45,64),(82,151,156)),
            "moss":((55,93,62),(32,68,47),(110,145,77))}
        for kind,(base,shadow,light) in tile_specs.items():
            variants=[]
            for variant in range(5):
                rng=random.Random(sum(ord(ch) for ch in kind)*97+variant*731)
                tile=rgba_surface((64,64));tile.fill(base)
                for _ in range(76):
                    x,y=rng.randrange(3,61),rng.randrange(3,61)
                    tone=rng.choice((base,shadow,light))
                    size=rng.choice((1,1,2,3))
                    pygame.draw.rect(tile,tone,(x,y,size,size))
                if kind in ("grass","forest","moss"):
                    for _ in range(12):
                        x,y=rng.randrange(5,59),rng.randrange(9,61)
                        pygame.draw.line(tile,rng.choice((light,shadow)),(x,y),
                                         (x-rng.randrange(1,4),y-rng.randrange(3,8)),1)
                    if variant in (1,3):
                        x,y=rng.randrange(10,55),rng.randrange(14,55)
                        flower=rng.choice(((235,220,180),(197,166,211),(240,197,123)))
                        pygame.draw.circle(tile,(53,91,49),(x,y+2),3)
                        pygame.draw.circle(tile,flower,(x,y),2)
                        pygame.draw.circle(tile,(245,227,156),(x,y),1)
                    if kind=="forest":
                        pygame.draw.ellipse(tile,(21,52,37),(3,42,22,14))
                        pygame.draw.ellipse(tile,(65,103,58),(35,3,25,19))
                elif kind in ("path","sand","ash"):
                    for _ in range(9):
                        x,y=rng.randrange(5,57),rng.randrange(5,57)
                        pygame.draw.ellipse(tile,shadow,(x,y,rng.randrange(3,8),rng.randrange(2,5)))
                elif kind in ("stone","wetstone"):
                    for _ in range(4):
                        x,y=rng.randrange(2,46),rng.randrange(2,46)
                        rw,rh=rng.randrange(10,20),rng.randrange(8,16)
                        pygame.draw.rect(tile,shadow,(x,y,rw,rh),border_radius=3)
                        pygame.draw.line(tile,light,(x+2,y+2),(x+rw-3,y+2),1)
                        pygame.draw.line(tile,(33,54,61),(x+rw//2,y+rh//2),
                                         (x+rw//2+3,y+rh-2),1)
                elif kind=="water":
                    for _ in range(6):
                        x,y=rng.randrange(6,51),rng.randrange(7,57)
                        pygame.draw.arc(tile,light,(x,y,13,6),.2,2.5,1)
                pygame.draw.line(tile,light,(1,1),(62,1),1)
                pygame.draw.line(tile,shadow,(1,63),(63,63),2)
                variants.append(tile.convert_alpha())
            self.tile_sprites[kind]=variants

        self.tree_sprites=[]
        palettes=[
            ((23,64,43),(35,91,53),(61,128,67),(112,163,83)),
            ((20,57,53),(31,83,71),(55,119,93),(108,163,125)),
            ((70,53,35),(113,73,38),(166,108,49),(218,160,76)),
            ((18,53,48),(25,76,62),(39,111,78),(84,158,111))]
        for variant,palette in enumerate(palettes):
            rng=random.Random(190+variant*19)
            tree=rgba_surface((120,146));dark,mid,bright,shine=palette
            pygame.draw.ellipse(tree,(5,20,14,110),(12,116,98,24))
            pygame.draw.polygon(tree,(69,48,31),[(48,86),(69,87),(76,127),(89,134),
                (72,131),(60,119),(54,139),(48,124),(27,133),(41,118)])
            pygame.draw.polygon(tree,(107,73,42),[(51,91),(63,90),(68,126),(57,118),(49,132),(53,111)])
            pygame.draw.line(tree,(151,106,61),(55,101),(57,126),3)
            pygame.draw.line(tree,(80,57,35),(57,97),(27,61),6)
            pygame.draw.line(tree,(80,57,35),(61,94),(93,58),6)
            clusters=[(59,43,29),(34,58,25),(86,57,27),(43,81,23),(79,80,24),(61,66,31)]
            for cx,cy,radius in clusters:
                pygame.draw.circle(tree,dark,(cx+2,cy+4),radius+2)
            for cx,cy,radius in clusters:
                pygame.draw.circle(tree,mid,(cx,cy),radius)
            for cx,cy,radius in clusters:
                pygame.draw.circle(tree,bright,(cx-5,cy-7),max(5,int(radius*.62)))
                pygame.draw.arc(tree,shine,(cx-radius//2,cy-radius//2,radius,radius),.5,2.8,3)
            for _ in range(80):
                cx,cy,radius=rng.choice(clusters)
                px=int(cx+rng.uniform(-radius*.6,radius*.6))
                py=int(cy+rng.uniform(-radius*.55,radius*.55))
                pygame.draw.ellipse(tree,rng.choice((bright,shine,mid,dark)),
                                    (px,py,rng.randrange(2,5),rng.randrange(2,4)))
            self.tree_sprites.append(tree)

        self.bush_sprites=[]
        for variant in range(3):
            rng=random.Random(710+variant);bush=rgba_surface((86,62))
            pygame.draw.ellipse(bush,(4,17,13,90),(5,43,76,15))
            for i in range(6):
                x=14+i*12;y=rng.randrange(18,34);r=rng.randrange(13,20)
                pygame.draw.circle(bush,(20,61,40),(x+2,y+3),r)
                pygame.draw.circle(bush,(35+variant*3,98+variant*5,52+variant*4),(x,y),r)
                pygame.draw.circle(bush,(91,145,73),(x-5,y-6),max(3,r//3))
            self.bush_sprites.append(bush)

        self.rock_sprites=[]
        for variant in range(4):
            rock=rgba_surface((78,58))
            pygame.draw.ellipse(rock,(4,12,16,95),(7,42,65,13))
            pts=[(7,43),(10,28),(24,10),(44,5),(65,19),(72,39),(59,49),(22,51)]
            pygame.draw.polygon(rock,(53+variant*4,68+variant*3,69+variant*3),pts)
            pygame.draw.polygon(rock,(106,127,122),[pts[1],pts[2],pts[3],pts[4],(40,26)])
            pygame.draw.polygon(rock,(147,158,143),[pts[2],pts[3],(44,23),(25,26)])
            pygame.draw.polygon(rock,(31,48,53),pts,2)
            self.rock_sprites.append(rock)

        self.ruin_sprites=[]
        for variant in range(3):
            ruin=rgba_surface((116,132))
            pygame.draw.ellipse(ruin,(4,12,18,100),(9,111,100,16))
            stone=(62+variant*5,77+variant*4,83+variant*4)
            pygame.draw.polygon(ruin,(34,48,58),[(20,116),(16,60),(30,28),(44,22),(49,115)])
            pygame.draw.polygon(ruin,stone,[(24,113),(23,63),(35,32),(47,30),(54,113)])
            pygame.draw.polygon(ruin,(48,61,70),[(67,117),(64,52),(78,16),(91,23),(96,117)])
            pygame.draw.polygon(ruin,(119,139,145),[(71,110),(70,53),(79,27),(86,32),(89,110)])
            pygame.draw.polygon(ruin,(42,55,64),[(14,49),(28,35),(85,31),(104,48),(100,60),(20,61)])
            pygame.draw.line(ruin,(119,139,145),(30,48),(87,44),3)
            self.ruin_sprites.append(ruin)

        self.crystal_sprites=[]
        for variant in range(3):
            crystal=rgba_surface((72,112))
            pygame.draw.ellipse(crystal,(5,18,25,90),(8,94,58,12))
            for ox,bw,height,col in ((7,19,58,(34,104,135)),(26,22,93,(48,147,166)),(48,17,51,(40,111,139))):
                poly=[(ox,96),(ox+bw//3,int(96-height*.78)),(ox+bw//2,96-height),(ox+bw,96)]
                pygame.draw.polygon(crystal,col,poly)
                pygame.draw.polygon(crystal,(145,223,218),poly,2)
            self.crystal_sprites.append(crystal)

        self.person_sprites={}
        outfits={"player":((48,108,119),(31,48,52)),
                 "echo":((69,139,111),(29,48,39)),
                 "archivist":((86,116,157),(42,49,72)),
                 "warden":((144,91,61),(55,39,34))}
        for name,(coat,pack) in outfits.items():
            frames=[]
            for frame in range(3):
                sprite=rgba_surface((58,78));bob=frame%2
                pygame.draw.ellipse(sprite,(4,15,20,100),(8,66,43,10))
                stride=(-3,0,3)[frame]
                pygame.draw.ellipse(sprite,(24,31,37),(16+stride,56,11,14))
                pygame.draw.ellipse(sprite,(24,31,37),(32-stride,56,11,14))
                pygame.draw.rect(sprite,pack,(13,28+bob,31,30),border_radius=7)
                shape=[(17,28+bob),(11,50+bob),(17,60+bob),(40,60+bob),(47,50+bob),(41,28+bob)]
                pygame.draw.polygon(sprite,coat,shape)
                pygame.draw.polygon(sprite,tuple(min(255,v+30) for v in coat),shape,2)
                pygame.draw.line(sprite,(192,179,139),(29,32+bob),(29,57+bob),2)
                pygame.draw.line(sprite,coat,(15,33+bob),(9,49+bob),6)
                pygame.draw.line(sprite,coat,(43,33+bob),(49,48+bob),6)
                pygame.draw.circle(sprite,(211,181,149),(10,51+bob),4)
                pygame.draw.circle(sprite,(211,181,149),(49,50+bob),4)
                pygame.draw.circle(sprite,(220,190,159),(29,20+bob),12)
                pygame.draw.arc(sprite,(39,43,45),(17,8+bob,24,24),.05,3.12,6)
                pygame.draw.line(sprite,(111,219,218),(32,19+bob),(40,20+bob),3)
                frames.append(sprite)
            self.person_sprites[name]=frames
        self.menu_vignette=None

    def build_terrain_map(self):
        rng=random.Random(92026);tile=self.tile_size
        self.terrain_cols=(WORLD[0]+tile-1)//tile
        self.terrain_rows=(WORLD[1]+tile-1)//tile
        terrain=[]
        for ty in range(self.terrain_rows):
            row=[]
            for tx in range(self.terrain_cols):
                wx=tx*tile+tile//2
                zone=0 if wx<1080 else 1 if wx<2140 else 2
                roll=rng.random()
                if zone==0:kind="forest" if roll<.57 else "grass" if roll<.85 else "moss"
                elif zone==1:kind="wetstone" if roll<.48 else "stone" if roll<.83 else "moss"
                else:kind="ash" if roll<.60 else "sand" if roll<.83 else "stone"
                row.append(kind)
            terrain.append(row)
        for ty in range(self.terrain_rows):
            y=ty*tile+tile//2
            centre=1605+int(math.sin(y*.0042)*155)+int(math.sin(y*.011)*38)
            for tx in range(self.terrain_cols):
                x=tx*tile+tile//2
                if 1080<=x<2140 and abs(x-centre)<92:
                    terrain[ty][tx]="water"
        route=[(500,1150),(440,430),(820,1770),(760,970),(1240,1260),
               (1510,580),(1710,1060),(1960,1770),(2320,1120),(2600,620),
               (2860,1780),(3100,1150)]
        for a,b in zip(route,route[1:]):
            steps=max(1,int(dist(a,b)/22))
            for step in range(steps+1):
                k=step/steps;tx=int((a[0]+(b[0]-a[0])*k)//tile);ty=int((a[1]+(b[1]-a[1])*k)//tile)
                for oy in (-1,0,1):
                    for ox in (-1,0,1):
                        ix,iy=tx+ox,ty+oy
                        if 0<=ix<self.terrain_cols and 0<=iy<self.terrain_rows:
                            zone=0 if ix*tile<1080 else 1 if ix*tile<2140 else 2
                            if zone==0:terrain[iy][ix]="path" if abs(ox)+abs(oy)<=1 else terrain[iy][ix]
                            elif zone==1 and terrain[iy][ix]!="water":terrain[iy][ix]="stone"
                            elif zone==2:terrain[iy][ix]="path" if abs(ox)+abs(oy)<=1 else terrain[iy][ix]
        self.terrain_grid=terrain
        self.terrain_variants=[[rng.randrange(5) for _ in range(self.terrain_cols)]
                               for _ in range(self.terrain_rows)]

    def make_world(self):
        rng=random.Random(4407)
        safe=[((500,1150),160)]
        safe.extend((b["pos"],115) for b in self.beacons)
        safe.extend((m["pos"],72) for m in self.memories)
        safe.extend((n["pos"],86) for n in self.npcs)
        for _ in range(525):
            x=rng.randrange(65,WORLD[0]-65);y=rng.randrange(65,WORLD[1]-65)
            if any(dist((x,y),pos)<radius for pos,radius in safe):
                continue
            size=rng.randrange(19,55)
            zone=0 if x<1080 else 1 if x<2140 else 2
            if zone==0:
                kind=rng.choices(("tree","bush","rock","crystal"),weights=(63,16,14,7),k=1)[0]
            elif zone==1:
                kind=rng.choices(("tree","bush","rock","crystal","ruin"),weights=(17,12,18,12,41),k=1)[0]
            else:
                kind=rng.choices(("tree","rock","crystal","ruin"),weights=(9,39,25,27),k=1)[0]
            self.obstacles.append({"rect":pygame.Rect(x-size,y-size,size*2,size*2),
                                   "kind":kind,"size":size,"variant":rng.randrange(4),
                                   "seed":rng.random()})
        self.obstacles.sort(key=lambda item:item["rect"].bottom)
        self.build_terrain_map()
        for _ in range(130):
            self.fireflies.append([rng.randrange(1080),rng.randrange(WORLD[1]),
                                   rng.random()*math.tau,rng.uniform(.55,1.4)])

    def notice(self, message, duration=3.0):
        self.banner = message
        self.banner_t = duration

    def save_settings(self):
        data = {"volume": self.audio.volume, "muted": self.audio.muted,
                "tutorial": self.tutorial, "show_fps": self.show_fps,
                "fullscreen": self.fullscreen}
        try:
            temporary = SETTINGS.with_suffix(".tmp")
            temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
            temporary.replace(SETTINGS)
        except OSError:
            pass

    def load_settings(self):
        try:
            data = json.loads(SETTINGS.read_text(encoding="utf-8"))
            self.audio.set_volume(clamp(float(data.get("volume", 0.58)), 0, 1))
            self.audio.muted = bool(data.get("muted", False))
            self.tutorial = bool(data.get("tutorial", True))
            self.show_fps = bool(data.get("show_fps", False))
            if self.audio.ok:
                pygame.mixer.music.set_volume(
                    0 if self.audio.muted else self.audio.volume * 0.38)
            # Fullscreen is deliberately the default, even on an old save.
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            pass

    def save(self, quiet=False):
        data = {
            "version": 4,
            "player": {"x": self.player["x"], "y": self.player["y"]},
            "beacons": sorted(self.activated),
            "memories": sorted(self.collected),
            "read": sorted(self.read),
            "play_time": self.play_time,
            "tutorial_done": self.tutorial_done,
        }
        try:
            temporary = SAVE.with_suffix(".tmp")
            temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
            temporary.replace(SAVE)
            if not quiet:
                self.notice("SPIELSTAND GESICHERT.")
                self.audio.play("on")
        except OSError:
            if not quiet:
                self.notice("SPEICHERN FEHLGESCHLAGEN.")

    def load(self, quiet=False):
        if not SAVE.exists():
            return
        try:
            data = json.loads(SAVE.read_text(encoding="utf-8"))
            player = data.get("player", {})
            self.player["x"] = clamp(float(player.get("x", 500)), 25, WORLD[0] - 25)
            self.player["y"] = clamp(float(player.get("y", 1150)), 25, WORLD[1] - 25)
            self.activated = {int(i) for i in data.get("beacons", [])
                              if str(i).isdigit() and 0 <= int(i) < 6}
            self.collected = {int(i) for i in data.get("memories", [])
                              if str(i).isdigit() and 0 <= int(i) < 8}
            self.read = {int(i) for i in data.get("read", [])
                         if str(i).isdigit() and 0 <= int(i) < 8}
            self.play_time = max(0.0, float(data.get("play_time", 0)))
            self.tutorial_done = bool(data.get("tutorial_done", False))
            if not quiet:
                self.notice("SPIELSTAND GELADEN.")
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            if not quiet:
                self.notice("Spielstand konnte nicht gelesen werden.")

    def nearest(self):
        player_pos = (self.player["x"], self.player["y"])
        candidates = []
        candidates.extend((dist(player_pos, b["pos"]), "beacon", b)
                          for b in self.beacons if b["id"] not in self.activated)
        candidates.extend((dist(player_pos, m["pos"]), "memory", m)
                          for m in self.memories if m["id"] not in self.collected)
        candidates.extend((dist(player_pos, n["pos"]), "npc", n) for n in self.npcs)
        if len(self.activated) == 6 and len(self.collected) == 8:
            candidates.append((dist(player_pos, (3100, 1150)), "portal",
                               {"name": "LETZTES TOR", "pos": (3100, 1150)}))
        return min(candidates, key=lambda item: item[0]) if candidates else None

    def burst(self, position, colour, count=36, power=1.0):
        for _ in range(count):
            self.particles.append(Particle(position[0], position[1], colour, power))

    def interact(self):
        target = self.nearest()
        if not target or target[0] > 100:
            self.notice("Kein Signal in unmittelbarer Nähe.")
            return
        _, kind, obj = target
        if kind == "beacon":
            self.activated.add(obj["id"])
            colour = ZONES[obj["zone"]]["accent"]
            self.audio.play("complete")
            self.notice("SIGNAL REAKTIVIERT  •  " + str(len(self.activated)) + "/6")
            self.burst(obj["pos"], colour, 58, 1.15)
            self.save(quiet=True)
        elif kind == "memory":
            self.collected.add(obj["id"])
            self.active_memory = obj
            self.state = "memory"
            self.audio.play("terminal_se")
            self.burst(obj["pos"], C["pink"], 22, 0.7)
            self.save(quiet=True)
        elif kind == "npc":
            self.notice(obj["name"] + ": " + obj["line"], 5.2)
            self.audio.play("beep_02")
        elif kind == "portal":
            self.state = "victory"
            self.audio.play("mission_clear_se")
            self.save(quiet=True)

    def scan(self):
        if self.scan_t > 0:
            return
        self.scan_t = 4.4
        self.audio.play("beep_02")
        self.notice("PULSSCANNER AKTIV  •  Verborgene Signale werden sichtbar.")

    def move(self, dt):
        dx = int(pygame.K_d in self.keys or pygame.K_RIGHT in self.keys)
        dx -= int(pygame.K_a in self.keys or pygame.K_LEFT in self.keys)
        dy = int(pygame.K_s in self.keys or pygame.K_DOWN in self.keys)
        dy -= int(pygame.K_w in self.keys or pygame.K_UP in self.keys)
        if not (dx or dy):
            self.player["walk"] = 0.0
            self.player["stamina"] = min(100, self.player["stamina"] + 22 * dt)
            return
        magnitude = math.hypot(dx, dy)
        dx, dy = dx / magnitude, dy / magnitude
        player = self.player
        sprint = (pygame.K_LSHIFT in self.keys or pygame.K_RSHIFT in self.keys) and player["stamina"] > 2
        speed = player["speed"] * (1.55 if sprint else 1.0)
        player["stamina"] = max(0, player["stamina"] - (29 if sprint else -17) * dt)
        old_x, old_y = player["x"], player["y"]
        next_x = clamp(old_x + dx * speed * dt, 24, WORLD[0] - 24)
        next_y = clamp(old_y + dy * speed * dt, 24, WORLD[1] - 24)

        def collides(x, y):
            box = pygame.Rect(int(x - 15), int(y - 12), 30, 24)
            return any(item["rect"].colliderect(box) for item in self.obstacles)

        if not collides(next_x, next_y):
            player["x"], player["y"] = next_x, next_y
        else:
            if not collides(next_x, old_y):
                player["x"] = next_x
            if not collides(old_x, next_y):
                player["y"] = next_y
        player["face"] = (dx, dy)
        player["walk"] += dt * (13 if sprint else 8.5)
        self.distance += speed * dt
        self.footstep_t -= dt
        if self.footstep_t <= 0:
            self.audio.play(random.choice(("footstep00", "footstep02",
                                           "footstep06", "footstep09")))
            zone = 0 if player["x"] < 1080 else 1 if player["x"] < 2140 else 2
            dust = ((75, 143, 111), (91, 150, 178), (177, 115, 82))[zone]
            self.burst((player["x"] - dx * 12, player["y"] + 17), dust, 3, 0.28)
            self.footstep_t = 0.34 if sprint else 0.48

    def update(self, dt):
        self.elapsed += dt
        self.timer += dt
        self.banner_t = max(0, self.banner_t - dt)
        if self.state == "intro" and self.timer > 5.8:
            self.state = "menu"
            self.timer = 0
        if self.state != "playing":
            return
        self.play_time += dt
        self.autosave_timer += dt
        self.move(dt)
        self.scan_t = max(0, self.scan_t - dt)
        target_x = clamp(self.player["x"] - self.screen.get_width() / 2,
                          0, max(0, WORLD[0] - self.screen.get_width()))
        target_y = clamp(self.player["y"] - self.screen.get_height() / 2,
                          0, max(0, WORLD[1] - self.screen.get_height()))
        camera_smooth = min(1.0, dt * 8.5)
        self.camera[0] += (target_x - self.camera[0]) * camera_smooth
        self.camera[1] += (target_y - self.camera[1]) * camera_smooth
        for particle in self.particles:
            particle.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        for mote in self.fireflies:
            mote[2] += dt * mote[3]
            mote[0] += math.cos(mote[2]) * 12 * dt
            mote[1] += math.sin(mote[2] * 0.8) * 9 * dt
        if self.autosave_timer >= 45:
            self.save(quiet=True)
            self.autosave_timer = 0
        if self.tutorial and not self.tutorial_done:
            if self.tutorial_step == 0 and self.distance > 80:
                self.tutorial_step = 1
            elif self.tutorial_step == 1 and self.scan_t > 0:
                self.tutorial_step = 2
            elif self.tutorial_step == 2 and self.activated:
                self.tutorial_step = 3
            elif self.tutorial_step == 3 and self.collected:
                self.tutorial_step = 4
            if self.tutorial_step >= 4:
                self.tutorial_done = True

    def draw_gradient(self, surface, top, bottom):
        width, height = surface.get_size()
        key = ((width, height), top, bottom)
        if key not in self.gradient_cache:
            strip = pygame.Surface((1, height))
            for y in range(height):
                t = y / max(1, height - 1)
                colour = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
                strip.set_at((0, y), colour)
            self.gradient_cache[key] = pygame.transform.scale(strip, (width, height))
        surface.blit(self.gradient_cache[key], (0, 0))

    def draw_menu_art(self):
        surface = self.screen
        w, h = surface.get_size()
        self.draw_gradient(surface, (5, 13, 30), (11, 25, 35))
        # Distant ridges create depth behind the luminous tree.
        for layer in range(4):
            points = []
            for i in range(13):
                x = int(w * 0.43 + i * w * 0.055)
                wave = math.sin(i * 1.15 + layer * 0.8 + self.elapsed * 0.07)
                y = int(h * (0.63 + layer * 0.07) + wave * h * 0.035)
                points.append((x, y))
            points.extend([(w, h), (int(w * 0.42), h)])
            shade = (10 + layer * 3, 25 + layer * 5, 39 + layer * 5)
            pygame.draw.polygon(surface, shade, points)
        cx, cy = int(w * 0.76), int(h * 0.53)
        # Ancient tree silhouette, roots, branches and an illuminated core.
        pygame.draw.ellipse(surface, (3, 11, 20),
                            (cx - w * 0.20, cy + h * 0.30, w * 0.42, h * 0.08))
        trunk = [(cx - 24, cy + 180), (cx - 43, cy + 70), (cx - 20, cy - 55),
                 (cx - 90, cy - 140), (cx - 40, cy - 82), (cx + 4, cy - 170),
                 (cx + 29, cy - 53), (cx + 105, cy - 138), (cx + 59, cy - 35),
                 (cx + 80, cy + 74), (cx + 38, cy + 180)]
        pygame.draw.polygon(surface, (23, 63, 70), trunk)
        pygame.draw.aalines(surface, (69, 154, 143), True, trunk, 2)
        for index in range(9):
            angle = index * math.tau / 9 + self.elapsed * 0.045
            rx, ry = math.cos(angle) * w * 0.15, math.sin(angle) * h * 0.19
            position = (int(cx + rx), int(cy - 30 + ry))
            radius = int(18 + 10 * math.sin(index * 2.4) ** 2)
            pygame.draw.circle(surface, (21, 69, 73), position, radius * 2)
            pygame.draw.circle(surface, (39, 113, 104), position, radius)
            pygame.draw.circle(surface, (76, 182, 152),
                               (position[0] - radius // 4, position[1] - radius // 3),
                               max(3, radius // 4))
        self.glow((cx, cy - 62), "mint", 2.2)
        self.glow((cx + 4, cy - 62), "cyan", 0.9)
        for i in range(3):
            radius = int(h * (0.15 + i * 0.07))
            pulse = int(5 * math.sin(self.elapsed * 1.2 + i))
            pygame.draw.circle(surface, (39, 116, 139), (cx, cy - 60),
                               radius + pulse, 1)
        # Small moving sparks.
        for index, (sx, sy, size) in enumerate(self.stars):
            x = int((sx + self.elapsed * (7 + size * 3)) % w)
            y = int((sy + math.sin(self.elapsed * 0.3 + index) * 8) % h)
            alpha = 90 + int(70 * (0.5 + 0.5 * math.sin(self.elapsed + index)))
            pygame.draw.circle(surface, (60, 135, 161), (x, y), size)
            if index % 8 == 0:
                pygame.draw.circle(surface, (100, 206, 214), (x, y), 3)
        # Distant portal-like moon.
        pygame.draw.circle(surface, (53, 121, 145),
                           (int(w * 0.88), int(h * 0.22)), int(h * 0.07), 2)
        pygame.draw.circle(surface, (34, 78, 111),
                           (int(w * 0.88), int(h * 0.22)), int(h * 0.095), 1)

    def menu_buttons(self):
        w, h = self.screen.get_size()
        scale = self.ui_scale
        width = min(int(w * 0.35), int(440 * scale))
        width = max(min(290, w - 48), width)
        x = max(34, int(w * 0.075))
        button_h = int(46 * scale)
        gap = int(10 * scale)
        top = int(h * 0.425)
        labels = ("NEUE EXPEDITION", "FORTSETZEN", "EINSTELLUNGEN",
                  "STEUERUNG", "CREDITS", "BEENDEN")
        keys = ("new", "continue", "settings", "controls", "credits", "quit")
        for index, label in enumerate(labels):
            y = top + index * (button_h + gap)
            rect = pygame.Rect(x, y, width, button_h)
            hovered = rect.collidepoint(self.mouse)
            selected = index == self.menu_selection
            active = hovered or selected
            bg = rgba_surface(rect.size)
            fill = (16, 48, 64, 240) if active else (7, 22, 39, 224)
            pygame.draw.rect(bg, fill, bg.get_rect(), border_radius=10)
            border = C["cyan"] if active else (35, 75, 98)
            pygame.draw.rect(bg, (*border, 245 if active else 155),
                             bg.get_rect(), 2 if active else 1, border_radius=10)
            if active:
                pygame.draw.rect(bg, (*C["mint"], 240), (0, 5, 4, button_h - 10),
                                 border_radius=3)
            self.screen.blit(bg, rect.topleft)
            marker = "›" if active else " "
            self.text(self.screen, marker, (x + 18, y + button_h // 2),
                      25, C["mint"], "midleft", True)
            self.text(self.screen, label, (x + 52, y + button_h // 2),
                      15, C["white"] if active else C["muted"],
                      "midleft", True)
        return keys

    def menu(self):
        self.draw_menu_art()
        w, h = self.screen.get_size()
        x = max(34, int(w * 0.075))
        self.text(self.screen, "NORTHSTAR INTERACTIVE", (x, int(h * 0.12)),
                  12, C["mint"], bold=True)
        self.text(self.screen, "AETHERFALL", (x - 3, int(h * 0.17)),
                  58, C["white"], bold=True)
        self.text(self.screen, "THE LAST SIGNAL", (x + 3, int(h * 0.265)),
                  18, C["cyan"], bold=True)
        self.text(self.screen, "Eine verlorene Welt. Ein letztes Erwachen.",
                  (x + 3, int(h * 0.315)), 14, C["muted"])
        self.menu_buttons()
        self.text(self.screen, "WASD BEWEGEN  •  E INTERAGIEREN  •  F11 VOLLBILD",
                  (x, h - int(38 * self.ui_scale)), 10, (101, 140, 157))
        self.text(self.screen, "VERSION " + VERSION,
                  (w - 28, h - int(38 * self.ui_scale)), 10,
                  (101, 140, 157), "bottomright")

    def draw_intro(self):
        self.draw_menu_art()
        w, h = self.screen.get_size()
        self.text(self.screen, "NORTHSTAR INTERACTIVE", (w // 2, int(h * 0.38)),
                  14, C["mint"], "midtop", True)
        self.text(self.screen, "AETHERFALL", (w // 2, int(h * 0.44)),
                  66, C["white"], "midtop", True)
        self.text(self.screen, "THE LAST SIGNAL", (w // 2, int(h * 0.54)),
                  19, C["cyan"], "midtop", True)
        self.text(self.screen, "DAS SIGNAL IST NICHT ERLOSCHEN.",
                  (w // 2, int(h * 0.63)), 13, C["muted"], "midtop")
        alpha = int(110 + 100 * (0.5 + 0.5 * math.sin(self.elapsed * 2.8)))
        self.text(self.screen, "LEERTASTE  •  ÜBERSPRINGEN",
                  (w // 2, int(h * 0.86)), 12, (alpha, alpha + 10, alpha + 20),
                  "midtop")

    def draw_ground(self):
        surface = self.screen
        w, h = surface.get_size()
        cx, cy = self.camera
        surface.fill(C["bg"])
        for zone in ZONES:
            left = int(zone["x"] - cx)
            rect = pygame.Rect(left, int(-cy), zone["w"], WORLD[1])
            pygame.draw.rect(surface, zone["floor"], rect)
            # Soft horizontal strata make the ground less like a flat fill.
            for band in range(1, 7):
                yy = int((band * 390) - cy)
                pygame.draw.line(surface, zone["deep"],
                                 (left, yy), (left + zone["w"], yy),
                                 max(1, int(1.5 * self.ui_scale)))
        for x, y, rw, rh, zone, variant in self.ground_patches:
            sx, sy = int(x - cx), int(y - cy)
            if sx + rw < 0 or sy + rh < 0 or sx - rw > w or sy - rh > h:
                continue
            base = ZONES[zone]["accent"]
            floor = ZONES[zone]["floor"]
            strength = 0.13 + (variant * 0.012)
            tint = tuple(int(floor[i] * (1 - strength) + base[i] * strength)
                         for i in range(3))
            pygame.draw.ellipse(surface, tint, (sx - rw, sy - rh, rw * 2, rh * 2))
        # Worn paths connect the places the player is meant to discover.
        routes = [
            [(500, 1150), (440, 430), (820, 1770), (760, 970)],
            [(760, 970), (1240, 1260), (1510, 580), (1710, 1060),
             (1960, 1770)],
            [(1960, 1770), (2320, 1120), (2600, 620), (2860, 1780),
             (3020, 1020), (3100, 1150)],
        ]
        for route in routes:
            points = [(int(x - cx), int(y - cy)) for x, y in route]
            if len(points) > 1:
                pygame.draw.lines(surface, (17, 40, 47), False, points, 18)
                pygame.draw.lines(surface, (49, 77, 75), False, points, 2)
        for x, y, radius, zone, kind in self.ground_marks:
            sx, sy = int(x - cx), int(y - cy)
            if sx < -8 or sy < -8 or sx > w + 8 or sy > h + 8:
                continue
            if zone == 0:
                if kind < 3:
                    colour = (24 + kind * 3, 76 + kind * 5, 63 + kind * 4)
                    pygame.draw.line(surface, colour, (sx, sy + radius),
                                     (sx - radius, sy - radius), 1)
                    pygame.draw.line(surface, colour, (sx, sy + radius),
                                     (sx + radius, sy - radius), 1)
                elif kind == 3:
                    pygame.draw.circle(surface, (48, 110, 93), (sx, sy), 2)
                else:
                    pygame.draw.circle(surface, (74, 151, 129), (sx, sy), 1)
            elif zone == 1:
                if kind < 3:
                    pygame.draw.ellipse(surface, (26, 57, 73),
                                        (sx - radius * 2, sy, radius * 4, 2))
                elif kind == 3:
                    pygame.draw.circle(surface, (36, 71, 87), (sx, sy), 2)
                else:
                    pygame.draw.circle(surface, (65, 111, 130), (sx, sy), 1)
            else:
                colour = (80, 57, 47) if kind < 3 else (101, 66, 49)
                if kind == 4:
                    pygame.draw.line(surface, colour, (sx - radius, sy),
                                     (sx + radius * 2, sy - radius), 1)
                else:
                    pygame.draw.circle(surface, colour, (sx, sy), 1 + radius // 4)
        # Biome borders are broad and softly illuminated rather than hard walls.
        for boundary, colour in ((1080, ZONES[1]["accent"]),
                                 (2140, ZONES[2]["accent"])):
            bx = int(boundary - cx)
            if -3 <= bx <= w + 3:
                pygame.draw.line(surface, (33, 75, 87), (bx, 0), (bx, h), 2)
                pygame.draw.line(surface, colour, (bx + 2, 0), (bx + 2, h), 1)

    def draw_tree(self, x, y, size, variant, seed):
        surface = self.screen
        dark = (19, 49, 48) if variant % 2 == 0 else (22, 52, 61)
        mid = (31, 90, 77) if variant % 2 == 0 else (34, 88, 104)
        light = (64, 144, 117) if variant % 2 == 0 else (65, 140, 158)
        shadow = pygame.Rect(x - size, y + size // 2, size * 2, size // 2)
        pygame.draw.ellipse(surface, (3, 13, 20), shadow)
        trunk = [(x - size // 5, y + size // 2), (x - size // 7, y - size // 3),
                 (x + size // 8, y - size // 3), (x + size // 4, y + size // 2)]
        pygame.draw.polygon(surface, (66, 56, 44), trunk)
        pygame.draw.line(surface, (117, 94, 67), (x, y), (x - size // 2, y - size),
                         max(2, size // 8))
        offsets = [(-0.43, -0.20), (0, -0.47), (0.4, -0.18), (-0.2, 0.08),
                   (0.28, 0.08), (0.0, -0.1)]
        for index, (ox, oy) in enumerate(offsets):
            radius = int(size * (0.45 if index == 5 else 0.37))
            centre = (int(x + ox * size), int(y + oy * size))
            pygame.draw.circle(surface, dark, centre, radius + 3)
            pygame.draw.circle(surface, mid, (centre[0] - 2, centre[1] - 4), radius)
            if index in (0, 1, 2):
                pygame.draw.circle(surface, light,
                                   (centre[0] - radius // 3, centre[1] - radius // 3),
                                   max(3, radius // 5))
        if seed > 0.65:
            pygame.draw.circle(surface, (104, 211, 170),
                               (x + size // 3, y - size // 2), max(2, size // 10))

    def draw_obstacle(self, item):
        cx, cy = self.camera
        rect = item["rect"].move(-int(cx), -int(cy))
        if not rect.colliderect(self.screen.get_rect()):
            return
        x, y = rect.center
        size = item["size"]
        kind = item["kind"]
        variant = item["variant"]
        pygame.draw.ellipse(self.screen, (3, 11, 18),
                            (rect.x + 2, rect.bottom - size // 3,
                             rect.width - 4, max(7, size // 2)))
        if kind == "tree":
            self.draw_tree(x, y - 5, size, variant, item["seed"])
        elif kind == "rock":
            points = [(x - size, y + size // 3), (x - size * 3 // 4, y - size // 3),
                      (x - size // 5, y - size), (x + size // 2, y - size * 3 // 4),
                      (x + size, y + size // 4), (x + size // 3, y + size)]
            pygame.draw.polygon(self.screen, (49, 71, 82), points)
            pygame.draw.polygon(self.screen, (83, 111, 123), points, 2)
            pygame.draw.polygon(self.screen, (112, 142, 148),
                                [points[1], points[2], points[3],
                                 (x + size // 8, y - size // 5)])
            pygame.draw.line(self.screen, (35, 53, 66),
                             (x - size // 4, y), (x + size // 2, y + size // 2), 2)
            if variant == 1:
                pygame.draw.line(self.screen, (128, 172, 171),
                                 (x - size // 2, y - size // 3),
                                 (x - size // 8, y - size // 2), 2)
        elif kind == "crystal":
            base_y = y + size // 2
            for offset, height, colour in ((-size // 3, 1.2, (40, 126, 151)),
                                            (0, 1.75, (58, 177, 190)),
                                            (size // 3, 0.95, (44, 115, 145))):
                half = max(5, size // 4)
                crystal = [(x + offset - half, base_y),
                           (x + offset - half // 2, base_y - size * height * 0.65),
                           (x + offset, base_y - size * height),
                           (x + offset + half, base_y)]
                pygame.draw.polygon(self.screen, colour, crystal)
                pygame.draw.polygon(self.screen, (117, 224, 225), crystal, 1)
                pygame.draw.line(self.screen, (155, 242, 235),
                                 (x + offset, base_y - size * height),
                                 (x + offset - half // 3, base_y - size * height * 0.25), 2)
        else:
            # Ruin: layered foundation blocks with a broken upright pillar.
            pygame.draw.rect(self.screen, (48, 65, 77),
                             (x - size, y - size // 3, size * 2, size),
                             border_radius=5)
            pygame.draw.rect(self.screen, (91, 112, 126),
                             (x - size, y - size // 3, size * 2, size), 2,
                             border_radius=5)
            pygame.draw.rect(self.screen, (72, 90, 104),
                             (x - size // 3, y - size, size // 2, size * 2 // 3),
                             border_radius=3)
            pygame.draw.line(self.screen, (132, 160, 165),
                             (x - size // 3, y - size),
                             (x - size // 3, y - size // 2), 2)
            pygame.draw.line(self.screen, (30, 48, 61),
                             (x + size // 4, y - size // 4),
                             (x + size // 2, y + size // 3), 2)

    def world_point(self, position):
        return (int(position[0] - self.camera[0]),
                int(position[1] - self.camera[1]))

    def draw_beacon(self, beacon):
        x, y = self.world_point(beacon["pos"])
        if x < -150 or y < -180 or x > self.screen.get_width() + 150 or y > self.screen.get_height() + 180:
            return
        colour = C["mint"] if beacon["id"] in self.activated else ZONES[beacon["zone"]]["accent"]
        pulse = math.sin(self.elapsed * 2.2 + beacon["id"]) * 5
        pygame.draw.ellipse(self.screen, (4, 16, 25), (x - 42, y + 22, 84, 25))
        pygame.draw.ellipse(self.screen, (18, 53, 66), (x - 38, y - 17, 76, 58), 2)
        pygame.draw.ellipse(self.screen, colour, (x - 31, y - 12, 62, 48), 1)
        # Four engraved arcs and the standing signal pylons.
        for side in (-1, 1):
            pygame.draw.line(self.screen, (58, 105, 117),
                             (x + side * 27, y + 9), (x + side * 22, y - 35), 5)
            pygame.draw.line(self.screen, colour,
                             (x + side * 27, y + 9), (x + side * 22, y - 35), 2)
            pygame.draw.circle(self.screen, colour, (x + side * 22, y - 37), 4)
        core = [(x, y - 44 - int(pulse)), (x + 13, y - 20),
                (x, y + 4), (x - 13, y - 20)]
        pygame.draw.polygon(self.screen, (37, 117, 139), core)
        pygame.draw.polygon(self.screen, (161, 244, 236), core, 2)
        pygame.draw.line(self.screen, (217, 255, 249),
                         (x, y - 40 - int(pulse)), (x, y - 4), 2)
        if beacon["id"] in self.activated:
            pygame.draw.circle(self.screen, colour, (x, y - 20), 8, 2)
            for i in range(3):
                radius = int(37 + i * 9 + 3 * math.sin(self.elapsed * 1.5 + i))
                pygame.draw.ellipse(self.screen, (*colour, 150),
                                    (x - radius, y - 20 - radius // 3,
                                     radius * 2, radius * 2 // 3), 1)
        self.glow((x, y - 20), "mint" if beacon["id"] in self.activated else
                  ("cyan" if beacon["zone"] == 1 else "gold" if beacon["zone"] == 2 else "mint"),
                  0.82)

    def draw_memory(self, memory):
        x, y = self.world_point(memory["pos"])
        if x < -55 or y < -55 or x > self.screen.get_width() + 55 or y > self.screen.get_height() + 55:
            return
        collected = memory["id"] in self.collected
        colour = (92, 113, 125) if collected else C["pink"]
        angle = self.elapsed * 1.1 + memory["id"]
        bob = math.sin(self.elapsed * 2.3 + memory["id"]) * 5
        y += int(bob)
        pygame.draw.ellipse(self.screen, (4, 11, 21), (x - 18, y + 19, 36, 10))
        points = []
        for i in range(4):
            theta = angle + i * math.pi / 2
            points.append((int(x + math.cos(theta) * 12),
                           int(y + math.sin(theta) * 19)))
        pygame.draw.polygon(self.screen, (84, 49, 131), points)
        pygame.draw.polygon(self.screen, colour, points, 2)
        pygame.draw.line(self.screen, (245, 221, 255),
                         (x, y - 15), (x, y + 11), 2)
        if not collected:
            self.glow((x, y), "pink", 0.48)

    def draw_person(self, position, coat, hair, walking=0.0, facing=(1.0, 0.0),
                   is_player=False):
        x, y = self.world_point(position)
        bob = math.sin(walking) * (2.5 if is_player else 1.5)
        stride = math.sin(walking * 1.7) * 5 if walking else 0
        skin = (222, 190, 160) if not is_player else (230, 207, 178)
        # Foot shadow, boots and animated legs.
        pygame.draw.ellipse(self.screen, (3, 10, 17), (x - 20, y + 19, 40, 13))
        pygame.draw.line(self.screen, (32, 43, 58),
                         (x - 6, y + 10 + bob), (x - 9 - stride, y + 26), 7)
        pygame.draw.line(self.screen, (32, 43, 58),
                         (x + 6, y + 10 + bob), (x + 9 + stride, y + 26), 7)
        pygame.draw.ellipse(self.screen, (12, 20, 30),
                            (x - 15 - stride, y + 21, 13, 6))
        pygame.draw.ellipse(self.screen, (12, 20, 30),
                            (x + 3 + stride, y + 21, 13, 6))
        # Backpack and fitted expedition coat.
        pygame.draw.rect(self.screen, (54, 68, 77),
                         (x - 14, y - 8 + bob, 28, 25), border_radius=6)
        coat_shape = [(x - 12, y - 11 + bob), (x - 16, y + 11 + bob),
                      (x - 10, y + 20 + bob), (x + 10, y + 20 + bob),
                      (x + 16, y + 11 + bob), (x + 12, y - 11 + bob)]
        pygame.draw.polygon(self.screen, coat, coat_shape)
        pygame.draw.polygon(self.screen, tuple(min(255, c + 40) for c in coat),
                            coat_shape, 2)
        pygame.draw.line(self.screen, (196, 209, 195),
                         (x, y - 7 + bob), (x, y + 17 + bob), 2)
        pygame.draw.rect(self.screen, (180, 148, 94),
                         (x - 4, y + 7 + bob, 8, 5), border_radius=2)
        # Arms and hands.
        arm_y = y - 4 + bob
        pygame.draw.line(self.screen, coat, (x - 12, arm_y), (x - 18, y + 8 + bob), 6)
        pygame.draw.line(self.screen, coat, (x + 12, arm_y), (x + 18, y + 8 + bob), 6)
        pygame.draw.circle(self.screen, skin, (x - 18, y + 9 + int(bob)), 4)
        pygame.draw.circle(self.screen, skin, (x + 18, y + 9 + int(bob)), 4)
        # Head, hood, hair and a small directional visor.
        pygame.draw.circle(self.screen, skin, (x, y - 19 + int(bob)), 10)
        pygame.draw.arc(self.screen, hair, (x - 11, y - 31 + int(bob), 22, 22),
                        0.1, 3.05, 6)
        pygame.draw.arc(self.screen, (27, 38, 51),
                        (x - 11, y - 27 + int(bob), 22, 15), 3.1, 6.1, 3)
        fx, fy = facing
        visor_start = (x + int(fx * 3), y - 19 + int(bob + fy * 3))
        visor_end = (x + int(fx * 11), y - 18 + int(bob + fy * 5))
        pygame.draw.line(self.screen, C["cyan"] if is_player else (145, 216, 226),
                         visor_start, visor_end, 3)
        if is_player:
            pygame.draw.rect(self.screen, (195, 216, 206),
                             (x - 12, y + 1 + int(bob), 4, 8), border_radius=2)
            pygame.draw.circle(self.screen, (255, 213, 133),
                               (x + 9, y + 7 + int(bob)), 3)

    def draw_npc(self, npc):
        x, y = npc["pos"]
        sx, sy = self.world_point((x, y))
        if -70 < sx < self.screen.get_width() + 70 and -70 < sy < self.screen.get_height() + 70:
            self.draw_person(npc["pos"], npc["coat"], npc["hair"],
                             self.elapsed * 1.2 + npc["pos"][0] * 0.01,
                             (1.0, 0.0), False)
            self.text(self.screen, npc["name"], (sx, sy - 48), 10,
                      C["white"], "midbottom", True)
            self.glow((sx, sy - 18), "cyan", 0.38)

    def draw_portal(self):
        point = self.world_point((3100, 1150))
        x, y = point
        if not (-170 < x < self.screen.get_width() + 170 and
                -200 < y < self.screen.get_height() + 200):
            return
        active = len(self.activated) == 6 and len(self.collected) == 8
        colour = C["cyan"] if active else (68, 99, 116)
        pulse = int(5 * math.sin(self.elapsed * 2.4))
        pygame.draw.ellipse(self.screen, (3, 11, 20), (x - 66, y + 66, 132, 24))
        pygame.draw.ellipse(self.screen, (28, 56, 73),
                            (x - 48, y - 88, 96, 180), 8)
        pygame.draw.ellipse(self.screen, colour,
                            (x - 39 - pulse, y - 80 - pulse, 78 + pulse * 2,
                             164 + pulse * 2), 3)
        pygame.draw.arc(self.screen, (142, 235, 255),
                        (x - 31, y - 70, 62, 145), 0.3, 2.8, 2)
        pygame.draw.arc(self.screen, (80, 163, 203),
                        (x - 31, y - 70, 62, 145), 3.4, 6.0, 2)
        if active:
            self.glow(point, "cyan", 1.45)
            for index in range(5):
                angle = self.elapsed * (0.55 + index * 0.05) + index * math.tau / 5
                px = x + int(math.cos(angle) * 57)
                py = y + int(math.sin(angle) * 90)
                pygame.draw.circle(self.screen, C["mint"], (px, py), 3)

    def draw_scan(self):
        if self.scan_t <= 0:
            return
        px, py = self.world_point((self.player["x"], self.player["y"]))
        progress = 1 - self.scan_t / 4.4
        radius = int(470 * progress)
        pygame.draw.circle(self.screen, (75, 204, 235), (px, py), radius, 2)
        pygame.draw.circle(self.screen, (35, 104, 140), (px, py),
                           max(1, radius - 4), 1)
        for beacon in self.beacons:
            if beacon["id"] not in self.activated:
                bx, by = self.world_point(beacon["pos"])
                pygame.draw.circle(self.screen, C["gold"], (bx, by), 32, 2)
        for memory in self.memories:
            if memory["id"] not in self.collected:
                mx, my = self.world_point(memory["pos"])
                pygame.draw.circle(self.screen, C["pink"], (mx, my), 25, 2)

    def draw_fireflies(self):
        cx, cy = self.camera
        for x, y, phase, speed in self.fireflies:
            sx = int(x - cx)
            sy = int(y - cy + math.sin(phase) * 7)
            if 0 <= sx < self.screen.get_width() and 0 <= sy < self.screen.get_height():
                if math.sin(phase * 2) > -0.25:
                    colour = (97, 230, 180)
                    pygame.draw.circle(self.screen, colour, (sx, sy), 2)
                    if int(phase * 3) % 4 == 0:
                        self.glow((sx, sy), "mint", 0.26)

    def draw_lighting(self):
        px, py = self.world_point((self.player["x"], self.player["y"]))
        self.glow((px, py), "cyan", 0.72)
        for beacon in self.beacons:
            if beacon["id"] in self.activated:
                bx, by = self.world_point(beacon["pos"])
                if -180 < bx < self.screen.get_width() + 180 and -180 < by < self.screen.get_height() + 180:
                    self.glow((bx, by - 20), "mint", 0.84)

    def draw_world(self):
        self.draw_ground()
        cx, cy = self.camera
        w, h = self.screen.get_size()
        # Draw world objects back-to-front.
        for obstacle in self.obstacles:
            rect = obstacle["rect"]
            if rect.right < cx - 100 or rect.left > cx + w + 100:
                continue
            if rect.bottom < cy - 140 or rect.top > cy + h + 100:
                continue
            self.draw_obstacle(obstacle)
        for memory in self.memories:
            self.draw_memory(memory)
        for beacon in self.beacons:
            self.draw_beacon(beacon)
        for npc in self.npcs:
            self.draw_npc(npc)
        self.draw_portal()
        player_pos = (self.player["x"], self.player["y"])
        self.draw_person(player_pos, (46, 107, 130), (37, 47, 61),
                         self.player["walk"], self.player["face"], True)
        for particle in self.particles:
            particle.draw(self.screen, self.camera)
        self.draw_scan()
        self.draw_fireflies()
        self.draw_lighting()
        # Soft cinematic letterbox is avoided: every pixel remains playable/fullscreen.

    def draw_minimap(self):
        w, h = self.screen.get_size()
        box_w = int(196 * self.ui_scale)
        box_h = int(138 * self.ui_scale)
        x = w - box_w - int(22 * self.ui_scale)
        y = h - box_h - int(22 * self.ui_scale)
        self.panel((x, y, box_w, box_h), 210, C["cyan"])
        inner = pygame.Rect(x + 12, y + 25, box_w - 24, box_h - 39)
        pygame.draw.rect(self.screen, (9, 25, 38), inner, border_radius=5)
        colors = ((31, 78, 67), (31, 63, 91), (89, 58, 43))
        for i, zone in enumerate(ZONES):
            left = inner.x + int(inner.w * zone["x"] / WORLD[0])
            width = max(1, int(inner.w * zone["w"] / WORLD[0]))
            pygame.draw.rect(self.screen, colors[i],
                             (left, inner.y, width, inner.h))
        for beacon in self.beacons:
            bx = inner.x + int(beacon["pos"][0] / WORLD[0] * inner.w)
            by = inner.y + int(beacon["pos"][1] / WORLD[1] * inner.h)
            colour = C["mint"] if beacon["id"] in self.activated else C["gold"]
            pygame.draw.circle(self.screen, colour, (bx, by), 3)
        for memory in self.memories:
            if memory["id"] not in self.collected:
                mx = inner.x + int(memory["pos"][0] / WORLD[0] * inner.w)
                my = inner.y + int(memory["pos"][1] / WORLD[1] * inner.h)
                pygame.draw.circle(self.screen, C["pink"], (mx, my), 2)
        px = inner.x + int(self.player["x"] / WORLD[0] * inner.w)
        py = inner.y + int(self.player["y"] / WORLD[1] * inner.h)
        pygame.draw.circle(self.screen, C["white"], (px, py), 4)
        self.text(self.screen, "KARTE", (x + 13, y + 7), 9, C["muted"], bold=True)

    def draw_hud(self):
        w, h = self.screen.get_size()
        scale = self.ui_scale
        left_w = int(318 * scale)
        self.panel((int(20 * scale), int(20 * scale), left_w, int(115 * scale)),
                   215, C["cyan"])
        x = int(39 * scale)
        self.text(self.screen, "EXPEDITION  /  AETHERFALL",
                  (x, int(34 * scale)), 11, C["cyan"], bold=True)
        self.text(self.screen, "SECHS SIGNALE", (x, int(58 * scale)),
                  12, C["muted"], bold=True)
        self.text(self.screen, str(len(self.activated)).zfill(1) + " / 6",
                  (x, int(77 * scale)), 22, C["white"], bold=True)
        bar_x = x + int(80 * scale)
        bar_y = int(91 * scale)
        bar_w = int(195 * scale)
        pygame.draw.rect(self.screen, (25, 47, 61),
                         (bar_x, bar_y, bar_w, int(7 * scale)), border_radius=4)
        pygame.draw.rect(self.screen, C["mint"],
                         (bar_x, bar_y, int(bar_w * len(self.activated) / 6),
                          int(7 * scale)), border_radius=4)
        self.text(self.screen, "FRAGMENTE " + str(len(self.collected)) + "/8",
                  (x, int(111 * scale)), 10, C["pink"])
        # Energy card, kept away from the screen edge at every aspect ratio.
        energy_w = int(220 * scale)
        ex = w - energy_w - int(22 * scale)
        self.panel((ex, int(20 * scale), energy_w, int(74 * scale)), 215, C["mint"])
        self.text(self.screen, "AUSDAUER", (ex + 16 * scale, 31 * scale),
                  10, C["muted"], bold=True)
        bar = pygame.Rect(ex + 16 * scale, 56 * scale,
                          energy_w - 32 * scale, 10 * scale)
        pygame.draw.rect(self.screen, (26, 48, 61), bar, border_radius=5)
        fill = bar.copy()
        fill.width = int(bar.width * self.player["stamina"] / 100)
        pygame.draw.rect(self.screen, C["mint"], fill, border_radius=5)
        zone = next((z["name"] for z in ZONES
                     if z["x"] <= self.player["x"] < z["x"] + z["w"]), "RAND")
        self.text(self.screen, zone, (w // 2, int(25 * scale)),
                  12, C["white"], "midtop", True)
        target = self.nearest()
        if target and target[0] < 190:
            prompt_w = int(385 * scale)
            prompt_h = int(72 * scale)
            px = w // 2 - prompt_w // 2
            py = h - prompt_h - int(25 * scale)
            self.panel((px, py, prompt_w, prompt_h), 228, C["gold"])
            label = "E  INTERAGIEREN" if target[0] < 100 else "SIGNAL IN REICHWEITE"
            self.text(self.screen, label, (w // 2, py + 13 * scale),
                      10, C["gold"], "midtop", True)
            self.text(self.screen, target[2].get("name", target[2].get("title", "")),
                      (w // 2, py + 36 * scale), 17, C["white"], "midtop")
        if self.banner_t > 0:
            banner_w = min(int(670 * scale), w - 40)
            bx = (w - banner_w) // 2
            self.panel((bx, int(112 * scale), banner_w, int(43 * scale)),
                       230, C["cyan"])
            self.text(self.screen, self.banner, (w // 2, int(134 * scale)),
                      12, C["white"], "center")
        if self.tutorial and not self.tutorial_done and self.tutorial_step < 4:
            tips = [
                "Bewege dich mit WASD oder den Pfeiltasten.",
                "Drücke Q, um den Puls-Scanner zu verwenden.",
                "Finde einen Signalanker und drücke E.",
                "Sammle ein Erinnerungsfragment und lies es.",
            ]
            ty = h - int(91 * scale)
            self.panel((int(20 * scale), ty, int(445 * scale), int(70 * scale)),
                       224, C["gold"])
            self.text(self.screen, "ERSTE SCHRITTE",
                      (int(37 * scale), ty + 11 * scale), 10, C["gold"], bold=True)
            self.text(self.screen, tips[self.tutorial_step],
                      (int(37 * scale), ty + 36 * scale), 12, C["white"])
        self.draw_minimap()
        if self.show_fps:
            self.text(self.screen, str(int(self.clock.get_fps())) + " FPS",
                      (w - 12, h - 10), 11, C["mint"], "bottomright")

    def draw_overlay_base(self, title, subtitle=""):
        w, h = self.screen.get_size()
        shade = rgba_surface((w, h))
        shade.fill((2, 8, 17, 178))
        self.screen.blit(shade, (0, 0))
        panel_w = min(int(760 * self.ui_scale), w - 50)
        panel_h = min(int(520 * self.ui_scale), h - 50)
        rect = pygame.Rect((w - panel_w) // 2, (h - panel_h) // 2,
                           panel_w, panel_h)
        self.panel(rect, 246, C["cyan"])
        self.text(self.screen, title, (w // 2, rect.y + 42 * self.ui_scale),
                  28, C["cyan"], "midtop", True)
        if subtitle:
            self.text(self.screen, subtitle, (w // 2, rect.y + 91 * self.ui_scale),
                      12, C["muted"], "midtop")
        return rect

    def draw_lines(self, title, lines, subtitle=""):
        rect = self.draw_overlay_base(title, subtitle)
        w, h = self.screen.get_size()
        line_gap = min(34 * self.ui_scale,
                       (rect.height - 155 * self.ui_scale) / max(1, len(lines)))
        y = rect.y + 142 * self.ui_scale
        for line in lines:
            self.text(self.screen, line, (w // 2, y), 14, C["white"], "midtop")
            y += line_gap
        self.text(self.screen, "ESC  •  ZURÜCK",
                  (w // 2, rect.bottom - 42 * self.ui_scale),
                  10, C["muted"], "midtop")

    def draw_map(self):
        self.draw_overlay_base("WELTKARTE", "Drei Regionen  •  Sechs Signalanker  •  Acht Erinnerungen")
        w, h = self.screen.get_size()
        map_w = min(int(820 * self.ui_scale), w - 100)
        map_h = min(int(390 * self.ui_scale), h - 210)
        x = (w - map_w) // 2
        y = (h - map_h) // 2 - 5
        map_rect = pygame.Rect(x, y, map_w, map_h)
        pygame.draw.rect(self.screen, (7, 18, 31), map_rect, border_radius=9)
        colors = ((25, 66, 55), (24, 55, 79), (78, 49, 37))
        for index, zone in enumerate(ZONES):
            zx = x + int(zone["x"] / WORLD[0] * map_w)
            zw = int(zone["w"] / WORLD[0] * map_w)
            pygame.draw.rect(self.screen, colors[index],
                             (zx, y, zw, map_h))
            self.text(self.screen, zone["name"], (zx + zw // 2, y + 12),
                      10, (189, 213, 218), "midtop", True)
        for beacon in self.beacons:
            bx = x + int(beacon["pos"][0] / WORLD[0] * map_w)
            by = y + int(beacon["pos"][1] / WORLD[1] * map_h)
            colour = C["mint"] if beacon["id"] in self.activated else C["gold"]
            pygame.draw.circle(self.screen, colour, (bx, by), 7)
            pygame.draw.circle(self.screen, (7, 20, 29), (bx, by), 3)
        for memory in self.memories:
            if memory["id"] not in self.collected:
                mx = x + int(memory["pos"][0] / WORLD[0] * map_w)
                my = y + int(memory["pos"][1] / WORLD[1] * map_h)
                pygame.draw.circle(self.screen, C["pink"], (mx, my), 4)
        px = x + int(self.player["x"] / WORLD[0] * map_w)
        py = y + int(self.player["y"] / WORLD[1] * map_h)
        pygame.draw.circle(self.screen, C["white"], (px, py), 8, 2)
        pygame.draw.circle(self.screen, C["cyan"], (px, py), 3)
        self.text(self.screen, "GELB  SIGNAL  •  VIOLETT  ERINNERUNG  •  WEISS  DU",
                  (w // 2, y + map_h + 18), 10, C["muted"], "midtop")

    def draw_memory_view(self):
        memory = self.active_memory
        rect = self.draw_overlay_base("ERINNERUNG GEBORGEN", "ARCHIVFRAGMENT  /  " + str(memory["id"] + 1).zfill(2))
        w, h = self.screen.get_size()
        cx, cy = w // 2, h // 2
        self.glow((cx, cy - 30), "pink", 1.0)
        points = [(cx, cy - 70), (cx + 48, cy), (cx, cy + 70), (cx - 48, cy)]
        pygame.draw.polygon(self.screen, (85, 52, 134), points)
        pygame.draw.polygon(self.screen, (220, 166, 255), points, 2)
        self.text(self.screen, memory["title"], (cx, cy + 100),
                  20, C["white"], "midtop", True)
        self.text(self.screen, memory["text"], (cx, cy + 146),
                  13, C["muted"], "midtop")
        self.text(self.screen, "ENTER  •  WEITER",
                  (cx, rect.bottom - 42 * self.ui_scale),
                  11, C["cyan"], "midtop", True)

    def draw_archive(self):
        collected = [m for m in self.memories if m["id"] in self.collected]
        lines = [f"{m['id'] + 1:02d}  •  {m['title']}" for m in collected]
        if not lines:
            lines = ["Noch keine Erinnerungen geborgen.",
                     "Suche nach schwebenden violetten Fragmenten."]
        lines.append("")
        lines.append("Geborgen: " + str(len(collected)) + " / 8")
        self.draw_lines("ERINNERUNGSARCHIV", lines,
                        "Was von Aetherfall übrig geblieben ist")

    def draw_status(self):
        minutes = int(self.play_time // 60)
        seconds = int(self.play_time % 60)
        lines = [
            "SIGNALANKER       " + str(len(self.activated)) + " / 6",
            "ERINNERUNGEN      " + str(len(self.collected)) + " / 8",
            "ERKUNDETE STRECKE " + f"{self.distance / 1000:.1f}" + " km",
            "EXPEDITIONSZEIT   " + f"{minutes:02d}:{seconds:02d}",
            "",
            "Aktiviere alle Signalanker.",
            "Finde die acht Erinnerungen.",
            "Erreiche danach das Tor im Osten.",
            "",
            "F5  •  SPIELSTAND SICHERN",
        ]
        self.draw_lines("EXPEDITIONSLOG", lines,
                        "Dein Fortschritt wird automatisch gesichert.")

    def draw(self):
        if self.state == "intro":
            self.draw_intro()
        elif self.state in ("menu", "settings", "controls", "credits"):
            self.menu()
            if self.state == "settings":
                self.draw_lines("EINSTELLUNGEN", [
                    "MUSIK & SOUNDS  " + ("AN" if not self.audio.muted else "AUS") + "  (M)",
                    "LAUTSTÄRKE  " + str(int(self.audio.volume * 100)) + "%  (PFEILTASTEN)",
                    "TUTORIAL  " + ("AN" if self.tutorial else "AUS") + "  (T)",
                    "VOLLBILD  " + ("AN" if self.fullscreen else "AUS") + "  (F11)",
                    "Die Einstellungen werden automatisch gespeichert.",
                ])
            elif self.state == "controls":
                self.draw_lines("STEUERUNG", [
                    "WASD / PFEILTASTEN  •  BEWEGEN",
                    "SHIFT  •  SPRINTEN",
                    "E  •  INTERAGIEREN",
                    "Q  •  PULSSCANNER",
                    "TAB  •  EXPEDITIONSLOG",
                    "M  •  WELTKARTE",
                    "J  •  ERINNERUNGSARCHIV",
                    "F5  •  SPEICHERN",
                    "ESC  •  PAUSE",
                    "F11  •  VOLLBILD UMSCHALTEN",
                ])
            elif self.state == "credits":
                self.draw_lines("CREDITS", [
                    "KONZEPT, CODE UND PROZEDURALE GRAFIK: NORTHSTAR INTERACTIVE",
                    "MUSIK UND SOUNDS: SIEHE AUDIO_CREDITS.MD",
                    "ENGINE: PYTHON + PYGAME-CE",
                    "DANKE, DASS DU AETHERFALL ERKUNDEST.",
                ])
        else:
            self.draw_world()
            self.draw_hud()
            if self.state == "paused":
                self.draw_lines("PAUSE", [
                    "Deine Expedition ist angehalten.",
                    "ENTER  •  WEITER",
                    "F5  •  SPIELSTAND SICHERN",
                    "H  •  HAUPTMENÜ",
                ])
            elif self.state == "memory":
                self.draw_memory_view()
            elif self.state == "inventory":
                self.draw_status()
            elif self.state == "archive":
                self.draw_archive()
            elif self.state == "map":
                self.draw_map()
            elif self.state == "victory":
                self.draw_lines("DAS SIGNAL LEBT", [
                    "Du hast alle sechs Signalanker reaktiviert.",
                    "Erinnerungen geborgen: " + str(len(self.collected)) + " / 8",
                    "Die Welt beginnt sich zu erinnern.",
                    "Danke, dass du AETHERFALL gespielt hast.",
                    "ENTER  •  NEUE EXPEDITION",
                ], "DIE EXPEDITION IST ABGESCHLOSSEN")

    def set_fullscreen(self, enabled):
        if enabled == self.fullscreen:
            return
        try:
            if enabled:
                self.screen = pygame.display.set_mode(
                    (0, 0), pygame.FULLSCREEN | pygame.DOUBLEBUF)
            else:
                self.screen = pygame.display.set_mode(
                    self.windowed_size, pygame.RESIZABLE | pygame.DOUBLEBUF)
            self.fullscreen = enabled
            self.camera = [0.0, 0.0]
            self.save_settings()
        except pygame.error:
            self.notice("Vollbild konnte nicht umgeschaltet werden.")

    def toggle_fullscreen(self):
        self.set_fullscreen(not self.fullscreen)

    def center_camera(self):
        width, height = self.screen.get_size()
        self.camera[0] = clamp(self.player["x"] - width / 2,
                               0, max(0, WORLD[0] - width))
        self.camera[1] = clamp(self.player["y"] - height / 2,
                               0, max(0, WORLD[1] - height))

    def start_new(self):
        self.player.update({"x": 500.0, "y": 1150.0, "stamina": 100.0, "walk": 0.0})
        self.activated = set()
        self.collected = set()
        self.read = set()
        self.play_time = 0.0
        self.distance = 0.0
        self.autosave_timer = 0.0
        self.tutorial_step = 0
        self.tutorial_done = False
        self.state = "playing"
        self.center_camera()
        self.notice("WILLKOMMEN AUF AETHERFALL. Folge den Signalen.", 5)
        self.save(quiet=True)

    def click_menu(self, position):
        keys = self.menu_buttons()
        width = min(int(self.screen.get_width() * 0.35),
                    int(440 * self.ui_scale))
        width = max(min(290, self.screen.get_width() - 48), width)
        x = max(34, int(self.screen.get_width() * 0.075))
        button_h = int(46 * self.ui_scale)
        gap = int(10 * self.ui_scale)
        top = int(self.screen.get_height() * 0.425)
        for index, key in enumerate(keys):
            y = top + index * (button_h + gap)
            if pygame.Rect(x, y, width, button_h).collidepoint(position):
                self.activate_menu(key)
                return

    def activate_menu(self, key):
        self.audio.play("button1")
        if key == "new":
            self.start_new()
        elif key == "continue":
            self.load()
            self.state = "playing"
            self.center_camera()
        elif key in ("settings", "controls", "credits"):
            self.state = key
        elif key == "quit":
            self.running = False

    def event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.MOUSEMOTION:
            self.mouse = event.pos
        elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
            self.windowed_size = event.size
            self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.state == "menu":
                self.click_menu(event.pos)
        elif event.type == pygame.KEYDOWN:
            self.keys.add(event.key)
            if event.key == pygame.K_F11:
                self.toggle_fullscreen()
                return
            if self.state == "intro":
                if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                    self.state = "menu"
                    self.timer = 0
            elif self.state == "menu":
                if event.key in (pygame.K_UP, pygame.K_w):
                    self.menu_selection = (self.menu_selection - 1) % 6
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    self.menu_selection = (self.menu_selection + 1) % 6
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.activate_menu(("new", "continue", "settings",
                                        "controls", "credits", "quit")[self.menu_selection])
                elif event.key == pygame.K_ESCAPE:
                    self.running = False
            elif self.state == "playing":
                if event.key == pygame.K_ESCAPE:
                    self.state = "paused"
                    self.keys.clear()
                elif event.key == pygame.K_e:
                    self.interact()
                elif event.key == pygame.K_q:
                    self.scan()
                elif event.key == pygame.K_F5:
                    self.save()
                elif event.key == pygame.K_F3:
                    self.show_fps = not self.show_fps
                    self.save_settings()
                elif event.key == pygame.K_TAB:
                    self.state = "inventory"
                elif event.key == pygame.K_m:
                    self.state = "map"
                elif event.key == pygame.K_j:
                    self.state = "archive"
                elif event.key == pygame.K_t:
                    self.tutorial = not self.tutorial
                    self.save_settings()
                elif event.key == pygame.K_h:
                    self.state = "menu"
                    self.save(quiet=True)
            elif self.state in ("paused", "inventory", "archive", "map", "memory"):
                if self.state == "paused" and event.key == pygame.K_F5:
                    self.save()
                elif self.state == "paused" and event.key == pygame.K_h:
                    self.state = "menu"
                    self.save(quiet=True)
                elif event.key in (pygame.K_ESCAPE, pygame.K_RETURN,
                                   pygame.K_TAB, pygame.K_m, pygame.K_j):
                    was_memory = self.state == "memory"
                    self.state = "playing"
                    self.keys.clear()
                    if was_memory:
                        self.read.add(self.active_memory["id"])
                        self.save(quiet=True)
            elif self.state in ("settings", "controls", "credits"):
                if event.key == pygame.K_ESCAPE:
                    self.state = "menu"
                elif self.state == "settings":
                    if event.key in (pygame.K_LEFT, pygame.K_DOWN):
                        self.audio.set_volume(self.audio.volume - 0.05)
                        self.save_settings()
                    elif event.key in (pygame.K_RIGHT, pygame.K_UP):
                        self.audio.set_volume(self.audio.volume + 0.05)
                        self.save_settings()
                    elif event.key == pygame.K_m:
                        self.audio.toggle()
                        self.save_settings()
                    elif event.key == pygame.K_t:
                        self.tutorial = not self.tutorial
                        self.save_settings()
            elif self.state == "victory" and event.key == pygame.K_RETURN:
                self.start_new()
        elif event.type == pygame.KEYUP:
            self.keys.discard(event.key)

    def run(self):
        while self.running:
            dt = min(self.clock.tick(60) / 1000.0, 0.04)
            for event in pygame.event.get():
                self.event(event)
            self.update(dt)
            if (self.state == "playing" and len(self.activated) == 6
                    and len(self.collected) == 8
                    and dist((self.player["x"], self.player["y"]), (3100, 1150)) < 92):
                self.state = "victory"
                self.audio.play("mission_clear_se")
            self.draw()
            pygame.display.flip()
        self.save(quiet=True)
        pygame.quit()


if __name__ == "__main__":
    try:
        Game().run()
    except Exception:
        import traceback
        traceback.print_exc()
        try:
            pygame.quit()
        except Exception:
            pass
        input("AETHERFALL wurde beendet. Enter zum Schließen...")
