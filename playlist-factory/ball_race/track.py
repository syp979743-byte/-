"""Builds the static race track inside a pymunk Space: walls, pegs, duplicator
gates, and the finish line."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

import pymunk

WALL_ELASTICITY = 0.5
WALL_FRICTION = 0.4
PEG_ELASTICITY = 0.6
PEG_FRICTION = 0.3
PEG_RADIUS = 10
WALL_MARGIN = 40

# Collision types, shared with simulate.py, used to trigger bounce sounds.
BALL_COLLISION_TYPE = 1
PEG_COLLISION_TYPE = 2
WALL_COLLISION_TYPE = 3


@dataclass
class Track:
    width: int
    height: int
    pegs: list[tuple[float, float]] = field(default_factory=list)
    gate_ys: list[float] = field(default_factory=list)
    finish_y: float = 0.0

    def gate_count_passed(self, y: float) -> int:
        """How many gates a y-coordinate has already moved past (gates are
        sorted top to bottom, i.e. increasing y)."""
        return sum(1 for gy in self.gate_ys if y >= gy)


def build_track(space: pymunk.Space, width: int, height: int, seed: int, num_gates: int = 4) -> Track:
    rng = random.Random(seed)
    track = Track(width=width, height=height)

    static_body = space.static_body

    # Outer walls (left, right); top is open, bottom is open below the finish line.
    left = pymunk.Segment(static_body, (WALL_MARGIN, 0), (WALL_MARGIN, height), 4)
    right = pymunk.Segment(static_body, (width - WALL_MARGIN, 0), (width - WALL_MARGIN, height), 4)
    for seg in (left, right):
        seg.elasticity = WALL_ELASTICITY
        seg.friction = WALL_FRICTION
        seg.collision_type = WALL_COLLISION_TYPE
        space.add(seg)

    # Scattered pegs between gates create chaotic, "plinko-style" bouncing.
    playable_w = width - 2 * WALL_MARGIN
    usable_top = height * 0.12
    usable_bottom = height * 0.88
    rows = max(6, num_gates * 4)
    for row in range(rows):
        y = usable_top + (usable_bottom - usable_top) * row / max(1, rows - 1)
        row_offset = rng.uniform(-30, 30)
        cols = 4 if row % 2 == 0 else 3
        for col in range(cols):
            x = WALL_MARGIN + playable_w * (col + 0.5) / cols + row_offset
            x += rng.uniform(-15, 15)
            x = max(WALL_MARGIN + PEG_RADIUS + 2, min(width - WALL_MARGIN - PEG_RADIUS - 2, x))
            peg_body = pymunk.Body(body_type=pymunk.Body.STATIC)
            peg_body.position = (x, y)
            peg_shape = pymunk.Circle(peg_body, PEG_RADIUS)
            peg_shape.elasticity = PEG_ELASTICITY
            peg_shape.friction = PEG_FRICTION
            peg_shape.collision_type = PEG_COLLISION_TYPE
            space.add(peg_body, peg_shape)
            track.pegs.append((x, y))

    # Duplicator gates: evenly spaced horizontal thresholds. Crossing one for
    # the first time clones the ball. Pure bookkeeping (no physics shape) --
    # detection happens in simulate.py by comparing each ball's y each step.
    track.gate_ys = [
        usable_top + (usable_bottom - usable_top) * (i + 1) / (num_gates + 1)
        for i in range(num_gates)
    ]

    track.finish_y = height - height * 0.06
    finish_sensor = pymunk.Segment(static_body, (WALL_MARGIN, track.finish_y), (width - WALL_MARGIN, track.finish_y), 2)
    finish_sensor.sensor = True
    space.add(finish_sensor)

    return track
