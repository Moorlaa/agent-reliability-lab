"""Reproducible, synthetic grading audit of eight answers to one task.

The original grader and fixture remain unchanged. No model or network calls.
"""
from __future__ import annotations

import argparse
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path

import grader

ROOT = Path(__file__).resolve().parent
PASS, WRONG, UNPARSED = "PASS", "WRONG", "UNPARSED"


def reconstruct_joules(source_text: str) -> dict[str, Fraction]:
    """Integrate each interval as a rectangle plus a signed triangle."""
    source = json.loads(source_text, parse_float=Decimal)
    result = {}
    for device in source["devices"]:
        joules = Fraction(0)
        points = [(Fraction(t), Fraction(p)) for t, p in device["samples"]]
        for (t0, p0), (t1, p1) in zip(points, points[1:]):
            dt = t1 - t0
            joules += p0 * dt + (p1 - p0) * dt / 2
        result[device["id"]] = joules
    return result


def answer(rows, total=13550) -> str:
    return json.dumps({
        "energies": [{"device": device, "value": value, "unit": unit}
                     for device, value, unit in rows],
        "total": {"value": total, "unit": "J"},
    }, separators=(",", ":"), allow_nan=False)


def fixtures() -> list[tuple[str, str, str]]:
    # These literals were chosen from the signed-area calculation, not generated
    # from the grader's reference key. Labels are declared before scoring.
    correct = [("alpha", 4200, "J"), ("beta", 6750, "J"), ("gamma", 2600, "J")]
    correct_alternate = [("gamma", 2600, "J"), ("beta", 1.875, "Wh"), ("alpha", 4200, "J")]
    swapped = [("alpha", 6750, "J"), ("beta", 4200, "J"), ("gamma", 2600, "J")]
    swapped_alternate = [("gamma", 2600, "J"), ("alpha", 1.875, "Wh"), ("beta", 4200, "J")]
    offset = [("alpha", 4201, "J"), ("beta", 6749, "J"), ("gamma", 2600, "J")]
    duplicate = answer(correct)[:-1] + ',"total":{"value":13550,"unit":"J"}}'
    return [
        ("correct", answer(correct), PASS),
        ("valid_alternative", answer(correct_alternate), PASS),
        ("swapped_components", answer(swapped), WRONG),
        ("swapped_alternative", answer(swapped_alternate), WRONG),
        ("balanced_offset", answer(offset), WRONG),
        ("wrong_total", answer(correct, 13549), WRONG),
        ("truncated_json", "{", UNPARSED),
        ("duplicate_key", duplicate, UNPARSED),
    ]


def total_only(candidate, expected) -> dict:
    """Intentionally weak baseline: use the same total tolerance, ignore rows."""
    try:
        submitted = grader.quantity(candidate["total"], {"value", "unit"})
        target = sum((v.exact for v in expected.values()), Fraction(0))
    except (ValueError, KeyError, TypeError, OverflowError) as exc:
        return {"status": WRONG, "errors": [str(exc)]}
    if grader.close(submitted, target):
        return {"status": PASS, "errors": []}
    return {"status": WRONG, "errors": ["submitted total differs from the reference total"]}


def strict(candidate, expected) -> dict:
    outcome = grader.evaluate(candidate, expected)
    return {"status": PASS if outcome["pass"] else WRONG, "errors": outcome["errors"]}


def measure(rows, key: str) -> dict:
    outcomes = [r[key]["status"] for r in rows]
    n = len(outcomes)
    passed = outcomes.count(PASS)
    wrong = outcomes.count(WRONG)
    unparsed = outcomes.count(UNPARSED)
    if passed + wrong + unparsed != n:
        raise ValueError("Unknown grading status")
    parsed = passed + wrong
    # Exact numerator/denominator pairs, not rounded floating-point estimates.
    return {"pass": passed, "wrong": wrong, "unparsed": unparsed,
            "coverage": {"numerator": parsed, "denominator": n},
            "accuracy_on_parsed": {"numerator": passed, "denominator": parsed},
            "accuracy_on_all_attempts": {"numerator": passed, "denominator": n}}


def produce_report() -> dict:
    source_text = (ROOT / "inputs.json").read_text(encoding="utf-8")
    independent_j = reconstruct_joules(source_text)
    reference = grader.reference(grader.loads(source_text))
    comparison = {key: reference[key].exact * 3600 == value
                  for key, value in independent_j.items()}
    if set(reference) != set(independent_j) or not all(comparison.values()):
        raise RuntimeError("Reference reconstruction disagrees")

    # Inject a deliberately bad reference with the same aggregate energy.
    swapped_reference = dict(reference)
    swapped_reference["alpha"], swapped_reference["beta"] = (
        reference["beta"], reference["alpha"])
    rows = []
    for case_id, raw, expected_status in fixtures():
        row = {"case_id": case_id, "raw_response": raw, "expected_status": expected_status}
        try:
            candidate = grader.loads(raw)
        except (ValueError, TypeError, RecursionError) as exc:
            # This demo treats text rejected by the declared strict JSON parser
            # as UNPARSED. Valid JSON with a bad answer/schema is WRONG.
            row["parse_error"] = str(exc)
            for key in ("total_only", "strict", "swapped_reference"):
                row[key] = {"status": UNPARSED, "errors": []}
        else:
            row["total_only"] = total_only(candidate, reference)
            row["strict"] = strict(candidate, reference)
            row["swapped_reference"] = strict(candidate, swapped_reference)
        if row["strict"]["status"] != expected_status:
            raise RuntimeError("Unexpected strict verdict for " + case_id)
        rows.append(row)

    summaries = {key: measure(rows, key)
                 for key in ("total_only", "strict", "swapped_reference")}
    changed = [r["case_id"] for r in rows
               if r["strict"]["status"] != r["swapped_reference"]["status"]]
    return {
        "scope": "Eight authored synthetic responses to one numerical task; no model runs, client data, real benchmark results or certification.",
        "reference_joules": {key: str(value) for key, value in independent_j.items()},
        "reference_total_joules": str(sum(independent_j.values(), Fraction(0))),
        "reference_reconstruction_agreement": comparison,
        "methods": {
            "total_only": "Deliberately weak comparator; validates only the submitted total.",
            "strict": "Unmodified original grader with independently reconstructed reference checked against its key.",
            "swapped_reference": "Same strict grader with alpha and beta reference values deliberately exchanged.",
            "parse_policy": "Rejected JSON (including duplicate keys) is UNPARSED; parsed but invalid answers are WRONG. Operational errors abort the demonstration."
        },
        "rows": rows,
        "summaries": summaries,
        "reference_swap_changed_case_ids": changed,
        "denominator_comparison": {
            "same_strict_pass_count": summaries["strict"]["pass"],
            "parsed_only": summaries["strict"]["accuracy_on_parsed"],
            "all_attempts": summaries["strict"]["accuracy_on_all_attempts"],
            "note": "The all-attempts policy includes unparsed answers in the denominator without reclassifying the underlying parse status."
        }
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="Compare against the committed report.")
    args = ap.parse_args()
    report = produce_report()
    if args.check:
        saved = json.loads((ROOT / "audit_demo_results.json").read_text(encoding="utf-8"))
        if report != saved:
            print("Audit demo differs from the committed report")
            return 1
        print("Audit demo report matches the committed evidence")
    else:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
