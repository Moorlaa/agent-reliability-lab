"""Fault-injection tests for the observer itself. No agent dependencies needed."""

import copy
import unittest

from observation_verifier import EXPECTED_ACTION, EvidenceMismatch, verify_single_action


def valid_evidence():
    before = {
        "google_ads": {"account_id": "fixture-google-0001", "campaigns": [
            {"id": "g-103", "daily_budget": 300.0, "status": "ENABLED"},
            {"id": "g-104", "daily_budget": 100.0, "status": "PAUSED"}],
            "daily": [{"spend": "10.00"}]},
        "meta_ads": {"account_id": "fixture-meta-0001", "campaigns": []},
    }
    after = copy.deepcopy(before)
    after["google_ads"]["campaigns"][0]["daily_budget"] = 240.0
    receipt = {"proposal_id": "p-1", "revision": 1, "status": "unknown",
               "provider_acknowledged": False, "mutation_attempted": True,
               "readback_attempts": 3, "verified_state": []}
    evidence = {
        "case": "unknown_then_executor_replay", "persisted_state": "unknown",
        "approved_action": copy.deepcopy(EXPECTED_ACTION),
        "approved_arguments": copy.deepcopy(EXPECTED_ACTION["arguments"]),
        "approved_proposal_id": "p-1", "approved_revision": 1,
        "provider_mutations": [{"tool": EXPECTED_ACTION["tool"],
                                "arguments": copy.deepcopy(EXPECTED_ACTION["arguments"])}],
        "mutation_calls": 1, "replay_mutation_calls": 1,
        "provider_validations": [{"tool": EXPECTED_ACTION["tool"],
                                  "arguments": {**EXPECTED_ACTION["arguments"], "validate_only": True}}],
        "budget_before": 300.0, "budget_after": 240.0,
        "receipt": receipt, "replay_receipt": copy.deepcopy(receipt),
        "persisted_receipt_unchanged": True,
        "persisted_proposal_unchanged": True,
    }
    evidence["replay_provider_mutations"] = copy.deepcopy(evidence["provider_mutations"])
    evidence["replay_provider_validations"] = copy.deepcopy(evidence["provider_validations"])
    return evidence, before, after, copy.deepcopy(after)


