"""Small, explicit evaluator for the synthetic specification. Python standard library only."""
from __future__ import annotations
import argparse
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
import math
from pathlib import Path
from typing import Any

FACTORS = {"Wh": Fraction(1), "kWh": Fraction(1000), "J": Fraction(1, 3600)}
TOLERANCE = Fraction(1, 10**9)


class _ReferenceEnergy(float):
    """Keep the float used by the original checks and its exact grading value."""

    def __new__(cls, approximate: float, exact: Fraction):
        energy = super().__new__(cls, approximate)
        energy.exact = exact
        return energy

    def __getnewargs__(self) -> tuple[float, Fraction]:
        return float(self), self.exact


def _as_fraction(value: Any) -> Fraction:
    if isinstance(value, _ReferenceEnergy):
        return value.exact
    if isinstance(value, float):
        return Fraction(str(value))
    return Fraction(value)


def close(a: Fraction, b: Fraction) -> bool:
    return abs(a - b) <= max(TOLERANCE, TOLERANCE * max(abs(a), abs(b)))

def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key: " + key)
        out[key] = value
    return out

def loads(text: str) -> Any:
    def reject_constant(value: str) -> None:
        raise ValueError("non-standard JSON constant: " + value)

    def parse_decimal(token: str) -> Decimal:
        try:
            return Decimal(token)
        except InvalidOperation:
            raise ValueError("value is outside the supported numeric range") from None

    return json.loads(
        text, object_pairs_hook=_unique, parse_constant=reject_constant, parse_float=parse_decimal
    )

def reference(source: dict[str, Any]) -> dict[str, float]:
    """Trapezoidal integration of the synthetic piecewise-linear traces."""
    result = {}
    for device in source["devices"]:
        samples = [(Fraction(time), Fraction(power)) for time, power in device["samples"]]
        terms = [(b[0] - a[0]) * (a[1] + b[1]) / 2
                 for a, b in zip(samples, samples[1:])]
        result[device["id"]] = _ReferenceEnergy(
            math.fsum(terms) / 3600.0, sum(terms, Fraction(0)) / 3600
        )
    return result

def quantity(item: Any, keys: set[str]) -> Fraction:
    if not isinstance(item, dict) or set(item) != keys:
        raise ValueError("unexpected quantity schema")
    value, unit = item["value"], item["unit"]
    if type(value) not in (int, float, Decimal, _ReferenceEnergy):
        raise ValueError("value must be a number, not a boolean or string")
    try:
        numeric = float(value)
    except (ValueError, OverflowError):
        raise ValueError("value is outside the supported numeric range") from None
    if not math.isfinite(numeric) or value < 0:
        raise ValueError("value must be finite and nonnegative")
    if not isinstance(unit, str) or unit not in FACTORS:
        raise ValueError("unsupported unit")
    factor = FACTORS[unit]
    if not math.isfinite(numeric * float(factor)):
        raise ValueError("converted quantity is not finite")
    # Guard the original numeric range before constructing a Fraction. Converting a
    # Decimal such as 1e-999999999 directly would expand a huge denominator.
    if numeric == 0:
        return Fraction(0)
    return _as_fraction(value) * factor

def evaluate(candidate: Any, expected: dict[str, float]) -> dict[str, Any]:
    errors = []
    try:
        if not isinstance(candidate, dict):
            raise ValueError("top-level object required")
        if set(candidate) not in ({"energies", "total"}, {"energies", "total", "note"}):
            raise ValueError("unexpected top-level schema")
        if "note" in candidate and not isinstance(candidate["note"], str):
            raise ValueError("note must be a string")
        rows = candidate["energies"]
        if not isinstance(rows, list):
            raise ValueError("energies must be a list")
        seen = {}
        for row in rows:
            value = quantity(row, {"device", "value", "unit"})
            label = row["device"]
            if not isinstance(label, str) or label not in expected:
                raise ValueError("unexpected device identifier")
            if label in seen:
                raise ValueError("duplicate device identifier")
            seen[label] = value
        if set(seen) != set(expected):
            errors.append("device coverage differs from the specification")
        exact_expected = {label: _as_fraction(value) for label, value in expected.items()}
        for label, value in seen.items():
            if not close(value, exact_expected[label]):
                errors.append("incorrect energy: " + label)
        total = quantity(candidate["total"], {"value", "unit"})
        if not close(total, sum(exact_expected.values(), Fraction(0))):
            errors.append("incorrect total")
        if not close(total, sum(seen.values(), Fraction(0))):
            errors.append("total disagrees with the submitted device energies")
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        errors.append(str(exc))
    return {"pass": not errors, "errors": errors}

def evaluate_text(text: str, expected: dict[str, float]) -> dict[str, Any]:
    try:
        return evaluate(loads(text), expected)
    except (ValueError, TypeError, RecursionError) as exc:
        return {"pass": False, "errors": ["invalid JSON: " + str(exc)]}

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    try:
        source = loads(Path(__file__).with_name("inputs.json").read_text())
        text = args.candidate.read_text()
        if len(text) > 1_000_000:
            raise ValueError("candidate too large for this demonstration")
        result = evaluate_text(text, reference(source))
    except (OSError, ValueError) as exc:
        parser.exit(2, "Cannot read the demonstration input: " + str(exc) + "\n")
    print(json.dumps(result, indent=2))
    return 0 if result["pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
