# -*- coding: utf-8 -*-
"""AETHERFALL 4.6: Die lebendige Welt — expedition, weather, quests and dynamic forest events."""
from __future__ import annotations

import json
import os
import sys
import array
import math
import random
from pathlib import Path

import pygame

TITLE = "AETHERFALL: DAS FLÜSTERN DES WALDES"
VERSION = "4.6.0"
BASE_W, BASE_H = 1600, 900
WORLD = (3200, 2300)
ROOT = Path(__file__).resolve().parent
AUDIO = ROOT / "assets" / "audio"
SAVE = Path.home() / ".aetherfall_reforged.json"
SETTINGS = Path.home() / ".aetherfall_settings.json"

C = {
    "bg": (8, 17, 10), "panel": (15, 29, 18), "panel2": (27, 45, 28),
    "white": (238, 236, 208), "muted": (174, 180, 145),
    "cyan": (164, 183, 118), "mint": (138, 171, 106),
    "gold": (220, 196, 132), "pink": (180, 141, 130),
    "line": (105, 127, 81), "dark": (4, 10, 5)
}

ZONES = [
    {"name": "DÄMMERHAIN", "x": 0, "w": 1080,
     "floor": (44, 75, 43), "deep": (24, 48, 34),
     "accent": (151, 185, 103)},
    {"name": "MOOSRUINEN", "x": 1080, "w": 1060,
     "floor": (57, 78, 57), "deep": (31, 51, 43),
     "accent": (175, 181, 119)},
    {"name": "NEBELSEE", "x": 2140, "w": 1060,
     "floor": (48, 77, 73), "deep": (27, 49, 49),
     "accent": (149, 183, 162)}
]

def clamp(value, low, high):
    return max(low, min(high, value))


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def rgba_surface(size):
    return pygame.Surface(size, pygame.SRCALPHA)


