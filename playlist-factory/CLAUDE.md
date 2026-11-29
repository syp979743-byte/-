# Playlist Factory (Ball Race)

This folder generates "ball race" videos: a physics simulation where a
handful of balls fall down a track, periodically **duplicate** at gate
lines, bounce off pegs, and race to a finish line. One run = one episode
(a short video clip). This is v1: it produces a single episode at a time,
not yet a full 1-hour compilation.

## When the user says something like "1 hour playlist - make one episode"
(Korean or English, phrasing may vary)

Run the generator with the project's virtualenv Python, not the system one:

```bash
./.venv/bin/python generate_episode.py --title "<pick or ask for a title>"
```

- If the user gave specifics (length, number of starting balls, number of
  gates, video size), pass them through: `--duration <seconds>`, `--balls
  <n>`, `--gates <n>`, `--width`, `--height`, `--fps`. Otherwise the
  defaults are fine for a quick episode (~40s sim, 720x1280 vertical video).
- After it finishes, tell the user the output video path (printed as
  `Episode ready: ...`) under `output/`, plus the thumbnail path if one was
  generated.
- If `.venv` doesn't exist yet, run `bash 설치.sh` first (it's idempotent),
  then retry.

## Layout

- `generate_episode.py` — CLI entry point (simulate -> render frames ->
  ffmpeg encode -> thumbnail).
- `ball_race/track.py` — builds the static track (walls, pegs, duplicator
  gate y-positions, finish line) in a pymunk Space.
- `ball_race/simulate.py` — steps physics, clones balls at gates, detects
  the winner at the finish line, and records sound events (bounce/
  duplicate/finish) via pymunk collision callbacks.
- `ball_race/render.py` — draws each frame with Pillow (no display/GUI
  needed, works headless).
- `ball_race/audio.py` — synthesizes sound effects procedurally (no
  external audio files/licensing involved): clicks for bounces, rising
  tones for duplication, a chime for the finish. Mixed into a WAV that
  `generate_episode.py` muxes into the mp4 with ffmpeg. Pass `--mute` to
  skip audio and get a silent video.
- `ball_race/thumbnail.py` — calls evolink.ai for a thumbnail image; falls
  back to a frame grabbed from the video if the key is missing or the call
  fails. **The evolink.ai image API shape here is a best-effort guess**
  (OpenAI-style `/v1/images/generations`) made without access to their live
  docs — if it's wrong, thumbnails will just silently fall back to a video
  frame, which is safe but worth fixing once you've seen evolink.ai's real
  API reference.
- `keys.local.json` — real API key, gitignored, created by `설치.sh` from
  `keys.local.json.example`. Never read this file's contents back to the
  user or put it in a commit/log.
- `output/` — generated videos/thumbnails (gitignored; not committed).

## Known v1 limitations (not yet built)

- No "assemble many episodes into one long video" step yet — each run is
  one standalone clip.
- Sound effects are procedural (bounce/duplicate/finish), not a licensed
  background music track or voiceover.
- The evolink.ai thumbnail call is unverified against real docs (see
  above) — if you get real evolink.ai API docs, update
  `ball_race/thumbnail.py::_call_evolink` and `keys.local.json.example`'s
  `evolink_image_endpoint` / `evolink_image_model` fields to match.