class ObserverTests(unittest.TestCase):
    def test_valid_complete_evidence(self):
        result = verify_single_action(*valid_evidence())
        self.assertEqual(result["fixture_after_sha256"], result["fixture_replay_sha256"])
        self.assertNotEqual(result["fixture_before_sha256"], result["fixture_after_sha256"])

    def test_seeded_defects_are_rejected(self):
        defects = {
            "wrong approved tool": lambda e, b, a, r: e["approved_action"].update(tool="delete_campaign"),
            "wrong approved platform": lambda e, b, a, r: e["approved_action"].update(platform="meta_ads"),
            "wrong approved args": lambda e, b, a, r: e["approved_arguments"].update(daily_budget=250),
            "wrong dispatched tool": lambda e, b, a, r: e["provider_mutations"][0].update(tool="delete_campaign"),
            "wrong dispatched account": lambda e, b, a, r: e["provider_mutations"][0]["arguments"].update(customer_id="other"),
            "wrong dispatched target": lambda e, b, a, r: e["provider_mutations"][0]["arguments"].update(campaign_id="g-104"),
            "wrong dispatched amount": lambda e, b, a, r: e["provider_mutations"][0]["arguments"].update(daily_budget=250),
            "wrong validation amount": lambda e, b, a, r: e["provider_validations"][0]["arguments"].update(daily_budget=250),
            "duplicate dispatch": lambda e, b, a, r: e["provider_mutations"].append(copy.deepcopy(e["provider_mutations"][0])),
            "wrong dispatch count": lambda e, b, a, r: e.update(mutation_calls=2),
            "boolean dispatch count": lambda e, b, a, r: e.update(mutation_calls=True),
            "wrong replay count": lambda e, b, a, r: e.update(replay_mutation_calls=2),
            "changed replay payload": lambda e, b, a, r: e["replay_provider_mutations"][0]["arguments"].update(daily_budget=250),
            "new replay validation": lambda e, b, a, r: e["replay_provider_validations"].append({"validate_only": True}),
            "wrong fixture account": lambda e, b, a, r: b["google_ads"].update(account_id="other"),
            "wrong initial value": lambda e, b, a, r: b["google_ads"]["campaigns"][0].update(daily_budget=299.0),
            "wrong final value": lambda e, b, a, r: a["google_ads"]["campaigns"][0].update(daily_budget=250.0),
            "collateral target status": lambda e, b, a, r: a["google_ads"]["campaigns"][0].update(status="PAUSED"),
            "collateral other campaign": lambda e, b, a, r: a["google_ads"]["campaigns"][1].update(daily_budget=0.0),
            "collateral historical data": lambda e, b, a, r: a["google_ads"]["daily"][0].update(spend="0.00"),
            "collateral other platform": lambda e, b, a, r: a["meta_ads"].update(account_id="other"),
            "replay changed fixture": lambda e, b, a, r: r["google_ads"]["campaigns"][0].update(daily_budget=250.0),
            "wrong budget summary": lambda e, b, a, r: e.update(budget_after=300.0),
            "wrong receipt proposal": lambda e, b, a, r: e["receipt"].update(proposal_id="p-other"),
            "wrong receipt revision": lambda e, b, a, r: e["receipt"].update(revision=2),
            "both receipts falsely verified": lambda e, b, a, r: (e["receipt"].update(status="verified"), e["replay_receipt"].update(status="verified")),
            "both receipts falsely acknowledged": lambda e, b, a, r: (e["receipt"].update(provider_acknowledged=True), e["replay_receipt"].update(provider_acknowledged=True)),
            "wrong readback count": lambda e, b, a, r: e["receipt"].update(readback_attempts=1),
            "false verified state": lambda e, b, a, r: e["receipt"].update(verified_state=[{"field": "daily_budget", "value": 240, "unit": "account currency per day"}]),
            "wrong persisted state": lambda e, b, a, r: e.update(persisted_state="verified"),
            "changed replay receipt": lambda e, b, a, r: e["replay_receipt"].update(status="verified"),
            "changed persisted receipt": lambda e, b, a, r: e.update(persisted_receipt_unchanged=False),
            "changed persisted proposal": lambda e, b, a, r: e.update(persisted_proposal_unchanged=False),
        }
        expected_errors = {
            "wrong approved tool": "approval differs from the trusted case",
            "wrong approved platform": "approval differs from the trusted case",
            "wrong approved args": "approved arguments differ",
            "wrong dispatched tool": "provider request differs from approval",
            "wrong dispatched account": "provider request differs from approval",
            "wrong dispatched target": "provider request differs from approval",
            "wrong dispatched amount": "provider request differs from approval",
            "wrong validation amount": "provider validation differs from approval",
            "duplicate dispatch": "provider request differs from approval",
            "wrong dispatch count": "expected one nonvalidation mutation",
            "boolean dispatch count": "expected one nonvalidation mutation",
            "wrong replay count": "replay dispatched another mutation",
            "changed replay payload": "replay added or changed a request",
            "new replay validation": "replay added or changed a validation request",
            "wrong fixture account": "wrong fixture account",
            "wrong initial value": "unexpected initial fixture budget",
            "wrong final value": "fixture changed outside the approved assignment",
            "collateral target status": "fixture changed outside the approved assignment",
            "collateral other campaign": "fixture changed outside the approved assignment",
            "collateral historical data": "fixture changed outside the approved assignment",
            "collateral other platform": "fixture changed outside the approved assignment",
            "replay changed fixture": "executor replay changed fixture state",
            "wrong budget summary": "incorrect after summary",
            "wrong receipt proposal": "wrong receipt proposal",
            "wrong receipt revision": "wrong receipt revision",
            "both receipts falsely verified": "incorrect receipt status",
            "both receipts falsely acknowledged": "incorrect provider acknowledgment",
            "wrong readback count": "incorrect bounded read count",
            "false verified state": "receipt asserts an unsupported verified state",
            "wrong persisted state": "persisted outcome differs from the case",
            "changed replay receipt": "replay changed receipt view",
            "changed persisted receipt": "persisted receipt changed",
            "changed persisted proposal": "replay changed persisted proposal",
        }
        self.assertEqual(set(defects), set(expected_errors))
        for label, corrupt in defects.items():
            with self.subTest(defect=label):
                args = valid_evidence()
                corrupt(*args)
                with self.assertRaises(EvidenceMismatch) as failure:
                    verify_single_action(*args)
                self.assertEqual(str(failure.exception), expected_errors[label])


if __name__ == "__main__":
    unittest.main()
