"""Runs the ball-race physics simulation: spawns balls, steps the pymunk
space, and handles duplication at gates + winner detection at the finish line."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

import pymunk

from .track import Track, build_track

BALL_RADIUS = 11
BALL_ELASTICITY = 0.55
BALL_FRICTION = 0.3
BALL_MASS = 1.0

PALETTE = [
    (255, 99, 97), (255, 176, 59), (255, 221, 89), (121, 222, 137),
    (92, 201, 255), (138, 149, 255), (219, 118, 255), (255, 118, 196),
]


@dataclass
class Ball:
    id: int
    body: pymunk.Body
    shape: pymunk.Circle
    color: tuple[int, int, int]
    gates_passed: int = 0
    finished: bool = False
    finish_frame: int | None = None


@dataclass
class SimulationResult:
    winner_id: int | None
    total_frames: int
    peak_ball_count: int


class Simulation:
    def __init__(
        self,
        width: int,
        height: int,
        seed: int = 0,
        initial_balls: int = 3,
        num_gates: int = 4,
        max_balls: int = 150,
        gravity: float = 900.0,
        dt: float = 1.0 / 120,
    ):
        self.width = width
        self.height = height
        self.seed = seed
        self.max_balls = max_balls
        self.dt = dt
        self.rng = random.Random(seed)

        self.space = pymunk.Space()
        self.space.gravity = (0, gravity)
        self.space.damping = 0.999

        self.track: Track = build_track(self.space, width, height, seed, num_gates=num_gates)

        self.balls: list[Ball] = []
        self._next_id = 0
        self.winner: Ball | None = None
        self.frame = 0
        self._post_finish_frames = 0

        for i in range(initial_balls):
            x = width / 2 + (i - (initial_balls - 1) / 2) * (BALL_RADIUS * 3)
            self._spawn_ball(x, height * 0.05)

    def _spawn_ball(self, x: float, y: float, vx: float | None = None) -> Ball:
        body = pymunk.Body(BALL_MASS, pymunk.moment_for_circle(BALL_MASS, 0, BALL_RADIUS))
        body.position = (x, y)
        body.velocity = (vx if vx is not None else self.rng.uniform(-40, 40), 0)
        shape = pymunk.Circle(body, BALL_RADIUS)
        shape.elasticity = BALL_ELASTICITY
        shape.friction = BALL_FRICTION
        self.space.add(body, shape)
        ball = Ball(id=self._next_id, body=body, shape=shape, color=PALETTE[self._next_id % len(PALETTE)])
        self._next_id += 1
        self.balls.append(ball)
        return ball

    def step(self) -> None:
        self.space.step(self.dt)
        self.frame += 1

        new_balls: list[Ball] = []
        for ball in self.balls:
            x, y = ball.body.position
            # Keep balls inside the playable width even if physics jitters them out.
            if x < 0 or x > self.width or y > self.height + 200:
                ball.body.position = (self.width / 2, max(0, y - 50))
                ball.body.velocity = (0, 0)
                continue

            passed = self.track.gate_count_passed(y)
            if passed > ball.gates_passed and len(self.balls) + len(new_balls) < self.max_balls:
                ball.gates_passed = passed
                clone_body = pymunk.Body(BALL_MASS, pymunk.moment_for_circle(BALL_MASS, 0, BALL_RADIUS))
                offset = self.rng.uniform(-18, 18)
                clone_body.position = (x + offset, y - 4)
                clone_body.velocity = (ball.body.velocity.x + self.rng.uniform(-60, 60), ball.body.velocity.y)
                clone_shape = pymunk.Circle(clone_body, BALL_RADIUS)
                clone_shape.elasticity = BALL_ELASTICITY
                clone_shape.friction = BALL_FRICTION
                self.space.add(clone_body, clone_shape)
                clone = Ball(
                    id=self._next_id,
                    body=clone_body,
                    shape=clone_shape,
                    color=ball.color,
                    gates_passed=ball.gates_passed,
                )
                self._next_id += 1
                new_balls.append(clone)
            elif passed > ball.gates_passed:
                ball.gates_passed = passed

            if not ball.finished and y >= self.track.finish_y:
                ball.finished = True
                ball.finish_frame = self.frame
                if self.winner is None:
                    self.winner = ball

        self.balls.extend(new_balls)

        if self.winner is not None:
            self._post_finish_frames += 1

    def is_done(self, max_frames: int, post_finish_grace_frames: int) -> bool:
        if self.frame >= max_frames:
            return True
        if self.winner is not None and self._post_finish_frames >= post_finish_grace_frames:
            return True
        return False

    def ball_states(self) -> list[tuple[float, float, tuple[int, int, int], bool]]:
        return [
            (ball.body.position.x, ball.body.position.y, ball.color, ball is self.winner)
            for ball in self.balls
        ]
