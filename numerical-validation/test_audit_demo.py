"""Independent expected-value assertions for the new synthetic demonstration."""
import unittest
from fractions import Fraction
from audit_demo import produce_report, PASS, WRONG, UNPARSED


class AuditDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = produce_report()

    def test_reference_from_input_traces(self):
        # Areas (J): alpha 560 + 1440 + 2200; beta 1350 + 5400;
        # gamma 640 + 1260 + 700. Derived directly from inputs.json.
        expected = {"alpha": 4200, "beta": 6750, "gamma": 2600}
        self.assertEqual({k: Fraction(v) for k, v in self.report["reference_joules"].items()}, expected)
        self.assertEqual(Fraction(self.report["reference_total_joules"]), 13550)
        self.assertTrue(all(self.report["reference_reconstruction_agreement"].values()))

    def test_all_outcomes_and_reference_swaps(self):
        expected = {
            "correct": (PASS, PASS, WRONG),
            "valid_alternative": (PASS, PASS, WRONG),
            "swapped_components": (PASS, WRONG, PASS),
            "swapped_alternative": (PASS, WRONG, PASS),
            "balanced_offset": (PASS, WRONG, WRONG),
            "wrong_total": (WRONG, WRONG, WRONG),
            "truncated_json": (UNPARSED, UNPARSED, UNPARSED),
            "duplicate_key": (UNPARSED, UNPARSED, UNPARSED),
        }
        got = {r["case_id"]: tuple(r[k]["status"] for k in ("total_only", "strict", "swapped_reference"))
               for r in self.report["rows"]}
        self.assertEqual(len(self.report["rows"]), len(expected))
        self.assertEqual(got, expected)
        rows = {r["case_id"]: r for r in self.report["rows"]}
        self.assertTrue(rows["wrong_total"]["total_only"]["errors"])
        for case in ("truncated_json", "duplicate_key"):
            self.assertTrue(rows[case]["parse_error"])
        self.assertEqual(set(self.report["reference_swap_changed_case_ids"]),
                         {"correct", "valid_alternative", "swapped_components", "swapped_alternative"})

    def test_denominators(self):
        summary = self.report["summaries"]
        self.assertEqual([summary[k]["pass"] for k in ("total_only", "strict", "swapped_reference")], [5, 2, 2])
        for item in summary.values():
            self.assertEqual(item["coverage"], {"numerator": 6, "denominator": 8})
            self.assertEqual(item["unparsed"], 2)
        self.assertEqual(summary["strict"]["accuracy_on_parsed"], {"numerator": 2, "denominator": 6})
        self.assertEqual(summary["strict"]["accuracy_on_all_attempts"], {"numerator": 2, "denominator": 8})


if __name__ == "__main__":
    unittest.main()
