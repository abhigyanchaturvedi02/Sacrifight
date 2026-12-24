import unittest

from sacrifight.world import GROUND, HEARTS, STEP, TOP_SPEED, Thing, World


def empty(**kw) -> World:
    """A world with nothing placed ahead, so each test controls what is met."""
    w = World(seed=1, **kw)
    w.next_at = 1e12
    return w


def run(w: World, seconds: float) -> None:
    for _ in range(round(seconds / STEP)):
        w.update()


class Jumping(unittest.TestCase):
    def peak(self, hold: float) -> float:
        w = empty()
        w.press_jump()
        top = w.runner.y
        for i in range(90):
            if i * STEP >= hold:
                w.release_jump()
            w.update()
            top = min(top, w.runner.y)
        return GROUND - w.runner.h - top

    def test_holding_jumps_higher(self):
        self.assertGreater(self.peak(0.3), self.peak(0.0) + 25)

    def test_an_early_press_counts_on_landing(self):
        w = empty()
        w.press_jump()
        w.release_jump()
        run(w, 0.55)
        self.assertFalse(w.runner.grounded)
        w.press_jump()
        run(w, 0.12)
        self.assertEqual(w.events.count("jump"), 2)

    def test_no_second_jump_in_the_air(self):
        w = empty()
        w.press_jump()
        run(w, 0.2)
        w.press_jump()
        run(w, 0.05)
        self.assertEqual(w.events.count("jump"), 1)


class Sacrifice(unittest.TestCase):
    def at_altar(self) -> World:
        w = empty()
        w.things = [Thing("altar", w.runner.x, GROUND - 58, 44, 58)]
        return w

    def test_trades_a_heart_for_richer_souls(self):
        w = self.at_altar()
        self.assertTrue(w.sacrifice())
        self.assertEqual((w.hearts, w.multiplier), (HEARTS - 1, 2))
        w.things.append(Thing("soul", w.runner.x, w.runner.y, 18, 18))
        w.update()
        self.assertEqual(w.souls, 2)

    def test_each_altar_works_once(self):
        w = self.at_altar()
        w.sacrifice()
        self.assertFalse(w.sacrifice())

    def test_never_takes_the_last_heart(self):
        w = self.at_altar()
        w.hearts = 1
        self.assertFalse(w.sacrifice())
        self.assertEqual(w.hearts, 1)

    def test_running_past_an_altar_is_free(self):
        w = self.at_altar()
        run(w, 1)
        self.assertEqual(w.hearts, HEARTS)

    def test_needs_an_altar(self):
        self.assertFalse(empty().sacrifice())


class Danger(unittest.TestCase):
    def test_a_hit_costs_one_heart_then_protects(self):
        w = empty()
        w.things = [Thing("spike", w.runner.x, GROUND - 32, 26, 32), Thing("spike", w.runner.x + 60, GROUND - 32, 26, 32)]
        run(w, 0.5)
        self.assertEqual(w.hearts, HEARTS - 1)

    def test_three_hits_end_the_run(self):
        w = empty()
        for _ in range(3):
            w.runner.safe = 0
            w.things = [Thing("spike", w.runner.x, GROUND - 32, 26, 32)]
            w.update()
        self.assertTrue(w.over)
        before = w.distance
        w.update()
        self.assertEqual(w.distance, before)

    def test_stomping_a_slime_is_safe_and_pays(self):
        w = empty()
        w.runner.y, w.runner.grounded, w.runner.speed_y = GROUND - 90, False, 200
        w.things = [Thing("slime", w.runner.x, GROUND - 24, 32, 24)]
        run(w, 0.15)
        self.assertEqual((w.hearts, w.souls), (HEARTS, 3))

    def test_a_pit_costs_a_heart_and_throws_you_back_up(self):
        w = empty()
        w.things = [Thing("pit", w.runner.x - 40, GROUND, 120, 80)]
        w.update()
        self.assertEqual(w.hearts, HEARTS - 1)
        self.assertFalse(w.runner.grounded)


class Fairness(unittest.TestCase):
    def test_speed_rises_but_has_a_ceiling(self):
        w = empty()
        slow = w.speed
        w.distance = 1e9
        self.assertGreater(w.speed, slow)
        self.assertLessEqual(w.speed, TOP_SPEED)

    def test_a_simple_player_survives_a_long_time(self):
        """Jumping a fixed time before each obstacle should be enough. If it isn't, the course is unfair."""
        for seed in range(20):
            w = World(seed=seed)
            for _ in range(round(90 / STEP)):
                r = w.runner
                ahead = [t for t in w.things if t.kind in ("spike", "pit", "slime") and t.x + t.w > r.x]
                if ahead:
                    first = min(ahead, key=lambda t: t.x)
                    if r.grounded and first.x - (r.x + r.w) < w.speed * 0.13:
                        w.press_jump()
                w.update()
            self.assertFalse(w.over, f"seed {seed} ended after {w.distance:.0f}")

    def test_same_seed_same_course(self):
        a, b = World(seed=7), World(seed=7)
        run(a, 5)
        run(b, 5)
        self.assertEqual(a.things, b.things)


if __name__ == "__main__":
    unittest.main()
