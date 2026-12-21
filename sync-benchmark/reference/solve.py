"""Rebuild the complete answer key for session 07 using integer sample positions."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent / "task"
RATE = 48_000
FRAME, remainder = divmod(RATE * 1001, 24_000)
if remainder:
    raise ValueError("This session requires integral samples per frame")
LIMIT = 25 * RATE // 1000
SHIFTS = range(-2, 3)


def read_log(path):
    cuts = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            cues = cuts.setdefault(row["cut"], {})
            cue = row["cue"]
            if cue in cues:
                raise ValueError(f"Duplicate marker {cue}")
            frame, onset, radius = (int(row[k]) for k in ("frame", "onset_sample", "radius_samples"))
            if radius < 0:
                raise ValueError("Negative uncertainty")
            cues[cue] = frame * FRAME - onset, radius
    return cuts


def options(cues):
    choices = {}
    for shift in SHIFTS:
        errors = {cue: abs(delta + shift * FRAME) + radius
                  for cue, (delta, radius) in cues.items()}
        worst = max(errors.values())
        choices[shift] = {
            "worst_samples": worst,
            "limiting_cues": sorted(cue for cue, e in errors.items() if e == worst),
        }
    return choices


def reference(path=TASK / "markers.csv"):
    result = {}
    for name, cues in read_log(path).items():
        shifts = options(cues)
        best = min(v["worst_samples"] for v in shifts.values())
        safe = [k for k, v in shifts.items() if v["worst_samples"] <= LIMIT]
        result[name] = {
            "decision": "RELEASE" if safe else "HOLD",
            "safe_frames": safe,
            "optimal_frames": [k for k, v in shifts.items() if v["worst_samples"] == best],
            "by_shift": {str(k): v for k, v in shifts.items()},
        }
    return result


if __name__ == "__main__":
    print(json.dumps(reference(), indent=2))
