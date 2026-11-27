#!/usr/bin/env python3
"""Generate only the two silent synthetic fixtures defined in SPEC.md."""
import argparse
import json
from pathlib import Path
import wave


def make_fixture(root):
    root = Path(root)
    (root / "audio").mkdir(parents=True, exist_ok=True)
    clips = []
    for clip_id, rate, channels, frames in [
        ("mono_clip", 8000, 1, 2000),
        ("stereo_clip", 16000, 2, 4000),
    ]:
        relative = f"audio/{clip_id}.wav"
        with wave.open(str(root / relative), "wb") as audio:
            audio.setnchannels(channels)
            audio.setsampwidth(2)
            audio.setframerate(rate)
            audio.writeframes(b"\x00" * frames * channels * 2)
        clips.append({
            "id": clip_id, "file": relative, "sample_rate_hz": rate,
            "channels": channels, "sample_width_bits": 16, "frame_count": frames,
            "duration_seconds": 0.25, "duration_tolerance_seconds": 0.000001,
        })
    destination = root / "delivery.json"
    destination.write_text(json.dumps({"schema_version": 1, "clips": clips}, indent=2) + "\n", encoding="utf-8")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", default="sample")
    args = parser.parse_args()
    print(make_fixture(args.directory))
