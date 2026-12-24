"""The rules of the game. Knows nothing about windows, keys or pictures, so it can be tested on its own."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

WIDTH, HEIGHT = 800, 450
GROUND = 370
STEP = 1 / 60  # The world always moves in steps this long, however fast the screen draws.

GRAVITY = 2700.0
JUMP = 820.0
HOLD_LIFT = 1500.0  # Extra lift while jump is held, for up to HOLD_TIME.
HOLD_TIME = 0.2
COYOTE = 0.08  # You can still jump this long after leaving the ground.
BUFFER = 0.12  # A jump pressed this early still counts on landing.
START_SPEED, TOP_SPEED = 290.0, 560.0
HEARTS = 3
SAFE_TIME = 1.1  # Seconds of protection after being hurt.
REACH = 74  # How close to an altar you need to be to use it.


@dataclass
class Thing:
    kind: str  # spike, pit, altar, slime or soul
    x: float
    y: float
    w: float
    h: float
    used: bool = False

    def overlaps(self, x: float, y: float, w: float, h: float) -> bool:
        return self.x < x + w and x < self.x + self.w and self.y < y + h and y < self.y + self.h


@dataclass
class Runner:
    x: float = 130.0
    y: float = GROUND - 54.0
    w: float = 24.0
    h: float = 54.0
    speed_y: float = 0.0
    grounded: bool = True
    holding: bool = False
    held_for: float = 0.0
    off_ground: float = 0.0
    wants_jump: float = 0.0
    safe: float = 0.0


@dataclass
class World:
    seed: int | None = None
    runner: Runner = field(default_factory=Runner)
    things: list[Thing] = field(default_factory=list)
    hearts: int = HEARTS
    souls: int = 0
    multiplier: int = 1
    distance: float = 0.0
    over: bool = False
    events: list[str] = field(default_factory=list)  # What just happened, for sounds and effects.

    def __post_init__(self) -> None:
        self.dice = random.Random(self.seed)
        self.next_at = 700.0
        self.since_altar = 0

    @property
    def speed(self) -> float:
        """Starts gently and levels off, so a long run stays possible."""
        return START_SPEED + (TOP_SPEED - START_SPEED) * (1 - 1 / (1 + self.distance / 14000))

    # --- What the player can do ---

    def press_jump(self) -> None:
        self.runner.wants_jump = BUFFER
        self.runner.holding = True

    def release_jump(self) -> None:
        self.runner.holding = False

    def altar_in_reach(self) -> Thing | None:
        middle = self.runner.x + self.runner.w / 2
        return next((t for t in self.things if t.kind == "altar" and not t.used and abs(t.x + t.w / 2 - middle) <= REACH), None)

    def sacrifice(self) -> bool:
        """Give up a heart to make every soul worth more for the rest of the run. Your last heart is never taken."""
        altar = self.altar_in_reach()
        if altar is None or self.over or self.hearts <= 1:
            return False
        altar.used = True
        self.hearts -= 1
        self.multiplier += 1
        self.events.append("sacrifice")
        return True

    # --- Time ---

    def update(self) -> None:
        if self.over:
            return
        self._move_runner()
        travelled = self.speed * STEP
        self.distance += travelled
        for thing in self.things:
            thing.x -= travelled
        self.things = [t for t in self.things if t.x + t.w > -40]
        while self.next_at <= self.distance + WIDTH:
            self._place_next()
        self._touch()

    def _move_runner(self) -> None:
        r = self.runner
        r.safe = max(0.0, r.safe - STEP)
        r.wants_jump = max(0.0, r.wants_jump - STEP)
        r.off_ground = 0.0 if r.grounded else r.off_ground + STEP
        if r.wants_jump > 0 and (r.grounded or r.off_ground < COYOTE) and r.speed_y >= 0:
            r.speed_y, r.grounded, r.wants_jump, r.held_for = -JUMP, False, 0.0, 0.0
            r.off_ground = COYOTE
            self.events.append("jump")
        if not r.grounded:
            if r.holding and r.speed_y < 0 and r.held_for < HOLD_TIME:
                r.speed_y -= HOLD_LIFT * STEP
                r.held_for += STEP
            r.speed_y += GRAVITY * STEP
            r.y += r.speed_y * STEP
        if r.y >= GROUND - r.h:
            if not r.grounded:
                self.events.append("land")
            r.y, r.speed_y, r.grounded = GROUND - r.h, 0.0, True

    def _place_next(self) -> None:
        """Adds one obstacle. Gaps grow with speed, so there is always room to land and jump again."""
        x = self.next_at - self.distance
        self.since_altar += 1
        if self.since_altar >= self.dice.randint(5, 8):
            self.since_altar = 0
            self.things.append(Thing("altar", x, GROUND - 58, 44, 58))
        else:
            kind = self.dice.choices(["spike", "pit", "slime"], [4, 3, 3])[0]
            if kind == "spike":
                count = self.dice.randint(1, 1 + min(2, int(self.distance // 5000)))
                self.things.append(Thing("spike", x, GROUND - 32, 26 * count, 32))
            elif kind == "pit":
                self.things.append(Thing("pit", x, GROUND, 70 + 50 * self.dice.random(), HEIGHT - GROUND))
            else:
                self.things.append(Thing("slime", x, GROUND - 24, 32, 24))
            if self.dice.random() < 0.6:
                for i, lift in enumerate((92, 122, 92)):
                    self.things.append(Thing("soul", x - 34 + i * 34, GROUND - lift - 18, 18, 18))
        self.next_at += self.speed * self.dice.uniform(0.95, 1.55)

    def _touch(self) -> None:
        r = self.runner
        for t in list(self.things):
            if t.kind == "altar":
                continue
            if t.kind == "pit":
                # Only a runner standing well inside the edges falls in.
                if r.grounded and t.x < r.x + 4 and t.x + t.w > r.x + r.w - 4:
                    self._hurt("fall")
                continue
            if not t.overlaps(r.x, r.y, r.w, r.h):
                continue
            if t.kind == "soul":
                self.things.remove(t)
                self.souls += self.multiplier
                self.events.append("soul")
            elif t.kind == "slime" and r.speed_y > 0 and r.y + r.h - t.y < 22:
                self.things.remove(t)
                self.souls += 3 * self.multiplier
                r.speed_y = -JUMP * 0.72
                self.events.append("stomp")
            elif t.kind == "spike" and r.y + r.h < t.y + 8:
                continue  # Only brushing the tips.
            else:
                self._hurt("hit")

    def _hurt(self, how: str) -> None:
        r = self.runner
        if r.safe > 0:
            return
        self.hearts -= 1
        r.safe = SAFE_TIME
        self.events.append(how)
        if self.hearts <= 0:
            self.hearts = 0
            self.over = True
            self.events.append("over")
        elif how == "fall":
            r.speed_y, r.grounded = -JUMP, False  # Thrown back up, one heart lighter.
