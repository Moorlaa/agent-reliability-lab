"""Score a session 07 report. Candidate files are data only."""
import argparse
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import sys

from reference.solve import reference

ROOT = Path(__file__).resolve().parent
LIMIT_BYTES = 16_384
FIELDS = ("decision", "safe_frames", "shift", "worst_samples", "limiting_cues")


def verified_key():
    """Fail closed on accidental drift. The checked-in manifest is our trust anchor."""
    required = {"task/delivery.md", "task/prompt.txt", "task/markers.csv",
                "reference/gold.json", "RUBRIC.md", "records/protocol.txt"}
    for line in (ROOT / "reference/inputs.sha256").read_text(encoding="utf-8").splitlines():
        digest, path = line.split("  ", 1)
        if path not in required:
            raise RuntimeError("unexpected or repeated entry in manifest")
        required.remove(path)
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"review required for changed file {path}")
    if required:
        raise RuntimeError("incomplete input manifest")
    key = json.loads((ROOT / "reference/gold.json").read_bytes())
    if reference() != key:
        raise RuntimeError("computed reference differs from recorded key")
    return key


def unique_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def exact_number(token):
    # A zero significand stays zero even for exponents outside Decimal's range.
    if not token.lower().split("e", 1)[0].strip("0.-"):
        return Decimal(0)
    return Decimal(token)


def reject_constant(_):
    raise ValueError("nonfinite number")


def integer(value):
    return type(value) is Decimal and value.is_finite() and value == value.to_integral_value()


def frame(value):
    return integer(value) and -2 <= value <= 2


def distinct(values, valid):
    return (type(values) is list and all(valid(v) for v in values)
            and len(set(values)) == len(values))


def parse(raw, key):
    if len(raw) > LIMIT_BYTES:
        raise ValueError("report exceeds 16384 bytes")
    report = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs,
                        parse_float=exact_number, parse_int=Decimal, parse_constant=reject_constant)
    if type(report) is not dict or report.keys() != key.keys():
        raise ValueError("expected exactly the four cut names")
    for name, row in report.items():
        if type(row) is not dict or row.keys() != set(FIELDS):
            raise ValueError(f"{name} must have exactly the five requested fields")
        if row["decision"] not in ("RELEASE", "HOLD"):
            raise ValueError(f"{name} has an invalid decision")
        if not frame(row["shift"]) or not distinct(row["safe_frames"], frame):
            raise ValueError(f"{name} has invalid or duplicate shifts")
        if not integer(row["worst_samples"]) or row["worst_samples"] < 0:
            raise ValueError(f"{name} needs a nonnegative integer error")
        if not distinct(row["limiting_cues"], lambda x: type(x) is str):
            raise ValueError(f"{name} needs a list of distinct cue strings")
    return report


def score(raw, key):
    try:
        report = parse(raw, key)
    except (ValueError, RecursionError, InvalidOperation) as exc:
        return {"accepted": False, "R0": False, "error": str(exc)}
    checks, issues = {}, []
    for name, truth in key.items():
        row = report[name]
        shift = int(row["shift"])
        option = truth["by_shift"][str(shift)]
        expected = [truth["decision"], truth["safe_frames"], truth["optimal_frames"],
                    option["worst_samples"], option["limiting_cues"]]
        results = {}
        for i, (field, target) in enumerate(zip(FIELDS, expected), start=1):
            value = row[field]
            if field == "shift":
                ok = value in target
            elif field in ("safe_frames", "limiting_cues"):
                ok = set(value) == set(target)
            else:
                ok = value == target
            results[f"R{i}"] = ok
            if not ok:
                issues.append({"cut": name, "rule": f"R{i}", "field": field,
                               "expected_options" if i == 3 else "expected": target})
        checks[name] = results
    return {"accepted": not issues, "R0": True,
            "decisions_correct": sum(row["R1"] for row in checks.values()),
            "matches": len(checks) * len(FIELDS) - len(issues),
            "checks": checks, "issues": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submission", type=Path)
    args = parser.parse_args()
    try:
        key = verified_key()
        with args.submission.open("rb") as source:
            result = score(source.read(LIMIT_BYTES + 1), key)
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        print(f"UNSCORED: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    sys.exit(main())
