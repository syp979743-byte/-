"""Draws one simulation frame to a PIL image."""

from __future__ import annotations

import random

from PIL import Image, ImageDraw, ImageFont

from .simulate import BALL_RADIUS, Simulation

BG_TOP = (18, 20, 34)
BG_BOTTOM = (34, 22, 54)
WALL_COLOR = (90, 95, 130)
PEG_COLOR = (120, 126, 165)
GATE_COLOR = (255, 255, 255, 40)
FINISH_COLOR = (255, 221, 89)
TEXT_COLOR = (255, 255, 255)

_FONT_CACHE: dict[int, ImageFont.ImageFont] = {}


def _font(size: int) -> ImageFont.ImageFont:
    if size not in _FONT_CACHE:
        try:
            _FONT_CACHE[size] = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size
            )
        except OSError:
            _FONT_CACHE[size] = ImageFont.load_default()
    return _FONT_CACHE[size]


def _vertical_gradient(width: int, height: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    base = Image.new("RGB", (width, height), top)
    draw = ImageDraw.Draw(base)
    for y in range(height):
        t = y / max(1, height - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (width, y)], fill=color)
    return base


class Renderer:
    def __init__(self, width: int, height: int, title: str):
        self.width = width
        self.height = height
        self.title = title
        self._background = _vertical_gradient(width, height, BG_TOP, BG_BOTTOM)
        self._rng = random.Random(0)

    def render(self, sim: Simulation, frame_index: int, confetti: bool) -> Image.Image:
        img = self._background.copy()
        draw = ImageDraw.Draw(img, "RGBA")
        track = sim.track

        for gy in track.gate_ys:
            draw.line([(40, gy), (self.width - 40, gy)], fill=GATE_COLOR, width=2)

        for px, py in track.pegs:
            draw.ellipse([px - 10, py - 10, px + 10, py + 10], fill=PEG_COLOR)

        draw.line(
            [(40, track.finish_y), (self.width - 40, track.finish_y)],
            fill=FINISH_COLOR,
            width=4,
        )

        draw.line([(40, 0), (40, self.height)], fill=WALL_COLOR, width=6)
        draw.line([(self.width - 40, 0), (self.width - 40, self.height)], fill=WALL_COLOR, width=6)

        for x, y, color, is_winner in sim.ball_states():
            r = BALL_RADIUS
            bbox = [x - r, y - r, x + r, y + r]
            draw.ellipse(bbox, fill=color, outline=(255, 255, 255, 180), width=2 if is_winner else 1)

        draw.text((self.width / 2, 36), self.title, fill=TEXT_COLOR, font=_font(28), anchor="ma")
        draw.text(
            (self.width / 2, 72),
            f"balls: {len(sim.balls)}",
            fill=(220, 220, 230),
            font=_font(18),
            anchor="ma",
        )

        if sim.winner is not None:
            draw.text(
                (self.width / 2, self.height / 2 - 20),
                "WINNER!",
                fill=FINISH_COLOR,
                font=_font(48),
                anchor="ma",
            )
            if confetti:
                for _ in range(40):
                    cx = self._rng.uniform(0, self.width)
                    cy = self._rng.uniform(0, self.height)
                    c = self._rng.choice(
                        [(255, 99, 97), (255, 221, 89), (121, 222, 137), (92, 201, 255), (219, 118, 255)]
                    )
                    draw.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=c)

        return img
