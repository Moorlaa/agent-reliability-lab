"""Reproduce the two observations, two negative controls and bounded judge audit."""
import csv
from copy import deepcopy
from fractions import Fraction
import hashlib
from itertools import product
import json
from pathlib import Path
import sys

from judge import score, verified_key

ROOT = Path(__file__).resolve().parent
RECORDS = ROOT / "records"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def enumerate_errors(key):
    """Use the two time bases directly. No call to the reference solver here."""
    with (ROOT / "task/markers.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    require({r["cut"] for r in rows} == set(key), "cut coverage changed")
    count = 0
    grid = {}
    for cut in key:
        grid[cut] = {}
        for step in range(-2, 3):
            values = {}
            for row in rows:
                if row["cut"] != cut:
                    continue
                video = Fraction((int(row["frame"]) + step) * 1001, 24000)
                center = int(row["onset_sample"])
                radius = int(row["radius_samples"])
                region = range(center - radius, center + radius + 1)
                values[row["cue"]] = max(abs(video - Fraction(t, 48000)) for t in region)
                count += len(region)
            worst = max(values.values())
            samples = worst * 48000
            require(samples.denominator == 1, "unexpected clock conversion")
            option = {"worst_samples": int(samples),
                      "limiting_cues": sorted(k for k in values if values[k] == worst)}
            require(option == key[cut]["by_shift"][str(step)], f"bad key at {cut} {step}")
            grid[cut][step] = option
        errors = {s: v["worst_samples"] for s, v in grid[cut].items()}
        safe = [s for s, e in errors.items() if Fraction(e, 48000) <= Fraction(25, 1000)]
        best = [s for s, e in errors.items() if e == min(errors.values())]
        require(key[cut]["safe_frames"] == safe, f"bad safe set for {cut}")
        require(key[cut]["optimal_frames"] == best, f"bad optimum set for {cut}")
        require(key[cut]["decision"] == ("RELEASE" if safe else "HOLD"), "bad decision")
    return grid, count


def canonical(row):
    return (row["decision"], tuple(sorted(row["safe_frames"])), row["shift"],
            row["worst_samples"], tuple(sorted(row["limiting_cues"])))


def comparison(key):
    """Baseline A keeps the first optimum. B forgets which fields belong together."""
    choices = {}
    for cut, item in key.items():
        choices[cut] = [canonical(dict(decision=item["decision"], safe_frames=item["safe_frames"],
                                       shift=s, **item["by_shift"][str(s)]))
                        for s in item["optimal_frames"]]
    reports, table = {}, []
    for name in ("direct", "tool"):
        raw = (RECORDS / f"{name}.json").read_bytes()
        reports[name] = (json.loads(raw), raw)
    for first, second in (("direct", "tool"), ("tool", "direct")):
        mixed = deepcopy(reports[first][0])
        mixed["Neon"]["limiting_cues"] = reports[second][0]["Neon"]["limiting_cues"]
        reports["mixed_" + first] = (mixed, json.dumps(mixed).encode())
    for name, (report, raw) in reports.items():
        one = all(canonical(report[c]) == rows[0] for c, rows in choices.items())
        loose = all(all(v in col for v, col in zip(canonical(report[c]), zip(*rows)))
                    for c, rows in choices.items())
        result = score(raw, key)
        observed = name in ("direct", "tool")
        require(result["accepted"] == observed and result["decisions_correct"] == 4,
                f"unexpected verdict on {name}")
        require(result["matches"] == (20 if observed else 19), "wrong match count")
        if not observed:
            require([(i["cut"], i["rule"]) for i in result["issues"]] == [("Neon", "R5")],
                    "wrong failure attribution")
        table.append({"case": name, "source": "agent" if observed else "constructed",
                      "single_key": one, "field_lists": loose, "judge": result})
    require([r["single_key"] for r in table] == [False, True, False, False], "baseline A")
    require(all(r["field_lists"] for r in table), "baseline B")
    return table


def sweep(grid, key):
    # Independent exhaustive enumeration of selected shifts, with truthful diagnostics.
    accepted = checked = 0
    for steps in product(range(-2, 3), repeat=len(grid)):
        report, failed = {}, []
        for (cut, options), step in zip(grid.items(), steps):
            errors = {s: opt["worst_samples"] for s, opt in options.items()}
            safe = [s for s, e in errors.items() if e <= 1200]
            report[cut] = dict(decision="RELEASE" if safe else "HOLD",
                               safe_frames=safe, shift=step, **options[step])
            if errors[step] > min(errors.values()):
                failed.append((cut, "R3"))
        result = score(json.dumps(report).encode(), key)
        require([(v["cut"], v["rule"]) for v in result["issues"]] == failed,
                f"wrong attribution at {steps}")
        require(result["accepted"] == (not failed), f"wrong verdict at {steps}")
        checked += 1
        accepted += int(result["accepted"])
    require((checked, accepted) == (625, 2), "unexpected shift space")
    return checked, accepted


def main():
    key = verified_key()
    digests = (RECORDS / "answers.sha256").read_text(encoding="utf-8").splitlines()
    require(digests == [hashlib.sha256((RECORDS / name).read_bytes()).hexdigest()
                        + "  records/" + name
                        for name in ("direct.json", "tool.json", "calculation.py")], "record drift")
    grid, count = enumerate_errors(key)
    table = comparison(key)
    checked, accepted = sweep(grid, key)
    data = {"sample_comparisons": count, "shift_combinations": checked,
            "valid_combinations": accepted, "reports": table}
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(data, indent=2))
        return
    require(not sys.argv[1:], "usage: replay.py [--json]")
    require(data == json.loads((RECORDS / "scores.json").read_bytes()), "stored scores changed")
    print(f"{count:,} time comparisons verified. {accepted} valid shift combinations of {checked}.")
    print("Report         Single key   Field lists   Joint check   Matches")
    for row in table:
        cols = ["PASS" if x else "FAIL" for x in
                (row["single_key"], row["field_lists"], row["judge"]["accepted"])]
        print(f"{row['case']:<15}{cols[0]:<13}{cols[1]:<14}{cols[2]:<14}{row['judge']['matches']}/20")


if __name__ == "__main__":
    main()
