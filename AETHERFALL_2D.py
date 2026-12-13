# -*- coding: utf-8 -*-
"""AETHERFALL: THE LAST SIGNAL — 2D-Neufassung mit pygame-ce.

Start in Thonny mit F5. Benötigt nur pygame-ce und die Python-Standardbibliothek.
Steuerung: WASD/Pfeiltasten, Shift sprinten, E interagieren, Q scannen,
ESC Pause, F5 speichern.
"""

import json
import math
import random
from pathlib import Path

import pygame

TITLE = "AETHERFALL: THE LAST SIGNAL"
STUDIO = "NORTHSTAR INTERACTIVE"
WIDTH, HEIGHT = 1280, 720
WORLD_W, WORLD_H = 2500, 1900
SAVE_PATH = Path.home() / ".aetherfall_save.json"
FPS = 60

INK = (5, 12, 24)
PANEL = (8, 22, 38)
CYAN = (73, 211, 255)
PALE = (210, 239, 250)
MINT = (105, 245, 196)
MUTED = (105, 145, 169)


def clamp(value, low, high):
    return max(low, min(high, value))


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


class Aetherfall:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.fonts = {}
        self.running = True
        self.mode = "intro"
        self.mode_time = 0.0
        self.show_fps = False
        self.sound_on = True
        self.volume = 0.65
        self.camera = [0.0, 0.0]
        self.keys = set()
        self.particles = []
        self.banner = ""
        self.banner_time = 0.0
        self.scan_time = 0.0
        self.player = {"x": WORLD_W / 2, "y": WORLD_H / 2, "speed": 230.0, "distance": 0.0}
        self.relays = []
        self.shards = []
        self.obstacles = []
        self.decor = []
        self.portal = (WORLD_W / 2, WORLD_H / 2 - 690)
        self.activated = set()
        self.collected = set()
        self.menu_stars = [(random.randrange(WIDTH), random.randrange(HEIGHT), random.choice((1, 1, 2))) for _ in range(150)]
        self.make_world()

    def font(self, size, bold=False):
        key = (size, bold)
        if key not in self.fonts:
            self.fonts[key] = pygame.font.SysFont("dejavusans", size, bold=bold)
        return self.fonts[key]

    def text(self, surface, value, pos, size=20, color=PALE, anchor="topleft", bold=False):
        image = self.font(size, bold).render(str(value), True, color)
        rect = image.get_rect()
        setattr(rect, anchor, (int(pos[0]), int(pos[1])))
        surface.blit(image, rect)
        return rect

    def make_world(self):
        rng = random.Random(731)
        cx, cy = WORLD_W / 2, WORLD_H / 2
        self.relays = [
            {"id": 0, "name": "Signalrelais 01", "pos": (cx - 760, cy - 180)},
            {"id": 1, "name": "Signalrelais 02", "pos": (cx + 650, cy - 100)},
            {"id": 2, "name": "Signalrelais 03", "pos": (cx + 80, cy + 570)},
        ]
        self.shards = [
            {"id": 0, "name": "Erinnerungssplitter 01", "pos": (cx - 460, cy - 480)},
            {"id": 1, "name": "Erinnerungssplitter 02", "pos": (cx + 350, cy - 520)},
            {"id": 2, "name": "Erinnerungssplitter 03", "pos": (cx - 760, cy + 420)},
            {"id": 3, "name": "Erinnerungssplitter 04", "pos": (cx + 760, cy + 420)},
        ]
        safe = [(cx, cy, 180), (self.portal[0], self.portal[1], 130)]
        safe += [(r["pos"][0], r["pos"][1], 100) for r in self.relays]
        safe += [(s["pos"][0], s["pos"][1], 65) for s in self.shards]
        for _ in range(280):
            x, y = rng.randrange(80, WORLD_W - 80), rng.randrange(80, WORLD_H - 80)
            if any(distance((x, y), (sx, sy)) < radius for sx, sy, radius in safe):
                continue
            kind = rng.choice(("rock", "crystal", "ruin", "plant"))
            size = rng.randrange(13, 43) if kind != "ruin" else rng.randrange(22, 52)
            self.obstacles.append({"x": x, "y": y, "kind": kind, "size": size, "tone": rng.randrange(0, 35)})
        for _ in range(850):
            x, y = rng.randrange(WORLD_W), rng.randrange(WORLD_H)
            self.decor.append((x, y, rng.randrange(1, 4), rng.choice(("grass", "glow", "stone"))))

    def reset_game(self, load=False):
        self.player = {"x": WORLD_W / 2, "y": WORLD_H / 2, "speed": 230.0, "distance": 0.0}
        self.activated, self.collected = set(), set()
        if load and SAVE_PATH.exists():
            try:
                data = json.loads(SAVE_PATH.read_text(encoding="utf-8"))
                p = data.get("player", {})
                if not p and "player_pos" in data:
                    old = data.get("player_pos", [0, 0, 0])
                    p = {"x": WORLD_W / 2 + float(old[0]) * 3.0,
                         "y": WORLD_H / 2 + float(old[1]) * 3.0}
                self.player["x"] = clamp(float(p.get("x", WORLD_W / 2)), 30, WORLD_W - 30)
                self.player["y"] = clamp(float(p.get("y", WORLD_H / 2)), 30, WORLD_H - 30)
                self.player["distance"] = max(0.0, float(p.get("distance", 0)))
                relay_data = data.get("activated", data.get("activated_relays", []))
                shard_data = data.get("collected", data.get("collected_shards", []))
                self.activated = {int(i) for i in relay_data if int(i) in (0, 1, 2)}
                self.collected = {int(i) for i in shard_data if int(i) in (0, 1, 2, 3)}
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                self.notice("Spielstand konnte nicht gelesen werden.")
        self.particles.clear()
        self.mode = "playing"
        self.notice("EXPEDITION GESTARTET  •  Finde die drei Signalrelais.", 4)

    def save_game(self):
        data = {"version": 2, "game": TITLE,
                "player": {"x": self.player["x"], "y": self.player["y"], "distance": self.player["distance"]},
                "activated": sorted(self.activated), "collected": sorted(self.collected)}
        try:
            SAVE_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
            self.notice("SPIELSTAND GESPEICHERT.")
        except OSError:
            self.notice("SPEICHERN FEHLGESCHLAGEN.")

    def notice(self, message, duration=2.8):
        self.banner, self.banner_time = message, duration

    def nearest_target(self):
        px, py = self.player["x"], self.player["y"]
        options = []
        for item in self.relays:
            if item["id"] not in self.activated:
                options.append((item["name"], item["pos"], "relay", item["id"]))
        for item in self.shards:
            if item["id"] not in self.collected:
                options.append((item["name"], item["pos"], "shard", item["id"]))
        options.append(("Das letzte Tor", self.portal, "portal", 0))
        return min(((distance((px, py), item[1]), item) for item in options), key=lambda pair: pair[0]) if options else None

    def interact(self):
        target = self.nearest_target()
        if not target or target[0] > 72:
            self.notice("Kein Signal in Reichweite.")
            return
        _, item = target
        name, _, kind, index = item
        if kind == "relay":
            self.activated.add(index)
            self.notice(f"SIGNALRELAIS SYNCHRONISIERT  •  {len(self.activated)}/3")
            self.save_silent()
        elif kind == "shard":
            self.collected.add(index)
            self.notice(f"ERINNERUNG GESICHERT  •  {len(self.collected)}/4")
            self.save_silent()
        elif len(self.activated) == 3 and len(self.collected) == 4:
            self.mode = "victory"
        else:
            self.notice(f"TOR VERSIEGELT  •  Noch {3-len(self.activated)} Relais und {4-len(self.collected)} Splitter.")

    def save_silent(self):
        data = {"version": 2, "game": TITLE,
                "player": {"x": self.player["x"], "y": self.player["y"], "distance": self.player["distance"]},
                "activated": sorted(self.activated), "collected": sorted(self.collected)}
        try:
            SAVE_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError:
            pass

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.VIDEORESIZE:
            self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
        elif event.type == pygame.KEYDOWN:
            self.keys.add(event.key)
            if self.mode == "intro" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.mode = "menu"
            elif event.key == pygame.K_ESCAPE:
                if self.mode == "playing": self.mode = "paused"
                elif self.mode == "paused": self.mode = "playing"
                elif self.mode in ("settings", "credits", "controls"): self.mode = "menu"
                elif self.mode in ("menu", "victory"): self.running = False
            elif self.mode == "playing":
                if event.key == pygame.K_e: self.interact()
                elif event.key == pygame.K_q:
                    self.scan_time = 4.0
                    self.notice("SCANNER AKTIV  •  Signalquellen werden markiert.")
                elif event.key == pygame.K_F5: self.save_game()
                elif event.key == pygame.K_F3: self.show_fps = not self.show_fps
            elif self.mode == "menu":
                if event.key == pygame.K_RETURN: self.reset_game(False)
                elif event.key == pygame.K_c and SAVE_PATH.exists(): self.reset_game(True)
        elif event.type == pygame.KEYUP:
            self.keys.discard(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.click(event.pos)

    def click(self, pos):
        w, h = self.screen.get_size()
        x, y = pos
        cx = w // 2
        if self.mode == "menu":
            entries = [("NEUE EXPEDITION", self.reset_game), ("FORTSETZEN", lambda: self.reset_game(True)),
                       ("EINSTELLUNGEN", lambda: setattr(self, "mode", "settings")),
                       ("STEUERUNG", lambda: setattr(self, "mode", "controls")),
                       ("CREDITS", lambda: setattr(self, "mode", "credits")),
                       ("BEENDEN", lambda: setattr(self, "running", False))]
            for i, (_, action) in enumerate(entries):
                if abs(x - cx) < 190 and abs(y - (h * 0.43 + i * 58)) < 22:
                    if i == 1 and not SAVE_PATH.exists(): continue
                    action(); return
        elif self.mode == "paused":
            actions = [lambda: setattr(self, "mode", "playing"), self.save_game,
                       lambda: setattr(self, "mode", "menu")]
            for i, action in enumerate(actions):
                if abs(x-cx) < 190 and abs(y-(h*0.43+i*62)) < 23: action(); return
        elif self.mode == "settings":
            if abs(x-cx) < 190 and abs(y-(h*0.43)) < 24: self.sound_on = not self.sound_on
            elif abs(x-cx) < 190 and abs(y-(h*0.43+62)) < 24: self.volume = (self.volume + 0.1) % 1.1
            elif abs(x-cx) < 190 and abs(y-(h*0.43+124)) < 24: self.mode = "menu"
        elif self.mode in ("credits", "controls"):
            if abs(x-cx) < 190 and abs(y-(h*0.43)) < 24: self.mode = "menu"
        elif self.mode == "victory":
            if abs(x-cx) < 190 and abs(y-(h*0.43)) < 24: self.reset_game(False)
            elif abs(x-cx) < 190 and abs(y-(h*0.43+62)) < 24: self.mode = "menu"

    def update(self, dt):
        if self.mode != "playing": return
        dx = int(pygame.K_d in self.keys or pygame.K_RIGHT in self.keys) - int(pygame.K_a in self.keys or pygame.K_LEFT in self.keys)
        dy = int(pygame.K_s in self.keys or pygame.K_DOWN in self.keys) - int(pygame.K_w in self.keys or pygame.K_UP in self.keys)
        length = math.hypot(dx, dy)
        if length:
            speed = self.player["speed"] * (1.55 if pygame.K_LSHIFT in self.keys or pygame.K_RSHIFT in self.keys else 1.0)
            mx, my = dx / length * speed * dt, dy / length * speed * dt
            old = (self.player["x"], self.player["y"])
            nx = clamp(old[0] + mx, 28, WORLD_W - 28)
            ny = clamp(old[1] + my, 28, WORLD_H - 28)
            for obj in self.obstacles:
                if obj["kind"] in ("rock", "ruin") and distance((nx, ny), (obj["x"], obj["y"])) < obj["size"] * 0.72 + 15:
                    nx, ny = old[0], old[1]
                    break
            self.player["x"], self.player["y"] = nx, ny
            self.player["distance"] += distance(old, (nx, ny))
        self.camera[0] += (self.player["x"] - self.camera[0] - self.screen.get_width()/2) * min(1, dt*7)
        self.camera[1] += (self.player["y"] - self.camera[1] - self.screen.get_height()/2) * min(1, dt*7)
        self.camera[0] = clamp(self.camera[0], 0, max(0, WORLD_W-self.screen.get_width()))
        self.camera[1] = clamp(self.camera[1], 0, max(0, WORLD_H-self.screen.get_height()))
        self.scan_time = max(0, self.scan_time-dt)
        self.banner_time = max(0, self.banner_time-dt)
        if random.random() < dt * 18:
            self.particles.append([self.player["x"]+random.uniform(-25,25), self.player["y"]+random.uniform(-25,25), random.uniform(0.5,1.3)])
        self.particles = [[x, y, t-dt] for x, y, t in self.particles if t > dt]

    def world_to_screen(self, point):
        return int(point[0]-self.camera[0]), int(point[1]-self.camera[1])

    def draw_world(self):
        w, h = self.screen.get_size()
        self.screen.fill((11, 27, 38))
        ox, oy = int(self.camera[0]), int(self.camera[1])
        tile = 96
        for y in range((oy//tile)*tile, oy+h+tile, tile):
            for x in range((ox//tile)*tile, ox+w+tile, tile):
                n = math.sin(x*0.013 + y*0.017)*0.5 + math.cos(y*0.021)*0.5
                c = (int(13+n*3), int(37+n*6), int(43+n*7))
                pygame.draw.rect(self.screen, c, (x-ox, y-oy, tile+1, tile+1))
        for x, y, size, kind in self.decor:
            if ox-5 < x < ox+w+5 and oy-5 < y < oy+h+5:
                sx, sy = x-ox, y-oy
                if kind == "grass": pygame.draw.line(self.screen, (28, 73, 75), (sx, sy), (sx+size, sy-size*2), 1)
                elif kind == "glow": pygame.draw.circle(self.screen, (25, 100, 116), (sx, sy), size)
                else: pygame.draw.circle(self.screen, (29, 55, 62), (sx, sy), size)
        for obj in self.obstacles:
            sx, sy = obj["x"]-ox, obj["y"]-oy
            r = obj["size"]
            if -r-5 < sx < w+r+5 and -r-5 < sy < h+r+5:
                if obj["kind"] == "rock":
                    pygame.draw.ellipse(self.screen, (23, 39, 49), (sx-r, sy-r*.62+8, r*2, r*1.25))
                    pygame.draw.ellipse(self.screen, (52+obj["tone"], 75+obj["tone"], 84+obj["tone"]), (sx-r, sy-r*.8, r*2, r*1.25))
                elif obj["kind"] == "crystal":
                    pygame.draw.polygon(self.screen, (27, 103, 128), [(sx,sy-r*1.7),(sx+r*.5,sy),(sx,sy+r*.65),(sx-r*.5,sy)])
                    pygame.draw.line(self.screen, (102, 222, 245), (sx,sy-r*1.5),(sx,sy+r*.4), 2)
                elif obj["kind"] == "ruin":
                    rect = pygame.Rect(sx-r, sy-r*.55, r*2, r*1.1)
                    pygame.draw.rect(self.screen, (34, 57, 69), rect, border_radius=5)
                    pygame.draw.rect(self.screen, (66, 104, 119), rect, 2, border_radius=5)
                    pygame.draw.line(self.screen, (47, 166, 190), (sx-r*.6,sy),(sx+r*.6,sy), 2)
                else:
                    pygame.draw.line(self.screen, (31, 113, 120), (sx,sy+r),(sx-r*.25,sy-r), 3)
                    pygame.draw.circle(self.screen, (37, 151, 165), (sx,sy-r), max(5,int(r*.45)))
        pulse = 1 + math.sin(pygame.time.get_ticks()*.003)*.10
        for item in self.relays:
            x, y = self.world_to_screen(item["pos"]); active = item["id"] in self.activated
            color = MINT if active else CYAN
            pygame.draw.circle(self.screen, (16, 59, 73), (x,y), int(29*pulse))
            pygame.draw.circle(self.screen, color, (x,y), 19, 3)
            pygame.draw.circle(self.screen, color, (x,y), 7)
            pygame.draw.line(self.screen, color, (x-23,y),(x+23,y),2)
            pygame.draw.line(self.screen, color, (x,y-23),(x,y+23),2)
        for item in self.shards:
            if item["id"] in self.collected: continue
            x, y = self.world_to_screen(item["pos"])
            bob = math.sin(pygame.time.get_ticks()*.004 + item["id"])*5
            points = [(x,y-17+bob),(x+10,y+bob),(x,y+17+bob),(x-10,y+bob)]
            pygame.draw.polygon(self.screen, (32, 127, 163), [(px+3,py+5) for px,py in points])
            pygame.draw.polygon(self.screen, (91, 225, 255), points)
            pygame.draw.polygon(self.screen, (211, 249, 255), points, 2)
        px, py = self.world_to_screen(self.portal)
        pygame.draw.circle(self.screen, (20, 72, 96), (px,py), 66, 8)
        pygame.draw.circle(self.screen, (52, 164, 199), (px,py), 53, 3)
        pygame.draw.circle(self.screen, (8, 26, 43), (px,py), 43)
        if len(self.activated)==3 and len(self.collected)==4:
            pygame.draw.circle(self.screen, (86, 245, 204), (px,py), 39, 3)
        x, y = self.world_to_screen((self.player["x"], self.player["y"]))
        pygame.draw.ellipse(self.screen, (3, 10, 16), (x-15,y+9,30,12))
        pygame.draw.circle(self.screen, (30, 95, 119), (x,y), 14)
        pygame.draw.circle(self.screen, (190, 225, 231), (x,y-2), 9)
        pygame.draw.circle(self.screen, CYAN, (x+8,y+5), 4)
        pygame.draw.circle(self.screen, (235, 248, 250), (x+2,y-5), 3)
        for sx, sy, life in self.particles:
            qx, qy = self.world_to_screen((sx,sy))
            pygame.draw.circle(self.screen, (48, 147, 174), (qx,qy), max(1,int(life*2)))
        if self.scan_time > 0:
            for item in self.relays:
                if item["id"] not in self.activated:
                    q = self.world_to_screen(item["pos"]); pygame.draw.circle(self.screen, CYAN, q, 34, 2)
            for item in self.shards:
                if item["id"] not in self.collected:
                    q = self.world_to_screen(item["pos"]); pygame.draw.circle(self.screen, (128, 222, 255), q, 23, 2)
        self.draw_hud()

    def draw_hud(self):
        w, h = self.screen.get_size()
        panel = pygame.Surface((w, 84), pygame.SRCALPHA); panel.fill((4, 13, 25, 210)); self.screen.blit(panel,(0,0))
        relays, shards = len(self.activated), len(self.collected)
        objective = "MISSION 01  /  AKTIVIERE DIE SIGNALRELAIS" if relays < 3 else ("MISSION 02  /  FINDE DIE ERINNERUNGSSPLITTER" if shards < 4 else "MISSION 03  /  BETRITT DAS LETZTE TOR")
        self.text(self.screen, objective, (24,18), 17, CYAN, bold=True)
        self.text(self.screen, f"RELAIS  {relays}/3       ERINNERUNGEN  {shards}/4", (w-24,20), 16, PALE, anchor="topright")
        target = self.nearest_target()
        prompt = "Q  SCANNER     E  INTERAGIEREN     SHIFT  SPRINTEN     F5  SPEICHERN     ESC  PAUSE"
        if target and target[0] < 72: prompt = "E  INTERAGIEREN  —  " + target[1][0].upper() + "     •     " + prompt
        self.text(self.screen, prompt, (24,h-28), 14, (154,193,211))
        if self.banner_time > 0:
            self.text(self.screen, self.banner, (w//2, 110), 19, MINT, anchor="midtop", bold=True)
        if self.show_fps:
            self.text(self.screen, f"{self.clock.get_fps():.0f} FPS", (w-18,92), 13, MUTED, anchor="topright")

    def draw_button(self, label, y, selected=False):
        w = self.screen.get_width(); rect = pygame.Rect(w//2-185, y-22, 370, 44)
        pygame.draw.rect(self.screen, (15, 54, 72) if selected else (8, 27, 43), rect, border_radius=7)
        pygame.draw.rect(self.screen, (63, 191, 220) if selected else (34, 91, 112), rect, 1, border_radius=7)
        self.text(self.screen, label, rect.center, 17, PALE, anchor="center", bold=True)

    def draw_backdrop(self):
        w,h=self.screen.get_size(); self.screen.fill((5,13,28))
        for i in range(5):
            radius=130+i*95
            pygame.draw.circle(self.screen,(8+i*2,24+i*3,43+i*4),(w//2,h//2-25),radius,1)
        for x,y,size in self.menu_stars:
            xx=(x+pygame.time.get_ticks()*.006*(size*.4))%w
            pygame.draw.circle(self.screen,(65,130,165),(int(xx),y),size)
        pygame.draw.rect(self.screen,(5,17,31,220),(w//2-250,75,500,h-150),border_radius=18)
        pygame.draw.rect(self.screen,(34,102,132),(w//2-250,75,500,h-150),2,border_radius=18)

    def draw_menu(self):
        self.draw_backdrop(); w,h=self.screen.get_size()
        self.text(self.screen,STUDIO,(w//2,105),14,CYAN,anchor="midtop",bold=True)
        self.text(self.screen,"A E T H E R F A L L",(w//2,155),43,PALE,anchor="midtop",bold=True)
        self.text(self.screen,"THE LAST SIGNAL",(w//2,211),20,CYAN,anchor="midtop",bold=True)
        self.text(self.screen,"A SCI-FI EXPLORATION ADVENTURE",(w//2,250),12,MUTED,anchor="midtop")
        labels=["NEUE EXPEDITION","FORTSETZEN","EINSTELLUNGEN","STEUERUNG","CREDITS","BEENDEN"]
        for i,label in enumerate(labels):
            if i==1 and not SAVE_PATH.exists(): label += "  (KEIN SPIELSTAND)"
            self.draw_button(label,h*.43+i*58)
        self.text(self.screen,"WASD / PFEILE  •  E INTERAGIEREN  •  Q SCANNER  •  ESC PAUSE",(w//2,h-104),12,MUTED,anchor="center")

    def draw_overlay(self, title, lines, buttons):
        self.draw_backdrop(); w,h=self.screen.get_size()
        self.text(self.screen,title,(w//2,145),34,PALE,anchor="midtop",bold=True)
        for i,line in enumerate(lines): self.text(self.screen,line,(w//2,235+i*38),16,(151,190,208),anchor="midtop")
        for i,label in enumerate(buttons): self.draw_button(label,h*.43+i*62)

    def render(self):
        if self.mode == "playing": self.draw_world()
        elif self.mode == "intro":
            self.screen.fill((4,12,25)); w,h=self.screen.get_size()
            self.text(self.screen,STUDIO,(w//2,h*.37),18,CYAN,anchor="center",bold=True)
            self.text(self.screen,"P R E S E N T S",(w//2,h*.45),15,MUTED,anchor="center")
            self.text(self.screen,TITLE,(w//2,h*.53),28,PALE,anchor="center",bold=True)
            self.text(self.screen,"A signal is waiting beyond the horizon.",(w//2,h*.62),16,MUTED,anchor="center")
            self.text(self.screen,"ENTER ZUM FORTFAHREN",(w//2,h*.83),13,CYAN,anchor="center")
        elif self.mode == "menu": self.draw_menu()
        elif self.mode == "paused": self.draw_overlay("PAUSE",["Die Expedition wartet."],["WEITERSPIELEN","SPIELSTAND SPEICHERN","HAUPTMENÜ"])
        elif self.mode == "settings": self.draw_overlay("EINSTELLUNGEN",[f"Sound: {'AN' if self.sound_on else 'AUS'}  (anklicken zum Umschalten)",f"Lautstärke: {int(self.volume*100)}%  (anklicken zum Ändern)","Grafik: prozedurale 2D-Darstellung"],["SOUND UMSCHALTEN","LAUTSTÄRKE ÄNDERN","ZURÜCK"])
        elif self.mode == "controls": self.draw_overlay("STEUERUNG",["WASD oder Pfeiltasten  —  Bewegen","SHIFT  —  Sprinten     E  —  Interagieren","Q  —  Scanner     F5  —  Speichern","ESC  —  Pause / zurück"],["ZURÜCK"])
        elif self.mode == "credits": self.draw_overlay("CREDITS",[STUDIO,"Ein unabhängiges Sci-Fi-Expeditionsspiel","Konzept, Welt und Programmierung mit Python"],["ZURÜCK"])
        elif self.mode == "victory": self.draw_overlay("SIGNAL WIEDERHERGESTELLT",["DIE STILLE IST VORBEI.","Alle drei Relais aktiviert und alle Erinnerungen geborgen.",f"Erkundete Strecke: {self.player['distance']:.0f} m"],["NOCH EINMAL SPIELEN","HAUPTMENÜ"])
        pygame.display.flip()

    def run(self):
        while self.running:
            dt=min(self.clock.tick(FPS)/1000.0,0.05)
            for event in pygame.event.get(): self.handle_event(event)
            if self.mode == "intro":
                self.mode_time += dt
                if self.mode_time > 3.2: self.mode="menu"
            self.update(dt)
            self.render()
        pygame.quit()


if __name__ == "__main__":
    Aetherfall().run()
