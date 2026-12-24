# Sacrifight

**An endless runner with one hard question: is a heart worth it?**

You have three. Give one up at an altar, and every soul you collect is worth more for the rest of the run. Do it early and you'll score faster with less room for mistakes. Your last heart is never taken.

[**Play it in your browser**](https://abhigyanchaturvedi02.github.io/Sacrifight/)

![The runner beside a burning altar](docs/screenshot.png)

## Controls

| | |
| --- | --- |
| Jump | `Space`, `W`, `↑`, or tap. Hold to go higher. |
| Sacrifice | `S` beside an altar, or tap the altar |
| Pause, mute | `P`, `M` |

Land on slimes to bounce off them for three souls. Spikes and pits cost a heart.

## Run it

```bash
pip install -r requirements.txt
python main.py
```

Needs Python 3.10 or later.

## How it's built

```
main.py               starts the game
sacrifight/world.py   all the rules, with no Pygame in it
sacrifight/game.py    window, drawing, sound and keys
tests/test_world.py   15 tests, which run without a screen
```

- **The world moves in fixed steps**, so the game plays the same on a slow laptop and a fast monitor.
- **Jumping is forgiving.** Pressing slightly early still counts on landing, and you can still jump just after leaving the ground.
- **The course is checked for fairness.** One test plays 20 different courses for 90 seconds each with a very simple bot. If timing alone can't get through, the test fails.
- **Everything but the runner is drawn in code**, and the sounds are generated when the game starts.

```bash
python -m unittest
```

## Credits

The first version was made in October 2025 around the idea "sacrifices must be made". It was rebuilt in December 2026 with new rules, art and tests.

The runner comes from [ErisEsra's Character Templates Pack](https://erisesra.itch.io/character-templates-pack). It isn't covered by this repository's licence, so check that page before reusing it.

## Licence

MIT for the code.
