# Verification Lab change log

The original grader rejected `4199.9999958 J` for `alpha` and `2600.0000036 J` for `gamma`. Both values are exactly on the inclusive tolerance limit. The grader now preserves JSON decimals and uses rational arithmetic for unit conversion, the reference integral, tolerance comparisons, and the consistency check on the submitted total.

The input magnitude guard runs before rational conversion to bound work for extreme exponents. Magnitudes beyond the finite float range are rejected. Tiny nonnegative magnitudes that underflow to zero fail the relevant numerical check for this strictly positive fixture.

`test_boundaries.py` covers both literal limits, values just outside them, the boundary for total consistency, and extreme exponents.

## Local verification

Python 3.12.14. Commands ran from this distribution directory unless noted.

| Command | Observed result |
| --- | --- |
| `python3 -B test_boundaries.py -v` | Exit 0. All four regression tests passed. |
| `python3 -B run_checks.py` | Exit 0. All 166 valid cases were accepted and all 24 invalid cases were rejected. The total-only baseline accepted swapped values and the strict grader rejected them. |
| `python3 -B grader.py example_valid.json` | Exit 0. Accepted. |
| `python3 -B grader.py example_invalid.json` | Exit 1. Rejected with incorrect device energies. |
| `python3 -B grader.py missing_candidate.json` | Exit 2. The candidate file could not be read. |

Before the change, this regression script was run against the original `grader.py`. It exited 1 with three failed assertions at the inclusive boundaries. To reproduce that baseline, run the following from the original lab directory with `VERIFICATION_LAB_PATCHED` set to the absolute path of this distribution directory.

```sh
python3 -B - "$VERIFICATION_LAB_PATCHED/test_boundaries.py" <<'PY'
import grader
import runpy
import sys

path = sys.argv.pop()
print(grader.__file__, flush=True)
runpy.run_path(path, run_name="__main__")
PY
```
