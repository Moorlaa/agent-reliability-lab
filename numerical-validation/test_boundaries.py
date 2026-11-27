"""Regression checks for literal JSON numbers at the tolerance limits."""

from pathlib import Path
import unittest

from grader import evaluate_text, loads, reference


def candidate(*, alpha="4200", beta="6750", gamma="2600", total="13550"):
    return (
        '{"energies": ['
        f'{{"device": "alpha", "value": {alpha}, "unit": "J"}},'
        f'{{"device": "beta", "value": {beta}, "unit": "J"}},'
        f'{{"device": "gamma", "value": {gamma}, "unit": "J"}}'
        f'], "total": {{"value": {total}, "unit": "J"}}}}'
    )


class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = loads(Path(__file__).with_name("inputs.json").read_text())
        cls.expected = reference(source)

    def test_inclusive_device_boundaries(self):
        for device, value in {"alpha": "4199.9999958", "gamma": "2600.0000036"}.items():
            with self.subTest(device=device):
                outcome = evaluate_text(candidate(**{device: value}), self.expected)
                self.assertEqual(outcome, {"pass": True, "errors": []})

    def test_values_just_outside_device_boundaries(self):
        values = {
            "alpha": "4199.9999957999999999999999999999999",
            "gamma": "2600.0000036000000000000000000000001",
        }
        for device, value in values.items():
            with self.subTest(device=device):
                outcome = evaluate_text(candidate(**{device: value}), self.expected)
                self.assertEqual(outcome, {"pass": False, "errors": [f"incorrect energy: {device}"]})

    def test_total_consistency_boundary(self):
        lower_energies = {"alpha": "4199.9999958", "beta": "6749.99999325"}
        boundary = candidate(**lower_energies, gamma="2599.9999974")
        outside = candidate(**lower_energies, gamma="2599.9999973999999999999999999999999")
        self.assertEqual(evaluate_text(boundary, self.expected), {"pass": True, "errors": []})
        self.assertEqual(
            evaluate_text(outside, self.expected),
            {"pass": False, "errors": ["total disagrees with the submitted device energies"]},
        )

    def test_extreme_exponents_fail_gracefully(self):
        for value in ("1e999999999", "1e-999999999", "1e999999999999999999999999999"):
            with self.subTest(value=value):
                outcome = evaluate_text(candidate(alpha=value), self.expected)
                self.assertFalse(outcome["pass"])
                self.assertTrue(outcome["errors"])


if __name__ == "__main__":
    unittest.main()