class Audio:
    """Robust mixer wrapper with independent music/effects levels and a fallback score."""
    def __init__(self):
        self.ok = False
        self.error = ""
        self.muted = False
        self.music_volume = 0.66
        self.sfx_volume = 0.72
        self.sounds = {}
        self.music_source = "kein Audiogerät"
        self.music_channel = None
        self.generated_music = None
        self.test_sound = None
        self.intro_sound = None
        self.intro_channel = None
        self.intro_active = False
        try:
            if pygame.mixer.get_init() is None:
                last_error = None
                drivers = [os.environ.get("SDL_AUDIODRIVER"), "pulseaudio", "alsa"]
                tried = set()
                for driver in drivers:
                    if driver in tried:
                        continue
                    tried.add(driver)
                    if driver:
                        os.environ["SDL_AUDIODRIVER"] = driver
                    try:
                        pygame.mixer.quit()
                        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                    except pygame.error as exc:
                        last_error = exc
                    if pygame.mixer.get_init() is not None:
                        break
                if pygame.mixer.get_init() is None:
                    raise pygame.error(str(last_error or "Mixer konnte nicht gestartet werden"))
            self.ok = pygame.mixer.get_init() is not None
            if not self.ok:
                raise pygame.error("Mixer konnte nicht gestartet werden")
            pygame.mixer.set_num_channels(16)
            self.intro_channel = pygame.mixer.Channel(1)
            self.test_sound = self._make_test_tone()
            self._load_effects()
            self.sounds.setdefault("button1", self.test_sound)
            self.sounds.setdefault("on", self.test_sound)
            self.sounds.setdefault("complete", self.test_sound)
            self._start_music()
            self.apply_volumes()
        except pygame.error as exc:
            self.ok = False
            self.error = str(exc)
            self.music_source = "Audio nicht verfügbar"

    @property
    def volume(self):
        return self.sfx_volume

    @volume.setter
    def volume(self, value):
        self.set_sfx_volume(value)

    @property
    def status(self):
        if not self.ok:
            return "Audio nicht verfügbar: " + (self.error or "Mixer-Initialisierung fehlgeschlagen")
        return "Audio aktiv · Musik: " + self.music_source

    def _load_effects(self):
        names = ("button1", "on", "complete", "beep_02", "mission_clear_se",
                 "footstep00", "footstep02", "footstep06", "footstep09")
        for name in names:
            folders = ("footsteps",) if name.startswith("footstep") else ("sfx",)
            for folder in folders:
                for ext in (".ogg", ".wav"):
                    path = AUDIO / folder / (name + ext)
                    if path.exists():
                        try:
                            self.sounds[name] = pygame.mixer.Sound(str(path))
                            break
                        except pygame.error as exc:
                            self.error = str(exc)
                if name in self.sounds:
                    break

    def _make_test_tone(self):
        mixer_info = pygame.mixer.get_init()
        rate = mixer_info[0] if mixer_info else 44100
        samples = array.array("h")
        count = int(rate * 0.42)
        for i in range(count):
            t = i / rate
            env = (1.0 - i / count) ** 2.2
            wave = math.sin(math.tau * 392 * t) * 0.58 + math.sin(math.tau * 494 * t) * 0.42
            value = int(5200 * env * wave)
            samples.extend((value, value))
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def _make_studio_theme(self):
        """Cinematic studio ident: low brass-like synth, rising strings and a warm title hit."""
        mixer_info = pygame.mixer.get_init()
        rate = mixer_info[0] if mixer_info else 44100
        duration = 13.0
        count = int(rate * duration)
        samples = array.array("h")
        chords = (
            (55.0, (110.0, 164.81, 220.0, 261.63)),
            (65.41, (130.81, 164.81, 196.0, 261.63)),
            (73.42, (146.83, 185.0, 220.0, 293.66)),
            (82.41, (164.81, 220.0, 261.63, 329.63)),
        )
        for i in range(count):
            t = i / rate
            section = min(3, int(t / 3.25))
            bass, notes = chords[section]
            progress = (t % 3.25) / 3.25
            swell = 0.5 - 0.5 * math.cos(math.pi * clamp(progress, 0.0, 1.0))
            pad = sum(math.sin(math.tau * hz * t + voice * 0.21) *
                      (0.17 if voice == 0 else 0.105)
                      for voice, hz in enumerate(notes))
            low = math.sin(math.tau * bass * t) * 0.32
            fifth = math.sin(math.tau * (bass * 1.5) * t) * 0.12
            rise_hz = 130.81 + 95.0 * clamp(t / 6.3, 0.0, 1.0)
            rise = math.sin(math.tau * rise_hz * t) * 0.075 * clamp(t / 2.0, 0.0, 1.0)
            pulse = 0.92 + 0.08 * math.sin(math.tau * 0.38 * t)
            impact = 0.0
            for hit in (1.45, 6.55, 9.15):
                age = t - hit
                if 0.0 <= age < 1.5:
                    impact += math.sin(math.tau * (47.0 + 19.0 * math.exp(-age * 3.2)) * age)
                    impact *= math.exp(-age * 3.0) * 0.34
            shimmer = math.sin(math.tau * 392.0 * t) * 0.018 * clamp((t - 6.2) / 0.8, 0.0, 1.0)
            fade_out = clamp((duration - t) / 1.15, 0.0, 1.0)
            attack = clamp(t / 0.55, 0.0, 1.0)
            value = (pad + low + fifth + rise * (0.35 + 0.65 * swell) +
                     impact + shimmer) * pulse * attack * fade_out
            left = int(clamp(value * 7600, -26000, 26000))
            right = int(clamp(value * 7350, -26000, 26000))
            samples.extend((left, right))
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def play_intro_theme(self):
        if not self.ok or self.intro_channel is None:
            return
        try:
            if self.intro_sound is None:
                self.intro_sound = self._make_studio_theme()
            self.intro_active = True
            if self.music_channel:
                self.music_channel.set_volume(0.0)
            self.intro_channel.stop()
            self.intro_channel.play(self.intro_sound)
            self.apply_volumes()
        except pygame.error as exc:
            self.error = str(exc)
            self.intro_active = False
            self.apply_volumes()

    def end_intro_theme(self):
        self.intro_active = False
        if self.intro_channel:
            self.intro_channel.fadeout(350)
        self.apply_volumes()

    def _make_ambient_music(self):
        """Warm, low-register 24-second forest score with a seamless chord cycle.

        It follows the older forest-game arrangement: Am-F-C-G, slowly shifting
        pads and a restrained melody. No sharp high-pitched pings are used.
        """
        mixer_info = pygame.mixer.get_init()
        rate = mixer_info[0] if mixer_info else 44100
        duration = 24.0
        count = int(rate * duration)
        samples = array.array("h")
        chords = (
            (55.0, (110.00, 164.81, 220.00, 261.63)),
            (43.65, (87.31, 130.81, 174.61, 220.00)),
            (65.41, (130.81, 164.81, 196.00, 261.63)),
            (49.00, (98.00, 146.83, 196.00, 246.94)),
        )
        melody = (196.00, 220.00, 246.94, 220.00,
                  174.61, 196.00, 220.00, 196.00,
                  164.81, 196.00, 220.00, 196.00,
                  146.83, 174.61, 196.00, 174.61)
        for i in range(count):
            t = i / rate
            section = int(t / 6.0) % 4
            local = (t % 6.0) / 6.0
            blend = 0.5 - 0.5 * math.cos(math.pi * clamp((local - 0.82) / 0.18, 0.0, 1.0))
            bass_a, notes_a = chords[section]
            bass_b, notes_b = chords[(section + 1) % 4]
            pad_a = sum(math.sin(math.tau * hz * t + voice * 0.16) *
                        (0.17 if voice == 0 else 0.095)
                        for voice, hz in enumerate(notes_a))
            pad_b = sum(math.sin(math.tau * hz * t + voice * 0.16) *
                        (0.17 if voice == 0 else 0.095)
                        for voice, hz in enumerate(notes_b))
            pad = pad_a * (1.0 - blend) + pad_b * blend
            bass = (math.sin(math.tau * bass_a * t) * (1.0 - blend) +
                    math.sin(math.tau * bass_b * t) * blend) * 0.25
            phrase_index = int(t / 1.5) % len(melody)
            note_age = (t % 1.5) / 1.5
            note_env = math.sin(math.pi * clamp(note_age, 0.0, 1.0)) ** 0.65
            note = math.sin(math.tau * melody[phrase_index] * t) * 0.045 * note_env
            low_air = math.sin(math.tau * 55.0 * t) * 0.055
            pulse = 0.965 + 0.035 * math.sin(math.tau * t / 6.0)
            value = (pad + bass + note + low_air) * pulse
            left = int(clamp(value * 7900, -25000, 25000))
            right = int(clamp(value * 7650, -25000, 25000))
            samples.extend((left, right))
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def _start_music(self):
        # Prefer an AETHERFALL forest theme, otherwise use the built-in score.
        for filename in ("forest_theme.ogg", "forest_theme.wav"):
            music = AUDIO / "music" / filename
            if music.exists():
                try:
                    pygame.mixer.music.load(str(music))
                    pygame.mixer.music.set_volume(self.music_volume)
                    pygame.mixer.music.play(-1)
                    self.music_source = filename
                    return
                except pygame.error as exc:
                    self.error = str(exc)
        try:
            self.generated_music = self._make_ambient_music()
            self.music_channel = pygame.mixer.Channel(0)
            self.music_channel.play(self.generated_music, loops=-1)
            self.music_source = "Waldthema · 24 s · prozedural"
        except (pygame.error, ValueError) as exc:
            self.error = str(exc)
            legacy = AUDIO / "music" / "sector.mp3"
            if legacy.exists():
                try:
                    pygame.mixer.music.load(str(legacy))
                    pygame.mixer.music.set_volume(self.music_volume)
                    pygame.mixer.music.play(-1)
                    self.music_source = "sector.mp3 (Ausweichmusik)"
                    return
                except pygame.error as fallback_exc:
                    self.error = str(fallback_exc)
            self.music_source = "keine Musikdatei abspielbar"

    def apply_volumes(self):
        if not self.ok:
            return
        try:
            pygame.mixer.music.set_volume(0.0 if self.muted else self.music_volume)
            if self.music_channel:
                base_volume = 0.0 if self.muted or self.intro_active else self.music_volume
                self.music_channel.set_volume(base_volume)
            if self.intro_channel:
                intro_volume = self.music_volume if self.intro_active and not self.muted else 0.0
                self.intro_channel.set_volume(intro_volume)
        except pygame.error:
            pass

    def play(self, name):
        if not self.ok or self.muted:
            return
        sound = self.sounds.get(name)
        if sound:
            try:
                sound.set_volume(self.sfx_volume)
                sound.play()
            except pygame.error:
                pass

    def set_music_volume(self, value):
        self.music_volume = clamp(float(value), 0.0, 1.0)
        self.apply_volumes()

    def set_sfx_volume(self, value):
        self.sfx_volume = clamp(float(value), 0.0, 1.0)

    def set_volume(self, value):
        """Compatibility alias for older settings files and tests."""
        self.set_sfx_volume(value)

    def toggle(self):
        self.muted = not self.muted
        self.apply_volumes()

    def test_tone(self):
        if self.ok and not self.muted and self.test_sound:
            try:
                channel = self.test_sound.play()
                if channel:
                    channel.set_volume(self.sfx_volume)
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
        if sys.platform.startswith("linux") and not os.environ.get("SDL_AUDIODRIVER"):
            # PipeWire exposes a PulseAudio-compatible server on standard Ubuntu installs.
            os.environ["SDL_AUDIODRIVER"] = "pulseaudio"
        pygame.mixer.pre_init(44100, -16, 2, 512)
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
                       "speed": 245.0, "walk": 0.0, "face": (1.0, 0.0),
                       "vx": 0.0, "vy": 0.0}
        self.beacons = [
            {"id": 0, "name": "Wurzelquelle", "pos": (620, 540), "zone": 0,
             "echo_need": 1, "trial": [0, 2, 1, 3]},
            {"id": 1, "name": "Mondhain-Schrein", "pos": (1560, 1540), "zone": 1,
             "echo_need": 2, "trial": [2, 0, 3, 1, 2, 0]},
            {"id": 2, "name": "Sonnenhain-Altar", "pos": (2580, 650), "zone": 2,
             "echo_need": 1, "trial": [3, 1, 0, 2, 1, 3, 0, 2]},
        ]
        self.memories = []
        self.dialogue = None
        self.npcs = [
            {"pos": (500, 1310), "home_pos": (500, 1310), "route": [(500, 1310), (260, 720), (300, 1740), (500, 1310)], "quest_id": "mira", "name": "MIRA",
             "line": "Im Dämmerhain liegt ein Echo. Der Echosucher zeigt dir seine Spur. Auch alte Orte erzählen Geschichten: Achte auf Mondquell, Wurzelbogen und Flüsterlichtung.",
             "coat": (65, 155, 151), "hair": (36, 48, 62)},
            {"pos": (1740, 1060), "home_pos": (1740, 1060), "route": [(1740, 1060), (1560, 1540), (1905, 430), (1740, 1060)], "quest_id": "elian", "name": "ELIAN",
             "line": "Die Moosruinen bewahren zwei Echos. Dort ist die Resonanzfolge länger. Schau genau hin, bevor du die Runen wiederholst.",
             "coat": (94, 116, 190), "hair": (55, 57, 78)},
            {"pos": (2460, 1430), "home_pos": (2460, 1430), "route": [(2460, 1430), (2580, 650), (2850, 1880), (2460, 1430)], "quest_id": "warden", "name": "WALDHÜTER",
             "line": "Am Nebelsee wartet das letzte Echo. Bestehe die längste Resonanzprüfung und das Waldherz wird wieder schlagen.",
             "coat": (167, 104, 71), "hair": (47, 42, 42)},
        ]
        # Phase 3: living-world systems.
        self.world_clock = 8.0
        self.weather = "clear"
        self.weather_timer = 72.0
        self.lightning = 0.0
        self.focus = 100.0
        self.quest_state = {"mira": 0, "elian": 0, "warden": 0}
        self.quest_marks = set()
        self.dialogue_lines = []
        self.dialogue_index = 0
        self.dialogue_chars = 0.0
        self.world_event = None
        self.world_event_timer = 62.0
        self.world_events_found = 0
        self.world_event_points = {
            0: ((740, 920), (360, 1640), (890, 500)),
            1: ((1320, 1250), (1880, 720), (1460, 560)),
            2: ((2460, 1120), (2870, 1720), (2300, 560))
        }
        self.landmarks = [
            {"id": 0, "name": "MONDQUELL", "pos": (260, 720), "zone": 0,
             "kind": "spring", "lore": "Klares Wasser erinnert sich an jeden Stern."},
            {"id": 1, "name": "WURZELBOGEN", "pos": (910, 390), "zone": 0,
             "kind": "arch", "lore": "Ein uralter Baum bewacht den vergessenen Pfad."},
            {"id": 2, "name": "FLÜSTERLICHTUNG", "pos": (300, 1740), "zone": 0,
             "kind": "glade", "lore": "Im Wind klingt die Stimme des Waldes."}
        ]
        self.caves = [
            {"id": 0, "name": "WURZELGROTTE", "pos": (835, 1865), "zone": 0,
             "clue": "WANDINSCHRIFT: WURZEL, MOND, STERN, dann die WELLE. Kein Zeichen darf fehlen.",
             "sequence": (1, 0, 3, 2),
             "lore": "Tief unter Dämmerhain hält ein alter Wurzelknoten das Licht zusammen."},
            {"id": 1, "name": "HALLE DER ECHOS", "pos": (1905, 430), "zone": 1,
             "clue": "WANDINSCHRIFT: WELLE, STERN, MOND, WURZEL – dann beginnt der Kreis von vorn.",
             "sequence": (2, 3, 0, 1),
             "lore": "Die Moosruinen bewahren die Erinnerung an den ersten Hüter."}
        ]
        self.secret_caches = [
            {"id": 0, "name": "VERGESSENE TRUHE", "pos": (445, 2040), "zone": 0,
             "lore": "Jemand hat hier Samen für eine Zeit versteckt, in der der Wald sie braucht."},
            {"id": 1, "name": "VERSUNKENES PÄCKCHEN", "pos": (1450, 860), "zone": 1,
             "lore": "Die Zeichen auf dem Stoff stammen aus der Zeit vor den Resonanzschreinen."},
            {"id": 2, "name": "UFERKISTE", "pos": (2850, 1880), "zone": 2,
             "lore": "Das Wasser hat diese kleine Gabe über viele Jahre bewahrt."}
        ]
        self.discovered_caves = set()
        self.solved_caves = set()
        self.cave_rewards_claimed = set()
        self.found_secrets = set()
        self.current_cave = None
        self.cave_player = {"x": 145.0, "y": 555.0}
        self.cave_progress = {}
        self.cave_glyphs = ((0, (390, 375)), (1, (625, 280)),
                            (2, (860, 375)), (3, (625, 480)))
        self.animals = []
        self.activated = set()
        self.collected = set()
        self.echoes = set()
        self.discovered_landmarks = set()
        self.scan_cd = 0.0
        self.trial_shrine = None
        self.trial_phase = "show"
        self.trial_timer = 0.0
        self.trial_index = 0
        self.trial_input = []
        self.trial_widgets = {}
        self.map_focus = 0
        self.map_landmark_focus = None
        self.map_pin_rects = {}
        self.map_row_rects = {}
        self.read = set()
        self.resources = {"wood": 0, "stone": 0, "herb": 0, "seed": 0}
        self.gather_nodes = []
        self.obstacles = []
        self.ground_marks = []
        self.ground_patches = []
        self.particles = []
        self.fireflies = []
        self.leaves = []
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
        self.menu_background = None
        self.menu_background_cache = {}
        self.menu_button_rects = {}
        self.settings_widgets = {}
        self.settings_return_state = "menu"
        self.pause_widgets = {}
        self.tutorial_widgets = {}
        self.slider_drag = None
        self.loading_t = 0.0
        self.loading_action = "new"
        self.tutorial_page = 0
        self.title_cache = {}
        self.scaled_sprite_cache = {}
        self.menu_vignette = None
        self.make_art_assets()
        self.make_world()
        self.make_glows()
        self.load(quiet=True)
        self.load_settings()
        self.audio.play_intro_theme()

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
        radius = max(8, int(13 * self.ui_scale))
        layer = rgba_surface((w, h))
        pygame.draw.rect(layer, (*C["panel"], alpha), (0, 0, w, h),
                         border_radius=radius)
        border = accent if accent else C["line"]
        pygame.draw.rect(layer, (*border, min(255, alpha + 15)),
                         (0, 0, w, h), max(1, int(self.ui_scale)),
                         border_radius=radius)
        inset = max(5, int(7 * self.ui_scale))
        pygame.draw.rect(layer, (104, 119, 76, min(155, alpha)),
                         (inset, inset, max(1, w - inset * 2), max(1, h - inset * 2)),
                         1, border_radius=max(5, radius - 4))
        pygame.draw.line(layer, (183, 179, 125, min(160, alpha)),
                         (radius, 2), (max(radius + 1, w - radius), 2), 1)
        if accent:
            pygame.draw.rect(layer, (*accent, 235),
                             (0, 0, max(3, int(4 * self.ui_scale)), h),
                             border_radius=4)
        self.screen.blit(layer, (x, y))
    def make_glows(self):
        self.glows = {}
        self.glow_cache = {}
        palette = {
            "cyan": (110, 190, 182),
            "mint": (139, 192, 112),
            "gold": (226, 190, 108),
            "echo": (118, 190, 224),
        }
        palette["pink"] = (190, 133, 186)
        for name, colour in palette.items():
            texture = rgba_surface((128, 128))
            for radius in range(61, 0, -1):
                alpha = int(2 + 23 * ((61 - radius) / 61) ** 1.7)
                pygame.draw.circle(texture, (*colour, alpha), (64, 64), radius)
            self.glows[name] = texture

    def glow(self, point, name="cyan", scale=1.0):
        texture = self.glows.get(name, self.glows.get("mint"))
        if texture is None:
            return
        diameter = max(18, int(112 * scale))
        key = (name, diameter)
        image = self.glow_cache.get(key)
        if image is None:
            image = pygame.transform.smoothscale(texture, (diameter, diameter))
            self.glow_cache[key] = image
        image.set_alpha(125)
        self.screen.blit(image, image.get_rect(center=(int(point[0]), int(point[1]))),
                         special_flags=pygame.BLEND_RGBA_ADD)
    def make_art_assets(self):
        """Create cached forest tiles and layered sprites before play begins."""
        self.tile_size = 64
        self.tile_sprites = {}
        tile_specs = {
            "grass": ((68, 112, 59), (43, 81, 44), (125, 151, 79)),
            "forest": ((39, 76, 45), (23, 53, 35), (83, 123, 67)),
            "path": ((132, 111, 76), (91, 78, 57), (177, 152, 104)),
            "stone": ((82, 105, 89), (48, 69, 58), (140, 153, 113)),
            "wetstone": ((63, 91, 81), (39, 67, 61), (109, 143, 109)),
            "ash": ((91, 73, 60), (60, 52, 48), (139, 103, 75)),
            "sand": ((167, 146, 104), (117, 103, 77), (208, 186, 133)),
            "water": ((21, 73, 67), (12, 45, 44), (82, 151, 126)),
            "moss": ((58, 91, 54), (34, 64, 42), (112, 145, 78)),
            "wildflower": ((75, 111, 57), (43, 76, 43), (160, 164, 94)),
            "leaf_litter": ((78, 91, 48), (49, 61, 37), (139, 131, 72))
        }
        for kind, (base, shadow, light) in tile_specs.items():
            variants = []
            for variant in range(5):
                rng = random.Random(sum(ord(ch) for ch in kind) * 97 + variant * 731)
                tile = rgba_surface((64, 64))
                tile.fill(base)
                for _ in range(86):
                    x, y = rng.randrange(3, 61), rng.randrange(3, 61)
                    tone = rng.choice((base, shadow, light))
                    size = rng.choice((1, 1, 2, 3))
                    pygame.draw.rect(tile, tone, (x, y, size, size))
                if kind in ("grass", "forest", "moss", "wildflower", "leaf_litter"):
                    for _ in range(16 if kind != "wildflower" else 24):
                        x, y = rng.randrange(5, 59), rng.randrange(9, 61)
                        pygame.draw.line(tile, rng.choice((light, shadow)), (x, y),
                                         (x - rng.randrange(1, 4), y - rng.randrange(3, 8)), 1)
                    if variant in (1, 3) or kind == "wildflower":
                        flower_count = 5 if kind == "wildflower" else 1
                        for _flower in range(flower_count):
                            x, y = rng.randrange(7, 57), rng.randrange(12, 57)
                            flower = rng.choice(((235, 220, 180), (197, 166, 211),
                                                 (240, 197, 123), (220, 202, 151)))
                            pygame.draw.circle(tile, (53, 91, 49), (x, y + 2), 3)
                            pygame.draw.circle(tile, flower, (x, y), 2)
                            pygame.draw.circle(tile, (245, 227, 156), (x, y), 1)
                    if kind == "leaf_litter":
                        for _leaf in range(18):
                            x, y = rng.randrange(4, 60), rng.randrange(4, 60)
                            pygame.draw.ellipse(tile, rng.choice(((125, 108, 57),
                                (151, 129, 68), (92, 111, 57))), (x, y, 4, 2))
                    if kind == "forest":
                        pygame.draw.ellipse(tile, (21, 52, 37), (3, 42, 22, 14))
                        pygame.draw.ellipse(tile, (65, 103, 58), (35, 3, 25, 19))
                elif kind in ("path", "sand", "ash"):
                    for _ in range(12):
                        x, y = rng.randrange(5, 57), rng.randrange(5, 57)
                        pygame.draw.ellipse(tile, shadow, (x, y, rng.randrange(3, 8), rng.randrange(2, 5)))
                elif kind in ("stone", "wetstone"):
                    for _ in range(4):
                        x, y = rng.randrange(2, 46), rng.randrange(2, 46)
                        rw, rh = rng.randrange(10, 20), rng.randrange(8, 16)
                        pygame.draw.rect(tile, shadow, (x, y, rw, rh), border_radius=3)
                        pygame.draw.line(tile, light, (x + 2, y + 2), (x + rw - 3, y + 2), 1)
                        pygame.draw.line(tile, (33, 54, 45), (x + rw // 2, y + rh // 2),
                                         (x + rw // 2 + 3, y + rh - 2), 1)
                elif kind == "water":
                    for _ in range(7):
                        x, y = rng.randrange(6, 51), rng.randrange(7, 57)
                        pygame.draw.arc(tile, light, (x, y, 13, 6), .2, 2.5, 1)
                variants.append(tile.convert_alpha())
            self.tile_sprites[kind] = variants

        self.tree_sprites = []
        palettes = [
            ((23, 64, 43), (35, 91, 53), (61, 128, 67), (112, 163, 83)),
            ((20, 57, 53), (31, 83, 71), (55, 119, 93), (108, 163, 125)),
            ((70, 53, 35), (113, 73, 38), (166, 108, 49), (218, 160, 76)),
            ((18, 53, 48), (25, 76, 62), (39, 111, 78), (84, 158, 111))
        ]
        for variant, palette in enumerate(palettes):
            rng = random.Random(190 + variant * 19)
            tree = rgba_surface((120, 146))
            dark, mid, bright, shine = palette
            pygame.draw.ellipse(tree, (5, 20, 14, 110), (12, 116, 98, 24))
            pygame.draw.polygon(tree, (69, 48, 31),
                                [(48, 86), (69, 87), (76, 127), (89, 134),
                                 (72, 131), (60, 119), (54, 139), (48, 124),
                                 (27, 133), (41, 118)])
            pygame.draw.polygon(tree, (107, 73, 42),
                                [(51, 91), (63, 90), (68, 126), (57, 118), (49, 132), (53, 111)])
            pygame.draw.line(tree, (151, 106, 61), (55, 101), (57, 126), 3)
            pygame.draw.line(tree, (80, 57, 35), (57, 97), (27, 61), 6)
            pygame.draw.line(tree, (80, 57, 35), (61, 94), (93, 58), 6)
            clusters = [(59, 43, 29), (34, 58, 25), (86, 57, 27),
                        (43, 81, 23), (79, 80, 24), (61, 66, 31)]
            for cx, cy, radius in clusters:
                pygame.draw.circle(tree, dark, (cx + 2, cy + 4), radius + 2)
            for cx, cy, radius in clusters:
                pygame.draw.circle(tree, mid, (cx, cy), radius)
            for cx, cy, radius in clusters:
                pygame.draw.circle(tree, bright, (cx - 5, cy - 7), max(5, int(radius * .62)))
                pygame.draw.arc(tree, shine, (cx - radius // 2, cy - radius // 2,
                                               radius, radius), .5, 2.8, 3)
            for _ in range(100):
                cx, cy, radius = rng.choice(clusters)
                px = int(cx + rng.uniform(-radius * .6, radius * .6))
                py = int(cy + rng.uniform(-radius * .55, radius * .55))
                pygame.draw.ellipse(tree, rng.choice((bright, shine, mid, dark)),
                                    (px, py, rng.randrange(2, 5), rng.randrange(2, 4)))
            self.tree_sprites.append(tree)

        self.bush_sprites = []
        for variant in range(3):
            rng = random.Random(710 + variant)
            bush = rgba_surface((86, 62))
            pygame.draw.ellipse(bush, (4, 17, 13, 90), (5, 43, 76, 15))
            for i in range(6):
                x = 14 + i * 12
                y = rng.randrange(18, 34)
                radius = rng.randrange(13, 20)
                pygame.draw.circle(bush, (20, 61, 40), (x + 2, y + 3), radius)
                pygame.draw.circle(bush, (35 + variant * 3, 98 + variant * 5, 52 + variant * 4),
                                   (x, y), radius)
                pygame.draw.circle(bush, (91, 145, 73), (x - 5, y - 6), max(3, radius // 3))
            self.bush_sprites.append(bush)

        self.rock_sprites = []
        for variant in range(4):
            rock = rgba_surface((78, 58))
            pygame.draw.ellipse(rock, (4, 12, 16, 95), (7, 42, 65, 13))
            pts = [(7, 43), (10, 28), (24, 10), (44, 5), (65, 19), (72, 39), (59, 49), (22, 51)]
            pygame.draw.polygon(rock, (53 + variant * 4, 68 + variant * 3, 69 + variant * 3), pts)
            pygame.draw.polygon(rock, (106, 127, 122), [pts[1], pts[2], pts[3], pts[4], (40, 26)])
            pygame.draw.polygon(rock, (147, 158, 143), [pts[2], pts[3], (44, 23), (25, 26)])
            pygame.draw.polygon(rock, (31, 48, 53), pts, 2)
            self.rock_sprites.append(rock)

        self.ruin_sprites = []
        for variant in range(3):
            ruin = rgba_surface((116, 132))
            pygame.draw.ellipse(ruin, (5, 17, 11, 105), (8, 111, 101, 16))
            stone = (91 + variant * 4, 103 + variant * 3, 78 + variant * 3)
            moss = (82, 120 + variant * 4, 67)
            # Broken ancient arch, worn stones and creeping roots.
            pygame.draw.polygon(ruin, (43, 58, 42),
                                [(14, 111), (18, 48), (29, 28), (42, 33),
                                 (39, 109), (75, 109), (72, 38), (86, 24),
                                 (101, 42), (103, 111)])
            pygame.draw.polygon(ruin, stone,
                                [(20, 110), (23, 52), (33, 34), (40, 39),
                                 (37, 110), (77, 110), (77, 43), (87, 30),
                                 (96, 46), (98, 110)])
            pygame.draw.arc(ruin, stone, (24, 8, 72, 74), 0.1, 3.03, 12)
            pygame.draw.arc(ruin, (49, 64, 45), (29, 13, 62, 67), 0.1, 3.03, 5)
            pygame.draw.line(ruin, (150, 151, 111), (27, 52), (34, 39), 2)
            pygame.draw.line(ruin, (150, 151, 111), (81, 40), (91, 53), 2)
            pygame.draw.ellipse(ruin, moss, (16, 40, 16, 7))
            pygame.draw.ellipse(ruin, moss, (83, 35, 18, 7))
            pygame.draw.line(ruin, (58, 100, 54), (19, 83), (8, 60), 3)
            pygame.draw.line(ruin, (58, 100, 54), (94, 89), (109, 61), 3)
            for px, py in ((9, 105), (106, 100), (55, 114)):
                pygame.draw.ellipse(ruin, moss, (px - 7, py - 4, 14, 7))
            self.ruin_sprites.append(ruin)

        self.crystal_sprites = []
        for variant in range(3):
            crystal = rgba_surface((72, 112))
            pygame.draw.ellipse(crystal, (5, 18, 25, 90), (8, 94, 58, 12))
            for ox, bw, height, col in ((7, 19, 58, (61, 112, 90)),
                                        (26, 22, 93, (82, 151, 112)),
                                        (48, 17, 51, (52, 108, 87))):
                poly = [(ox, 96), (ox + bw // 3, int(96 - height * .78)),
                        (ox + bw // 2, 96 - height), (ox + bw, 96)]
                pygame.draw.polygon(crystal, col, poly)
                pygame.draw.polygon(crystal, (165, 203, 150), poly, 2)
            self.crystal_sprites.append(crystal)

        self.person_sprites = {}
        outfits = {"player": ((78, 119, 76), (62, 49, 34)),
                   "echo": ((91, 139, 87), (38, 55, 35)),
                   "archivist": ((126, 143, 93), (63, 67, 48)),
                   "warden": ((148, 105, 66), (58, 45, 31))}
        for name, (coat, pack) in outfits.items():
            frames = []
            for frame in range(3):
                sprite = rgba_surface((58, 78))
                bob = frame % 2
                pygame.draw.ellipse(sprite, (4, 15, 20, 100), (8, 66, 43, 10))
                stride = (-3, 0, 3)[frame]
                pygame.draw.ellipse(sprite, (24, 31, 37), (16 + stride, 56, 11, 14))
                pygame.draw.ellipse(sprite, (24, 31, 37), (32 - stride, 56, 11, 14))
                pygame.draw.rect(sprite, pack, (13, 28 + bob, 31, 30), border_radius=7)
                shape = [(17, 28 + bob), (11, 50 + bob), (17, 60 + bob),
                         (40, 60 + bob), (47, 50 + bob), (41, 28 + bob)]
                pygame.draw.polygon(sprite, coat, shape)
                pygame.draw.polygon(sprite, tuple(min(255, v + 30) for v in coat), shape, 2)
                pygame.draw.line(sprite, (192, 179, 139), (29, 32 + bob), (29, 57 + bob), 2)
                pygame.draw.line(sprite, coat, (15, 33 + bob), (9, 49 + bob), 6)
                pygame.draw.line(sprite, coat, (43, 33 + bob), (49, 48 + bob), 6)
                pygame.draw.circle(sprite, (211, 181, 149), (10, 51 + bob), 4)
                pygame.draw.circle(sprite, (211, 181, 149), (49, 50 + bob), 4)
                pygame.draw.circle(sprite, (220, 190, 159), (29, 20 + bob), 12)
                pygame.draw.arc(sprite, (39, 43, 45), (17, 8 + bob, 24, 24), .05, 3.12, 6)
                pygame.draw.line(sprite, (73, 52, 43), (21, 17 + bob), (26, 16 + bob), 2)
                pygame.draw.line(sprite, (73, 52, 43), (32, 16 + bob), (37, 17 + bob), 2)
                pygame.draw.circle(sprite, (42, 48, 43), (24, 20 + bob), 2)
                pygame.draw.circle(sprite, (42, 48, 43), (34, 20 + bob), 2)
                pygame.draw.circle(sprite, (247, 237, 211), (24, 19 + bob), 1)
                pygame.draw.circle(sprite, (247, 237, 211), (34, 19 + bob), 1)
                pygame.draw.line(sprite, (175, 128, 102), (29, 21 + bob), (28, 24 + bob), 1)
                pygame.draw.arc(sprite, (117, 62, 57), (25, 23 + bob, 9, 6), 3.3, 6.0, 1)
                pygame.draw.line(sprite, (191, 184, 139), (32, 19 + bob), (40, 20 + bob), 3)
                pygame.draw.line(sprite, (205, 195, 146), (21, 34 + bob), (37, 48 + bob), 2)
                pygame.draw.rect(sprite, (125, 88, 52), (18, 51 + bob, 22, 5), border_radius=2)
                frames.append(sprite)
            self.person_sprites[name] = frames
        self.menu_vignette = None
    def build_terrain_map(self):
        rng = random.Random(92026)
        tile = self.tile_size
        self.terrain_cols = (WORLD[0] + tile - 1) // tile
        self.terrain_rows = (WORLD[1] + tile - 1) // tile
        terrain = []
        for ty in range(self.terrain_rows):
            row = []
            for tx in range(self.terrain_cols):
                wx = tx * tile + tile // 2
                zone = 0 if wx < 1080 else 1 if wx < 2140 else 2
                roll = rng.random()
                if zone == 0:
                    kind = "forest" if roll < .53 else "grass" if roll < .84 else "moss"
                elif zone == 1:
                    kind = "moss" if roll < .34 else "forest" if roll < .69 else "grass" if roll < .90 else "stone"
                else:
                    kind = "grass" if roll < .40 else "forest" if roll < .75 else "wetstone" if roll < .90 else "moss"
                row.append(kind)
            terrain.append(row)

        # A natural stream curves through the central valley; it no longer divides the map.
        for ty in range(self.terrain_rows):
            y = ty * tile + tile // 2
            centre = 1740 + int(math.sin(y * .0035) * 118) + int(math.sin(y * .009) * 28)
            for tx in range(self.terrain_cols):
                x = tx * tile + tile // 2
                if 1120 <= x <= 2140 and abs(x - centre) < 38:
                    terrain[ty][tx] = "water"

        route = [(500, 1150), (620, 540), (920, 1020), (1560, 1540),
                 (1850, 1130), (2580, 650), (2800, 1050), (3100, 1150)]
        for a, b in zip(route, route[1:]):
            steps = max(1, int(dist(a, b) / 22))
            for step in range(steps + 1):
                k = step / steps
                tx = int((a[0] + (b[0] - a[0]) * k) // tile)
                ty = int((a[1] + (b[1] - a[1]) * k) // tile)
                for oy in (-1, 0, 1):
                    for ox in (-1, 0, 1):
                        ix, iy = tx + ox, ty + oy
                        if 0 <= ix < self.terrain_cols and 0 <= iy < self.terrain_rows:
                            zone = 0 if ix * tile < 1080 else 1 if ix * tile < 2140 else 2
                            if abs(ox) + abs(oy) <= 1:
                                terrain[iy][ix] = "path" if zone != 1 else "moss" if terrain[iy][ix] != "water" else "path"
        # Dämmerhain gets its own winding brook and three gentle clearings.
        for ty in range(self.terrain_rows):
            y = ty * tile + tile // 2
            creek_x = 410 + math.sin(y * .0038) * 126 + math.sin(y * .0105) * 34
            for tx in range(self.terrain_cols):
                x = tx * tile + tile // 2
                if 150 <= x <= 1050 and abs(x - creek_x) < 25:
                    terrain[ty][tx] = "water"

        for landmark in self.landmarks:
            lx, ly = landmark["pos"]
            radius = 138 if landmark["kind"] != "glade" else 168
            for ty in range(max(0, int((ly - radius) // tile)),
                            min(self.terrain_rows, int((ly + radius) // tile) + 1)):
                for tx in range(max(0, int((lx - radius) // tile)),
                                min(self.terrain_cols, int((lx + radius) // tile) + 1)):
                    wx, wy = tx * tile + tile // 2, ty * tile + tile // 2
                    if dist((wx, wy), (lx, ly)) < radius and terrain[ty][tx] != "water":
                        terrain[ty][tx] = "wildflower" if rng.random() < .38 else "grass"

        # Fallen leaves collect below the oldest trees, deeper into the first region.
        for ty in range(self.terrain_rows):
            for tx in range(min(self.terrain_cols, 1080 // tile)):
                if terrain[ty][tx] == "forest" and rng.random() < .13:
                    terrain[ty][tx] = "leaf_litter"

        self.terrain_grid = terrain
        self.terrain_variants = [[rng.randrange(5) for _ in range(self.terrain_cols)]
                                 for _ in range(self.terrain_rows)]
    def make_world(self):
        rng = random.Random(4407)
        safe = [((500, 1150), 180), ((3100, 1150), 150)]
        safe.extend((b["pos"], 145) for b in self.beacons)
        safe.extend((n["pos"], 95) for n in self.npcs)
        safe.extend((landmark["pos"], 150) for landmark in self.landmarks)
        safe.extend((cave["pos"], 132) for cave in self.caves)
        safe.extend((cache["pos"], 108) for cache in self.secret_caches)

        route = [(500, 1150), (620, 540), (920, 1020), (1560, 1540),
                 (1850, 1130), (2580, 650), (2800, 1050), (3100, 1150)]

        def near_route(px, py, radius=112):
            for start, end in zip(route, route[1:]):
                vx, vy = end[0] - start[0], end[1] - start[1]
                length_sq = vx * vx + vy * vy
                t = 0.0 if length_sq == 0 else clamp(
                    ((px - start[0]) * vx + (py - start[1]) * vy) / length_sq, 0.0, 1.0)
                closest = (start[0] + vx * t, start[1] + vy * t)
                if dist((px, py), closest) < radius:
                    return True
            return False

        for _ in range(430):
            x = rng.randrange(65, WORLD[0] - 65)
            y = rng.randrange(65, WORLD[1] - 65)
            if any(dist((x, y), pos) < radius for pos, radius in safe):
                continue
            if near_route(x, y):
                continue
            size = rng.randrange(20, 58)
            zone = 0 if x < 1080 else 1 if x < 2140 else 2
            if zone == 0:
                kind = rng.choices(("tree", "bush", "rock", "crystal"),
                                   weights=(55, 25, 17, 3), k=1)[0]
            elif zone == 1:
                kind = rng.choices(("tree", "bush", "rock", "crystal", "ruin"),
                                   weights=(45, 20, 20, 7, 8), k=1)[0]
            else:
                kind = rng.choices(("tree", "bush", "rock", "crystal", "ruin"),
                                   weights=(52, 18, 20, 6, 4), k=1)[0]
            visual_rect = pygame.Rect(x - size, y - size, size * 2, size * 2)
            ground_y = int(y + size * 1.22)
            hitbox = None
            if kind == "tree":
                hitbox = pygame.Rect(x - 11, ground_y - 17, 22, 18)
            elif kind == "rock":
                hitbox = pygame.Rect(int(x - size * 0.28), ground_y - 12,
                                     max(14, int(size * 0.56)), 14)
            elif kind == "ruin":
                hitbox = pygame.Rect(x - 18, ground_y - 22, 36, 22)
            elif kind == "crystal":
                hitbox = pygame.Rect(x - 9, ground_y - 12, 18, 12)
            self.obstacles.append({
                "rect": visual_rect, "hitbox": hitbox,
                "kind": kind, "size": size, "variant": rng.randrange(4),
                "seed": rng.random()
            })
        self.obstacles.sort(key=lambda item: item["rect"].bottom)
        self.build_terrain_map()

        # Collectible natural materials are spread across all three forest regions.
        self.gather_nodes = []
        material_counts = {"wood": 14, "stone": 13, "herb": 16, "seed": 8, "echo": 4}
        echo_zones = (0, 1, 1, 2)
        echo_index = 0
        material_id = 0
        for kind, count in material_counts.items():
            for _ in range(count):
                placed = False
                for _attempt in range(260):
                    zone = echo_zones[echo_index] if kind == "echo" else rng.randrange(3)
                    left = (0, 1080, 2140)[zone] + 90
                    right = (1080, 2140, 3110)[zone]
                    x = rng.randrange(left, right)
                    y = rng.randrange(100, WORLD[1] - 100)
                    if any(dist((x, y), pos) < radius for pos, radius in safe):
                        continue
                    if any(dist((x, y), item["rect"].center) < item["size"] + 36
                           for item in self.obstacles):
                        continue
                    self.gather_nodes.append({
                        "id": material_id, "type": kind, "pos": (x, y),
                        "zone": zone, "variant": rng.randrange(3)
                    })
                    material_id += 1
                    placed = True
                    if kind == "echo":
                        echo_index += 1
                    break
                if not placed:
                    continue

        self.fireflies = []
        for _ in range(90):
            self.fireflies.append([rng.randrange(WORLD[0]), rng.randrange(WORLD[1]),
                                   rng.random() * math.tau, rng.uniform(.25, .65)])
        self.leaves = []
        for _ in range(46):
            self.leaves.append([rng.randrange(60, 1040), rng.randrange(WORLD[1]),
                                rng.random() * math.tau, rng.uniform(10.0, 24.0),
                                rng.uniform(2.0, 4.5)])
        # Distinct ground dressing across all three regions, seeded for repeatable layouts.
        self.ground_marks = []
        mark_rng = random.Random(4408)
        mark_profiles = (
            (120, ("flower", "fern", "mushroom", "leaf")),
            (120, ("moss", "lichen", "fern", "fungus")),
            (120, ("reed", "pebble", "waterflower", "grass"))
        )
        zone_bounds = ((55, 1050), (1110, 2110), (2170, 3145))
        for zone, (count, kinds) in enumerate(mark_profiles):
            left, right = zone_bounds[zone]
            for _ in range(count):
                self.ground_marks.append({
                    "pos": (mark_rng.randrange(left, right),
                            mark_rng.randrange(55, WORLD[1] - 55)),
                    "kind": mark_rng.choice(kinds),
                    "zone": zone,
                    "variant": mark_rng.randrange(4),
                    "phase": mark_rng.random() * math.tau
                })

        animal_rng = random.Random(4505)
        animal_profiles = (
            ("deer", "fox", "rabbit", "bird", "rabbit", "deer"),
            ("fox", "rabbit", "bird", "deer", "moth", "rabbit"),
            ("deer", "bird", "fox", "rabbit", "bird", "deer")
        )
        self.animals = []
        animal_id = 0
        for zone, species_list in enumerate(animal_profiles):
            left, right = zone_bounds[zone]
            for species in species_list:
                for _attempt in range(180):
                    x = animal_rng.randrange(left + 70, right - 70)
                    y = animal_rng.randrange(90, WORLD[1] - 90)
                    if any(dist((x, y), pos) < radius for pos, radius in safe):
                        continue
                    if any(dist((x, y), item["rect"].center) < item["size"] + 48
                           for item in self.obstacles):
                        continue
                    self.animals.append({
                        "id": animal_id, "species": species,
                        "x": float(x), "y": float(y),
                        "home_left": left + 55, "home_right": right - 55,
                        "angle": animal_rng.random() * math.tau,
                        "phase": animal_rng.random() * math.tau,
                        "timer": animal_rng.uniform(.2, 2.0),
                        "target": (float(x), float(y)),
                        "mode": "roam"
                    })
                    animal_id += 1
                    break

    def notice(self, message, duration=3.0):
        self.banner = message
        self.banner_t = duration

    def save_settings(self):
        data = {
            "music_volume": self.audio.music_volume,
            "sfx_volume": self.audio.sfx_volume,
            "muted": self.audio.muted,
            "tutorial": self.tutorial,
            "show_fps": self.show_fps,
            "fullscreen": self.fullscreen
        }
        try:
            temporary = SETTINGS.with_suffix(".tmp")
            temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
            temporary.replace(SETTINGS)
        except OSError:
            pass
    def load_settings(self):
        try:
            data = json.loads(SETTINGS.read_text(encoding="utf-8"))
            legacy = data.get("volume", 0.48)
            self.audio.set_music_volume(clamp(float(data.get("music_volume", legacy)), 0, 1))
            self.audio.set_sfx_volume(clamp(float(data.get("sfx_volume", legacy)), 0, 1))
            self.audio.muted = bool(data.get("muted", False))
            self.tutorial = bool(data.get("tutorial", True))
            self.show_fps = bool(data.get("show_fps", False))
            self.audio.apply_volumes()
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            pass
    def save(self, quiet=False):
        data = {
            "version": 10,
            "player": {"x": self.player["x"], "y": self.player["y"]},
            "shrines": sorted(self.activated),
            "gathered": sorted(self.collected),
            "echoes": sorted(self.echoes),
            "landmarks": sorted(self.discovered_landmarks),
            "caves_discovered": sorted(self.discovered_caves),
            "caves_solved": sorted(self.solved_caves),
            "cave_rewards": sorted(self.cave_rewards_claimed),
            "secrets_found": sorted(self.found_secrets),
            "resources": self.resources,
            "play_time": self.play_time,
            "tutorial_done": self.tutorial_done,
            "quest_state": self.quest_state,
            "quest_marks": sorted(self.quest_marks),
            "world_clock": self.world_clock,
            "weather": self.weather,
            "world_events_found": self.world_events_found,
            "focus": self.focus
        }
        try:
            temporary = SAVE.with_suffix(".tmp")
            temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
            temporary.replace(SAVE)
            if not quiet:
                self.notice("DEIN FORTSCHRITT WURDE GESICHERT.")
                self.audio.play("on")
        except OSError:
            if not quiet:
                self.notice("SPEICHERN FEHLGESCHLAGEN.")
    def load(self, quiet=False):
        if not SAVE.exists():
            return
        try:
            data = json.loads(SAVE.read_text(encoding="utf-8"))
            # Saves before v5 belong to the previous game concept.
            save_version = int(data.get("version", 0))
            if save_version < 5:
                if not quiet:
                    self.notice("Der alte Spielstand gehört zum vorherigen Spielkonzept.", 5.0)
                return
            player = data.get("player", {})
            self.player["x"] = clamp(float(player.get("x", 500)), 25, WORLD[0] - 25)
            self.player["y"] = clamp(float(player.get("y", 1150)), 25, WORLD[1] - 25)
            echo_ids = {node["id"] for node in self.gather_nodes if node["type"] == "echo"}
            self.collected = {int(i) for i in data.get("gathered", [])
                              if str(i).isdigit() and 0 <= int(i) < len(self.gather_nodes)}
            if save_version >= 7:
                self.activated = {int(i) for i in data.get("shrines", [])
                                  if str(i).isdigit() and 0 <= int(i) < len(self.beacons)}
                self.echoes = self.collected.intersection(echo_ids)
            else:
                # The older shrine material loop is replaced by local memory trials.
                # Keep the player's position and supplies, but restart shrine/echo progress.
                self.activated = set()
                self.collected.difference_update(echo_ids)
                self.echoes = set()
                if not quiet:
                    self.notice("Neue Resonanzprüfungen: Deine Vorräte bleiben, die Schreine beginnen neu.", 5.0)
            self.discovered_landmarks = set()
            if save_version >= 8:
                self.discovered_landmarks = {
                    int(i) for i in data.get("landmarks", [])
                    if str(i).isdigit() and 0 <= int(i) < len(self.landmarks)
                }
            self.discovered_caves = set()
            self.solved_caves = set()
            self.cave_rewards_claimed = set()
            self.found_secrets = set()
            if save_version >= 9:
                self.discovered_caves = {
                    int(i) for i in data.get("caves_discovered", [])
                    if str(i).isdigit() and 0 <= int(i) < len(self.caves)
                }
                self.solved_caves = {
                    int(i) for i in data.get("caves_solved", [])
                    if str(i).isdigit() and 0 <= int(i) < len(self.caves)
                }
                self.cave_rewards_claimed = {
                    int(i) for i in data.get("cave_rewards", [])
                    if str(i).isdigit() and 0 <= int(i) < len(self.caves)
                }
                self.found_secrets = {
                    int(i) for i in data.get("secrets_found", [])
                    if str(i).isdigit() and 0 <= int(i) < len(self.secret_caches)
                }
            self.cave_progress = {}
            self.current_cave = None
            loaded = data.get("resources", {})
            self.resources = {
                key: max(0, min(99, int(loaded.get(key, 0))))
                for key in ("wood", "stone", "herb", "seed")
            }
            self.play_time = max(0.0, float(data.get("play_time", 0)))
            self.tutorial_done = bool(data.get("tutorial_done", False))
            self.quest_state = {"mira": 0, "elian": 0, "warden": 0}
            if save_version >= 10:
                loaded_quests = data.get("quest_state", {})
                self.quest_state = {key: max(0, min(2, int(loaded_quests.get(key, 0))))
                                    for key in self.quest_state}
                self.quest_marks = {int(i) for i in data.get("quest_marks", [])
                                    if str(i).isdigit() and 0 <= int(i) < 3}
                self.world_clock = float(data.get("world_clock", 8.0)) % 24.0
                self.weather = data.get("weather", "clear")
                if self.weather not in ("clear", "rain", "fog", "storm"):
                    self.weather = "clear"
                self.world_events_found = max(0, int(data.get("world_events_found", 0)))
                self.focus = clamp(float(data.get("focus", 100.0)), 0.0, 100.0)
            else:
                self.quest_marks = set(self.activated)
                for quest_key, zone_id in (("mira", 0), ("elian", 1), ("warden", 2)):
                    self.quest_state[quest_key] = 2 if zone_id in self.quest_marks else 0
                self.world_clock = 8.0
                self.weather = "clear"
                self.world_events_found = 0
                self.focus = 100.0
            self.world_event = None
            self.world_event_timer = random.uniform(55.0, 80.0)
            if not quiet:
                self.notice("EXPEDITION GELADEN.")
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            if not quiet:
                self.notice("Spielstand konnte nicht gelesen werden.")
    def nearest(self):
        player_pos = (self.player["x"], self.player["y"])
        candidates = []
        candidates.extend((dist(player_pos, shrine["pos"]), "shrine", shrine)
                          for shrine in self.beacons if shrine["id"] not in self.activated)
        candidates.extend((dist(player_pos, node["pos"]), "resource", node)
                          for node in self.gather_nodes if node["id"] not in self.collected)
        candidates.extend((dist(player_pos, npc["pos"]), "npc", npc) for npc in self.npcs)
        if self.world_event and self.scan_t > 0:
            candidates.append((dist(player_pos, self.world_event["pos"]), "event", self.world_event))
        candidates.extend((dist(player_pos, landmark["pos"]), "landmark", landmark)
                          for landmark in self.landmarks
                          if landmark["id"] not in self.discovered_landmarks)
        candidates.extend((dist(player_pos, cave["pos"]), "cave", cave)
                          for cave in self.caves
                          if cave["id"] not in self.cave_rewards_claimed)
        candidates.extend((dist(player_pos, cache["pos"]), "secret", cache)
                          for cache in self.secret_caches
                          if self.scan_t > 0 and cache["id"] not in self.found_secrets)
        if len(self.activated) == len(self.beacons):
            candidates.append((dist(player_pos, (3100, 1150)), "heart",
                               {"name": "HERZBAUM", "pos": (3100, 1150)}))
        return min(candidates, key=lambda item: item[0]) if candidates else None

    def enter_cave(self, cave):
        self.current_cave = cave["id"]
        self.discovered_caves.add(cave["id"])
        self.cave_player = {"x": 145.0, "y": 555.0}
        self.state = "cave"
        self.keys.clear()
        self.audio.play("complete")
        self.notice(cave["name"] + " · " + cave["lore"], 4.5)
        self.save(quiet=True)

    def exit_cave(self):
        if self.state != "cave":
            return
        cave = next((item for item in self.caves if item["id"] == self.current_cave), None)
        self.current_cave = None
        self.state = "playing"
        self.keys.clear()
        self.center_camera()
        self.notice("Zurück im Aetherwald.", 2.5)
        if cave:
            self.save(quiet=True)

    def move_cave(self, dt):
        dx = int(pygame.K_d in self.keys or pygame.K_RIGHT in self.keys)
        dx -= int(pygame.K_a in self.keys or pygame.K_LEFT in self.keys)
        dy = int(pygame.K_s in self.keys or pygame.K_DOWN in self.keys)
        dy -= int(pygame.K_w in self.keys or pygame.K_UP in self.keys)
        if not (dx or dy):
            return
        magnitude = math.hypot(dx, dy)
        speed = 305.0 if pygame.K_LSHIFT in self.keys or pygame.K_RSHIFT in self.keys else 235.0
        self.cave_player["x"] = clamp(
            self.cave_player["x"] + dx / magnitude * speed * dt, 78, 1200)
        self.cave_player["y"] = clamp(
            self.cave_player["y"] + dy / magnitude * speed * dt, 190, 620)

    def interact_cave(self):
        cave = next((item for item in self.caves if item["id"] == self.current_cave), None)
        if cave is None:
            self.exit_cave()
            return
        here = (self.cave_player["x"], self.cave_player["y"])
        if dist(here, (120, 555)) < 100:
            self.exit_cave()
            return
        if dist(here, (1135, 555)) < 104:
            if cave["id"] not in self.solved_caves:
                self.notice("Die Truhe ist versiegelt. Löse zuerst das Runenrätsel.", 3.0)
                return
            if cave["id"] not in self.cave_rewards_claimed:
                self.cave_rewards_claimed.add(cave["id"])
                self.resources["seed"] = min(99, self.resources["seed"] + 2)
                self.resources["herb"] = min(99, self.resources["herb"] + 1)
                self.audio.play("complete")
                self.notice("TRUHE GEÖFFNET  ·  +2 LICHT-SAMEN  ·  +1 WALDKRAUT", 4.0)
                self.save(quiet=True)
            else:
                self.notice("Die Truhe ist leer. Du hast ihre Gabe bereits geborgen.", 2.8)
            return
        nearby = [(dist(here, pos), rune) for rune, pos in self.cave_glyphs]
        distance, rune = min(nearby, key=lambda item: item[0])
        if distance > 86:
            self.notice("Hier ist nichts zum Untersuchen. Suche die leuchtenden Runen.", 2.5)
            return
        progress = self.cave_progress.get(cave["id"], 0)
        if cave["id"] in self.solved_caves:
            self.notice("Die Runen sind bereits in Harmonie.", 2.4)
            return
        expected = cave["sequence"][progress]
        rune_names = ("MOND", "WURZEL", "WELLE", "STERN")
        if rune == expected:
            progress += 1
            self.cave_progress[cave["id"]] = progress
            self.audio.play("on")
            self.notice(rune_names[rune] + " · RICHTIG  ·  " +
                        str(progress) + "/3 ZEICHEN", 2.4)
            if progress >= len(cave["sequence"]):
                self.solved_caves.add(cave["id"])
                self.cave_progress[cave["id"]] = len(cave["sequence"])
                self.audio.play("complete")
                self.notice("DIE RUNEN SIND ERWACHT · DIE TRUHE IST ENTRIEGELT", 4.0)
                self.save(quiet=True)
        else:
            self.cave_progress[cave["id"]] = 0
            self.audio.play("beep_02")
            self.notice("FALSCHE RESONANZ · DIE REIHENFOLGE BEGINNT VON VORN", 3.0)

    def open_secret(self, cache):
        if cache["id"] in self.found_secrets:
            return
        self.found_secrets.add(cache["id"])
        self.resources["seed"] = min(99, self.resources["seed"] + 1)
        self.resources["herb"] = min(99, self.resources["herb"] + 1)
        self.audio.play("complete")
        self.notice(cache["name"] + " · +1 LICHT-SAMEN · +1 WALDKRAUT · " + cache["lore"], 4.8)
        self.save(quiet=True)

    def clock_label(self):
        hour = int(self.world_clock) % 24
        minute = int((self.world_clock - hour) * 60)
        return f"{hour:02d}:{minute:02d}"

    def update_world_clock(self, dt):
        # A complete in-game day lasts six real minutes.
        self.world_clock = (self.world_clock + dt * 24.0 / 360.0) % 24.0
        self.weather_timer -= dt
        self.lightning = max(0.0, self.lightning - dt * 2.8)
        if self.weather_timer <= 0.0:
            previous = self.weather
            choices = ("clear", "rain", "fog", "storm")
            weights = (0.38, 0.25, 0.23, 0.14)
            self.weather = random.choices(choices, weights=weights, k=1)[0]
            if self.weather == previous:
                self.weather = random.choice([item for item in choices if item != previous])
            self.weather_timer = random.uniform(58.0, 105.0)
            labels = {"clear": "KLARE LUFT", "rain": "REGEN ZIEHT AUF",
                      "fog": "DICHTER NEBEL", "storm": "GEWITTER"}
            self.notice("WETTERWECHSEL  ·  " + labels[self.weather], 3.2)
        if self.weather == "storm" and random.random() < dt * 0.11:
            self.lightning = 0.85

    def update_npc_routines(self, dt):
        period = 0 if self.world_clock < 10.0 else 1 if self.world_clock < 16.0 else 2
        for npc in self.npcs:
            route = npc.get("route", ())
            if not route:
                continue
            target = npc.get("home_pos", npc["pos"]) if (
                self.weather == "storm" or self.world_clock >= 21.0 or self.world_clock < 5.0
            ) else route[period]
            x, y = npc["pos"]
            dx, dy = target[0] - x, target[1] - y
            length = math.hypot(dx, dy)
            step = 44.0 * dt
            if length > step and length > 0.1:
                x += dx / length * step
                y += dy / length * step
            else:
                x, y = target
            npc["pos"] = (x, y)

    def update_world_event(self, dt):
        if self.world_event:
            self.world_event["time_left"] -= dt
            if self.world_event["time_left"] <= 0:
                self.world_event = None
                self.world_event_timer = random.uniform(45.0, 75.0)
                self.notice("Das Waldzeichen ist wieder verblasst.", 2.6)
            return
        self.world_event_timer -= dt
        if self.world_event_timer > 0:
            return
        zone = 0 if self.player["x"] < 1080 else 1 if self.player["x"] < 2140 else 2
        pos = random.choice(self.world_event_points[zone])
        names = {"clear": "WANDERLICHT", "rain": "MONDTAUTROPFEN",
                 "fog": "NEBELBLÜTE", "storm": "STURMSPLITTER"}
        is_night = self.world_clock >= 20.0 or self.world_clock < 5.0
        event_name = "NACHTFLÜSTERN" if is_night else names[self.weather]
        self.world_event = {
            "name": event_name, "pos": pos, "zone": zone,
            "time_left": 48.0, "pulse": random.random() * math.tau
        }
        self.notice("WALDEREIGNIS  ·  Ein Aethersignal flackert. Nutze Q, um es zu finden.", 4.0)

    def talk_to_npc(self, npc):
        key = npc.get("quest_id", "")
        state = self.quest_state.get(key, 0)
        lines = []
        if state == 0:
            self.quest_state[key] = 1
            self.save(quiet=True)
            if key == "mira":
                lines = ["Der Wald verliert seine Schutzpfade. Ich brauche zwei Stücke Holz und drei Kräuter.",
                         "Bring sie zurück zu mir. Erst dann kann die Wurzelquelle wieder sicher erwachen."]
            elif key == "elian":
                lines = ["Die Moosruinen verschieben sich im Nebel. Ich brauche drei Steine und zwei Licht-Samen.",
                         "Damit baue ich einen Kompass, der die Resonanz im Ruinengebiet bündelt."]
            else:
                lines = ["Die letzte Prüfung ist gefährlicher als die anderen. Finde zwei Echosplitter und löse mindestens eine Höhle.",
                         "Kehre erst zurück, wenn du die Zeichen des alten Waldes verstanden hast."]
        elif state == 1:
            ready = False
            if key == "mira":
                requirements = {"wood": 2, "herb": 3}
                ready = all(self.resources[item] >= amount for item, amount in requirements.items())
                if ready:
                    for item, amount in requirements.items():
                        self.resources[item] -= amount
                    self.resources["seed"] = min(99, self.resources["seed"] + 2)
                    self.quest_marks.add(0)
                    lines = ["Du hast alles gebracht. Ich habe den Pfad wieder befestigt.",
                             "Die Wurzelquelle ist jetzt erreichbar. Nimm diese Licht-Samen – du wirst sie brauchen."]
            elif key == "elian":
                requirements = {"stone": 3, "seed": 2}
                ready = all(self.resources[item] >= amount for item, amount in requirements.items())
                if ready:
                    for item, amount in requirements.items():
                        self.resources[item] -= amount
                    self.resources["herb"] = min(99, self.resources["herb"] + 2)
                    self.quest_marks.add(1)
                    lines = ["Der Kompass ist fertig. Die Moosruinen reagieren jetzt auf deine Schritte.",
                             "Pass auf die Wetterzeichen auf. Bei Nebel sind manche Spuren leichter zu sehen."]
            else:
                ready = len(self.echoes) >= 2 and len(self.solved_caves) >= 1
                if ready:
                    self.quest_marks.add(2)
                    lines = ["Du hast genug Erinnerungen gesammelt und eine Höhle gemeistert.",
                             "Der Nebelsee ist bereit für seine letzte Resonanzprüfung."]
            if not ready:
                if key == "mira":
                    lines = [f"Mir fehlen noch {max(0, 2-self.resources['wood'])} Holz und {max(0, 3-self.resources['herb'])} Kräuter.",
                             "Durchsuche Lichtungen und die Wege am Wasser. Mit Q findest du auch verborgene Waldzeichen."]
                elif key == "elian":
                    lines = [f"Ich brauche noch {max(0, 3-self.resources['stone'])} Steine und {max(0, 2-self.resources['seed'])} Licht-Samen.",
                             "Schau auch in den Höhlen nach. Dort liegen Hinweise, die auf keiner Karte stehen."]
                else:
                    lines = [f"Derzeit hast du {len(self.echoes)}/2 Echosplitter und {len(self.solved_caves)}/1 gelöste Höhle.",
                             "Die Resonanzprüfungen sind nicht nur ein Gedächtnisspiel – bereite dich gut vor."]
            if ready:
                self.quest_state[key] = 2
                self.audio.play("complete")
                self.save(quiet=True)
        else:
            if key == "mira":
                lines = ["Die Wege halten wieder. Doch das Wetter verändert den Wald ständig.",
                         "Sieh nach oben: Der Tageslauf und die Zeichen am Himmel verraten, was als Nächstes kommt."]
            elif key == "elian":
                lines = ["Der Kompass schlägt stärker aus. Suche nach flackernden Signalen und nutze den Echosucher.",
                         "Ein Waldereignis bleibt nur kurze Zeit sichtbar – beeil dich."]
            else:
                lines = ["Drei Regionen, drei Prüfungen. Die Welt verändert sich mit jedem Wetterwechsel.",
                         "Achte auf deine Ausdauer und deinen Fokus. Nicht jede Spur bleibt für immer."]
        self.begin_dialogue(npc, lines)

    def begin_dialogue(self, npc, lines):
        self.dialogue = npc
        self.dialogue_lines = list(lines)
        self.dialogue_index = 0
        self.dialogue_chars = 0.0
        self.state = "dialogue"
        self.keys.clear()
        self.audio.play("beep_02")

    def update_dialogue(self, dt):
        if self.state != "dialogue" or not self.dialogue_lines:
            return
        current = self.dialogue_lines[self.dialogue_index]
        self.dialogue_chars = min(float(len(current)), self.dialogue_chars + 38.0 * dt)

    def advance_dialogue(self):
        if not self.dialogue_lines:
            self.state = "playing"
            self.dialogue = None
            return
        current = self.dialogue_lines[self.dialogue_index]
        if self.dialogue_chars < len(current):
            self.dialogue_chars = float(len(current))
            return
        if self.dialogue_index + 1 < len(self.dialogue_lines):
            self.dialogue_index += 1
            self.dialogue_chars = 0.0
            self.audio.play("button1")
            return
        self.dialogue = None
        self.dialogue_lines = []
        self.state = "playing"
        self.keys.clear()

    def update_animals(self, dt):
        player_pos = (self.player["x"], self.player["y"])
        for animal in self.animals:
            pos = (animal["x"], animal["y"])
            distance = dist(player_pos, pos)
            species = animal["species"]
            fear_radius = {"deer": 235, "fox": 185, "rabbit": 155,
                           "bird": 145, "moth": 120}.get(species, 170)
            if self.weather == "storm":
                fear_radius *= 1.35
            elif self.weather == "fog":
                fear_radius *= 0.88
            animal["phase"] += dt * (5.0 if animal["mode"] == "flee" else 2.0)
            animal["timer"] -= dt

            if distance < fear_radius:
                if animal["mode"] != "flee" or animal["timer"] <= 0:
                    angle = math.atan2(animal["y"] - self.player["y"],
                                       animal["x"] - self.player["x"])
                    animal["target"] = (
                        clamp(animal["x"] + math.cos(angle) * 260,
                              animal["home_left"], animal["home_right"]),
                        clamp(animal["y"] + math.sin(angle) * 260, 55, WORLD[1] - 55)
                    )
                    animal["timer"] = .65
                animal["mode"] = "flee"
                speed = 175.0 if species in ("deer", "fox") else 145.0
            else:
                if animal["mode"] == "flee":
                    animal["mode"] = "roam"
                    animal["timer"] = 0.0

                # Wildlife does more than wander: creatures forage and rest between walks.
                if animal["mode"] in ("rest", "forage"):
                    if animal["timer"] <= 0:
                        animal["mode"] = "roam"
                        animal["timer"] = 0.0
                    else:
                        speed = 0.0
                if animal["mode"] == "roam":
                    arrived = dist(pos, animal["target"]) < 18
                    if animal["timer"] <= 0 or arrived:
                        roll = random.random()
                        night = self.world_clock >= 20.0 or self.world_clock < 5.0
                        forage_chance = 0.16 if night else 0.29
                        rest_chance = 0.28 if self.weather == "storm" else 0.15
                        if roll < forage_chance:
                            animal["mode"] = "forage"
                            animal["timer"] = random.uniform(2.0, 4.5)
                            animal["target"] = pos
                        elif roll < forage_chance + rest_chance:
                            animal["mode"] = "rest"
                            animal["timer"] = random.uniform(1.8, 4.0)
                            animal["target"] = pos
                        else:
                            animal["target"] = (
                                random.uniform(animal["home_left"], animal["home_right"]),
                                random.uniform(65, WORLD[1] - 65)
                            )
                            animal["timer"] = random.uniform(1.5, 4.2)
                if animal["mode"] == "forage":
                    speed = 0.0
                elif animal["mode"] == "rest":
                    speed = 0.0
                else:
                    speed = {"deer": 48.0, "fox": 58.0, "rabbit": 42.0,
                             "bird": 72.0, "moth": 25.0}.get(species, 40.0)
                    if self.weather in ("rain", "storm"):
                        speed *= 0.72
                    if self.world_clock >= 20.0 or self.world_clock < 5.0:
                        speed *= 1.35 if species == "moth" else 0.68 if species == "bird" else 0.9

            tx, ty = animal["target"]
            vx, vy = tx - animal["x"], ty - animal["y"]
            length = math.hypot(vx, vy)
            if length > 2 and speed > 0:
                animal["angle"] = math.atan2(vy, vx)
                step = min(length, speed * dt)
                animal["x"] += vx / length * step
                animal["y"] += vy / length * step

    def burst(self, position, colour, count=36, power=1.0):
        for _ in range(count):
            self.particles.append(Particle(position[0], position[1], colour, power))

    def start_trial(self, shrine):
        required = int(shrine.get("echo_need", 1))
        found = sum(1 for node in self.gather_nodes
                    if node["type"] == "echo" and node.get("zone") == shrine["zone"]
                    and node["id"] in self.echoes)
        if shrine["id"] not in self.quest_marks:
            guide = ("MIRA", "ELIAN", "WALDHÜTER")[shrine["id"]]
            self.notice(f"ZUERST DEN AUFTRAG VON {guide} ABSCHLIESSEN.", 3.8)
            return
        if found < required:
            missing = required - found
            self.notice(f"{ZONES[shrine['zone']]['name']}: Noch {missing} Echo(s) suchen.", 3.8)
            return
        self.trial_shrine = shrine
        self.trial_phase = "show"
        self.trial_timer = 0.0
        self.trial_index = 0
        self.trial_input = []
        self.trial_widgets = {}
        self.state = "trial"
        self.keys.clear()
        self.audio.play("complete")

    def answer_trial(self, rune):
        if self.state != "trial" or self.trial_phase != "input":
            return
        sequence = self.trial_shrine["trial"]
        expected = sequence[len(self.trial_input)]
        if rune != expected:
            self.trial_phase = "fail"
            self.trial_timer = 0.0
            self.trial_input = []
            self.audio.play("beep_02")
            return
        self.trial_input.append(rune)
        self.audio.play("on")
        if len(self.trial_input) >= len(sequence):
            shrine = self.trial_shrine
            self.activated.add(shrine["id"])
            self.trial_phase = "success"
            self.state = "playing"
            self.trial_shrine = None
            self.notice(shrine["name"].upper() + " ERWACHT  ·  " +
                             str(len(self.activated)) + "/3 RESONANZEN", 4.0)
            self.audio.play("complete")
            self.burst(shrine["pos"], (169, 205, 132), 42, 0.8)
            self.save(quiet=True)

    def update_trial(self, dt):
        if self.state != "trial":
            return
        self.trial_timer += dt
        if self.trial_phase == "show":
            if self.trial_timer >= len(self.trial_shrine["trial"]) * 0.82 + 0.25:
                self.trial_phase = "input"
                self.trial_timer = 0.0
                self.trial_index = 0
                self.trial_input = []
        elif self.trial_phase == "fail" and self.trial_timer >= 1.15:
            self.trial_phase = "show"
            self.trial_timer = 0.0
            self.trial_index = 0
            self.trial_input = []

    def click_trial(self, position):
        for rune, rect in self.trial_widgets.items():
            if rect.collidepoint(position):
                self.answer_trial(rune)
                return

    def interact(self):
        target = self.nearest()
        if not target or target[0] > 108:
            self.notice("Hier gibt es gerade nichts zu tun.")
            return
        _, kind, obj = target
        if kind == "resource":
            self.collected.add(obj["id"])
            if obj["type"] == "echo":
                self.echoes.add(obj["id"])
                self.audio.play("complete")
                self.notice(f"ECHO GEBORGEN  ·  {len(self.echoes)}/4 ERINNERUNGEN", 3.8)
                self.burst(obj["pos"], (119, 195, 226), 22, 0.58)
            else:
                labels = {
                    "wood": "HOLZ",
                    "stone": "STEIN",
                    "herb": "KRÄUTER",
                    "seed": "LICHT-SAMEN"
                }
                label = labels[obj["type"]]
                self.resources[obj["type"]] += 1
                self.audio.play("on")
                self.notice(f"+1 {label}  ·  GESAMT {self.resources[obj['type']]}")
                self.burst(obj["pos"], (126, 158, 91), 9, 0.38)
            self.save(quiet=True)
        elif kind == "landmark":
            self.discovered_landmarks.add(obj["id"])
            self.resources["seed"] = min(99, self.resources["seed"] + 1)
            self.audio.play("complete")
            self.notice(obj["name"] + " ENTDECKT  ·  " + obj["lore"], 4.8)
            self.burst(obj["pos"], (191, 207, 135), 30, 0.55)
            self.save(quiet=True)
        elif kind == "cave":
            self.enter_cave(obj)
        elif kind == "secret":
            self.open_secret(obj)
        elif kind == "shrine":
            self.start_trial(obj)
        elif kind == "npc":
            self.talk_to_npc(obj)
        elif kind == "event":
            self.resources["seed"] = min(99, self.resources["seed"] + 1)
            self.resources["herb"] = min(99, self.resources["herb"] + 1)
            self.focus = min(100.0, self.focus + 35.0)
            self.world_events_found += 1
            self.burst(obj["pos"], (204, 218, 145), 30, 0.65)
            self.world_event = None
            self.world_event_timer = random.uniform(62.0, 92.0)
            self.audio.play("complete")
            self.notice("WALDEREIGNIS GEBORGEN  ·  +1 LICHT-SAMEN · +1 KRAUT · FOKUS AUFGELADEN", 4.0)
            self.save(quiet=True)
        elif kind == "heart":
            if len(self.activated) == 3:
                self.state = "victory"
                self.audio.play("mission_clear_se")
                self.save(quiet=True)
            else:
                missing = max(0, 4 - len(self.echoes))
                self.notice(f"Das Waldherz braucht noch {missing} Echosplitter.", 3.2)
    def scan(self):
        if self.state != "playing":
            return
        if self.scan_cd > 0:
            self.notice(f"Der Echosucher lädt noch {self.scan_cd:.0f} Sekunden.", 2.0)
            return
        if self.focus < 22.0:
            self.notice("ZU WENIG FOKUS  ·  Warte auf Regeneration oder finde ein Waldereignis.", 3.0)
            return
        self.focus -= 22.0
        self.scan_t = 6.0
        self.scan_cd = 8.0
        self.audio.play("complete")
        self.notice("ECHOSUCHER AKTIV  ·  ECHOS UND VERBORGENE TRUHEN LEUCHTEN AUF", 3.6)
        for node in self.gather_nodes:
            if node["type"] == "echo" and node["id"] not in self.collected:
                self.burst(node["pos"], (119, 195, 226), 7, 0.28)
        for cache in self.secret_caches:
            if cache["id"] not in self.found_secrets:
                self.burst(cache["pos"], (215, 187, 116), 8, 0.26)
    def move(self, dt):
        dx = int(pygame.K_d in self.keys or pygame.K_RIGHT in self.keys)
        dx -= int(pygame.K_a in self.keys or pygame.K_LEFT in self.keys)
        dy = int(pygame.K_s in self.keys or pygame.K_DOWN in self.keys)
        dy -= int(pygame.K_w in self.keys or pygame.K_UP in self.keys)
        player = self.player
        has_input = bool(dx or dy)
        if has_input:
            magnitude = math.hypot(dx, dy)
            dx, dy = dx / magnitude, dy / magnitude
        sprint = has_input and (
            pygame.K_LSHIFT in self.keys or pygame.K_RSHIFT in self.keys
        ) and player["stamina"] > 2
        weather_speed = {"clear": 1.0, "rain": 0.94, "fog": 0.92, "storm": 0.84}.get(self.weather, 1.0)
        speed = player["speed"] * (1.55 if sprint else 1.0) * weather_speed
        target_vx = dx * speed if has_input else 0.0
        target_vy = dy * speed if has_input else 0.0

        # A little acceleration and drag make starts, stops and direction changes feel natural.
        response = 1.0 - math.exp(-(8.5 if has_input else 10.5) * dt)
        player["vx"] = player.get("vx", 0.0) + (target_vx - player.get("vx", 0.0)) * response
        player["vy"] = player.get("vy", 0.0) + (target_vy - player.get("vy", 0.0)) * response
        velocity = math.hypot(player["vx"], player["vy"])
        if velocity < 2.5 and not has_input:
            player["vx"] = player["vy"] = 0.0
            player["walk"] = 0.0
            player["stamina"] = min(100, player["stamina"] + 22 * dt)
            self.footstep_t = max(0.0, self.footstep_t - dt)
            return

        if sprint and velocity > 18:
            player["stamina"] = max(0, player["stamina"] - 29 * dt)
        else:
            recovery = 17.0 if self.weather != "storm" else 10.0
            player["stamina"] = min(100, player["stamina"] + recovery * dt)

        old_x, old_y = player["x"], player["y"]
        next_x = clamp(old_x + player["vx"] * dt, 24, WORLD[0] - 24)
        next_y = clamp(old_y + player["vy"] * dt, 24, WORLD[1] - 24)

        def collides(x, y):
            body = pygame.Rect(int(x - 11), int(y - 10), 22, 20)
            return any(item.get("hitbox") is not None and
                       item["hitbox"].colliderect(body) for item in self.obstacles)

        if not collides(next_x, next_y):
            player["x"], player["y"] = next_x, next_y
        else:
            if not collides(next_x, old_y):
                player["x"] = next_x
            else:
                player["vx"] = 0.0
            if not collides(old_x, next_y):
                player["y"] = next_y
            else:
                player["vy"] = 0.0

        moved_x, moved_y = player["x"] - old_x, player["y"] - old_y
        moved = math.hypot(moved_x, moved_y)
        actual_speed = moved / max(dt, 0.0001)
        if moved > 0.05:
            player["face"] = (moved_x / moved, moved_y / moved)
            player["walk"] += dt * (13 if sprint else 8.5) * clamp(actual_speed / max(speed, 1), .2, 1.0)
            self.distance += moved

        self.footstep_t -= dt
        if actual_speed > 42 and self.footstep_t <= 0:
            self.audio.play(random.choice(("footstep00", "footstep02",
                                           "footstep06", "footstep09")))
            zone = 0 if player["x"] < 1080 else 1 if player["x"] < 2140 else 2
            dust = ((92, 151, 94), (91, 150, 178), (177, 115, 82))[zone]
            self.burst((player["x"] - player["face"][0] * 12,
                        player["y"] + 17), dust, 3, 0.28)
            self.footstep_t = 0.30 if sprint else 0.44

    def update(self, dt):
        self.elapsed += dt
        self.timer += dt
        self.banner_t = max(0, self.banner_t - dt)
        self.scan_t = max(0.0, self.scan_t - dt)
        self.scan_cd = max(0.0, self.scan_cd - dt)

        if self.state == "intro" and self.timer > 13.0:
            self.audio.end_intro_theme()
            self.state = "menu"
            self.timer = 0.0
        elif self.state == "loading":
            self.loading_t += dt
            if self.loading_t >= 1.65:
                self.finish_loading()
        if self.state == "trial":
            self.update_trial(dt)
            return
        if self.state == "dialogue":
            self.update_dialogue(dt)
            return
        if self.state == "cave":
            self.move_cave(dt)
            return
        if self.state != "playing":
            return

        self.play_time += dt
        self.autosave_timer += dt
        self.update_world_clock(dt)
        self.update_world_event(dt)
        self.update_npc_routines(dt)
        self.focus = min(100.0, self.focus + (4.8 if self.weather == "clear" else 3.1 if self.weather == "fog" else 2.4 if self.weather == "rain" else 1.2) * dt)
        self.move(dt)
        self.update_animals(dt)
        target_x = clamp(self.player["x"] - self.screen.get_width() / 2,
                         0, max(0, WORLD[0] - self.screen.get_width()))
        target_y = clamp(self.player["y"] - self.screen.get_height() / 2,
                         0, max(0, WORLD[1] - self.screen.get_height()))
        camera_smooth = min(1.0, dt * 7.8)
        look_x = clamp(self.player.get("vx", 0.0) * .24, -82, 82)
        look_y = clamp(self.player.get("vy", 0.0) * .18, -58, 58)
        target_x = clamp(target_x + look_x, 0, max(0, WORLD[0] - self.screen.get_width()))
        target_y = clamp(target_y + look_y, 0, max(0, WORLD[1] - self.screen.get_height()))
        self.camera[0] += (target_x - self.camera[0]) * camera_smooth
        self.camera[1] += (target_y - self.camera[1]) * camera_smooth

        for particle in self.particles:
            particle.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        for mote in self.fireflies:
            mote[2] += dt * mote[3]
            mote[0] += math.cos(mote[2]) * 8 * dt
            mote[1] += math.sin(mote[2] * 0.8) * 6 * dt
        wind = math.sin(self.elapsed * .42) * 8.0 + 5.0
        for leaf in self.leaves:
            leaf[2] += dt * (1.2 + leaf[3] * .025)
            leaf[0] += (wind + math.sin(leaf[2] * 1.7) * 12.0) * dt
            leaf[1] += leaf[3] * dt
            if leaf[1] > WORLD[1] + 20:
                leaf[1] = -20
                leaf[0] = random.randrange(60, 1040)
            if leaf[0] < 50:
                leaf[0] = 1050
            elif leaf[0] > 1060:
                leaf[0] = 55

        if self.autosave_timer >= 40:
            self.save(quiet=True)
            self.autosave_timer = 0.0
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
        w, h = self.screen.get_size()
        self.menu_camera[0] = clamp(35 + math.sin(self.elapsed * .075) * 92,
                                    0, max(0, WORLD[0] - w))
        self.menu_camera[1] = clamp(560 + math.cos(self.elapsed * .085) * 72,
                                    0, max(0, WORLD[1] - h))
        previous = self.camera
        self.camera = self.menu_camera
        self.draw_ground()
        for obstacle in self.obstacles:
            rect = obstacle["rect"]
            if (rect.right >= self.camera[0] - 100 and rect.left <= self.camera[0] + w + 100
                    and rect.bottom >= self.camera[1] - 150 and rect.top <= self.camera[1] + h + 100):
                self.draw_obstacle(obstacle)
        for shrine in self.beacons:
            self.draw_beacon(shrine)
        for node in self.gather_nodes[:18]:
            if node["id"] not in self.collected:
                self.draw_resource_node(node)
        self.draw_fireflies()
        self.camera = previous

        # A soft filmic shade keeps the title readable without covering the scenery.
        shade = rgba_surface((w, h))
        shade.fill((5, 15, 8, 118))
        self.screen.blit(shade, (0, 0))
        if self.menu_vignette is None or self.menu_vignette.get_size() != (w, h):
            self.menu_vignette = rgba_surface((w, h))
            for i in range(18):
                inset = i * max(2, min(w, h) // 54)
                alpha = min(43, 2 + i * 2)
                pygame.draw.rect(self.menu_vignette, (1, 10, 5, alpha),
                                 (inset, inset, w - 2 * inset, h - 2 * inset),
                                 width=max(2, min(w, h) // 62))
        self.screen.blit(self.menu_vignette, (0, 0))
    def has_current_save(self):
        if not SAVE.exists():
            return False
        try:
            data = json.loads(SAVE.read_text(encoding="utf-8"))
            return int(data.get("version", 0)) >= 5
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return False

    def draw_button(self, label, rect, selected=False, enabled=True, subtitle=None):
        rect = pygame.Rect(rect)
        hovered = enabled and rect.collidepoint(self.mouse)
        active = selected or hovered
        shadow = rect.move(0, max(3, int(4 * self.ui_scale)))
        pygame.draw.rect(self.screen, (9, 17, 12), shadow,
                         border_radius=max(8, int(12 * self.ui_scale)))
        fill = (61, 82, 50) if active else (30, 48, 34)
        edge = (205, 206, 153) if active else (112, 132, 83)
        if not enabled:
            fill, edge = (28, 35, 29), (68, 78, 60)
        pygame.draw.rect(self.screen, fill, rect, border_radius=max(8, int(12 * self.ui_scale)))
        pygame.draw.rect(self.screen, edge, rect, max(1, int(2 * self.ui_scale)),
                         border_radius=max(8, int(12 * self.ui_scale)))
        inner = rect.inflate(-max(6, int(8 * self.ui_scale)), -max(6, int(8 * self.ui_scale)))
        if inner.width > 0 and inner.height > 0:
            pygame.draw.rect(self.screen, (112, 135, 80) if active else (68, 88, 59),
                             inner, 1, border_radius=max(5, int(8 * self.ui_scale)))
        marker = (224, 222, 169) if active else (159, 177, 127)
        pygame.draw.circle(self.screen, marker if enabled else (86, 93, 79),
                           (rect.x + int(22 * self.ui_scale), rect.centery),
                           max(3, int(4 * self.ui_scale)))
        text_colour = (249, 246, 220) if enabled else (128, 137, 118)
        self.text(self.screen, label, (rect.x + int(40 * self.ui_scale),
                                      rect.y + int(9 * self.ui_scale)),
                  13, text_colour, bold=True)
        if subtitle:
            self.text(self.screen, subtitle, (rect.x + int(40 * self.ui_scale),
                                              rect.y + int(29 * self.ui_scale)),
                      9, (199, 205, 169) if enabled else (115, 123, 108))
        if active and enabled:
            pygame.draw.line(self.screen, (229, 220, 166),
                             (rect.right - int(23 * self.ui_scale), rect.y + int(13 * self.ui_scale)),
                             (rect.right - int(15 * self.ui_scale), rect.centery), 2)
            pygame.draw.line(self.screen, (229, 220, 166),
                             (rect.right - int(15 * self.ui_scale), rect.centery),
                             (rect.right - int(23 * self.ui_scale), rect.bottom - int(13 * self.ui_scale)), 2)
        return rect

    def menu_buttons(self):
        w, h = self.screen.get_size()
        scale = self.ui_scale
        width = min(int(w * .35), int(510 * scale))
        width = max(min(int(300 * scale), w - 40), width)
        x = max(int(38 * scale), int(w * .075))
        button_h = max(48, int(56 * scale))
        gap = max(7, int(10 * scale))
        top = int(h * .385)
        labels = (
            ("NEUE REISE", "new", "Eine neue Geschichte beginnen"),
            ("WEITERSPIELEN", "continue", "Deinen letzten Spielstand laden"),
            ("EINSTELLUNGEN", "settings", "Audio, Anzeige und Tutorial"),
            ("STEUERUNG", "controls", "Alle Tasten im Überblick"),
            ("CREDITS", "credits", "Hinter den Kulissen"),
            ("BEENDEN", "quit", "Zurück zum Desktop")
        )
        self.menu_button_rects = {}
        selected_key = ("new", "continue", "settings", "controls", "credits", "quit")[self.menu_selection]
        for index, (label, key, subtitle) in enumerate(labels):
            rect = pygame.Rect(x, top + index * (button_h + gap), width, button_h)
            enabled = not (key == "continue" and not self.has_current_save())
            self.menu_button_rects[key] = rect
            self.draw_button(label, rect, selected=(key == selected_key),
                             enabled=enabled, subtitle=subtitle)
        return self.menu_button_rects
    def menu(self):
        self.draw_menu_art()
        w, h = self.screen.get_size()
        scale = self.ui_scale
        x = max(int(38 * scale), int(w * .075))
        title_y = int(h * .115)
        self.text(self.screen, "NORTHSTAR INTERACTIVE  ·  EIN WALDABENTEUER",
                  (x, title_y), 10, (218, 223, 177), bold=True)

        title_size = max(42, int(61 * scale))
        title = self.font(title_size, True).render("AETHERFALL", True, (239, 236, 195))
        shadow = self.font(title_size, True).render("AETHERFALL", True, (14, 29, 17))
        title_rect = title.get_rect(topleft=(x - 3, int(h * .16)))
        self.screen.blit(shadow, title_rect.move(3, 5))
        self.screen.blit(title, title_rect)
        self.text(self.screen, "DAS FLÜSTERN DES WALDES",
                  (x + 2, title_rect.bottom + 5), 15, (206, 213, 160), bold=True)
        self.text(self.screen, "Vier Echos. Drei Runenprüfungen. Ein erwachender Wald.",
                  (x + 2, title_rect.bottom + 32), 11, (231, 229, 198))

        self.menu_buttons()

        info_w = min(int(w * .275), int(420 * scale))
        info_x = w - info_w - int(42 * scale)
        info_y = int(h * .245)
        info_h = int(h * .36)
        self.panel((info_x, info_y, info_w, info_h), 210, (156, 169, 110))
        self.text(self.screen, "DIE GESCHICHTE", (info_x + 24, info_y + 22),
                  10, (224, 221, 175), bold=True)
        story = (
            "Seit Jahren liegt ein stiller Nebel",
            "über dem Aetherwald. Die Quellen",
            "versiegen und die alten Pfade",
            "verschwinden unter Moos und Wurzeln.",
            "",
            "Finde vier verlorene Echos.",
            "Bestehe drei Resonanzprüfungen.",
            "Wecke das Herz des Waldes."
        )
        for index, line in enumerate(story):
            if line:
                self.text(self.screen, line,
                          (info_x + 24, info_y + 58 + index * 23),
                          10, (225, 228, 203))
        self.text(self.screen, "WASD BEWEGEN  ·  E INTERAGIEREN  ·  F11 VOLLBILD",
                  (x, h - int(31 * scale)), 9, (220, 221, 183))
        self.text(self.screen, "VERSION " + VERSION,
                  (w - int(28 * scale), h - int(24 * scale)),
                  9, (205, 208, 170), "bottomright")
    def draw_intro(self):
        w, h = self.screen.get_size()
        cx, cy = w // 2, h // 2
        self.draw_gradient(self.screen, (3, 7, 13), (7, 22, 18))
        haze = rgba_surface((w, h))
        pygame.draw.circle(haze, (74, 103, 66, 34), (cx, int(h * .42)), int(min(w, h) * .46))
        pygame.draw.circle(haze, (24, 80, 76, 24), (cx, int(h * .52)), int(min(w, h) * .28))
        self.screen.blit(haze, (0, 0))

        # Moving star dust and a rotating compass-star establish a studio ident.
        for index, (sx0, sy0, size) in enumerate(self.stars):
            sx = int((sx0 + self.elapsed * (7 + index % 9)) % w)
            sy = int((sy0 + self.elapsed * (index % 5 + 2)) % h)
            shimmer = 90 + int(95 * (0.5 + 0.5 * math.sin(self.elapsed * 1.8 + index)))
            pygame.draw.circle(self.screen, (shimmer, min(255, shimmer + 18),
                                             min(255, shimmer + 12)), (sx, sy), size)

        pulse = 1.0 + 0.045 * math.sin(self.elapsed * 2.3)
        logo_y = int(h * .235)
        logo_radius = int(min(w, h) * .067 * pulse)
        for radius, alpha in ((logo_radius + 18, 30), (logo_radius, 86), (logo_radius - 15, 50)):
            glow = rgba_surface((w, h))
            pygame.draw.circle(glow, (174, 199, 134, alpha), (cx, logo_y), max(1, radius), 2)
            self.screen.blit(glow, (0, 0))
        points = []
        rotation = self.elapsed * 22.0
        for index in range(8):
            angle = math.radians(rotation + index * 45 - 90)
            radius = logo_radius * (1.0 if index % 2 == 0 else .30)
            points.append((cx + int(math.cos(angle) * radius),
                           logo_y + int(math.sin(angle) * radius)))
        pygame.draw.polygon(self.screen, (220, 225, 180), points, 2)
        pygame.draw.circle(self.screen, (236, 221, 165), (cx, logo_y), 4)

        def centered_word(value, size, y, colour, alpha=255, scale=1.0, shadow=True):
            image = self.font(size, True).render(value, True, colour)
            max_width = int(w * .88)
            if image.get_width() > max_width:
                factor = max_width / image.get_width()
                image = pygame.transform.smoothscale(
                    image, (max_width, max(1, int(image.get_height() * factor))))
            if scale != 1.0:
                image = pygame.transform.smoothscale(
                    image, (max(1, int(image.get_width() * scale)),
                            max(1, int(image.get_height() * scale))))
            image.set_alpha(int(alpha))
            target = image.get_rect(center=(cx, int(y)))
            if shadow:
                shadow_img = image.copy()
                shadow_img.set_alpha(int(alpha * .32))
                self.screen.blit(shadow_img, target.move(0, 8))
                for offset, strength in ((-3, .12), (3, .12), (0, .20)):
                    glow_img = image.copy()
                    glow_img.set_alpha(int(alpha * strength))
                    self.screen.blit(glow_img, target.move(offset, 0))
            self.screen.blit(image, target)

        # First reveal: the developer identity is the hero of the opening.
        studio_in = clamp((self.timer - .75) / 1.25, 0.0, 1.0)
        studio_out = 1.0 - clamp((self.timer - 5.85) / .8, 0.0, 1.0)
        studio_alpha = int(255 * studio_in * studio_out)
        ease = 1.0 - (1.0 - studio_in) ** 3
        studio_scale = .68 + .32 * ease + .018 * math.sin(self.elapsed * 2.8) * studio_in
        north_size = max(74, min(int(w * .112), int(h * .165), 170))
        centered_word("NORTHSTAR", north_size, h * .455, (244, 241, 215),
                      studio_alpha, studio_scale)
        interactive_alpha = int(255 * clamp((self.timer - 2.1) / .9, 0.0, 1.0) * studio_out)
        centered_word("I N T E R A C T I V E", max(24, int(min(w * .037, h * .052))),
                      h * .555, (193, 211, 158), interactive_alpha, 1.0)
        line_width = int(w * .45 * clamp((self.timer - 2.0) / .8, 0.0, 1.0))
        line_y = int(h * .615)
        pygame.draw.line(self.screen, (119, 151, 99),
                         (cx - line_width // 2, line_y), (cx + line_width // 2, line_y), 2)
        if self.timer < 6.4:
            centered_word("A GAME STUDIO", max(13, int(h * .018)), h * .655,
                          (139, 158, 125), int(studio_alpha * .7), 1.0, False)

        # Second reveal: the game title replaces the studio name with a light sweep.
        title_in = clamp((self.timer - 6.0) / 1.15, 0.0, 1.0)
        title_out = 1.0 - clamp((self.timer - 12.45) / .5, 0.0, 1.0)
        title_alpha = int(255 * title_in * title_out)
        title_y = h * .49 - (1.0 - title_in) * h * .08
        sweep_x = int(-w * .2 + (w * 1.4) * clamp((self.timer - 6.0) / 1.7, 0.0, 1.0))
        sweep = rgba_surface((w, h))
        pygame.draw.line(sweep, (216, 225, 173, 65), (sweep_x, int(h * .25)),
                         (sweep_x + int(w * .18), int(h * .76)), max(2, int(w * .003)))
        self.screen.blit(sweep, (0, 0))
        centered_word("AETHERFALL", max(58, min(int(w * .095), int(h * .135), 146)),
                      title_y, (242, 239, 205), title_alpha, .82 + .18 * title_in)
        centered_word("DAS FLÜSTERN DES WALDES", max(19, int(h * .027)),
                      h * .585, (180, 207, 142), int(title_alpha * .92), 1.0, False)
        centered_word("EINE REISE DURCH EINEN VERLORENEN WALD", max(12, int(h * .016)),
                      h * .645, (176, 185, 157), int(title_alpha * .78), 1.0, False)

        hint_alpha = int(145 + 45 * math.sin(self.elapsed * 2.0))
        centered_word("LEERTASTE ODER KLICK  ·  ÜBERSPRINGEN", max(12, int(h * .016)),
                      h * .925, (205, 211, 183), hint_alpha, 1.0, False)
    def draw_ground(self):
        surface = self.screen
        w, h = surface.get_size()
        cx, cy = self.camera
        surface.fill((13, 29, 21))
        tile = self.tile_size
        x0 = max(0, int(cx // tile))
        y0 = max(0, int(cy // tile))
        x1 = min(self.terrain_cols, int((cx + w) // tile) + 2)
        y1 = min(self.terrain_rows, int((cy + h) // tile) + 2)
        for ty in range(y0, y1):
            for tx in range(x0, x1):
                kind = self.terrain_grid[ty][tx]
                sprite = self.tile_sprites[kind][self.terrain_variants[ty][tx]]
                surface.blit(sprite, (tx * tile - int(cx), ty * tile - int(cy)))

        # Small natural details break up the tile pattern without drawing grid lines.
        for index in range(58):
            wx = (index * 193 + 71) % WORLD[0]
            wy = (index * 317 + 43) % WORLD[1]
            sx, sy = int(wx - cx), int(wy - cy)
            if 0 <= sx < w and 0 <= sy < h:
                zone = 0 if wx < 1080 else 1 if wx < 2140 else 2
                sway = int(math.sin(self.elapsed * .7 + index) * 2)
                if zone == 0:
                    pygame.draw.line(surface, (111, 151, 77), (sx, sy + 3),
                                     (sx - 2 + sway, sy - 3), 1)
                elif zone == 1:
                    pygame.draw.ellipse(surface, (105, 126, 78), (sx - 3, sy - 1, 7, 3))
                    if index % 4 == 0:
                        pygame.draw.circle(surface, (181, 166, 120), (sx + 3, sy - 2), 1)
                else:
                    pygame.draw.line(surface, (115, 150, 126), (sx - 3, sy),
                                     (sx + 4, sy + 1), 1)

        # Hand-placed ground details give Dämmerhain a softer, less tiled forest floor.
        for mark in self.ground_marks:
            wx, wy = mark["pos"]
            if wx < cx - 12 or wx > cx + w + 12 or wy < cy - 12 or wy > cy + h + 12:
                continue
            sx, sy = int(wx - cx), int(wy - cy)
            sway = math.sin(self.elapsed * .85 + mark["phase"]) * 2.0
            if mark["kind"] == "flower":
                petal = ((226, 211, 170), (194, 172, 202), (230, 190, 126), (191, 207, 150))[mark["variant"]]
                pygame.draw.line(surface, (58, 105, 58), (sx, sy + 5), (int(sx + sway), sy - 3), 2)
                pygame.draw.circle(surface, petal, (int(sx + sway), sy - 4), 3)
                pygame.draw.circle(surface, (243, 224, 159), (int(sx + sway), sy - 4), 1)
            elif mark["kind"] == "fern":
                for side in (-1, 1):
                    pygame.draw.line(surface, (48, 96, 49), (sx, sy + 5),
                                     (int(sx + side * (7 + sway)), sy - 7), 2)
                    pygame.draw.ellipse(surface, (91, 139, 73),
                                        (int(sx + side * (4 + sway)) - 4, sy - 7, 7, 3))
            elif mark["kind"] == "mushroom" or mark["kind"] == "fungus":
                cap = (153, 111, 91) if mark["variant"] % 2 else (188, 157, 117)
                pygame.draw.line(surface, (207, 195, 164), (sx, sy + 4), (sx, sy - 2), 2)
                pygame.draw.ellipse(surface, cap, (sx - 5, sy - 6, 10, 6))
                pygame.draw.ellipse(surface, (230, 212, 174), (sx - 2, sy - 5, 3, 2))
            elif mark["kind"] == "leaf":
                leaf_colour = ((143, 126, 67), (165, 142, 73), (100, 123, 66))[mark["variant"] % 3]
                pygame.draw.ellipse(surface, leaf_colour, (sx - 5, sy - 2, 10, 4))
                pygame.draw.line(surface, (193, 169, 99), (sx - 4, sy), (sx + 4, sy), 1)
            elif mark["kind"] == "moss":
                pygame.draw.ellipse(surface, (55, 94, 58), (sx - 7, sy - 2, 14, 6))
                pygame.draw.ellipse(surface, (103, 137, 79), (sx - 4, sy - 3, 8, 4))
            elif mark["kind"] == "lichen":
                pygame.draw.circle(surface, (143, 155, 110), (sx, sy), 3)
                pygame.draw.circle(surface, (177, 174, 124), (sx + 3, sy - 1), 2)
            elif mark["kind"] == "reed":
                for offset, height in ((-4, 9), (0, 15), (4, 11)):
                    sway = math.sin(self.elapsed * .65 + mark["phase"] + offset) * 3
                    pygame.draw.line(surface, (68, 119, 88), (sx + offset, sy + 5),
                                     (int(sx + offset + sway), sy - height), 2)
            elif mark["kind"] == "pebble":
                points = [(sx - 5, sy + 2), (sx - 3, sy - 3), (sx + 2, sy - 4),
                          (sx + 6, sy), (sx + 4, sy + 3)]
                pygame.draw.polygon(surface, (82, 112, 101), points)
                pygame.draw.line(surface, (144, 164, 142), (sx - 2, sy - 2), (sx + 2, sy - 3), 1)
            elif mark["kind"] == "waterflower":
                # Slow concentric ripples animate the quiet water around each lily.
                ripple_phase = self.elapsed * 1.15 + mark["phase"]
                ripple_size = 9 + int((0.5 + 0.5 * math.sin(ripple_phase)) * 5)
                pygame.draw.ellipse(surface, (100, 145, 137),
                                    (sx - ripple_size, sy - ripple_size // 2,
                                     ripple_size * 2, ripple_size), 1)
                pygame.draw.ellipse(surface, (125, 165, 151),
                                    (sx - ripple_size - 5, sy - ripple_size // 2 - 2,
                                     (ripple_size + 5) * 2, ripple_size + 4), 1)
                for petal_index in range(5):
                    angle = petal_index * math.tau / 5
                    px = sx + int(math.cos(angle) * 4)
                    py = sy + int(math.sin(angle) * 3)
                    pygame.draw.circle(surface, (187, 207, 190), (px, py), 2)
                pygame.draw.circle(surface, (220, 207, 145), (sx, sy), 2)
            else:
                sway = math.sin(self.elapsed * .8 + mark["phase"]) * 2
                pygame.draw.line(surface, (105, 139, 103), (sx, sy + 3),
                                 (int(sx + sway), sy - 3), 1)
    def draw_obstacle(self,item):
        rect=item["rect"];cx,cy=self.camera
        x=int(rect.centerx-cx);ground=int(rect.bottom-cy+item["size"]*.22)
        size=item["size"];kind=item["kind"];variant=item["variant"]
        if kind=="tree":
            base=self.tree_sprites[variant%len(self.tree_sprites)]
            width=max(72,int(size*2.8));height=max(88,int(size*3.05))
        elif kind=="bush":
            base=self.bush_sprites[variant%len(self.bush_sprites)]
            width=max(58,int(size*2.1));height=max(44,int(size*1.48))
        elif kind=="rock":
            base=self.rock_sprites[variant%len(self.rock_sprites)]
            width=max(54,int(size*1.75));height=max(42,int(size*1.3))
        elif kind=="crystal":
            base=self.crystal_sprites[variant%len(self.crystal_sprites)]
            width=max(50,int(size*1.55));height=max(80,int(size*2.15))
        else:
            base=self.ruin_sprites[variant%len(self.ruin_sprites)]
            width=max(86,int(size*2.3));height=max(96,int(size*2.6))
        key=(kind,variant,width,height)
        sprite=self.scaled_sprite_cache.get(key)
        if sprite is None:
            sprite=base if base.get_size()==(width,height) else pygame.transform.smoothscale(base,(width,height))
            self.scaled_sprite_cache[key]=sprite
        self.screen.blit(sprite,(x-width//2,ground-height))
        if kind=="crystal":
            pygame.draw.polygon(self.screen,(141,184,154),[(x,ground-height),(x+8,ground-height//2),(x,ground-8),(x-8,ground-height//2)],1)

    def world_point(self,position):
        return (int(position[0]-self.camera[0]),int(position[1]-self.camera[1]))

    def draw_beacon(self, beacon):
        x, y = self.world_point(beacon["pos"])
        if x < -90 or y < -110 or x > self.screen.get_width() + 90 or y > self.screen.get_height() + 110:
            return
        restored = beacon["id"] in self.activated
        stone_dark = (49, 62, 47)
        stone = (105, 111, 79) if restored else (91, 94, 77)
        moss = (113, 144, 78) if restored else (83, 112, 68)
        pygame.draw.ellipse(self.screen, (8, 19, 13), (x - 48, y + 22, 96, 25))
        pygame.draw.ellipse(self.screen, stone_dark, (x - 43, y - 18, 86, 52))
        pygame.draw.ellipse(self.screen, stone, (x - 37, y - 22, 74, 44))
        pygame.draw.ellipse(self.screen, moss, (x - 29, y - 17, 58, 31), 3)
        for dx, dy, radius in ((-23, 0, 10), (18, 5, 12), (-3, -18, 11)):
            pygame.draw.circle(self.screen, stone_dark, (x + dx, y + dy), radius + 3)
            pygame.draw.circle(self.screen, stone, (x + dx, y + dy - 2), radius)
            pygame.draw.arc(self.screen, (142, 149, 109), (x + dx - radius, y + dy - radius - 2,
                                                           radius * 2, radius * 2), .2, 2.7, 2)
        pygame.draw.line(self.screen, (78, 104, 59), (x - 32, y - 4), (x - 41, y - 36), 3)
        pygame.draw.line(self.screen, (78, 104, 59), (x + 29, y - 3), (x + 37, y - 30), 3)
        for dx, dy in ((-42, -38), (37, -32), (0, -35)):
            pygame.draw.ellipse(self.screen, moss, (x + dx - 5, y + dy - 3, 11, 6))
        if restored:
            pygame.draw.circle(self.screen, (207, 204, 139), (x, y - 24), 6)
            pygame.draw.circle(self.screen, (101, 139, 77), (x, y - 24), 3)
            for angle in (0, 2.1, 4.2):
                ex = x + int(math.cos(angle) * 35)
                ey = y - 23 + int(math.sin(angle) * 14)
                pygame.draw.ellipse(self.screen, (117, 153, 82), (ex - 6, ey - 3, 12, 6))
    def draw_resource_node(self, node):
        x, y = self.world_point(node["pos"])
        if x < -45 or y < -48 or x > self.screen.get_width() + 45 or y > self.screen.get_height() + 48:
            return
        kind = node["type"]
        phase = math.sin(self.elapsed * 2.0 + node["id"]) * 1.5
        yy = int(y + phase)
        pygame.draw.ellipse(self.screen, (8, 18, 12), (x - 17, y + 9, 34, 10))
        if kind == "wood":
            pygame.draw.line(self.screen, (77, 52, 31), (x - 14, yy + 7), (x + 15, yy - 8), 7)
            pygame.draw.line(self.screen, (157, 111, 67), (x - 11, yy + 4), (x + 12, yy - 7), 3)
            pygame.draw.line(self.screen, (93, 65, 38), (x - 2, yy), (x + 2, yy - 10), 3)
        elif kind == "stone":
            points = [(x - 15, yy + 6), (x - 11, yy - 8), (x + 1, yy - 14),
                      (x + 14, yy - 4), (x + 12, yy + 7), (x - 2, yy + 11)]
            pygame.draw.polygon(self.screen, (63, 75, 67), points)
            pygame.draw.polygon(self.screen, (132, 141, 117),
                                [(x - 10, yy - 7), (x + 1, yy - 13), (x + 7, yy - 4),
                                 (x - 1, yy + 1)], 0)
            pygame.draw.polygon(self.screen, (41, 54, 46), points, 2)
        elif kind == "herb":
            for dx, lean in ((-8, -5), (0, 3), (9, 5)):
                pygame.draw.line(self.screen, (52, 103, 55), (x, yy + 8),
                                 (x + lean, yy - 12), 2)
                pygame.draw.ellipse(self.screen, (91, 145, 75),
                                    (x + lean - 7, yy - 12, 12, 6))
            pygame.draw.circle(self.screen, (225, 212, 157), (x, yy - 13), 3)
        elif kind == "seed":
            pygame.draw.line(self.screen, (92, 123, 63), (x, yy + 8), (x, yy - 13), 2)
            pygame.draw.ellipse(self.screen, (175, 177, 105), (x - 6, yy - 16, 12, 17))
            pygame.draw.ellipse(self.screen, (221, 213, 155), (x - 2, yy - 14, 5, 8))
            pygame.draw.line(self.screen, (102, 127, 66), (x - 4, yy + 1), (x - 12, yy - 4), 2)
        else:
            self.glow((x, yy - 6), "echo", 0.58)
            points = [(x, yy - 22), (x + 12, yy - 7), (x, yy + 8), (x - 12, yy - 7)]
            pygame.draw.polygon(self.screen, (78, 142, 169), points)
            pygame.draw.polygon(self.screen, (194, 231, 224), points, 2)
            pygame.draw.line(self.screen, (231, 247, 215), (x, yy - 18), (x, yy + 2), 2)
    def draw_landmark(self, landmark):
        x, y = self.world_point(landmark["pos"])
        if x < -170 or y < -170 or x > self.screen.get_width() + 170 or y > self.screen.get_height() + 170:
            return
        discovered = landmark["id"] in self.discovered_landmarks
        pulse = .5 + .5 * math.sin(self.elapsed * 1.6 + landmark["id"])
        pygame.draw.ellipse(self.screen, (9, 20, 13), (x - 76, y + 18, 152, 28))
        if landmark["kind"] == "spring":
            pygame.draw.ellipse(self.screen, (44, 71, 54), (x - 66, y - 22, 132, 66))
            pygame.draw.ellipse(self.screen, (22, 75, 75), (x - 56, y - 18, 112, 54))
            pygame.draw.ellipse(self.screen, (77, 139, 124), (x - 45, y - 13, 91, 43), 3)
            pygame.draw.arc(self.screen, (164, 211, 174), (x - 35, y - 8, 70, 30),
                            .25 + self.elapsed * .08, 2.4 + self.elapsed * .08, 2)
            for ox, oy, radius in ((-55, 5, 13), (48, -1, 15), (-22, -21, 8), (31, 24, 9)):
                pygame.draw.ellipse(self.screen, (71, 88, 65), (x + ox - radius, y + oy - radius // 2,
                                                                  radius * 2, radius))
                pygame.draw.arc(self.screen, (144, 156, 112),
                                (x + ox - radius, y + oy - radius // 2, radius * 2, radius),
                                .2, 2.3, 2)
            for ox in (-36, 38):
                pygame.draw.line(self.screen, (61, 117, 65), (x + ox, y + 16),
                                 (x + ox - 5, y - 26), 3)
                pygame.draw.ellipse(self.screen, (125, 164, 86), (x + ox - 12, y - 27, 15, 7))
        elif landmark["kind"] == "arch":
            # A giant fallen root forms a living arch over the old footpath.
            pygame.draw.lines(self.screen, (42, 53, 34), False,
                              [(x - 62, y + 19), (x - 53, y - 35), (x - 23, y - 68),
                               (x + 5, y - 74), (x + 34, y - 50), (x + 57, y + 12)], 22)
            pygame.draw.lines(self.screen, (112, 92, 53), False,
                              [(x - 62, y + 14), (x - 51, y - 34), (x - 22, y - 63),
                               (x + 5, y - 68), (x + 31, y - 46), (x + 56, y + 10)], 12)
            pygame.draw.lines(self.screen, (157, 133, 77), False,
                              [(x - 50, y - 34), (x - 22, y - 63), (x + 5, y - 68)], 3)
            for ox, oy in ((-42, -38), (20, -55), (48, -13)):
                pygame.draw.ellipse(self.screen, (73, 123, 61), (x + ox - 12, y + oy - 5, 24, 9))
            for ox in (-67, 63):
                pygame.draw.line(self.screen, (74, 105, 52), (x + ox, y + 15),
                                 (x + ox + (12 if ox < 0 else -12), y - 23), 4)
        else:
            # The clearing is a ring of soft flowers around three old standing stones.
            pygame.draw.ellipse(self.screen, (72, 103, 56), (x - 78, y - 26, 156, 66))
            pygame.draw.ellipse(self.screen, (104, 137, 71), (x - 62, y - 18, 124, 49), 2)
            for ox, oy, height in ((-36, 0, 34), (2, -13, 47), (39, 3, 29)):
                points = [(x + ox - 13, y + oy + 12), (x + ox - 10, y + oy - height + 8),
                           (x + ox, y + oy - height), (x + ox + 11, y + oy - height + 8),
                           (x + ox + 13, y + oy + 12)]
                pygame.draw.polygon(self.screen, (64, 77, 60), points)
                pygame.draw.polygon(self.screen, (127, 141, 101), points, 2)
                pygame.draw.line(self.screen, (167, 177, 124), (x + ox - 5, y + oy - height + 8),
                                 (x + ox - 1, y + oy + 8), 2)
            for index in range(12):
                angle = index * math.tau / 12
                fx = x + int(math.cos(angle) * 65)
                fy = y + int(math.sin(angle) * 25)
                pygame.draw.circle(self.screen, (218, 202, 151), (fx, fy), 3)
                pygame.draw.circle(self.screen, (245, 227, 169), (fx, fy), 1)

        if not discovered:
            self.glow((x, y - 28), "mint", .22 + pulse * .16)
        else:
            pygame.draw.circle(self.screen, (219, 211, 151), (x, y - 54), 5, 2)
        player_distance = dist((self.player["x"], self.player["y"]), landmark["pos"])
        if player_distance < 190:
            label_colour = (235, 232, 198) if not discovered else (222, 214, 159)
            self.text(self.screen, landmark["name"], (x, y - 91), 11,
                      label_colour, "midbottom", True)

    def draw_person(self,position,coat,hair,walking=0.0,facing=(1.0,0.0),is_player=False):
        x,y=self.world_point(position)
        if is_player:
            name="player";step=int(walking*1.15)%3 if walking else 0
        else:
            name="echo"
            if coat[2]>175:name="archivist"
            elif coat[0]>120:name="warden"
            step=int(walking*1.1)%3
        sprite=self.person_sprites[name][step]
        fx,fy=facing
        if abs(fx)>abs(fy) and fx<0:sprite=pygame.transform.flip(sprite,True,False)
        if abs(fy)>abs(fx) and fy<0:
            sprite=sprite.copy()
            pygame.draw.ellipse(sprite,(33,48,45),(17,7,24,23))
        self.screen.blit(sprite,(x-sprite.get_width()//2,y-sprite.get_height()+11))

    def draw_npc(self,npc):
        x,y=npc["pos"];sx,sy=self.world_point((x,y))
        if -70<sx<self.screen.get_width()+70 and -70<sy<self.screen.get_height()+70:
            self.draw_person(npc["pos"],npc["coat"],npc["hair"],
                             self.elapsed*1.2+npc["pos"][0]*.01,(1.0,0.0),False)
            self.text(self.screen,npc["name"],(sx,sy-54),13,C["white"],"midbottom",True)
            self.glow((sx,sy-18),"mint",.46)

    def draw_cave_entrance(self, cave):
        x, y = self.world_point(cave["pos"])
        if not (-110 < x < self.screen.get_width() + 110 and
                -110 < y < self.screen.get_height() + 110):
            return
        pulse = .5 + .5 * math.sin(self.elapsed * 2.1 + cave["id"])
        pygame.draw.ellipse(self.screen, (8, 17, 12), (x - 55, y + 15, 110, 26))
        pygame.draw.ellipse(self.screen, (43, 48, 39), (x - 48, y - 54, 96, 78))
        pygame.draw.ellipse(self.screen, (17, 22, 21), (x - 34, y - 42, 68, 61))
        pygame.draw.arc(self.screen, (119, 132, 91), (x - 47, y - 55, 94, 78),
                        math.pi, math.tau, 5)
        for dx, dy in ((-40, -8), (34, -15), (-22, -48), (22, -51)):
            pygame.draw.circle(self.screen, (84, 105, 68), (x + dx, y + dy), 9)
            pygame.draw.circle(self.screen, (143, 166, 106), (x + dx - 2, y + dy - 3), 3)
        self.glow((x, y - 24), "mint", .20 + pulse * .12)
        if dist((self.player["x"], self.player["y"]), cave["pos"]) < 230:
            self.text(self.screen, cave["name"], (x, y - 72), 10,
                      (235, 231, 195), "midbottom", True)

    def draw_secret_cache(self, cache):
        x, y = self.world_point(cache["pos"])
        if not (-35 < x < self.screen.get_width() + 35 and
                -35 < y < self.screen.get_height() + 35):
            return
        pygame.draw.ellipse(self.screen, (8, 18, 12), (x - 20, y + 8, 40, 12))
        pygame.draw.rect(self.screen, (93, 62, 37), (x - 16, y - 8, 32, 18),
                         border_radius=3)
        pygame.draw.rect(self.screen, (178, 139, 77), (x - 16, y - 12, 32, 9),
                         border_radius=3)
        pygame.draw.rect(self.screen, (224, 201, 131), (x - 2, y - 8, 4, 17))
        pygame.draw.rect(self.screen, (207, 183, 117), (x - 16, y - 12, 32, 27), 1,
                         border_radius=3)
        self.glow((x, y - 8), "gold", .35)

    def draw_animal(self, animal):
        x, y = self.world_point((animal["x"], animal["y"]))
        if x < -55 or y < -55 or x > self.screen.get_width() + 55 or y > self.screen.get_height() + 55:
            return
        species = animal["species"]
        fur, shade, light = {
            "deer": ((151, 111, 73), (91, 67, 48), (207, 171, 120)),
            "fox": ((180, 103, 55), (91, 54, 39), (231, 190, 139)),
            "rabbit": ((155, 151, 132), (91, 91, 82), (221, 214, 190)),
            "bird": ((93, 126, 111), (49, 75, 67), (188, 197, 149)),
            "moth": ((139, 139, 104), (77, 91, 72), (218, 210, 156))
        }.get(species, ((140, 130, 100), (70, 65, 50), (205, 190, 150)))
        bob = 0 if animal["mode"] in ("rest", "forage") else int(math.sin(animal["phase"]) * (2 if animal["mode"] == "roam" else 3))
        if species in ("bird", "moth"):
            spread = 8 + int(abs(math.sin(animal["phase"] * 2)) * 5)
            pygame.draw.ellipse(self.screen, shade, (x - 10, y - 4 + bob, 20, 10))
            pygame.draw.ellipse(self.screen, fur, (x - 7, y - 7 + bob, 14, 8))
            pygame.draw.polygon(self.screen, light, [(x, y - 5 + bob),
                                (x - spread, y - 11 + bob), (x - 4, y + 1 + bob)])
            pygame.draw.polygon(self.screen, light, [(x, y - 5 + bob),
                                (x + spread, y - 11 + bob), (x + 4, y + 1 + bob)])
            pygame.draw.circle(self.screen, shade, (x + 8, y - 5 + bob), 4)
            pygame.draw.circle(self.screen, light, (x + 10, y - 6 + bob), 1)
            return
        facing = 1 if math.cos(animal["angle"]) >= 0 else -1
        leg = 0 if animal["mode"] in ("rest", "forage") else int(math.sin(animal["phase"] * 2.0) * 3)
        width = 25 if species == "deer" else 20 if species == "fox" else 17
        height = 13 if species == "deer" else 11
        pygame.draw.ellipse(self.screen, (8, 18, 12), (x - width, y + 7, width * 2, 8))
        pygame.draw.ellipse(self.screen, shade, (x - width, y - height, width * 2, height * 2))
        pygame.draw.ellipse(self.screen, fur, (x - width + 3, y - height - 2,
                                               width * 2 - 7, height * 2 - 2))
        head_x = x + facing * (width - 1)
        head_y = y - height - 4 + bob + (5 if animal["mode"] == "forage" else 0)
        head_r = 8 if species == "deer" else 7
        pygame.draw.circle(self.screen, fur, (head_x, head_y), head_r)
        pygame.draw.circle(self.screen, light, (head_x + facing * 2, head_y - 2), 3)
        pygame.draw.circle(self.screen, (34, 30, 24), (head_x + facing * 5, head_y - 1), 1)
        for leg_x in (-width + 5, -2, width - 6):
            pygame.draw.line(self.screen, shade, (x + leg_x, y + 5),
                             (x + leg_x + leg, y + 15), 3)
        if species == "deer":
            for branch in (-1, 1):
                pygame.draw.line(self.screen, light, (head_x, head_y - 5),
                                 (head_x + branch * 5, head_y - 14), 2)
                pygame.draw.line(self.screen, light, (head_x + branch * 5, head_y - 14),
                                 (head_x + branch * 8, head_y - 17), 1)
        elif species == "rabbit":
            pygame.draw.ellipse(self.screen, shade, (head_x - 5, head_y - 15, 4, 12))
            pygame.draw.ellipse(self.screen, fur, (head_x + 1, head_y - 17, 5, 14))
        else:
            tail_x = x - facing * (width + 7)
            pygame.draw.ellipse(self.screen, shade, (tail_x - 8, y - 5, 17, 10))
            pygame.draw.circle(self.screen, light, (tail_x - facing * 6, y - 1), 3)

    def draw_cave(self):
        if self.current_cave is None:
            self.state = "playing"
            self.draw_world()
            self.draw_hud()
            return
        cave = next((item for item in self.caves if item["id"] == self.current_cave), None)
        if cave is None:
            self.exit_cave()
            return
        w, h = self.screen.get_size()
        sx, sy = w / 1280.0, h / 720.0
        scale = min(sx, sy)
        def p(x, y):
            return (int(x * sx), int(y * sy))
        def rect(x, y, rw, rh):
            return pygame.Rect(int(x * sx), int(y * sy),
                               max(1, int(rw * sx)), max(1, int(rh * sy)))
        self.screen.fill((8, 13, 17))
        for band in range(18):
            yy = int(band * h / 18)
            tone = 13 + band * 2
            pygame.draw.rect(self.screen, (tone // 2, tone, tone + 3),
                             (0, yy, w, max(1, h // 18 + 1)))
        pygame.draw.ellipse(self.screen, (26, 34, 34), rect(-95, -205, 1470, 660))
        pygame.draw.ellipse(self.screen, (37, 45, 40), rect(-65, -165, 1410, 600), 8)
        pygame.draw.polygon(self.screen, (38, 46, 39),
                            [p(-40, 0), p(0, 115), p(80, 175), p(190, 125),
                             p(305, 155), p(440, 95), p(560, 155), p(735, 110),
                             p(895, 150), p(1050, 95), p(1285, 155), p(1320, 0)])
        pygame.draw.polygon(self.screen, (20, 29, 29),
                            [p(-35, 115), p(0, 185), p(85, 205), p(158, 177),
                             p(230, 205), p(330, 178), p(455, 205), p(590, 173),
                             p(760, 205), p(920, 180), p(1085, 205), p(1285, 168),
                             p(1310, 110), p(1310, 0), p(-35, 0)])
        pygame.draw.polygon(self.screen, (35, 48, 39),
                            [p(0, 500), p(115, 448), p(250, 472), p(410, 442),
                             p(570, 475), p(725, 447), p(880, 476), p(1040, 444),
                             p(1280, 488), p(1280, 720), p(0, 720)])
        floor = (54, 65, 49) if cave["id"] == 0 else (48, 60, 59)
        pygame.draw.polygon(self.screen, floor,
                            [p(0, 555), p(130, 500), p(270, 520), p(420, 494),
                             p(590, 526), p(760, 493), p(940, 520), p(1110, 498),
                             p(1280, 550), p(1280, 720), p(0, 720)])
        for index in range(20):
            x = 18 + index * 67
            tip = 80 + (index * 47 % 80)
            pygame.draw.polygon(self.screen, (29, 37, 35),
                                [p(x, 0), p(x + 24, 0), p(x + 12, tip)])
            pygame.draw.polygon(self.screen, (65, 73, 57),
                                [p(x + 2, 0), p(x + 18, 0), p(x + 12, tip - 10)])
        crystal_colour = (103, 176, 144) if cave["id"] == 0 else (113, 164, 190)
        for x, y in ((210, 210), (1050, 230), (1040, 415), (260, 445)):
            self.glow(p(x, y), "mint" if cave["id"] == 0 else "cyan", .42)
            pygame.draw.polygon(self.screen, crystal_colour,
                                [p(x, y - 27), p(x + 11, y - 5), p(x + 3, y + 18),
                                 p(x - 10, y + 12), p(x - 13, y - 8)])
            pygame.draw.line(self.screen, (210, 229, 200), p(x, y - 22), p(x, y + 7), 2)
        entrance = p(120, 555)
        pygame.draw.ellipse(self.screen, (8, 12, 14),
                            (entrance[0] - int(62 * sx), entrance[1] - int(80 * sy),
                             int(124 * sx), int(115 * sy)))
        pygame.draw.arc(self.screen, (137, 143, 108),
                        (entrance[0] - int(64 * sx), entrance[1] - int(84 * sy),
                         int(128 * sx), int(126 * sy)), math.pi, math.tau, max(2, int(7 * scale)))
        self.glow(p(120, 540), "mint", .5)
        self.text(self.screen, "AUSGANG", p(120, 455), 10, (204, 218, 183), "midbottom", True)

        rune_names = ("MOND", "WURZEL", "WELLE", "STERN")
        progress = self.cave_progress.get(cave["id"], 0)
        for rune, (gx, gy) in self.cave_glyphs:
            centre = p(gx, gy)
            active = rune in cave["sequence"][:progress]
            pygame.draw.ellipse(self.screen, (13, 20, 18),
                                (centre[0] - int(47 * sx), centre[1] + int(29 * sy),
                                 int(94 * sx), int(22 * sy)))
            pygame.draw.polygon(self.screen, (64, 71, 61),
                                [p(gx - 40, gy + 22), p(gx - 34, gy - 28),
                                 p(gx - 17, gy - 43), p(gx + 29, gy - 39),
                                 p(gx + 43, gy - 20), p(gx + 39, gy + 22)])
            stone = (118, 148, 112) if active else (83, 101, 88)
            pygame.draw.polygon(self.screen, stone,
                                [p(gx - 32, gy + 16), p(gx - 27, gy - 24),
                                 p(gx - 13, gy - 34), p(gx + 23, gy - 31),
                                 p(gx + 34, gy - 16), p(gx + 31, gy + 16)])
            if rune == 0:
                pygame.draw.polygon(self.screen, (223, 228, 185),
                                    [p(gx, gy - 24), p(gx + 17, gy), p(gx, gy + 23),
                                     p(gx - 17, gy)], 3)
                pygame.draw.circle(self.screen, (226, 225, 180), p(gx, gy), max(2, int(3 * scale)))
            elif rune == 1:
                pygame.draw.line(self.screen, (223, 228, 185), p(gx, gy + 22), p(gx, gy - 23),
                                 max(2, int(4 * scale)))
                pygame.draw.ellipse(self.screen, (223, 228, 185), rect(gx - 23, gy - 17, 25, 16), 2)
                pygame.draw.ellipse(self.screen, (223, 228, 185), rect(gx, gy - 6, 24, 16), 2)
            elif rune == 2:
                for offset in (-11, 0, 11):
                    pygame.draw.lines(self.screen, (223, 228, 185), False,
                                      [p(gx - 22, gy + offset), p(gx - 7, gy + offset - 6),
                                       p(gx + 7, gy + offset + 6), p(gx + 22, gy + offset)],
                                      max(2, int(3 * scale)))
            else:
                points = [p(gx + math.cos(-math.pi / 2 + i * math.pi / 5) *
                            (24 if i % 2 == 0 else 10),
                            gy + math.sin(-math.pi / 2 + i * math.pi / 5) *
                            (24 if i % 2 == 0 else 10)) for i in range(10)]
                pygame.draw.polygon(self.screen, (223, 228, 185), points, 3)
            if active:
                self.glow(centre, "gold", .62)
            self.text(self.screen, rune_names[rune], p(gx, gy + 53), 10,
                      (231, 228, 194), "midtop", True)

        chest = p(1135, 555)
        chest_open = cave["id"] in self.solved_caves
        pygame.draw.ellipse(self.screen, (10, 17, 13),
                            (chest[0] - int(35 * sx), chest[1] + int(12 * sy),
                             int(70 * sx), int(17 * sy)))
        pygame.draw.rect(self.screen, (104, 66, 39),
                         rect(1101, 536, 68, 29), border_radius=max(3, int(5 * scale)))
        pygame.draw.rect(self.screen, (182, 136, 73),
                         rect(1101, 524 if chest_open else 532, 68, 15),
                         border_radius=max(3, int(5 * scale)))
        pygame.draw.rect(self.screen, (227, 197, 122), rect(1130, 538, 9, 15))
        if chest_open:
            self.glow(p(1135, 527), "gold", .58)
        self.text(self.screen, "TRUHE" if not chest_open else "GEÖFFNET",
                  p(1135, 505), 10, (225, 218, 184), "midbottom", True)

        px, py = p(self.cave_player["x"], self.cave_player["y"])
        pygame.draw.ellipse(self.screen, (10, 16, 13),
                            (px - int(17 * sx), py + int(9 * sy),
                             int(34 * sx), int(11 * sy)))
        pygame.draw.ellipse(self.screen, (43, 103, 125),
                            (px - int(11 * sx), py - int(23 * sy),
                             int(22 * sx), int(31 * sy)))
        pygame.draw.circle(self.screen, (193, 169, 131),
                           (px, py - int(26 * sy)), max(5, int(9 * scale)))
        pygame.draw.arc(self.screen, (32, 44, 43),
                        (px - int(10 * sx), py - int(34 * sy),
                         int(20 * sx), int(15 * sy)), math.pi, math.tau, 3)

        self.panel(rect(24, 20, 1232, 110), 228, (134, 168, 129))
        self.text(self.screen, cave["name"], p(48, 38), 20, (237, 235, 205), bold=True)
        self.text(self.screen, cave["clue"], p(48, 76), 12,
                  (205, 218, 179), bold=True)
        self.text(self.screen, f"RUNENFOLGE  ·  {min(progress, 3)}/3",
                  p(48, 101), 10, (230, 213, 158))
        if self.banner_t > 0:
            self.panel(rect(340, 144, 600, 42), 235, (159, 174, 125))
            self.text(self.screen, self.banner, p(640, 165), 10,
                      (245, 239, 209), "center")
        self.panel(rect(300, 650, 680, 48), 220, (125, 148, 112))
        self.text(self.screen, "WASD  BEWEGEN  ·  E  UNTERSUCHEN  ·  ESC  ZURÜCK",
                  p(640, 674), 11, (224, 228, 193), "center", True)

        here = (self.cave_player["x"], self.cave_player["y"])
        prompt = None
        if dist(here, (120, 555)) < 100:
            prompt = "E  ·  ZURÜCK IN DEN WALD"
        elif dist(here, (1135, 555)) < 104:
            prompt = "E  ·  TRUHE ÖFFNEN" if chest_open else "TRUHE VERSIEGELT"
        else:
            close_rune = min((dist(here, pos), rune) for rune, pos in self.cave_glyphs)
            if close_rune[0] < 86:
                prompt = "E  ·  RUNENZEICHEN AKTIVIEREN"
        if prompt:
            self.text(self.screen, prompt, p(640, 612), 12,
                      (245, 231, 180), "midbottom", True)

    def draw_trial(self):
        if not self.trial_shrine:
            self.state = "playing"
            return
        w, h = self.screen.get_size()
        scale = self.ui_scale
        veil = rgba_surface((w, h))
        veil.fill((2, 6, 8, 205))
        self.screen.blit(veil, (0, 0))

        panel_w = min(int(940 * scale), w - 40)
        panel_h = min(int(650 * scale), h - 40)
        rect = pygame.Rect((w - panel_w) // 2, (h - panel_h) // 2, panel_w, panel_h)
        self.panel(rect, 250, (163, 187, 139))
        shrine = self.trial_shrine
        zone_name = ZONES[shrine["zone"]]["name"]
        self.text(self.screen, "DIE RESONANZPRÜFUNG", (rect.centerx, rect.y + int(28 * scale)),
                  27, (238, 236, 201), "midtop", True)
        self.text(self.screen, shrine["name"] + "  ·  " + zone_name,
                  (rect.centerx, rect.y + int(70 * scale)),
                  13, (183, 207, 165), "midtop")

        if self.trial_phase == "show":
            heading = "MERKE DIR DIE LEUCHTENDE RUNENFOLGE"
            detail = "Gleich bist du dran. Schau genau hin."
            active = int(self.trial_timer / .82)
            self.trial_index = active
            if self.trial_timer % .82 > .48:
                active = -1
            if active >= len(shrine["trial"]):
                active = -1
        elif self.trial_phase == "input":
            heading = "WIEDERHOLE DIE FOLGE"
            detail = f"Richtig: {len(self.trial_input)} von {len(shrine['trial'])}"
            active = -1
        else:
            heading = "DIE RESONANZ IST GERISSEN"
            detail = "Kein Problem – die Folge wird gleich erneut gezeigt."
            active = -1

        self.text(self.screen, heading, (rect.centerx, rect.y + int(112 * scale)),
                  15, (226, 225, 190), "midtop", True)
        self.text(self.screen, detail, (rect.centerx, rect.y + int(142 * scale)),
                  12, (185, 202, 169), "midtop")

        colours = ((111, 155, 108), (132, 165, 121),
                   (87, 143, 143), (159, 143, 99))
        names = ("MOND", "WURZEL", "WELLE", "STERN")
        centres = (
            (rect.centerx - int(160 * scale), rect.y + int(278 * scale)),
            (rect.centerx + int(160 * scale), rect.y + int(278 * scale)),
            (rect.centerx - int(160 * scale), rect.y + int(438 * scale)),
            (rect.centerx + int(160 * scale), rect.y + int(438 * scale))
        )
        self.trial_widgets = {}
        for rune, centre in enumerate(centres):
            active_rune = active == rune and self.trial_phase == "show"
            complete_rune = (self.trial_phase == "input" and
                             rune in self.trial_input)
            radius = int((52 if not active_rune else 63) * scale)
            colour = colours[rune]
            if active_rune:
                self.glow(centre, "gold", 1.05)
            pygame.draw.circle(self.screen, (16, 29, 24), centre, radius + int(7 * scale))
            pygame.draw.circle(self.screen, colour if active_rune or complete_rune else
                               tuple(int(c * .74) for c in colour), centre, radius)
            pygame.draw.circle(self.screen, (223, 225, 182) if active_rune else
                               (135, 157, 117), centre, radius, max(1, int(2 * scale)))

            if rune == 0:
                points = [(centre[0], centre[1] - 25), (centre[0] + 22, centre[1]),
                          (centre[0], centre[1] + 25), (centre[0] - 22, centre[1])]
                pygame.draw.polygon(self.screen, (239, 232, 194), points, 3)
                pygame.draw.circle(self.screen, (239, 232, 194), centre, 5)
            elif rune == 1:
                pygame.draw.line(self.screen, (239, 232, 194),
                                 (centre[0], centre[1] + 25), (centre[0], centre[1] - 23), 4)
                pygame.draw.ellipse(self.screen, (239, 232, 194),
                                    (centre[0] - 25, centre[1] - 19, 26, 17), 3)
                pygame.draw.ellipse(self.screen, (239, 232, 194),
                                    (centre[0], centre[1] - 8, 25, 17), 3)
            elif rune == 2:
                for offset in (-16, 0, 16):
                    points = [(centre[0] - 26, centre[1] + offset),
                              (centre[0] - 9, centre[1] + offset - 8),
                              (centre[0] + 8, centre[1] + offset + 8),
                              (centre[0] + 26, centre[1] + offset)]
                    pygame.draw.lines(self.screen, (239, 232, 194), False, points, 3)
            else:
                points = []
                for index in range(10):
                    angle = -math.pi / 2 + index * math.pi / 5
                    radius2 = 26 if index % 2 == 0 else 10
                    points.append((centre[0] + int(math.cos(angle) * radius2),
                                   centre[1] + int(math.sin(angle) * radius2)))
                pygame.draw.polygon(self.screen, (239, 232, 194), points, 3)

            label = self.font(max(10, int(11 * scale)), True).render(names[rune], True,
                                                                       (240, 236, 206))
            self.screen.blit(label, label.get_rect(center=(centre[0], centre[1] + int(82 * scale))))
            self.trial_widgets[rune] = pygame.Rect(centre[0] - radius - 5, centre[1] - radius - 5,
                                                   (radius + 5) * 2, (radius + 5) * 2)

        sequence = shrine["trial"]
        pip_y = rect.bottom - int(60 * scale)
        pip_gap = int(23 * scale)
        start_x = rect.centerx - (len(sequence) - 1) * pip_gap // 2
        for index in range(len(sequence)):
            lit = (
                (self.trial_phase == "input" and index < len(self.trial_input)) or
                (self.trial_phase == "show" and
                 index <= min(len(sequence) - 1, int(self.trial_timer / .82)))
            )
            colour = (225, 220, 166) if lit else (68, 91, 67)
            pygame.draw.circle(self.screen, colour, (start_x + index * pip_gap, pip_y),
                               max(3, int(5 * scale)))
        self.text(self.screen, "PFEILTASTEN ODER RUNEN ANKLICKEN  ·  ESC  ABBRECHEN",
                  (rect.centerx, rect.bottom - int(30 * scale)),
                  10, (190, 204, 169), "midtop", True)

    def draw_dialogue(self):
        if not self.dialogue:
            return
        w, h = self.screen.get_size()
        scale = self.ui_scale
        shade = rgba_surface((w, h))
        shade.fill((2, 7, 5, 154))
        self.screen.blit(shade, (0, 0))
        panel_w = min(int(1160 * scale), w - 56)
        panel_h = min(int(260 * scale), h - 48)
        x = (w - panel_w) // 2
        y = h - panel_h - int(28 * scale)
        self.panel((x, y, panel_w, panel_h), 246, (167, 190, 132))
        npc = self.dialogue
        coat = npc.get("coat", (65, 155, 151))
        sprite_name = "echo"
        if coat[2] > 175:
            sprite_name = "archivist"
        elif coat[0] > 120:
            sprite_name = "warden"
        portrait = pygame.transform.smoothscale(self.person_sprites[sprite_name][0], (112, 150))
        self.screen.blit(portrait, (x + int(32 * scale), y + int(48 * scale)))
        self.text(self.screen, npc.get("name", "WALDGEIST"),
                  (x + int(176 * scale), y + int(28 * scale)),
                  23, (220, 226, 183), bold=True)

        current = self.dialogue_lines[self.dialogue_index] if self.dialogue_lines else ""
        visible = current[:int(self.dialogue_chars)]
        if int(self.dialogue_chars) < len(current):
            visible += "▌"
        body_font = self.font(21, False)
        words = visible.split()
        lines = []
        current_line = ""
        max_width = panel_w - int(224 * scale)
        for word in words:
            candidate = (current_line + " " + word).strip()
            if current_line and body_font.size(candidate)[0] > max_width:
                lines.append(current_line)
                current_line = word
            else:
                current_line = candidate
        if current_line:
            lines.append(current_line)
        line_y = y + int(82 * scale)
        for line in lines[:3]:
            self.screen.blit(body_font.render(line, True, (239, 238, 215)),
                             (x + int(176 * scale), line_y))
            line_y += body_font.get_linesize() + int(5 * scale)

        if self.dialogue_lines:
            progress = f"{self.dialogue_index + 1}/{len(self.dialogue_lines)}"
            self.text(self.screen, progress, (x + int(176 * scale), y + panel_h - int(54 * scale)),
                      10, (165, 187, 144), "midleft")
        prompt = "E / ENTER / LEERTASTE  ·  TEXT ZEIGEN" if int(self.dialogue_chars) < len(current) else "E / ENTER / LEERTASTE  ·  WEITER"
        self.text(self.screen, prompt,
                  (x + panel_w - int(26 * scale), y + panel_h - int(22 * scale)),
                  13, (183, 199, 151), "bottomright", True)

    def draw_portal(self):
        x, y = self.world_point((3100, 1150))
        if not (-170 < x < self.screen.get_width() + 170 and
                -210 < y < self.screen.get_height() + 210):
            return
        awakened = (len(self.activated) == len(self.beacons) and len(self.echoes) >= 4)
        trunk = (83, 66, 42)
        bark = (137, 105, 65)
        leaf = (57, 103, 54) if awakened else (43, 77, 46)
        pygame.draw.ellipse(self.screen, (7, 17, 12), (x - 84, y + 58, 168, 30))
        pygame.draw.polygon(self.screen, trunk,
                            [(x - 30, y + 62), (x - 37, y + 4), (x - 24, y - 74),
                             (x + 14, y - 91), (x + 35, y - 16), (x + 29, y + 62)])
        pygame.draw.line(self.screen, bark, (x - 18, y + 33), (x - 8, y - 66), 7)
        pygame.draw.line(self.screen, (64, 52, 36), (x + 16, y + 35), (x + 11, y - 67), 5)
        pygame.draw.line(self.screen, trunk, (x - 18, y - 52), (x - 72, y - 111), 13)
        pygame.draw.line(self.screen, trunk, (x + 20, y - 45), (x + 77, y - 107), 13)
        pygame.draw.line(self.screen, bark, (x - 60, y - 99), (x - 96, y - 136), 6)
        pygame.draw.line(self.screen, bark, (x + 65, y - 99), (x + 104, y - 132), 6)
        for dx, dy, radius in ((-54, -120, 35), (-18, -150, 43), (30, -142, 39),
                               (68, -116, 31), (0, -111, 37)):
            pygame.draw.circle(self.screen, (28, 57, 35), (x + dx + 3, y + dy + 5), radius + 2)
            pygame.draw.circle(self.screen, leaf, (x + dx, y + dy), radius)
            pygame.draw.circle(self.screen, (99, 139, 74), (x + dx - 9, y + dy - 12),
                               max(6, radius // 3))
        for index in range(8):
            angle = index * math.tau / 8 + self.elapsed * .12
            root_x = x + int(math.cos(angle) * 53)
            root_y = y + int(math.sin(angle) * 22)
            pygame.draw.line(self.screen, (93, 70, 43), (x, y + 44),
                             (root_x, root_y + 30), 7)
        heart = (226, 206, 126) if awakened else (75, 88, 64)
        pygame.draw.circle(self.screen, (44, 66, 43), (x, y - 30), 17)
        pygame.draw.circle(self.screen, heart, (x, y - 30), 9 if awakened else 5)
        if awakened:
            self.text(self.screen, "DAS WALDHERZ", (x, y + 84), 10,
                      (231, 225, 179), "midtop", True)
    def draw_scan(self):
        # The old scanner rings and their full-screen markers are intentionally gone.
        return
    def draw_fireflies(self):
        cx, cy = self.camera
        for x, y, phase, speed in self.fireflies:
            sx = int(x - cx)
            sy = int(y - cy + math.sin(phase + self.elapsed * .7) * 4)
            if 0 <= sx < self.screen.get_width() and 0 <= sy < self.screen.get_height():
                if math.sin((phase + self.elapsed * .7) * 2) > .25:
                    pygame.draw.circle(self.screen, (191, 190, 113), (sx, sy), 2)
                    pygame.draw.circle(self.screen, (126, 145, 86), (sx, sy), 5, 1)

        # Slow drifting leaves are visible only in the first, densely wooded region.
        for x, y, phase, speed, size in self.leaves:
            sx, sy = int(x - cx), int(y - cy + math.sin(phase) * 5)
            if 0 <= sx < self.screen.get_width() and 0 <= sy < self.screen.get_height():
                leaf_rect = pygame.Rect(sx - int(size), sy - max(1, int(size * .55)),
                                        max(3, int(size * 2)), max(2, int(size)))
                pygame.draw.ellipse(self.screen, (153, 137, 74), leaf_rect)
                pygame.draw.line(self.screen, (205, 184, 112),
                                 (sx - int(size * .6), sy), (sx + int(size * .6), sy), 1)

    def draw_canopy_light(self):
        # Each region has its own restrained atmosphere pass.
        w, h = self.screen.get_size()
        zone = 0 if self.player["x"] < 1080 else 1 if self.player["x"] < 2140 else 2
        if zone == 0:
            light = rgba_surface((w, h))
            for index in range(5):
                travel = (self.elapsed * (9 + index * 2) + index * w * .23) % (w + 260) - 130
                top = int(-h * .08 + index * h * .045)
                points = [(int(travel), top), (int(travel + 70), top),
                          (int(travel + 230), h), (int(travel + 125), h)]
                pygame.draw.polygon(light, (214, 226, 166, 10 + index % 3 * 3), points)
            self.screen.blit(light, (0, 0))
        elif zone == 1:
            # Fine dust and spores float in the broken light of the old ruins.
            dust = rgba_surface((w, h))
            for index in range(42):
                x = int((index * 137 + self.elapsed * (5 + index % 4) * 4) % (w + 40)) - 20
                y = int((index * 83 + math.sin(self.elapsed * .7 + index) * 19) % h)
                alpha = 35 + int(30 * (0.5 + 0.5 * math.sin(self.elapsed + index)))
                pygame.draw.circle(dust, (194, 195, 145, alpha), (x, y), 1 + index % 2)
            self.screen.blit(dust, (0, 0))
        else:
            # Long, translucent fog banks drift above the Nebelsee shoreline.
            fog = rgba_surface((w, h))
            drift = self.elapsed * 8.0
            for index in range(5):
                band_y = int(h * (.26 + index * .145) + math.sin(self.elapsed * .22 + index) * 13)
                band_x = int((drift * (1 if index % 2 else -0.65) + index * w * .29) % (w + 340)) - 170
                pygame.draw.ellipse(fog, (183, 210, 192, 12 + index % 3 * 3),
                                    (band_x - 120, band_y - 22, 400, 68))
                pygame.draw.ellipse(fog, (201, 218, 198, 8),
                                    (band_x + 45, band_y - 8, 340, 42))
            self.screen.blit(fog, (0, 0))

    def draw_lighting(self):
        w, h = self.screen.get_size()
        for shrine in self.beacons:
            sx, sy = self.world_point(shrine["pos"])
            if -100 < sx < w + 100 and -120 < sy < h + 120:
                colour = "gold" if shrine["id"] in self.activated else "mint"
                self.glow((sx, sy - 18), colour, 0.62 if shrine["id"] in self.activated else 0.34)
        for npc in self.npcs:
            sx, sy = self.world_point(npc["pos"])
            if -80 < sx < w + 80 and -80 < sy < h + 80:
                self.glow((sx, sy - 20), "mint", 0.24)
        if len(self.activated) == len(self.beacons) and len(self.echoes) >= 4:
            hx, hy = self.world_point((3100, 1150))
            if -150 < hx < w + 150 and -170 < hy < h + 170:
                self.glow((hx, hy - 70), "gold", 1.15)
    def draw_world_event(self, event):
        x, y = self.world_point(event["pos"])
        pulse = 0.5 + 0.5 * math.sin(self.elapsed * 4.0 + event.get("pulse", 0.0))
        radius = int(20 + pulse * 8)
        self.glow((x, y), "mint" if event["name"] == "NACHTFLÜSTERN" else "gold", 0.58 + pulse * 0.28)
        pygame.draw.circle(self.screen, (218, 213, 147), (x, y), radius, 2)
        pygame.draw.circle(self.screen, (247, 237, 191), (x, y), max(3, radius // 4))
        for index in range(3):
            orbit = self.elapsed * (0.8 + index * 0.14) + index * math.tau / 3
            px = x + int(math.cos(orbit) * (radius + 12))
            py = y + int(math.sin(orbit) * (radius + 12))
            pygame.draw.circle(self.screen, (179, 207, 142), (px, py), 3)
        self.text(self.screen, event["name"], (x, y - 34), 10,
                  (245, 236, 190), "midbottom", True)

    def draw_atmosphere(self):
        w, h = self.screen.get_size()
        daylight = max(0.0, math.sin((self.world_clock - 6.0) / 24.0 * math.tau))
        darkness = int((1.0 - daylight) * 118)
        if darkness > 4:
            shade = rgba_surface((w, h))
            shade.fill((5, 10, 20, darkness))
            self.screen.blit(shade, (0, 0))
        if self.weather in ("rain", "storm"):
            rain = rgba_surface((w, h))
            strength = 112 if self.weather == "rain" else 178
            for index in range(strength):
                x = int((index * 83 + self.elapsed * (260 + index % 4 * 24)) % (w + 80)) - 40
                y = int((index * 47 + self.elapsed * (440 + index % 3 * 30)) % (h + 60)) - 30
                pygame.draw.line(rain, (174, 193, 205, 85 if self.weather == "rain" else 116),
                                 (x, y), (x - 5, y + 15), 1)
            self.screen.blit(rain, (0, 0))
        elif self.weather == "fog":
            fog = rgba_surface((w, h))
            for index in range(7):
                x = int((index * 211 + self.elapsed * (18 if index % 2 else -12)) % (w + 420)) - 210
                y = int(h * (0.18 + (index % 4) * 0.2) + math.sin(self.elapsed * .25 + index) * 18)
                pygame.draw.ellipse(fog, (192, 207, 189, 24),
                                    (x - 160, y - 24, 430, 88))
            self.screen.blit(fog, (0, 0))
        if self.lightning > 0:
            flash = rgba_surface((w, h))
            flash.fill((221, 231, 236, int(115 * self.lightning)))
            self.screen.blit(flash, (0, 0))

    def draw_world(self):
        self.draw_ground()
        cx, cy = self.camera
        w, h = self.screen.get_size()
        queue = []
        for obstacle in self.obstacles:
            rect = obstacle["rect"]
            if (rect.right < cx - 120 or rect.left > cx + w + 120 or
                    rect.bottom < cy - 170 or rect.top > cy + h + 120):
                continue
            queue.append((rect.bottom, "obstacle", obstacle))
        for node in self.gather_nodes:
            if node["id"] not in self.collected:
                if node["type"] == "echo" and self.scan_t <= 0:
                    continue
                nx, ny = node["pos"]
                if -45 < nx - cx < w + 45 and -45 < ny - cy < h + 45:
                    queue.append((ny + 10, "resource", node))
        for shrine in self.beacons:
            sx, sy = shrine["pos"]
            if -100 < sx - cx < w + 100 and -120 < sy - cy < h + 120:
                queue.append((sy + 26, "shrine", shrine))
        for landmark in self.landmarks:
            lx, ly = landmark["pos"]
            if -150 < lx - cx < w + 150 and -170 < ly - cy < h + 170:
                queue.append((ly + 30, "landmark", landmark))
        for npc in self.npcs:
            nx, ny = npc["pos"]
            if -80 < nx - cx < w + 80 and -80 < ny - cy < h + 80:
                queue.append((ny + 28, "npc", npc))
        for cave in self.caves:
            ex, ey = cave["pos"]
            if -100 < ex - cx < w + 100 and -100 < ey - cy < h + 100:
                queue.append((ey + 25, "cave", cave))
        if self.scan_t > 0:
            for cache in self.secret_caches:
                if cache["id"] not in self.found_secrets:
                    ex, ey = cache["pos"]
                    if -45 < ex - cx < w + 45 and -45 < ey - cy < h + 45:
                        queue.append((ey + 12, "secret", cache))
        for animal in self.animals:
            if -55 < animal["x"] - cx < w + 55 and -55 < animal["y"] - cy < h + 55:
                queue.append((animal["y"] + 17, "animal", animal))
        if self.world_event and self.scan_t > 0:
            ex, ey = self.world_event["pos"]
            if -70 < ex - cx < w + 70 and -70 < ey - cy < h + 70:
                queue.append((ey + 12, "event", self.world_event))
        if -180 < 3100 - cx < w + 180 and -210 < 1150 - cy < h + 210:
            queue.append((1230, "heart", None))
        queue.append((self.player["y"] + 32, "player", None))

        for _, kind, obj in sorted(queue, key=lambda item: item[0]):
            if kind == "obstacle":
                self.draw_obstacle(obj)
            elif kind == "resource":
                self.draw_resource_node(obj)
            elif kind == "shrine":
                self.draw_beacon(obj)
            elif kind == "landmark":
                self.draw_landmark(obj)
            elif kind == "npc":
                self.draw_npc(obj)
            elif kind == "cave":
                self.draw_cave_entrance(obj)
            elif kind == "secret":
                self.draw_secret_cache(obj)
            elif kind == "animal":
                self.draw_animal(obj)
            elif kind == "event":
                self.draw_world_event(obj)
            elif kind == "heart":
                self.draw_portal()
            else:
                self.draw_person((self.player["x"], self.player["y"]),
                                 (46, 107, 130), (37, 47, 61),
                                 self.player["walk"], self.player["face"], True)
        for particle in self.particles:
            particle.draw(self.screen, self.camera)
        self.draw_fireflies()
        self.draw_canopy_light()
        self.draw_atmosphere()
        self.draw_lighting()
        self.draw_echo_reveals()

    def draw_echo_reveals(self):
        if self.scan_t <= 0:
            return
        pulse = 1.0 + 0.12 * math.sin(self.elapsed * 7.0)
        for node in self.gather_nodes:
            if node["type"] != "echo" or node["id"] in self.collected:
                continue
            sx, sy = self.world_point(node["pos"])
            if -36 < sx < self.screen.get_width() + 36 and -36 < sy < self.screen.get_height() + 36:
                radius = int(24 * pulse)
                self.glow((sx, sy - 8), "echo", 0.82)
                pygame.draw.circle(self.screen, (163, 221, 224), (sx, sy - 8), radius, 2)
                self.text(self.screen, "ECHO", (sx, sy - 40), 11,
                          (213, 239, 223), "midbottom", True)
        for cache in self.secret_caches:
            if cache["id"] in self.found_secrets:
                continue
            sx, sy = self.world_point(cache["pos"])
            if -36 < sx < self.screen.get_width() + 36 and -36 < sy < self.screen.get_height() + 36:
                radius = int(20 * pulse)
                self.glow((sx, sy - 7), "gold", .64)
                pygame.draw.circle(self.screen, (231, 207, 143), (sx, sy - 7), radius, 2)
                self.text(self.screen, "TRUHE", (sx, sy - 34), 10,
                          (243, 224, 177), "midbottom", True)

    def draw_minimap(self):
        w, h = self.screen.get_size()
        scale = self.ui_scale
        box_w = int(230 * scale)
        box_h = int(154 * scale)
        x = w - box_w - int(22 * scale)
        y = h - box_h - int(22 * scale)
        self.panel((x, y, box_w, box_h), 232, (143, 157, 104))
        inner = pygame.Rect(x + 12, y + 25, box_w - 24, box_h - 38)
        colours = ((48, 82, 49), (70, 82, 57), (43, 76, 70))
        for index, zone in enumerate(ZONES):
            left = inner.x + int(inner.w * zone["x"] / WORLD[0])
            width = max(1, int(inner.w * zone["w"] / WORLD[0]))
            pygame.draw.rect(self.screen, colours[index], (left, inner.y, width, inner.h))
        for band in range(7):
            py = inner.y + int((band + .5) * inner.h / 7)
            points = []
            for step in range(25):
                px = inner.x + int(step * (inner.w - 1) / 24)
                wave = int(math.sin(step * .43 + band) * 2)
                points.append((px, py + wave))
            pygame.draw.lines(self.screen, (81, 109, 72), False, points, 1)

        def mini_project(position):
            return (inner.x + int(position[0] / WORLD[0] * inner.w),
                    inner.y + int(position[1] / WORLD[1] * inner.h))

        river = []
        for wy in range(120, WORLD[1] - 80, 45):
            wx = 1740 + math.sin(wy * .0035) * 118 + math.sin(wy * .009) * 28
            river.append(mini_project((wx, wy)))
        pygame.draw.lines(self.screen, (34, 61, 58), False, river, 4)
        pygame.draw.lines(self.screen, (92, 143, 127), False, river, 2)
        # A second, thinner creek winds through the first region.
        creek = []
        for wy in range(80, 2240, 55):
            wx = 410 + math.sin(wy * .0038) * 126 + math.sin(wy * .0105) * 34
            creek.append(mini_project((wx, wy)))
        pygame.draw.lines(self.screen, (29, 66, 59), False, creek, 3)
        pygame.draw.lines(self.screen, (94, 148, 122), False, creek, 1)
        route = [(500, 1150), (620, 540), (920, 1020), (1560, 1540),
                 (1850, 1130), (2580, 650), (2800, 1050), (3100, 1150)]
        route_points = [mini_project(point) for point in route]
        pygame.draw.lines(self.screen, (43, 48, 35), False, route_points, 5)
        pygame.draw.lines(self.screen, (185, 157, 105), False, route_points, 2)

        for shrine in self.beacons:
            bx, by = mini_project(shrine["pos"])
            colour = (232, 215, 151) if shrine["id"] in self.activated else (199, 171, 111)
            pygame.draw.circle(self.screen, (21, 37, 27), (bx, by), 6)
            pygame.draw.circle(self.screen, colour, (bx, by), 4, 2)
        for landmark in self.landmarks:
            lx, ly = mini_project(landmark["pos"])
            colour = (229, 216, 154) if landmark["id"] in self.discovered_landmarks else (118, 151, 96)
            pygame.draw.circle(self.screen, colour, (lx, ly), 3, 1)
        for cave in self.caves:
            cx, cy = mini_project(cave["pos"])
            pygame.draw.circle(self.screen, (230, 205, 147), (cx, cy), 4, 1)
            pygame.draw.circle(self.screen, (230, 205, 147), (cx, cy), 1)
        for cache in self.secret_caches:
            if cache["id"] in self.found_secrets or self.scan_t > 0:
                sx, sy = mini_project(cache["pos"])
                pygame.draw.rect(self.screen, (225, 197, 131), (sx - 2, sy - 2, 5, 5))
        for npc in self.npcs:
            nx, ny = mini_project(npc["pos"])
            pygame.draw.circle(self.screen, (136, 194, 180), (nx, ny), 2)
        for node in self.gather_nodes:
            if node["type"] != "echo":
                continue
            if node["id"] not in self.collected and self.scan_t <= 0:
                continue
            ex, ey = mini_project(node["pos"])
            pygame.draw.circle(self.screen, (165, 226, 225), (ex, ey), 3)

        px, py = mini_project((self.player["x"], self.player["y"]))
        pulse = 4 + int(1.5 * math.sin(self.elapsed * 5))
        pygame.draw.circle(self.screen, (243, 237, 199), (px, py), pulse + 2, 1)
        pygame.draw.circle(self.screen, (255, 247, 215), (px, py), 2)
        fx, fy = self.player["face"]
        pygame.draw.line(self.screen, (255, 242, 194), (px, py),
                         (px + int(fx * 7), py + int(fy * 7)), 1)
        self.text(self.screen, "ATLAS  ·  M", (x + 13, y + 7), 9,
                  (213, 214, 174), bold=True)
    def draw_hud(self):
        w, h = self.screen.get_size()
        scale = self.ui_scale
        card_w = int(300 * scale)
        self.panel((int(18 * scale), int(18 * scale), card_w, int(88 * scale)),
                   218, (143, 157, 104))
        self.text(self.screen, "DIE LEBENDE EXPEDITION", (int(34 * scale), int(30 * scale)),
                  9, (206, 211, 166), bold=True)
        current_zone = 0 if self.player["x"] < 1080 else 1 if self.player["x"] < 2140 else 2
        zone_label = ZONES[current_zone]["name"]
        zone_discoveries = sum(1 for landmark in self.landmarks
                               if landmark["zone"] == current_zone
                               and landmark["id"] in self.discovered_landmarks)
        zone_total = sum(1 for landmark in self.landmarks if landmark["zone"] == current_zone)
        subtitle = (f"{zone_label}  ·  {zone_discoveries}/{zone_total} ORTE"
                    if zone_total else zone_label)
        self.text(self.screen, subtitle,
                  (int(34 * scale), int(49 * scale)), 12, (243, 238, 208), bold=True)
        weather_name = {"clear": "KLAR", "rain": "REGEN", "fog": "NEBEL", "storm": "GEWITTER"}.get(self.weather, "KLAR")
        self.text(self.screen, f"{self.clock_label()}  ·  {weather_name}",
                  (int(34 * scale), int(66 * scale)), 9, (195, 207, 167), bold=True)
        track = pygame.Rect(int(34 * scale), int(78 * scale), int(236 * scale), int(7 * scale))
        pygame.draw.rect(self.screen, (35, 51, 35), track, border_radius=4)
        fill = track.copy()
        progress = (len(self.activated) + len(self.echoes)) / 7.0
        fill.width = int(track.width * progress)
        pygame.draw.rect(self.screen, (165, 184, 116), fill, border_radius=4)
        self.text(self.screen, f"{len(self.activated)}/3 · {len(self.echoes)}/4",
                  (track.right + int(9 * scale), track.y - int(5 * scale)),
                  9, (230, 222, 181), bold=True)

        stamina_w = int(205 * scale)
        sx = w - stamina_w - int(20 * scale)
        self.panel((sx, int(18 * scale), stamina_w, int(94 * scale)),
                   218, (143, 157, 104))
        self.text(self.screen, "AUSDAUER", (sx + int(14 * scale), int(29 * scale)),
                  9, (208, 211, 170), bold=True)
        bar = pygame.Rect(sx + int(14 * scale), int(51 * scale),
                          stamina_w - int(28 * scale), int(9 * scale))
        pygame.draw.rect(self.screen, (35, 49, 34), bar, border_radius=5)
        fill = bar.copy()
        fill.width = int(bar.width * self.player["stamina"] / 100)
        pygame.draw.rect(self.screen, (169, 187, 120), fill, border_radius=5)
        self.text(self.screen, "FOKUS", (sx + int(14 * scale), int(68 * scale)),
                  8, (198, 208, 169), bold=True)
        focus_bar = pygame.Rect(sx + int(14 * scale), int(82 * scale),
                                stamina_w - int(28 * scale), int(7 * scale))
        pygame.draw.rect(self.screen, (35, 49, 34), focus_bar, border_radius=4)
        focus_fill = focus_bar.copy()
        focus_fill.width = int(focus_bar.width * self.focus / 100.0)
        pygame.draw.rect(self.screen, (135, 174, 189), focus_fill, border_radius=4)

        pouch_w = int(400 * scale)
        pouch_h = int(58 * scale)
        pouch_x = int(18 * scale)
        pouch_y = h - pouch_h - int(20 * scale)
        self.panel((pouch_x, pouch_y, pouch_w, pouch_h), 224, (143, 157, 104))
        items = (("wood", "HOLZ", (176, 128, 78)),
                 ("stone", "STEIN", (154, 164, 146)),
                 ("herb", "KRAUT", (133, 171, 100)),
                 ("seed", "SAMEN", (205, 190, 124)))
        gap = pouch_w // 4
        for i, (key, label, colour) in enumerate(items):
            ix = pouch_x + int((i + .5) * gap)
            pygame.draw.circle(self.screen, colour, (ix - int(15 * scale), pouch_y + pouch_h // 2), int(6 * scale))
            self.text(self.screen, label, (ix, pouch_y + int(10 * scale)),
                      8, (203, 208, 169), bold=True)
            self.text(self.screen, str(self.resources[key]), (ix, pouch_y + int(29 * scale)),
                      13, (244, 240, 211), bold=True)

        target = self.nearest()
        if target and target[0] < 118:
            _, kind, obj = target
            action = {"resource": "SAMMELN", "landmark": "ORT ENTDECKEN",
                      "cave": "HÖHLE ERKUNDEN", "secret": "TRUHE ÖFFNEN",
                      "shrine": "RESONANZ STARTEN", "npc": "SPRECHEN",
                      "heart": "ZUM HERZBAUM"}.get(kind, "INTERAGIEREN")
            name = obj.get("name", "")
            if kind == "resource":
                name = {"wood": "Ast", "stone": "Stein", "herb": "Waldkraut",
                        "seed": "Licht-Samen", "echo": "Echosplitter"}[obj["type"]]
            prompt_w = int(350 * scale)
            prompt_h = int(57 * scale)
            prompt_x = (w - prompt_w) // 2
            prompt_y = h - prompt_h - int(20 * scale)
            self.panel((prompt_x, prompt_y, prompt_w, prompt_h), 232, (181, 173, 117))
            self.text(self.screen, "E  ·  " + action, (w // 2, prompt_y + int(8 * scale)),
                      9, (220, 214, 170), "midtop", True)
            self.text(self.screen, name, (w // 2, prompt_y + int(27 * scale)),
                      13, (245, 240, 210), "midtop", True)

        if self.banner_t > 0:
            banner_w = min(int(610 * scale), w - 40)
            bx = (w - banner_w) // 2
            self.panel((bx, int(118 * scale), banner_w, int(42 * scale)),
                       230, (151, 161, 106))
            self.text(self.screen, self.banner, (w // 2, int(139 * scale)),
                      10, (243, 238, 207), "center")

        active_quest = next((key for key, value in self.quest_state.items() if value == 1), None)
        if active_quest:
            quest_names = {"mira": "MIRA: 2 HOLZ / 3 KRAUT", "elian": "ELIAN: 3 STEIN / 2 SAMEN",
                           "warden": f"WALDHÜTER: {len(self.echoes)}/2 ECHOS · {len(self.solved_caves)}/1 HÖHLE"}
            self.text(self.screen, "AUFTRAG  ·  " + quest_names[active_quest],
                      (int(24 * scale), int(116 * scale)), 8, (236, 224, 172), bold=True)
        if self.world_event:
            self.text(self.screen, f"WALDZEICHEN  ·  {int(self.world_event['time_left'])}s",
                      (w - int(24 * scale), int(118 * scale)), 9, (222, 214, 164), "topright", True)
        self.draw_minimap()
        if self.show_fps:
            self.text(self.screen, str(int(self.clock.get_fps())) + " FPS",
                      (w - 12, h - 10), 9, (208, 216, 177), "bottomright")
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
        w, h = self.screen.get_size()
        shade = rgba_surface((w, h))
        shade.fill((3, 8, 7, 224))
        self.screen.blit(shade, (0, 0))
        self.text(self.screen, "ATLAS DES AETHERWALDES", (w // 2, 28),
                  30, (236, 235, 205), "midtop", True)
        self.text(self.screen, "Drei Regionen · wechselndes Wetter · deine Aufträge und Resonanzziele",
                  (w // 2, 69), 13, (177, 195, 154), "midtop")

        margin = max(20, int(w * .022))
        map_w = min(int(w * .68), int((h - 190) * WORLD[0] / WORLD[1]))
        map_h = int(map_w * WORLD[1] / WORLD[0])
        map_x, map_y = margin, 108
        map_panel = pygame.Rect(map_x, map_y, map_w, map_h)
        self.panel(map_panel, 246, (144, 166, 115))
        inner = pygame.Rect(map_x + 14, map_y + 48, map_w - 28, map_h - 62)
        layer = pygame.Surface(inner.size)
        layer.fill((36, 62, 43))
        zone_colours = ((63, 91, 53), (84, 89, 61), (52, 83, 78))
        for index, zone in enumerate(ZONES):
            left = int(zone["x"] / WORLD[0] * inner.w)
            width = max(1, int(zone["w"] / WORLD[0] * inner.w))
            pygame.draw.rect(layer, zone_colours[index], (left, 0, width, inner.h))
            for band in range(13):
                points = []
                base_y = int((band + .5) * inner.h / 13)
                for step in range(41):
                    px = int(step * (inner.w - 1) / 40)
                    wave = (math.sin(px * .021 + band * 1.25 + index) * 13 +
                            math.sin(px * .008 - band * .65) * 8)
                    py = int(clamp(base_y + wave, 2, inner.h - 2))
                    points.append((px, py))
                pygame.draw.lines(layer, (zone_colours[index][0] + 11,
                                          zone_colours[index][1] + 9,
                                          zone_colours[index][2] + 7), False, points, 1)

        # Low-detail forest marks show density without hiding paths or objectives.
        map_rng = random.Random(9204)
        for _ in range(180):
            wx = map_rng.randrange(40, WORLD[0] - 40)
            wy = map_rng.randrange(40, WORLD[1] - 40)
            px = int(wx / WORLD[0] * inner.w)
            py = int(wy / WORLD[1] * inner.h)
            tone = map_rng.choice(((39, 68, 42), (46, 76, 46), (53, 82, 54)))
            pygame.draw.circle(layer, tone, (px, py), map_rng.choice((2, 3, 4)))

        def project(position):
            return (int(position[0] / WORLD[0] * inner.w),
                    int(position[1] / WORLD[1] * inner.h))

        # Winding river and the real footpath route used by the game world.
        river = []
        for wy in range(100, WORLD[1] - 80, 16):
            wx = 1740 + math.sin(wy * .0035) * 118 + math.sin(wy * .009) * 28
            river.append(project((wx, wy)))
        pygame.draw.lines(layer, (34, 60, 59), False, river, max(8, int(map_w * .010)))
        pygame.draw.lines(layer, (75, 132, 125), False, river, max(3, int(map_w * .004)))
        creek = []
        for wy in range(80, WORLD[1] - 60, 18):
            wx = 410 + math.sin(wy * .0038) * 126 + math.sin(wy * .0105) * 34
            creek.append(project((wx, wy)))
        pygame.draw.lines(layer, (31, 62, 54), False, creek, max(4, int(map_w * .005)))
        pygame.draw.lines(layer, (96, 148, 120), False, creek, max(2, int(map_w * .002)))
        route = [(500, 1150), (620, 540), (920, 1020), (1560, 1540),
                 (1850, 1130), (2580, 650), (2800, 1050), (3100, 1150)]
        route_points = [project(point) for point in route]
        pygame.draw.lines(layer, (48, 49, 35), False, route_points, max(9, int(map_w * .012)))
        pygame.draw.lines(layer, (190, 163, 111), False, route_points, max(4, int(map_w * .005)))
        for index in range(1, 3):
            zx = int((1080 if index == 1 else 2140) / WORLD[0] * inner.w)
            for py in range(0, inner.h, 18):
                pygame.draw.line(layer, (133, 152, 109), (zx, py), (zx + 1, py + 7), 1)

        self.screen.blit(layer, inner.topleft)
        pygame.draw.rect(self.screen, (162, 181, 127), inner, 2, border_radius=4)

        # Large region names, aligned to the actual landscape.
        for zone, world_centre in zip(ZONES, ((520, 265), (1600, 260), (2670, 265))):
            zx, zy = project(world_centre)
            label = self.font(max(13, int(map_w * .020)), True).render(zone["name"], True,
                                                                          (226, 225, 178))
            label.set_alpha(205)
            self.screen.blit(label, label.get_rect(center=(inner.x + zx, inner.y + zy)))

        # Compass and landmark icons.
        compass_x, compass_y = inner.right - 28, inner.y + 28
        pygame.draw.polygon(self.screen, (224, 215, 162),
                            [(compass_x, compass_y - 15), (compass_x - 6, compass_y + 4),
                             (compass_x, compass_y), (compass_x + 6, compass_y + 4)])
        self.text(self.screen, "N", (compass_x, compass_y - 29), 11,
                  (239, 230, 187), "midbottom", True)
        self.map_pin_rects = {}
        self.map_row_rects = {}
        for shrine in self.beacons:
            sx, sy = project(shrine["pos"])
            point = (inner.x + sx, inner.y + sy)
            active = shrine["id"] in self.activated
            colour = (233, 215, 147) if active else (202, 177, 112)
            pygame.draw.circle(self.screen, (28, 43, 30), point, 15)
            pygame.draw.circle(self.screen, colour, point, 11, 2)
            rune = [(point[0], point[1] - 7), (point[0] + 7, point[1]),
                    (point[0], point[1] + 7), (point[0] - 7, point[1])]
            pygame.draw.polygon(self.screen, colour, rune, 2)
            self.map_pin_rects[shrine["id"]] = pygame.Rect(point[0] - 17, point[1] - 17, 34, 34)

        self.map_landmark_rects = {}
        for landmark in self.landmarks:
            lx, ly = project(landmark["pos"])
            point = (inner.x + lx, inner.y + ly)
            discovered = landmark["id"] in self.discovered_landmarks
            colour = (227, 213, 147) if discovered else (123, 157, 101)
            pygame.draw.circle(self.screen, (25, 43, 30), point, 8)
            pygame.draw.circle(self.screen, colour, point, 5, 2)
            if not discovered:
                self.text(self.screen, "?", point, 8, (224, 229, 190), "center", True)
            else:
                self.text(self.screen, landmark["name"], (point[0] + 8, point[1] - 5),
                          7, (235, 228, 185), "midleft", True)
            self.map_landmark_rects[landmark["id"]] = pygame.Rect(point[0] - 9, point[1] - 9, 18, 18)

        self.map_cave_rects = {}
        for cave in self.caves:
            cx, cy = project(cave["pos"])
            point = (inner.x + cx, inner.y + cy)
            discovered = cave["id"] in self.discovered_caves
            pygame.draw.circle(self.screen, (24, 36, 31), point, 8)
            pygame.draw.circle(self.screen, (203, 185, 133), point, 5, 2)
            self.text(self.screen, "H" if discovered else "?",
                      point, 7, (239, 224, 177), "center", True)
            self.map_cave_rects[cave["id"]] = pygame.Rect(point[0] - 9, point[1] - 9, 18, 18)

        for cache in self.secret_caches:
            if cache["id"] in self.found_secrets or self.scan_t > 0:
                sx, sy = project(cache["pos"])
                point = (inner.x + sx, inner.y + sy)
                pygame.draw.rect(self.screen, (224, 196, 128),
                                 (point[0] - 3, point[1] - 3, 6, 6))

        for npc in self.npcs:
            nx, ny = project(npc["pos"])
            pygame.draw.circle(self.screen, (26, 39, 36), (inner.x + nx, inner.y + ny), 8)
            pygame.draw.circle(self.screen, (150, 203, 195), (inner.x + nx, inner.y + ny), 4)

        for node in self.gather_nodes:
            if node["type"] != "echo":
                continue
            if node["id"] not in self.collected and self.scan_t <= 0:
                continue
            nx, ny = project(node["pos"])
            pos = (inner.x + nx, inner.y + ny)
            colour = (128, 222, 230) if node["id"] not in self.collected else (225, 231, 183)
            pygame.draw.polygon(self.screen, colour,
                                [(pos[0], pos[1] - 6), (pos[0] + 5, pos[1]),
                                 (pos[0], pos[1] + 6), (pos[0] - 5, pos[1])])
        px, py = project((self.player["x"], self.player["y"]))
        player_point = (inner.x + px, inner.y + py)
        pulse = 8 + int(2 * math.sin(self.elapsed * 5.0))
        pygame.draw.circle(self.screen, (240, 233, 195), player_point, pulse, 2)
        pygame.draw.circle(self.screen, (250, 244, 215), player_point, 4)
        fx, fy = self.player["face"]
        pygame.draw.line(self.screen, (252, 239, 190), player_point,
                         (player_point[0] + int(fx * 18), player_point[1] + int(fy * 18)), 2)

        # Right-hand mission panel.
        side_x = map_panel.right + 18
        side_w = w - side_x - margin
        side = pygame.Rect(side_x, map_y, side_w, map_h)
        self.panel(side, 246, (144, 166, 115))
        self.text(self.screen, "DEINE RESONANZREISE", (side.x + 22, side.y + 22),
                  18, (231, 229, 193), "topleft", True)
        self.text(self.screen, "Wähle einen Schrein auf der Karte oder hier.",
                  (side.x + 22, side.y + 55), 11, (184, 197, 159), "topleft")

        row_y = side.y + 91
        self.map_row_rects = {}
        for shrine in self.beacons:
            row = pygame.Rect(side.x + 14, row_y, side.w - 28, 62)
            self.map_row_rects[shrine["id"]] = row
            selected = shrine["id"] == self.map_focus
            active = shrine["id"] in self.activated
            row_colour = (49, 72, 49) if selected else (29, 48, 36)
            pygame.draw.rect(self.screen, row_colour, row, border_radius=7)
            pygame.draw.rect(self.screen, (174, 189, 132) if selected else (85, 112, 78),
                             row, 2 if selected else 1, border_radius=7)
            found = sum(1 for node in self.gather_nodes
                        if node["type"] == "echo" and node.get("zone") == shrine["zone"]
                        and node["id"] in self.echoes)
            status = "ERWECKT" if active else (
                "PRÜFUNG BEREIT" if found >= shrine["echo_need"] else
                f"{found}/{shrine['echo_need']} ECHOS")
            status_colour = (211, 218, 165) if active else (170, 205, 196)
            self.text(self.screen, ZONES[shrine["zone"]]["name"], (row.x + 12, row.y + 8),
                      9, (174, 190, 150), "topleft", True)
            self.text(self.screen, shrine["name"], (row.x + 12, row.y + 26),
                      13, (239, 237, 207), "topleft", True)
            self.text(self.screen, status, (row.right - 12, row.y + 29),
                      9, status_colour, "topright", True)
            row_y += 70

        focus = self.beacons[max(0, min(len(self.beacons) - 1, self.map_focus))]
        focus_found = sum(1 for node in self.gather_nodes
                          if node["type"] == "echo" and node.get("zone") == focus["zone"]
                          and node["id"] in self.echoes)
        distance = int(dist((self.player["x"], self.player["y"]), focus["pos"]))
        info_y = row_y + 2
        self.text(self.screen, "AUSGEWÄHLTES ZIEL", (side.x + 22, info_y),
                  10, (182, 198, 155), "topleft", True)
        self.text(self.screen, focus["name"], (side.x + 22, info_y + 22),
                  15, (240, 235, 202), "topleft", True)
        self.text(self.screen, f"Echo-Spuren: {focus_found}/{focus['echo_need']}",
                  (side.x + 22, info_y + 48), 11, (190, 211, 188), "topleft")
        self.text(self.screen, f"Entfernung: {distance} m",
                  (side.x + 22, info_y + 68), 11, (190, 211, 188), "topleft")
        daemmerhain_found = len(self.discovered_landmarks)
        self.text(self.screen, f"DÄMMERHAIN-GEHEIMNISSE: {daemmerhain_found}/3 ENTDECKT",
                  (side.x + 22, info_y + 94), 10, (210, 218, 172), "topleft", True)
        self.text(self.screen, f"HÖHLEN: {len(self.discovered_caves)}/2  ·  VERBORGENE TRUHEN: {len(self.found_secrets)}/3",
                  (side.x + 22, info_y + 111), 9, (195, 208, 171), "topleft", True)
        if self.map_landmark_focus is not None:
            selected_landmark = next((item for item in self.landmarks
                                      if item["id"] == self.map_landmark_focus), None)
            if selected_landmark:
                known = selected_landmark["id"] in self.discovered_landmarks
                self.text(self.screen, "MARKIERTER ENTDECKUNGSORT",
                          (side.x + 22, info_y + 119), 9, (190, 204, 157), "topleft", True)
                place_name = selected_landmark["name"] if known else "UNBEKANNTER WALDORT"
                self.text(self.screen, place_name, (side.x + 22, info_y + 137),
                          12, (237, 232, 198), "topleft", True)
                description = (selected_landmark["lore"] if known
                               else "Erkunde diese Stelle in Dämmerhain und drücke E.")
                self.text(self.screen, description[:62], (side.x + 22, info_y + 158),
                          9, (190, 205, 171), "topleft")
        if side.bottom - info_y > 132:
            legend_y = side.bottom - 72
            pygame.draw.circle(self.screen, (239, 233, 190), (side.x + 26, legend_y + 3), 5, 2)
            self.text(self.screen, "Du", (side.x + 39, legend_y - 5), 10, C["white"], "topleft")
            pygame.draw.circle(self.screen, (219, 194, 131), (side.x + 95, legend_y + 3), 6, 2)
            self.text(self.screen, "Schrein", (side.x + 108, legend_y - 5), 10, C["white"], "topleft")
            pygame.draw.circle(self.screen, (150, 203, 195), (side.x + 193, legend_y + 3), 4)
            self.text(self.screen, "NPC", (side.x + 205, legend_y - 5), 10, C["white"], "topleft")
            self.text(self.screen, "Rauten: Echos  ·  Kreise: Entdeckungsorte",
                      (side.x + 22, legend_y + 25), 9, (187, 204, 176), "topleft")

        self.text(self.screen, "M / ESC  ·  KARTE SCHLIESSEN     KLICK  ·  ZIEL AUSWÄHLEN",
                  (w // 2, h - 28), 11, (201, 211, 180), "midtop", True)

    def click_map(self, position):
        for shrine_id, rect in self.map_row_rects.items():
            if rect.collidepoint(position):
                self.map_focus = shrine_id
                self.map_landmark_focus = None
                self.audio.play("button1")
                return
        for landmark_id, rect in self.map_landmark_rects.items():
            if rect.collidepoint(position):
                self.map_landmark_focus = landmark_id
                self.audio.play("button1")
                return
        for shrine_id, rect in self.map_pin_rects.items():
            if rect.collidepoint(position):
                self.map_focus = shrine_id
                self.map_landmark_focus = None
                self.audio.play("button1")
                return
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
        lines = [
            "DIE NEUE MISSION",
            "Erkunde Dämmerhain, Moosruinen und Nebelsee.",
            "Finde vier Echosplitter mit dem Echosucher.",
            "Jeder Schrein benötigt die Echos seiner Region.",
            "",
            "DIE RESONANZPRÜFUNGEN",
            "Merke dir die aufleuchtenden Runen und wiederhole sie.",
            "Die Folgen werden von Region zu Region länger.",
            "",
            "HÖHLEN UND GEHEIMNISSE",
            "Lies die Wandinschrift und aktiviere Runen in ihrer Reihenfolge.",
            "Q  ·  ECHOSUCHER FINDET AUCH VERBORGENE TRUHEN",
            "Tiere streifen durch den Wald und fliehen, wenn du dich näherst.",
            "E  ·  INTERAGIEREN   WASD  ·  BEWEGEN",
            "M  ·  ATLAS          TAB  ·  INVENTAR"
        ]
        self.draw_lines("WALDTAGEBUCH", lines,
                        "Die Seiten füllen sich, während du den Wald erkundest.")
    def draw_status(self):
        lines = [
            "DEIN RUCKSACK",
            "ECHOSPLITTER  " + str(len(self.echoes)) + " / 4",
            "RESONANZEN    " + str(len(self.activated)) + " / 3",
            "",
            "OPTIONALE FUNDSTÜCKE",
            "HOLZ          " + str(self.resources["wood"]),
            "STEINE        " + str(self.resources["stone"]),
            "KRÄUTER       " + str(self.resources["herb"]),
            "LICHT-SAMEN   " + str(self.resources["seed"]),
            "MATERIALIEN   " + str(len(self.collected)) + " / " + str(len(self.gather_nodes)),
            "ZEIT          " + f"{int(self.play_time // 60):02d}:{int(self.play_time % 60):02d}",
            "",
            "F5  ·  SPIELSTAND SICHERN"
        ]
        self.draw_lines("INVENTAR", lines, "Dein Rucksack und dein Fortschritt.")
    def draw(self):
        # Compatibility entry point; all screens use the new renderer.
        self.render()
    def draw_slider(self, label, key, value, x, y, width):
        self.text(self.screen, label, (x, y - int(25 * self.ui_scale)),
                  11, (230, 229, 196), bold=True)
        track = pygame.Rect(x, y, width, max(7, int(10 * self.ui_scale)))
        pygame.draw.rect(self.screen, (36, 54, 37), track, border_radius=6)
        fill = track.copy()
        fill.width = int(track.width * value)
        pygame.draw.rect(self.screen, (164, 185, 116), fill, border_radius=6)
        knob_x = track.x + int(track.w * value)
        pygame.draw.circle(self.screen, (225, 222, 178), (knob_x, track.centery), int(9 * self.ui_scale))
        pygame.draw.circle(self.screen, (79, 99, 57), (knob_x, track.centery), int(9 * self.ui_scale), 2)
        self.text(self.screen, str(int(value * 100)) + "%", (track.right + int(18 * self.ui_scale),
                  track.centery), 10, (226, 226, 195), "midleft")
        self.settings_widgets[key] = pygame.Rect(track.x - 8, track.y - int(18 * self.ui_scale),
                                                  track.w + 16, int(46 * self.ui_scale))

    def draw_settings(self):
        self.draw_menu_art()
        w, h = self.screen.get_size()
        scale = self.ui_scale
        shade = rgba_surface((w, h))
        shade.fill((5, 12, 7, 172))
        self.screen.blit(shade, (0, 0))
        panel_w = min(int(760 * scale), w - 50)
        panel_h = min(int(620 * scale), h - 40)
        rect = pygame.Rect((w - panel_w) // 2, (h - panel_h) // 2, panel_w, panel_h)
        self.panel(rect, 246, (151, 166, 111))
        self.text(self.screen, "EINSTELLUNGEN", (w // 2, rect.y + int(32 * scale)),
                  25, (231, 230, 194), "midtop", True)
        self.text(self.screen, "Stelle Musik, Effekte und Spielkomfort ein.",
                  (w // 2, rect.y + int(72 * scale)), 10,
                  (198, 208, 174), "midtop")
        self.settings_widgets = {}
        slider_x = rect.x + int(90 * scale)
        slider_w = rect.width - int(220 * scale)
        self.draw_slider("MUSIKLAUTSTÄRKE", "music", self.audio.music_volume,
                         slider_x, rect.y + int(155 * scale), slider_w)
        self.draw_slider("SOUND-EFFEKTE", "sfx", self.audio.sfx_volume,
                         slider_x, rect.y + int(245 * scale), slider_w)

        row_y = rect.y + int(330 * scale)
        mute_rect = pygame.Rect(slider_x, row_y, int(235 * scale), int(46 * scale))
        tut_rect = pygame.Rect(slider_x + int(250 * scale), row_y,
                               int(220 * scale), int(46 * scale))
        full_rect = pygame.Rect(slider_x + int(485 * scale), row_y,
                                int(150 * scale), int(46 * scale))
        self.draw_button("TON " + ("AN" if not self.audio.muted else "AUS"),
                         mute_rect, selected=self.audio.muted)
        self.draw_button("TUTORIAL " + ("AN" if self.tutorial else "AUS"),
                         tut_rect, selected=self.tutorial)
        self.draw_button("VOLLBILD " + ("AN" if self.fullscreen else "AUS"),
                         full_rect, selected=self.fullscreen)
        self.settings_widgets.update({"mute": mute_rect, "tutorial": tut_rect,
                                      "fullscreen": full_rect})

        test_rect = pygame.Rect(slider_x, rect.bottom - int(112 * scale),
                                int(250 * scale), int(48 * scale))
        back_rect = pygame.Rect(rect.right - int(205 * scale),
                                rect.bottom - int(112 * scale),
                                int(150 * scale), int(48 * scale))
        self.draw_button("TESTTON", test_rect, selected=False)
        self.draw_button("ZURÜCK", back_rect, selected=False)
        self.settings_widgets.update({"test": test_rect, "back": back_rect})
        status = self.audio.status
        self.text(self.screen, status[:88], (slider_x, rect.bottom - int(44 * scale)),
                  9, (205, 208, 177))

    def draw_loading(self):
        self.draw_menu_art()
        w, h = self.screen.get_size()
        shade = rgba_surface((w, h))
        shade.fill((4, 12, 6, 165))
        self.screen.blit(shade, (0, 0))
        self.text(self.screen, "DIE WELT ERWACHT", (w // 2, int(h * .42)),
                  22, (234, 232, 190), "midtop", True)
        lines = ("Die Wege werden sichtbar ...", "Der Wald erinnert sich ...",
                 "Die Schreine warten ...")
        line = lines[min(2, int(self.loading_t * 1.8))]
        self.text(self.screen, line, (w // 2, int(h * .50)),
                  11, (212, 218, 177), "midtop")
        bar = pygame.Rect(w // 2 - int(180 * self.ui_scale),
                          int(h * .61), int(360 * self.ui_scale), int(8 * self.ui_scale))
        pygame.draw.rect(self.screen, (35, 52, 35), bar, border_radius=4)
        fill = bar.copy()
        fill.width = int(bar.width * clamp(self.loading_t / 1.65, 0, 1))
        pygame.draw.rect(self.screen, (174, 187, 123), fill, border_radius=4)

    def finish_loading(self):
        self.center_camera()
        if self.loading_action == "new" and self.tutorial and not self.tutorial_done:
            self.tutorial_page = 0
            self.state = "tutorial"
        else:
            self.state = "playing"
        self.timer = 0.0

    def draw_tutorial(self):
        w, h = self.screen.get_size()
        scale = self.ui_scale
        shade = rgba_surface((w, h))
        shade.fill((3, 10, 7, 190))
        self.screen.blit(shade, (0, 0))
        panel_w = min(int(920 * scale), w - 44)
        panel_h = min(int(590 * scale), h - 44)
        rect = pygame.Rect((w - panel_w) // 2, (h - panel_h) // 2,
                           panel_w, panel_h)
        self.panel(rect, 250, (163, 181, 126))
        pages = [
            ("DIE STILLE IST NICHT NATÜRLICH",
             "Der Aetherwald verändert sich. Drei Regionen, drei Hüter und drei Schreine sind durch ein altes Geheimnis verbunden. Du musst Spuren lesen, Vorräte planen und entscheiden, welchem Hinweis du folgst.",
             "DEIN ZIEL", "Erfülle die regionalen Aufträge und finde heraus, was den Wald zerreißt."),
            ("DER WALD ZEIGT NICHT ALLES",
             "Q aktiviert den Echosucher. Er kostet 22 Fokus und zeigt Echos, verborgene Kisten und zeitlich begrenzte Waldzeichen für kurze Zeit. Fokus regeneriert langsam; schlechtes Wetter bremst ihn.",
             "ECHOSUCHER", "Q  ·  6 Sekunden sichtbar  ·  8 Sekunden Abklingzeit  ·  22 Fokus"),
            ("VERDIENE DIR DIE RESONANZ",
             "Ein Schrein öffnet sich erst nach dem Auftrag seines Hüters und den benötigten regionalen Echos. Die Runenfolgen werden länger: vier, sechs und acht Zeichen. Fehler bedeuten einen neuen Versuch.",
             "RESONANZPRÜFUNG", "Merke dir die Folge  ·  Pfeiltasten oder Runenfelder anklicken"),
            ("ZEIT UND WETTER ÄNDERN ALLES",
             "Ein kompletter Tag dauert sechs Minuten. Regen, Nebel und Gewitter verändern Sicht, Bewegung und Tierverhalten. Menschen gehen ihren Tagesrouten nach und kehren nachts nach Hause zurück.",
             "LEBENDIGE WELT", "Der HUD zeigt Uhrzeit und Wetter  ·  Plane deine Wege"),
            ("DIE HÜTER BRAUCHEN DICH",
             "Mira benötigt 2 Holz und 3 Kräuter. Elian braucht 3 Steine und 2 Licht-Samen. Der Waldhüter verlangt 2 Echos und eine gelöste Höhle. Mit E sprichst du; die Buchstaben erscheinen nacheinander.",
             "REGIONALE AUFTRÄGE", "E  ·  Sprechen, Vorräte abgeben und Orte entdecken"),
            ("SIGNALE VERSCHWINDEN WIEDER",
             "Höhlen enthalten längere Runenrätsel. Tiere ruhen und suchen Nahrung. Seltene Waldzeichen bleiben nur kurz: aktiviere Q, finde das Signal und erreiche es rechtzeitig. Die Karte hilft dir bei der Orientierung.",
             "LOS GEHT'S", "WASD  ·  Bewegen  ·  SHIFT  ·  Sprinten  ·  M  ·  Atlas  ·  J  ·  Tagebuch")
        ]
        title, body, tag, controls = pages[self.tutorial_page]
        page_count = len(pages)
        self.text(self.screen, "EINFÜHRUNG  ·  " + str(self.tutorial_page + 1) + " / " + str(page_count),
                  (rect.x + int(42 * scale), rect.y + int(30 * scale)),
                  11, (202, 216, 170), bold=True)
        self.text(self.screen, title, (rect.centerx, rect.y + int(83 * scale)),
                  25, (242, 239, 207), "midtop", True)
        body_box = pygame.Rect(rect.x + int(70 * scale), rect.y + int(150 * scale),
                               rect.w - int(140 * scale), int(128 * scale))
        words = body.split()
        body_font = self.font(max(15, int(17 * scale)), False)
        lines = []
        current = ""
        for word in words:
            candidate = (current + " " + word).strip()
            if current and body_font.size(candidate)[0] > body_box.w:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        line_y = body_box.y
        for line in lines[:4]:
            image = body_font.render(line, True, (224, 229, 203))
            self.screen.blit(image, image.get_rect(center=(rect.centerx, line_y + body_font.get_linesize() // 2)))
            line_y += body_font.get_linesize() + 5

        art_y = rect.y + int(315 * scale)
        self.text(self.screen, tag, (rect.centerx, art_y),
                  14, (193, 211, 151), "midtop", True)
        key_labels = controls.split("  ·  ")
        key_y = art_y + int(42 * scale)
        for index, label in enumerate(key_labels[:3]):
            key_rect = pygame.Rect(rect.centerx - int(280 * scale),
                                   key_y + index * int(38 * scale),
                                   int(560 * scale), int(30 * scale))
            pygame.draw.rect(self.screen, (30, 51, 35), key_rect, border_radius=6)
            pygame.draw.rect(self.screen, (101, 132, 83), key_rect, 1, border_radius=6)
            self.text(self.screen, label, (key_rect.centerx, key_rect.centery),
                      12, (235, 235, 204), "center")
        for i in range(page_count):
            colour = (222, 215, 160) if i == self.tutorial_page else (77, 102, 69)
            pygame.draw.circle(self.screen, colour,
                               (rect.centerx - int((page_count - 1) * 9 * scale) + i * int(18 * scale),
                                rect.bottom - int(100 * scale)), int(4 * scale))
        next_rect = pygame.Rect(rect.right - int(220 * scale), rect.bottom - int(75 * scale),
                                int(174 * scale), int(48 * scale))
        skip_rect = pygame.Rect(rect.x + int(44 * scale), rect.bottom - int(75 * scale),
                                int(160 * scale), int(48 * scale))
        self.draw_button("LOS GEHT'S" if self.tutorial_page == page_count - 1 else "WEITER",
                         next_rect, selected=True)
        self.draw_button("ÜBERSPRINGEN", skip_rect)
        self.tutorial_widgets = {"next": next_rect, "skip": skip_rect}

    def draw_pause(self):
        w, h = self.screen.get_size()
        scale = self.ui_scale
        shade = rgba_surface((w, h))
        shade.fill((3, 10, 5, 160))
        self.screen.blit(shade, (0, 0))
        panel_w = min(int(570 * scale), w - 50)
        panel_h = int(455 * scale)
        rect = pygame.Rect((w - panel_w) // 2, (h - panel_h) // 2,
                           panel_w, panel_h)
        self.panel(rect, 248, (158, 168, 112))
        self.text(self.screen, "PAUSE", (w // 2, rect.y + int(35 * scale)),
                  27, (239, 235, 198), "midtop", True)
        self.text(self.screen, "Deine Expedition ist angehalten.",
                  (w // 2, rect.y + int(82 * scale)),
                  11, (208, 214, 177), "midtop")
        keys = (("resume", "WEITER", "Zurück in den Wald"),
                ("save", "SPIELSTAND SICHERN", "Fortschritt speichern"),
                ("settings", "EINSTELLUNGEN", "Lautstärke und Anzeige"),
                ("menu", "HAUPTMENÜ", "Zurück zum Titelbild"))
        self.pause_widgets = {}
        top = rect.y + int(130 * scale)
        for i, (key, label, subtitle) in enumerate(keys):
            r = pygame.Rect(rect.x + int(58 * scale), top + i * int(68 * scale),
                            rect.width - int(116 * scale), int(55 * scale))
            self.pause_widgets[key] = r
            self.draw_button(label, r, selected=(r.collidepoint(self.mouse)), subtitle=subtitle)

    def render(self):
        if self.state == "intro":
            self.draw_intro()
        elif self.state == "loading":
            self.draw_loading()
        elif self.state == "menu":
            self.menu()
        elif self.state == "settings":
            self.draw_settings()
        elif self.state == "controls":
            self.menu()
            self.draw_lines("STEUERUNG", [
                "WASD / PFEILTASTEN  ·  BEWEGEN",
                "SHIFT  ·  SPRINTEN (kostet Ausdauer)",
                "Q  ·  ECHOSUCHER (kostet Fokus, zeigt Echos und Waldzeichen)",
                "E  ·  SAMMELN, SPRECHEN, AUFTRÄGE UND HÖHLEN",
                "Q  ·  ECHOSUCHER FINDET VERBORGENE TRUHEN",
                "TAB  ·  INVENTAR",
                "M  ·  WALDKARTE",
                "J  ·  WALDTAGEBUCH",
                "F5  ·  SPEICHERN",
                "ESC  ·  PAUSE",
                "F11  ·  VOLLBILD UMSCHALTEN",
            ], "Die wichtigsten Dinge liegen direkt im Spiel.")
        elif self.state == "credits":
            self.menu()
            self.draw_lines("CREDITS", [
                "KONZEPT, CODE UND PROZEDURALE GRAFIK: NORTHSTAR INTERACTIVE",
                "MUSIK UND SOUNDS: SIEHE AUDIO_CREDITS.MD",
                "ENGINE: PYTHON + PYGAME-CE",
                "DANKE, DASS DU AETHERFALL ERKUNDEST.",
            ])
        elif self.state == "cave":
            self.draw_cave()
        else:
            self.draw_world()
            self.draw_hud()
            if self.state == "paused":
                self.draw_pause()
            elif self.state == "tutorial":
                self.draw_tutorial()
            elif self.state == "dialogue":
                self.draw_dialogue()
            elif self.state == "trial":
                self.draw_trial()
            elif self.state == "inventory":
                self.draw_status()
            elif self.state == "archive":
                self.draw_archive()
            elif self.state == "map":
                self.draw_map()
            elif self.state == "memory":
                self.draw_memory_view()
            elif self.state == "victory":
                self.draw_lines("DAS WALDHERZ ERWACHT", [
                    "Du hast alle drei Resonanzprüfungen bestanden.",
                    "Die vier Echos sind zurückgekehrt und der Wald erinnert sich wieder.",
                    "Der Aetherwald erinnert sich an seine Zukunft.",
                    "Danke, dass du AETHERFALL gespielt hast.",
                    "ENTER  ·  NEUE REISE",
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
        self.player.update({"x": 500.0, "y": 1150.0, "stamina": 100.0,
                            "walk": 0.0, "face": (1.0, 0.0),
                            "vx": 0.0, "vy": 0.0})
        self.activated = set()
        self.collected = set()
        self.echoes = set()
        self.discovered_landmarks = set()
        self.discovered_caves = set()
        self.solved_caves = set()
        self.cave_rewards_claimed = set()
        self.found_secrets = set()
        self.cave_progress = {}
        self.current_cave = None
        self.scan_t = 0.0
        self.scan_cd = 0.0
        self.dialogue = None
        self.trial_shrine = None
        self.trial_phase = "show"
        self.trial_timer = 0.0
        self.trial_input = []
        self.read = set()
        self.resources = {"wood": 0, "stone": 0, "herb": 0, "seed": 0}
        self.quest_state = {"mira": 0, "elian": 0, "warden": 0}
        self.quest_marks = set()
        self.dialogue_lines = []
        self.dialogue_index = 0
        self.dialogue_chars = 0.0
        self.world_clock = 8.0
        self.weather = "clear"
        self.weather_timer = 72.0
        self.lightning = 0.0
        self.focus = 100.0
        self.world_event = None
        self.world_event_timer = 62.0
        self.world_events_found = 0
        for npc in self.npcs:
            npc["pos"] = npc.get("home_pos", npc["pos"])
        self.play_time = 0.0
        self.distance = 0.0
        self.autosave_timer = 0.0
        self.tutorial_page = 0
        self.tutorial_done = False
        self.loading_action = "new"
        self.loading_t = 0.0
        self.state = "loading"
        self.keys.clear()
        self.center_camera()
        self.notice("Drei Regionen. Drei Aufträge. Ein Wald, der sich ständig verändert.", 4.0)
        self.save(quiet=True)
    def click_menu(self, position):
        for key, rect in self.menu_button_rects.items():
            if rect.collidepoint(position):
                if key == "continue" and not self.has_current_save():
                    return
                self.activate_menu(key)
                return
    def activate_menu(self, key):
        self.audio.play("button1")
        if key == "new":
            self.start_new()
        elif key == "continue":
            if not self.has_current_save():
                self.notice("Kein passender Spielstand vorhanden. Starte eine neue Reise.")
                return
            self.load()
            self.loading_action = "continue"
            self.loading_t = 0.0
            self.state = "loading"
            self.center_camera()
        elif key in ("settings", "controls", "credits"):
            self.settings_return_state = "menu"
            self.state = key
        elif key == "quit":
            self.running = False
    def set_audio_slider(self, key, mouse_x):
        rect = self.settings_widgets.get(key)
        if not rect:
            return
        value = clamp((mouse_x - rect.x) / max(1, rect.width), 0.0, 1.0)
        if key == "music":
            self.audio.set_music_volume(value)
        elif key == "sfx":
            self.audio.set_sfx_volume(value)


    def click_settings(self, position):
        widgets = self.settings_widgets
        for key in ("music", "sfx"):
            rect = widgets.get(key)
            if rect and rect.collidepoint(position):
                self.slider_drag = key
                self.set_audio_slider(key, position[0])
                return
        for key, rect in widgets.items():
            if key in ("music", "sfx") or not rect.collidepoint(position):
                continue
            self.audio.play("button1")
            if key == "mute":
                self.audio.toggle()
            elif key == "tutorial":
                self.tutorial = not self.tutorial
            elif key == "fullscreen":
                self.toggle_fullscreen()
            elif key == "test":
                self.audio.test_tone()
            elif key == "back":
                self.state = getattr(self, "settings_return_state", "menu")
            self.save_settings()
            return

    def click_pause(self, position):
        for key, rect in self.pause_widgets.items():
            if not rect.collidepoint(position):
                continue
            self.audio.play("button1")
            if key == "resume":
                self.state = "playing"
                self.keys.clear()
            elif key == "save":
                self.save()
            elif key == "settings":
                self.settings_return_state = "paused"
                self.state = "settings"
            elif key == "menu":
                self.save(quiet=True)
                self.state = "menu"
                self.keys.clear()
            return

    def click_tutorial(self, position):
        for key, rect in self.tutorial_widgets.items():
            if not rect.collidepoint(position):
                continue
            self.audio.play("button1")
            if key == "skip" or self.tutorial_page >= 5:
                self.tutorial_done = True
                self.state = "playing"
                self.save(quiet=True)
                self.keys.clear()
                return
            self.tutorial_page += 1
            return

    def event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.MOUSEMOTION:
            self.mouse = event.pos
            if self.slider_drag:
                self.set_audio_slider(self.slider_drag, event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                if self.slider_drag:
                    self.save_settings()
                self.slider_drag = None
        elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
            self.windowed_size = event.size
            self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE | pygame.DOUBLEBUF)
            self.menu_vignette = None
            self.menu_background_cache.clear()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.state == "trial":
                self.click_trial(event.pos)
            elif self.state == "map":
                self.click_map(event.pos)
            elif self.state == "intro":
                self.audio.end_intro_theme()
                self.state = "menu"
                self.timer = 0.0
            elif self.state == "menu":
                self.click_menu(event.pos)
            elif self.state == "settings":
                self.click_settings(event.pos)
            elif self.state == "paused":
                self.click_pause(event.pos)
            elif self.state == "tutorial":
                self.click_tutorial(event.pos)
        elif event.type == pygame.KEYDOWN:
            self.keys.add(event.key)
            if event.key == pygame.K_F11:
                self.toggle_fullscreen()
                return

            if self.state == "cave":
                if event.key == pygame.K_ESCAPE:
                    self.exit_cave()
                elif event.key in (pygame.K_e, pygame.K_RETURN, pygame.K_SPACE):
                    self.interact_cave()
            elif self.state == "intro":
                if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                    self.audio.end_intro_theme()
                    self.state = "menu"
                    self.timer = 0.0
            elif self.state == "loading":
                if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self.loading_t = 1.65
                    self.finish_loading()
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
            elif self.state == "tutorial":
                if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_RIGHT):
                    self.click_tutorial(self.tutorial_widgets.get("next", pygame.Rect(0, 0, 0, 0)).center)
                elif event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    self.tutorial_done = True
                    self.state = "playing"
                    self.save(quiet=True)
                    self.keys.clear()
            elif self.state == "dialogue":
                if event.key in (pygame.K_e, pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                    self.advance_dialogue()
            elif self.state == "trial":
                rune_keys = {
                    pygame.K_UP: 0, pygame.K_RIGHT: 1,
                    pygame.K_DOWN: 2, pygame.K_LEFT: 3
                }
                if event.key == pygame.K_ESCAPE:
                    self.state = "playing"
                    self.trial_shrine = None
                    self.keys.clear()
                    self.notice("Resonanzprüfung abgebrochen.", 2.0)
                elif event.key in rune_keys:
                    self.answer_trial(rune_keys[event.key])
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
                    self.tutorial_page = 0
                    self.state = "tutorial"
            elif self.state == "paused":
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                    self.state = "playing"
                    self.keys.clear()
                elif event.key == pygame.K_F5:
                    self.save()
            elif self.state in ("inventory", "archive", "map", "memory"):
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN,
                                 pygame.K_TAB, pygame.K_m, pygame.K_j):
                    self.state = "playing"
                    self.keys.clear()
            elif self.state == "settings":
                if event.key == pygame.K_ESCAPE:
                    self.state = getattr(self, "settings_return_state", "menu")
                    self.slider_drag = None
                elif event.key in (pygame.K_LEFT, pygame.K_DOWN):
                    self.audio.set_music_volume(self.audio.music_volume - 0.05)
                    self.save_settings()
                elif event.key in (pygame.K_RIGHT, pygame.K_UP):
                    self.audio.set_music_volume(self.audio.music_volume + 0.05)
                    self.save_settings()
                elif event.key == pygame.K_m:
                    self.audio.toggle()
                    self.save_settings()
                elif event.key == pygame.K_t:
                    self.tutorial = not self.tutorial
                    self.save_settings()
            elif self.state in ("controls", "credits"):
                if event.key == pygame.K_ESCAPE:
                    self.state = "menu"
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
            self.render()
            pygame.display.flip()
        self.save(quiet=True)
        pygame.quit()


if __name__ == "__main__":
    game = Game()
    game.run()
