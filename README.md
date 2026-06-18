# Plane War — Opus Version

A classic vertical-scrolling shoot 'em up (飞机大战) built in Python with
[pygame](https://www.pygame.org/). You pilot a fighter at the bottom of the
screen, blasting enemy planes that swarm down from the top while dodging their
return fire.

## Features

- Player plane with smooth 8-direction movement and continuous fire
- Two enemy types: fast **basic** fighters and tougher **tank** planes
- Enemies drift, descend, and shoot back at you
- Score, lives, invulnerability-after-hit, pause, and game-over screens
- Difficulty ramps up as your score climbs (faster spawns, more tanks)
- Animated starfield background and explosion effects
- High-score tracking within a session

## Requirements

- Python 3.8+
- pygame 2.x

Install the dependency:

```bash
pip install -r requirements.txt
```

## Run

```bash
python plane_war.py
```

## Controls

| Action            | Keys                         |
| ----------------- | ---------------------------- |
| Move              | Arrow keys / `W` `A` `S` `D` |
| Shoot             | `Space` (hold to fire)       |
| Pause / resume    | `P`                          |
| Start / restart   | `Enter`                      |
| Quit              | `Esc`                        |

## Scoring

- Basic enemy: **30** points
- Tank enemy: **100** points (takes 3 hits)

Lose a life when an enemy bullet hits you or an enemy collides with you. The
game ends when all lives are gone — press `Enter` to play again.
