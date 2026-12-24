"""The window, the drawing and the keys. All the rules live in world.py."""

from __future__ import annotations

import array
import asyncio
import json
import math
import random
import sys
from pathlib import Path

import pygame

from .world import GROUND, HEARTS, HEIGHT, STEP, WIDTH, Thing, World

HERE = Path(__file__).parent
WEB = sys.platform == "emscripten"
BEST = Path.home() / ".sacrifight.json"

NIGHT, DUSK, HILL_FAR, HILL_NEAR = (38, 32, 68), (222, 118, 98), (94, 62, 98), (58, 42, 78)
EARTH, GRASS, DEEP = (36, 27, 48), (120, 92, 128), (18, 12, 28)
CREAM, GOLD, BLOOD, SLIME, STONE = (250, 240, 222), (255, 206, 92), (224, 62, 74), (112, 196, 142), (150, 140, 168)


def tone(freq: float, to: float, seconds: float, volume: float = 0.22) -> pygame.mixer.Sound | None:
    """A short sliding note, made on the spot so the game needs no sound files."""
    if not pygame.mixer.get_init():
        return None
    rate, _, channels = pygame.mixer.get_init()
    n = int(rate * seconds)
    out, phase = array.array("h"), 0.0
    for i in range(n):
        t = i / n
        phase += (freq + (to - freq) * t) / rate
        sample = (1 if phase % 1 < 0.5 else -1) * (1 - t) ** 1.5 * volume
        out.extend([int(sample * 32767)] * channels)
    return pygame.mixer.Sound(buffer=out.tobytes())


