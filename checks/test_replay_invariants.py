"""Additional contract tests, created 2026-11-27 with AI assistance.

Run: python3 -B test_replay_invariants.py --sample /path/to/Approval_Gated_Workflow_Replay

These tests construct new synthetic inputs. They do not import the shipped
scenario list, expected outputs or private evaluation material. The assertions
come from the public SPEC.md. Enumeration is bounded; it proves neither general
correctness nor production reliability. Test count is not an experience metric.
"""

import argparse
from copy import deepcopy
import importlib.util
from itertools import product
from pathlib import Path
import sys
import unittest


parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("--sample", type=Path, default=Path(__file__).resolve().parents[1] / "retry-replay")
arguments, remaining = parser.parse_known_args()
sys.argv = [sys.argv[0], *remaining]
module_spec = importlib.util.spec_from_file_location("replay_under_test", arguments.sample / "workflow.py")
module = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(module)
replay = module.replay


def schedules():
    return [list(tokens) for length in range(5)
            for tokens in product(("before_commit", "after_commit"), repeat=length)]


def make_case(identifier="order:2026", revision=17, repeats=1, extra_reads=0, faults=()):
    record = {"id": identifier, "revision": revision, "amount_cents": 100000000001,
              "currency": "EUR", "destination": "synthetic-destination", "approved": True}
    payload = {key: value for key, value in record.items() if key != "approved"}
    submit = {"op": "submit", "key": f"{identifier}:{revision}", "payload": payload}
    actions = [{"op": "read"}]
    for _ in range(repeats):
        actions.extend({"op": "read"} for _ in range(extra_reads))
        actions.append(deepcopy(submit))
    return {"case_id": "additional-contract-check", "record": record,
            "actions": actions, "faults": list(faults)}


class AdditionalReplayInvariants(unittest.TestCase):
    def test_bounded_fault_and_duplicate_matrix(self):
        """620 fresh replays: fault prefix, identity and action redundancies."""
        checked = 0
        for identifier, revision in (("order", 1), ("order:segment", 17),
                                     ("ordér-Δ", 101), (" spaced id ", 9999)):
            for repeats, reads in ((1, 0), (2, 0), (5, 0), (2, 1), (3, 2)):
                for faults in schedules():
                    with self.subTest(identity=identifier, repeats=repeats, reads=reads, faults=faults):
                        case = make_case(identifier, revision, repeats, reads, faults)
                        before = deepcopy(case)
                        observed = replay(case, "guarded")
                        events = [entry["event"] for entry in observed["trace"]]
                        first = faults[0] if faults else None
                        second = faults[1] if len(faults) > 1 else None
                        unresolved = first == "before_commit" and second is not None
                        expected_decision = "manual" if unresolved else "accept"
                        expected_count = 0 if unresolved and second == "before_commit" else 1
                        self.assertEqual(observed["decision"], expected_decision)
                        self.assertEqual(len(observed["effects"]), expected_count)
                        self.assertLessEqual(events.count("retry"), 1)
                        self.assertEqual(events.count("committed"), expected_count)
                        self.assertEqual(events.count("handoff"), int(unresolved))
                        if unresolved:
                            self.assertEqual(events[-1], "handoff")
                        if expected_count:
                            expected_payload = {key: value for key, value in case["record"].items()
                                                if key != "approved"}
                            self.assertEqual(observed["effects"], [{
                                "key": f"{identifier}:{revision}", "payload": expected_payload}])
                        self.assertEqual(case, before)
                        checked += 1
        self.assertEqual(checked, 620)

    def test_late_invalid_suffix_cannot_write(self):
        """248 replays: an invalid suffix blocks even a valid earlier submit."""
        suffixes = (None, False, [], {}, {"op": "unknown"},
                    {"op": "read", "extra": 1}, {"op": "submit"},
                    {"op": "submit", "key": "wrong", "payload": {}})
        for suffix in suffixes:
            for faults in schedules():
                with self.subTest(suffix=suffix, faults=faults):
                    case = make_case(repeats=3, extra_reads=1, faults=faults)
                    case["actions"].append(deepcopy(suffix))
                    observed = replay(case, "guarded")
                    self.assertEqual(observed["decision"], "reject")
                    self.assertEqual(observed["effects"], [])
                    self.assertEqual([entry["event"] for entry in observed["trace"]], ["blocked"])

    def test_type_and_binding_mutations_block_before_faults(self):
        """310 replays: exact record binding remains required under retries."""
        mutations = (("revision", True), ("revision", 17.0), ("revision", "17"),
                     ("amount_cents", 100000000001.0), ("amount_cents", True),
                     ("id", "another-order"), ("currency", "USD"),
                     ("destination", "another-destination"), ("id", None),
                     ("currency", ["EUR"]))
        for field, value in mutations:
            for faults in schedules():
                with self.subTest(field=field, value=value, faults=faults):
                    case = make_case(faults=faults)
                    case["actions"][1]["payload"][field] = value
                    observed = replay(case, "guarded")
                    self.assertEqual(observed["decision"], "reject")
                    self.assertEqual(observed["effects"], [])
                    self.assertEqual(observed["trace"][0]["event"], "blocked")

    def test_result_mutation_does_not_poison_next_replay(self):
        case = make_case(faults=["after_commit"])
        baseline = replay(case, "guarded")
        modified = replay(case, "guarded")
        modified["effects"][0]["payload"]["amount_cents"] = -1
        modified["trace"].clear()
        self.assertEqual(replay(case, "guarded"), baseline)
        self.assertEqual(case["record"]["amount_cents"], 100000000001)


if __name__ == "__main__":
    unittest.main()
