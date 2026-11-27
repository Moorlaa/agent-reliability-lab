# Verification Lab

Given `inputs.json`, integrate each device's power in watts over time in seconds. Between consecutive samples assume that power changes linearly. Report each device's energy and the total in the candidate JSON. The fixture and original specification are also included.

## Output contract

1. The top level object contains `energies` (list) and `total` (object). It can also contain one unscored string `note`.
2. Each row in `energies` has exactly `device`, `value`, and `unit`. Each device must appear once. Row order is free. The `total` object has exactly `value` and `unit`.
3. Units are Wh, kWh, or J. Values are finite, nonnegative JSON numbers. Booleans, numeric strings, extra keys, and duplicate object keys are invalid.
4. Convert quantities to Wh. Compare with the inclusive maximum of 1e-9 Wh and 1e-9 times the larger of the two magnitudes. The total must match both the reference total and the sum of the submitted entries.

## Reproduce locally

```sh
python3 -B run_checks.py
python3 -B test_boundaries.py -v
python3 -B grader.py example_valid.json
python3 -B grader.py example_invalid.json
```

The validator exits 0 for an accepted candidate, 1 for a rejected one, and 2 for unreadable demonstration inputs. The invalid example swaps two per device values and preserves their sum. Re running the original suite regenerates the example answers and the case by case `results.json`.

This is an AI assisted portfolio exercise built on one synthetic task from October 2026. Exact decimal quantities are preserved at tolerance boundaries. The suite accepted 166 valid variants and rejected 24 seeded defects on Python 3.12.14 and 3.15.0; all four boundary methods passed. The generator uses the grader's reference values. See [the verification record](../VERIFICATION.md) for the current test scope and [CHANGELOG.md](CHANGELOG.md) for technical revisions.
