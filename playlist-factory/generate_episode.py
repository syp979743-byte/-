#!/usr/bin/env python3
"""CLI entry point: simulates one "ball race" episode, renders it to an mp4,
and generates a thumbnail. Run `python3 generate_episode.py --help` for options.

Example:
    python3 generate_episode.py --title "Ball Race #1" --duration 40
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from ball_race.audio import render_audio, write_wav  # noqa: E402
from ball_race.render import Renderer  # noqa: E402
from ball_race.simulate import Simulation  # noqa: E402
from ball_race.thumbnail import generate_thumbnail  # noqa: E402

DEFAULT_KEYS_PATH = HERE / "keys.local.json"
DEFAULT_OUTPUT_DIR = HERE / "output"


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate one ball-race episode video.")
    p.add_argument("--title", default="Ball Race", help="Episode title shown on screen and used for the thumbnail prompt.")
    p.add_argument("--seed", type=int, default=None, help="Random seed (defaults to current time).")
    p.add_argument("--width", type=int, default=720)
    p.add_argument("--height", type=int, default=1280)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--duration", type=float, default=40.0, help="Max simulated seconds before cutting the episode, win or no win.")
    p.add_argument("--balls", type=int, default=3, help="Number of balls at the start.")
    p.add_argument("--gates", type=int, default=4, help="Number of duplicator gates down the track.")
    p.add_argument("--max-balls", type=int, default=150)
    p.add_argument("--out-dir", default=str(DEFAULT_OUTPUT_DIR))
    p.add_argument("--keys", default=str(DEFAULT_KEYS_PATH))
    p.add_argument("--keep-frames", action="store_true", help="Don't delete the intermediate PNG frames/audio after encoding.")
    p.add_argument("--no-thumbnail", action="store_true", help="Skip thumbnail generation entirely.")
    p.add_argument("--mute", action="store_true", help="Skip sound effects entirely and produce a silent video.")
    return p.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    seed = args.seed if args.seed is not None else int(time.time())

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    slug = f"{stamp}_seed{seed}"
    frames_dir = out_dir / f"frames_{slug}"
    frames_dir.mkdir(parents=True, exist_ok=True)
    video_path = out_dir / f"episode_{slug}.mp4"
    thumbnail_path = out_dir / f"episode_{slug}_thumb.png"

    sim = Simulation(
        width=args.width,
        height=args.height,
        seed=seed,
        initial_balls=args.balls,
        num_gates=args.gates,
        max_balls=args.max_balls,
    )
    renderer = Renderer(args.width, args.height, args.title)

    physics_substeps_per_frame = max(1, round((1 / args.fps) / sim.dt))
    max_sim_frames = int(args.duration / sim.dt)
    post_finish_grace_frames = int(1.5 / sim.dt)  # linger ~1.5s on the winner

    print(f"[sim] seed={seed} size={args.width}x{args.height} fps={args.fps} max_duration={args.duration}s")

    rendered_frames = 0
    peak_balls = len(sim.balls)
    last_frame_path: Path | None = None

    while True:
        for _ in range(physics_substeps_per_frame):
            sim.step()
            peak_balls = max(peak_balls, len(sim.balls))
            if sim.is_done(max_sim_frames, post_finish_grace_frames):
                break

        confetti = sim.winner is not None
        img = renderer.render(sim, rendered_frames, confetti=confetti)
        frame_path = frames_dir / f"frame_{rendered_frames:06d}.png"
        img.save(frame_path)
        last_frame_path = frame_path
        rendered_frames += 1

        if sim.is_done(max_sim_frames, post_finish_grace_frames):
            break

    print(f"[sim] done after {rendered_frames} frames, winner={'yes' if sim.winner else 'no'}, peak_balls={peak_balls}")

    audio_path = None
    if not args.mute:
        video_duration = rendered_frames / args.fps
        track = render_audio(sim.sound_events, total_duration=video_duration)
        audio_path = out_dir / f"episode_{slug}.wav"
        write_wav(audio_path, track)
        print(f"[audio] {len(sim.sound_events)} sound events rendered -> {audio_path}")

    encode_video(frames_dir, args.fps, audio_path, video_path)
    print(f"[video] saved -> {video_path}")

    if audio_path and not args.keep_frames:
        audio_path.unlink(missing_ok=True)

    if not args.no_thumbnail:
        try:
            generate_thumbnail(
                title=args.title,
                out_path=thumbnail_path,
                keys_path=args.keys,
                fallback_image_path=last_frame_path,
            )
            print(f"[thumbnail] saved -> {thumbnail_path}")
        except Exception as exc:  # thumbnail failure should never fail the whole episode
            print(f"[thumbnail] skipped entirely: {exc}")

    if not args.keep_frames:
        shutil.rmtree(frames_dir, ignore_errors=True)
    else:
        print(f"[frames] kept at {frames_dir}")

    print(f"\nEpisode ready: {video_path}")
    return 0


def encode_video(frames_dir: Path, fps: int, audio_path: Path | None, out_path: Path) -> None:
    cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-i", str(frames_dir / "frame_%06d.png")]
    if audio_path is not None:
        cmd += ["-i", str(audio_path)]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
    if audio_path is not None:
        cmd += ["-c:a", "aac", "-b:a", "160k", "-shortest"]
    cmd += ["-movflags", "+faststart", str(out_path)]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
