"""Generates an episode thumbnail via evolink.ai, falling back to a frame
grabbed from the rendered video if the API key is missing or the call fails.

NOTE: evolink.ai's exact image-generation API could not be verified against
live docs when this was written (the domain wasn't reachable from the build
sandbox). This assumes an OpenAI-compatible `/v1/images/generations`
endpoint with `{model, prompt, size, n}` -> `{"data": [{"url": ...}]}` or
`{"data": [{"b64_json": ...}]}`. If that guess is wrong, the call fails
cleanly and the pipeline falls back automatically -- check evolink.ai's own
API reference and adjust `_call_evolink` below once you've seen it.
"""

from __future__ import annotations

import base64
import json
import shutil
from pathlib import Path

import requests

DEFAULT_ENDPOINT = "https://evolink.ai/v1/images/generations"
DEFAULT_MODEL = "dall-e-3"
TIMEOUT_SECONDS = 60


def _load_keys(keys_path: str | Path) -> dict:
    path = Path(keys_path)
    if not path.exists():
        return {}
    try:
        with path.open(encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def generate_thumbnail(
    title: str,
    out_path: str | Path,
    keys_path: str | Path,
    fallback_image_path: str | Path | None,
    size: str = "1024x1792",
) -> Path:
    out_path = Path(out_path)
    keys = _load_keys(keys_path)
    api_key = keys.get("evolink")

    if api_key:
        try:
            _call_evolink(
                api_key=api_key,
                endpoint=keys.get("evolink_image_endpoint", DEFAULT_ENDPOINT),
                model=keys.get("evolink_image_model", DEFAULT_MODEL),
                title=title,
                size=size,
                out_path=out_path,
            )
            print(f"[thumbnail] evolink.ai generated thumbnail -> {out_path}")
            return out_path
        except Exception as exc:  # any failure here must fall back, not crash the episode
            print(f"[thumbnail] evolink.ai 호출 실패, 프레임 썸네일로 대체한다: {exc}")
    else:
        print("[thumbnail] keys.local.json에 evolink 키가 없다. 프레임 썸네일로 대체한다.")

    if fallback_image_path and Path(fallback_image_path).exists():
        shutil.copyfile(fallback_image_path, out_path)
        return out_path

    raise RuntimeError("no evolink key and no fallback frame available for thumbnail")


def _call_evolink(api_key: str, endpoint: str, model: str, title: str, size: str, out_path: Path) -> None:
    prompt = (
        f"Vibrant, high-contrast video thumbnail for a satisfying 'ball race' "
        f"physics simulation titled '{title}'. Colorful bouncing marbles "
        f"multiplying down a track, dynamic motion blur, bold clean composition, "
        f"no text."
    )
    resp = requests.post(
        endpoint,
        headers={"Authorization": f"Bearer {api_key}"},
        json={"model": model, "prompt": prompt, "size": size, "n": 1},
        timeout=TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    data = resp.json()
    items = data.get("data") or []
    if not items:
        raise ValueError(f"unexpected response shape: {data!r}")
    item = items[0]

    if item.get("b64_json"):
        out_path.write_bytes(base64.b64decode(item["b64_json"]))
        return
    if item.get("url"):
        img_resp = requests.get(item["url"], timeout=TIMEOUT_SECONDS)
        img_resp.raise_for_status()
        out_path.write_bytes(img_resp.content)
        return
    raise ValueError(f"response item had neither b64_json nor url: {item!r}")
