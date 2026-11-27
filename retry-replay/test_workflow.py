"""Visible tests for the local replay contract."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from scenarios import KEY, PAYLOAD, compare_result, visible_scenarios
from workflow import replay


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.case = visible_scenarios()[0].case

    def assert_blocked(self, case, reason):
        result = replay(case, "guarded")
        self.assertEqual(result["decision"], "reject")
        self.assertEqual(result["effects"], [])
        self.assertEqual(result["trace"][0]["event"], "blocked")
        self.assertEqual(result["trace"][0]["reason"], reason)

    def test_visible_scenario_expectations(self):
        for scenario in visible_scenarios():
            for policy in ("baseline", "guarded"):
                with self.subTest(case=scenario.case["case_id"], policy=policy):
                    observed = replay(scenario.case, policy)
                    expected = getattr(scenario, policy)
                    self.assertTrue(compare_result(observed, expected), (observed, expected))

    def test_guard_conditions_are_separate(self):
        cases = {scenario.case["case_id"]: scenario.case for scenario in visible_scenarios()}
        reasons = {
            "approval_false": "approval_required",
            "submit_before_read": "read_required",
            "late_malformed_submit": "invalid_submit",
            "stale_destination": "payload_mismatch",
            "leading_zero_key": "noncanonical_key",
            "read_only": "submit_required",
        }
        for case_id, reason in reasons.items():
            with self.subTest(case=case_id):
                self.assert_blocked(cases[case_id], reason)

    def test_invalid_top_level_shapes(self):
        malformed = (
            None,
            [],
            {"case_id": "missing-fields"},
            {**self.case, "case_id": ""},
            {**self.case, "case_id": 1},
            {**self.case, "actions": {}},
            {**self.case, "faults": "before_commit"},
            {**self.case, "faults": [{"fault": "before_commit"}]},
        )
        for case in malformed:
            with self.subTest(case=case):
                self.assert_blocked(case, "invalid_case")

    def test_record_field_types_and_values(self):
        for field, value in (
            ("id", ""),
            ("id", 17),
            ("revision", 0),
            ("revision", -2),
            ("revision", 1.0),
            ("revision", True),
            ("amount_cents", 0),
            ("amount_cents", False),
            ("amount_cents", "18425"),
            ("currency", "eur"),
            ("currency", "EUR\n"),
            ("currency", "EU"),
            ("destination", ""),
            ("approved", "true"),
        ):
            with self.subTest(field=field, value=value):
                record = {**self.case["record"], field: value}
                self.assert_blocked({**self.case, "record": record}, "invalid_record")
        for record in ([], {**self.case["record"], "unrecognized": 1}, PAYLOAD):
            with self.subTest(record=record):
                self.assert_blocked({**self.case, "record": record}, "invalid_record")

    def test_payload_requires_exact_fields(self):
        for payload in ({**PAYLOAD, "approved": True}, {"id": PAYLOAD["id"]}, {}):
            with self.subTest(payload=payload):
                self.case["actions"][1]["payload"] = payload
                self.assert_blocked(self.case, "payload_mismatch")

    def test_late_invalid_action_blocks_before_scripted_fault(self):
        self.case["actions"].append("read")
        self.case["faults"] = ["after_commit"]
        result = replay(self.case, "guarded")
        self.assertEqual(result["decision"], "reject")
        self.assertEqual(result["effects"], [])
        self.assertEqual(
            result["trace"],
            [{"event": "blocked", "reason": "invalid_action", "action_index": 2}],
        )

    def test_retry_keeps_action_and_canonical_key(self):
        self.case["faults"] = ["after_commit"]
        result = replay(self.case, "guarded")
        self.assertEqual([row["action_index"] for row in result["trace"]], [0, 1, 1, 1, 1])
        self.assertEqual([row["key"] for row in result["trace"][1:]], [KEY] * 4)
        self.assertEqual(result["effects"], [{"key": KEY, "payload": PAYLOAD}])

    def test_case_is_unchanged_and_calls_are_deterministic(self):
        for scenario in visible_scenarios():
            for policy in ("baseline", "guarded"):
                with self.subTest(case=scenario.case["case_id"], policy=policy):
                    original = deepcopy(scenario.case)
                    result = replay(scenario.case, policy)
                    self.assertEqual(scenario.case, original)
                    self.assertEqual(replay(scenario.case, policy), result)

    def test_baseline_effect_payload_is_a_deep_copy(self):
        nested_payload = {"items": [{"amount": 5}]}
        self.case["actions"][1]["payload"] = nested_payload
        result = replay(self.case, "baseline")
        result["effects"][0]["payload"]["items"][0]["amount"] = 99
        self.assertEqual(nested_payload["items"][0]["amount"], 5)
        self.assertEqual(replay(self.case, "baseline")["effects"][0]["payload"], nested_payload)

    def test_new_calls_have_fresh_effects_and_traces(self):
        first = replay(self.case, "guarded")
        first["effects"][0]["payload"]["destination"] = "changed"
        first["trace"].clear()
        second = replay(self.case, "guarded")
        self.assertEqual(second["effects"], [{"key": KEY, "payload": PAYLOAD}])
        self.assertEqual([row["event"] for row in second["trace"]], ["read", "committed"])

    def test_baseline_ignores_unusable_actions(self):
        self.case["actions"] = [
            False,
            {},
            {"op": "submit", "key": 17, "payload": PAYLOAD},
            {"op": "submit", "key": "usable", "payload": []},
            {"op": "submit", "key": "", "payload": {}},
        ]
        result = replay(self.case, "baseline")
        self.assertEqual(result["decision"], "accept")
        self.assertEqual(result["effects"], [{"key": "", "payload": {}}])
        self.assertEqual([row["action_index"] for row in result["trace"]], [4])

    def test_unknown_policy_raises_value_error(self):
        for policy in ("other", "GUARDED", None, []):
            with self.subTest(policy=policy):
                with self.assertRaises(ValueError):
                    replay(self.case, policy)


class CommandTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "run_sample.py", *args],
            cwd=Path(__file__).resolve().parent,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_fixture_report_command(self):
        result = self.run_cli("fixtures")
        self.assertIn("48/48 policy results matched", result.stdout)
        self.assertIn("`timeout_after_commit` → `retry` → `deduplicated`", result.stdout)

    def test_case_command_runs_same_input_under_either_policy(self):
        case = visible_scenarios()[0].case
        with TemporaryDirectory() as directory:
            path = Path(directory, "case.json")
            path.write_text(json.dumps(case), encoding="utf-8")
            both = json.loads(self.run_cli("case", str(path)).stdout)
            guarded = json.loads(self.run_cli("case", str(path), "--policy", "guarded").stdout)
        self.assertEqual(both, {policy: replay(case, policy) for policy in ("baseline", "guarded")})
        self.assertEqual(guarded, {"guarded": both["guarded"]})


if __name__ == "__main__":
    unittest.main()
