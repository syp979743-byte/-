"""Procedurally synthesizes sound effects for an episode (no external audio
files, so there's nothing to license): short clicks for bounces, rising
"pop" tones for ball duplication, and a triumphant chime when a ball
finishes. Events are mixed into a single mono track and written as a WAV
file, which generate_episode.py then muxes into the video with ffmpeg."""

from __future__ import annotations

import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SAMPLE_RATE = 44100


@dataclass
class SoundEvent:
    time: float
    kind: str  # "bounce" | "duplicate" | "finish"
    strength: float = 1.0  # roughly 0..1


def _envelope(n: int, attack: int, decay: int) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    a = max(1, min(attack, n))
    d = max(1, min(decay, n))
    env[:a] = np.linspace(0, 1, a, endpoint=False)
    env[n - d :] = np.minimum(env[n - d :], np.linspace(1, 0, d))
    return env


def _tone(freq: float, duration: float, volume: float) -> np.ndarray:
    n = max(1, int(duration * SAMPLE_RATE))
    t = np.arange(n) / SAMPLE_RATE
    wave_ = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * freq * 2 * t)
    env = _envelope(n, attack=int(0.002 * SAMPLE_RATE), decay=int(n * 0.85))
    return (wave_ * env * volume).astype(np.float32)


def _click(duration: float, volume: float, seed: int = 0) -> np.ndarray:
    n = max(1, int(duration * SAMPLE_RATE))
    noise = np.random.default_rng(seed).uniform(-1, 1, n).astype(np.float32)
    env = _envelope(n, attack=1, decay=n)
    return (noise * env * volume).astype(np.float32)


def _finish_chime(volume: float) -> np.ndarray:
    notes = (523.25, 659.25, 783.99)  # C5 E5 G5 major triad
    clips = [_tone(f, 0.6, volume) for f in notes]
    n = max(len(c) for c in clips)
    out = np.zeros(n, dtype=np.float32)
    for c in clips:
        out[: len(c)] += c
    return out


def render_audio(events: list[SoundEvent], total_duration: float, max_events: int = 4000) -> np.ndarray:
    n_total = max(1, int(total_duration * SAMPLE_RATE))
    track = np.zeros(n_total, dtype=np.float32)

    # Cap event count so a huge ball swarm can't blow up render time / loudness.
    if len(events) > max_events:
        step = len(events) / max_events
        events = [events[int(i * step)] for i in range(max_events)]

    for i, ev in enumerate(events):
        if ev.kind == "bounce":
            clip = _click(0.025, volume=0.10 * max(0.1, ev.strength), seed=i % 97)
        elif ev.kind == "duplicate":
            freq = 480 + 260 * max(0.0, min(1.0, ev.strength))
            clip = _tone(freq, 0.10, volume=0.3)
        elif ev.kind == "finish":
            clip = _finish_chime(volume=0.28)
        else:
            continue

        start = int(ev.time * SAMPLE_RATE)
        if start >= n_total:
            continue
        end = min(start + len(clip), n_total)
        track[start:end] += clip[: end - start]

    # Normalize to a consistent target loudness instead of only clamping
    # peaks -- a sparse/quiet scene (few balls, few bounces) should sound as
    # present as a busy one, not fade into near-silence.
    peak = float(np.max(np.abs(track))) if track.size else 0.0
    target_peak = 0.85
    if peak > 1e-6:
        track *= target_peak / peak

    return track


def write_wav(path: str | Path, track: np.ndarray, sample_rate: int = SAMPLE_RATE) -> None:
    pcm = (np.clip(track, -1.0, 1.0) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())