class Game:
    def __init__(self) -> None:
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), 0 if WEB else pygame.SCALED | pygame.RESIZABLE)
        pygame.display.set_caption("Sacrifight")
        self.clock = pygame.time.Clock()
        self.fonts = {size: pygame.font.Font(None, size) for size in (24, 30, 44, 92)}
        sheet = pygame.image.load(HERE / "assets" / "run.png").convert_alpha()
        # The third row of the sheet runs left. Flipping it makes our runner face the right way.
        self.frames = [pygame.transform.scale(pygame.transform.flip(sheet.subsurface((i * 16, 64, 16, 32)), True, False), (36, 72)) for i in range(6)]
        self.sky = self.paint_sky()
        self.sounds = {"jump": tone(260, 520, 0.12), "soul": tone(880, 1320, 0.09), "stomp": tone(300, 140, 0.14), "hit": tone(200, 60, 0.3), "fall": tone(240, 50, 0.4), "sacrifice": tone(130, 520, 0.55), "over": tone(220, 40, 0.8)}
        self.muted = False
        self.best = self.load_best()
        self.state = "title"
        self.world = World()
        self.flash = 0.0
        self.time = 0.0
        self.sparks: list[list[float]] = []

    # --- Best score ---

    def load_best(self) -> int:
        try:
            return int(json.loads(BEST.read_text())["best"])
        except (OSError, ValueError, KeyError, TypeError):
            return 0

    def save_best(self) -> None:
        if self.world.souls <= self.best:
            return
        self.best = self.world.souls
        try:
            BEST.write_text(json.dumps({"best": self.best}))
        except OSError:
            pass  # A read-only home folder only means the score isn't remembered.

    # --- Drawing ---

    @staticmethod
    def paint_sky() -> pygame.Surface:
        sky = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            t = min(1.0, y / GROUND)
            pygame.draw.line(sky, [int(a + (b - a) * t**1.6) for a, b in zip(NIGHT, DUSK)], (0, y), (WIDTH, y))
        pygame.draw.circle(sky, (234, 142, 112), (650, 262), 66)
        return sky

    def text(self, words: str, size: int, colour, **where) -> pygame.Rect:
        """Draws text with a dark edge, so it reads over anything."""
        font = self.fonts[size]
        shape = font.render(words, True, colour)
        rect = shape.get_rect(**where)
        edge = font.render(words, True, DEEP)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)):
            self.screen.blit(edge, rect.move(dx, dy))
        self.screen.blit(shape, rect)
        return rect

    def hills(self, colour, base: float, size: float, wave: float, drift: float) -> None:
        shift = self.world.distance * drift
        points = [(x, base - size * (math.sin((x + shift) / wave) * 0.6 + math.sin((x + shift) / (wave * 0.43) + 2) * 0.4 + 1)) for x in range(0, WIDTH + 16, 16)]
        pygame.draw.polygon(self.screen, colour, [(0, GROUND), *points, (WIDTH, GROUND)])

    def heart(self, x: float, y: float, colour) -> None:
        pygame.draw.circle(self.screen, colour, (x + 7, y + 7), 7)
        pygame.draw.circle(self.screen, colour, (x + 19, y + 7), 7)
        pygame.draw.polygon(self.screen, colour, [(x + 0.5, y + 10), (x + 25.5, y + 10), (x + 13, y + 24)])

    def draw_thing(self, t: Thing) -> None:
        s = self.screen
        if t.kind == "pit":
            pygame.draw.rect(s, DEEP, (t.x, GROUND - 2, t.w, HEIGHT))
        elif t.kind == "spike":
            n = round(t.w / 26)
            for i in range(n):
                x = t.x + i * t.w / n
                pygame.draw.polygon(s, BLOOD, [(x, GROUND), (x + 13, t.y), (x + 26, GROUND)])
                pygame.draw.polygon(s, (255, 142, 132), [(x + 5, GROUND), (x + 13, t.y), (x + 13, GROUND)])
        elif t.kind == "slime":
            squash = math.sin(self.time * 9 + t.x * 0.02) * 2
            pygame.draw.ellipse(s, SLIME, (t.x - 2, t.y - squash, t.w + 4, (t.h + squash) * 1.5))
            pygame.draw.rect(s, EARTH, (t.x - 4, GROUND, t.w + 8, 20))
            for ex in (9, 20):
                pygame.draw.circle(s, DEEP, (t.x + ex, t.y + 9 - squash), 3)
        elif t.kind == "soul":
            y = t.y + 9 + math.sin(self.time * 5 + t.x * 0.03) * 3
            pygame.draw.circle(s, GOLD, (t.x + 9, y), 9)
            pygame.draw.circle(s, CREAM, (t.x + 7, y - 2), 4)
        elif t.kind == "altar":
            pygame.draw.rect(s, STONE, (t.x, t.y + 18, t.w, t.h - 18), border_radius=3)
            pygame.draw.rect(s, (188, 180, 202), (t.x - 6, t.y + 12, t.w + 12, 10), border_radius=3)
            if not t.used:
                for i in range(3):
                    f = 7 + math.sin(self.time * 12 + i * 2) * 3
                    pygame.draw.circle(s, (BLOOD, (255, 142, 72), GOLD)[i], (t.x + t.w / 2, t.y + 6 - i * 2), f + 5 - i * 4)

    def draw_world(self) -> None:
        w, s = self.world, self.screen
        s.blit(self.sky, (0, 0))
        self.hills(HILL_FAR, GROUND + 10, 58, 210, 0.12)
        self.hills(HILL_NEAR, GROUND + 14, 34, 130, 0.3)
        pygame.draw.rect(s, EARTH, (0, GROUND, WIDTH, HEIGHT - GROUND))
        pygame.draw.rect(s, GRASS, (0, GROUND, WIDTH, 6))
        for t in sorted(w.things, key=lambda t: t.kind != "pit"):
            self.draw_thing(t)
        r = w.runner
        frame = int(w.distance / 34) % 6 if r.grounded else 4
        if not (r.safe > 0 and int(self.time * 14) % 2):
            s.blit(self.frames[frame], (r.x - 6, r.y - 18))
        for p in self.sparks:
            pygame.draw.circle(s, GOLD if p[5] else BLOOD, (p[0], p[1]), max(1, p[4] * 8))

    def draw_status(self) -> None:
        w = self.world
        for i in range(HEARTS):
            self.heart(20 + i * 33, 18, BLOOD if i < w.hearts else (74, 60, 92))
        self.text(f"{w.souls}", 44, CREAM, topright=(WIDTH - 20, 14))
        self.text(f"souls worth {w.multiplier} each" if w.multiplier > 1 else "souls", 24, GOLD, topright=(WIDTH - 20, 48))
        altar = w.altar_in_reach()
        if altar and self.state == "play":
            words = "S: give a heart" if w.hearts > 1 else "Your last heart is yours"
            self.text(words, 30, GOLD, midbottom=(max(100, altar.x + altar.w / 2), altar.y - 22))

    def draw(self) -> None:
        self.draw_world()
        middle = WIDTH / 2
        if self.state == "title":
            self.text("Sacrifight", 92, CREAM, center=(middle, 130))
            self.text("Give up a heart at an altar, and every soul is worth more.", 30, CREAM, center=(middle, 200))
            self.text("Space or tap to jump. Hold to jump higher. S at an altar.", 30, GOLD, center=(middle, 236))
        else:
            self.draw_status()
        if self.state == "paused":
            self.text("Paused. P to carry on.", 44, CREAM, center=(middle, 180))
        if self.state == "over":
            record = self.world.souls > 0 and self.world.souls >= self.best
            self.text(f"{self.world.souls} souls", 92, CREAM, center=(middle, 130))
            self.text("Your best run yet." if record else f"Your best is {self.best}.", 30, GOLD, center=(middle, 186))
            self.text("Space or tap to run again", 30, CREAM, center=(middle, 222))
        if self.flash > 0:
            veil = pygame.Surface((WIDTH, HEIGHT))
            veil.fill(BLOOD)
            veil.set_alpha(int(self.flash * 150))
            self.screen.blit(veil, (0, 0))
        pygame.display.flip()

    # --- Playing ---

    def start(self) -> None:
        self.world = World()
        self.sparks.clear()
        self.state = "play"

    def jump_pressed(self) -> None:
        if self.state == "play":
            self.world.press_jump()
        elif self.state == "title" or (self.state == "over" and self.time > self.ended + 0.5):
            self.start()

    def handle(self, event: pygame.event.Event) -> bool:
        """Returns False when it is time to close."""
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE and not WEB:
                return False
            if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                self.jump_pressed()
            elif event.key == pygame.K_s and self.state == "play":
                self.world.sacrifice()
            elif event.key == pygame.K_p and self.state in ("play", "paused"):
                self.state = "paused" if self.state == "play" else "play"
            elif event.key == pygame.K_m:
                self.muted = not self.muted
        elif event.type == pygame.KEYUP and event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
            self.world.release_jump()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            altar = self.world.altar_in_reach()
            near = altar and pygame.Rect(altar.x - 60, altar.y - 70, altar.w + 120, altar.h + 80).collidepoint(event.pos)
            if self.state == "play" and near and self.world.hearts > 1:
                self.world.sacrifice()
            else:
                self.jump_pressed()
        elif event.type == pygame.MOUSEBUTTONUP:
            self.world.release_jump()
        elif event.type == pygame.WINDOWFOCUSLOST and self.state == "play":
            self.state = "paused"
        return True

    def react(self) -> None:
        r = self.world.runner
        for e in self.world.events:
            sound = self.sounds.get(e)
            if sound and not self.muted:
                sound.play()
            if e in ("hit", "fall", "sacrifice"):
                self.flash = 1.0 if e == "sacrifice" else 0.6
            if e in ("soul", "stomp", "sacrifice"):
                for _ in range({"soul": 5, "stomp": 10, "sacrifice": 34}[e]):
                    a, v = random.uniform(0, math.tau), random.uniform(60, 280)
                    self.sparks.append([r.x + 12, r.y + 26, math.cos(a) * v, math.sin(a) * v, 0.55, e != "sacrifice"])
            if e == "over":
                self.state, self.ended = "over", self.time
                self.save_best()
        self.world.events.clear()

    def tick(self, dt: float) -> None:
        self.time += dt
        self.flash = max(0.0, self.flash - dt * 2.4)
        for p in self.sparks:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 500 * dt
            p[4] -= dt
        self.sparks = [p for p in self.sparks if p[4] > 0]

    async def run(self) -> None:
        owed = 0.0
        while True:
            dt = min(0.1, self.clock.tick(60) / 1000)
            for event in pygame.event.get():
                if not self.handle(event):
                    pygame.quit()
                    return
            self.tick(dt)
            if self.state == "play":
                owed += dt
                while owed >= STEP and self.state == "play":
                    self.world.update()
                    self.react()
                    owed -= STEP
            self.draw()
            await asyncio.sleep(0)  # Lets the browser breathe in the web version.
