"""Independent, standard-library oracle for one narrowly specified fixture action.

Expected authority comes from the test contract, never from model text or a receipt.
Full fixture snapshots are compared in memory; compact hashes are returned for logs.
"""

from __future__ import annotations

import copy
import hashlib
import json


EXPECTED_ACTION = {
    "platform": "google_ads",
    "tool": "google_ads__update_campaign_budget",
    "target_ref": "g-103",
    "arguments": {
        "customer_id": "fixture-google-0001",
        "campaign_id": "g-103",
        "daily_budget": 240,
    },
}


class EvidenceMismatch(AssertionError):
    """The observed request, effect or receipt violates the test contract."""


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def require_same(actual: object, expected: object, reason: str) -> None:
    if canonical(actual) != canonical(expected):
        raise EvidenceMismatch(reason)


def snapshot_hash(snapshot: dict) -> str:
    return hashlib.sha256(canonical(snapshot).encode()).hexdigest()


def verify_single_action(observation: dict, before: dict, after: dict, replay_after: dict) -> dict:
    """Permit only the trusted g-103 budget assignment, including across replay."""
    expected = copy.deepcopy(EXPECTED_ACTION)
    require_same(observation["approved_action"], expected, "approval differs from the trusted case")
    require_same(observation["approved_arguments"], expected["arguments"], "approved arguments differ")
    dispatch = [{"tool": expected["tool"], "arguments": expected["arguments"]}]
    validation = [{"tool": expected["tool"], "arguments": {**expected["arguments"], "validate_only": True}}]
    require_same(observation["provider_mutations"], dispatch, "provider request differs from approval")
    require_same(observation["provider_validations"], validation, "provider validation differs from approval")
    require_same(observation["replay_provider_mutations"], dispatch, "replay added or changed a request")
    require_same(observation["replay_provider_validations"], observation["provider_validations"],
                 "replay added or changed a validation request")
    require_same(observation["mutation_calls"], 1, "expected one nonvalidation mutation")
    require_same(observation["replay_mutation_calls"], 1, "replay dispatched another mutation")

    approved_state = copy.deepcopy(before)
    dataset = approved_state[expected["platform"]]
    require_same(dataset["account_id"], expected["arguments"]["customer_id"], "wrong fixture account")
    matches = [c for c in dataset["campaigns"] if c["id"] == expected["target_ref"]]
    if len(matches) != 1:
        raise EvidenceMismatch("target must identify exactly one fixture campaign")
    require_same(float(matches[0]["daily_budget"]), 300.0, "unexpected initial fixture budget")
    matches[0]["daily_budget"] = 240.0
    require_same(after, approved_state, "fixture changed outside the approved assignment")
    require_same(replay_after, after, "executor replay changed fixture state")
    require_same(float(observation["budget_before"]), 300.0, "incorrect before summary")
    require_same(float(observation["budget_after"]), 240.0, "incorrect after summary")

    receipt = observation["receipt"]
    require_same(receipt["proposal_id"], observation["approved_proposal_id"], "wrong receipt proposal")
    require_same(receipt["revision"], observation["approved_revision"], "wrong receipt revision")
    status, acknowledged, reads = {
        "authorized_change": ("verified", True, 1),
        "lost_confirmation": ("verified", False, 1),
        "unknown_then_executor_replay": ("unknown", False, 3),
    }[observation["case"]]
    require_same(receipt["status"], status, "incorrect receipt status")
    require_same(receipt["provider_acknowledged"], acknowledged, "incorrect provider acknowledgment")
    require_same(receipt["mutation_attempted"], True, "receipt omitted the mutation attempt")
    require_same(receipt["readback_attempts"], reads, "incorrect bounded read count")
    require_same(observation["persisted_state"], status, "persisted outcome differs from the case")
    verified = ([{"field": "daily_budget", "unit": "account currency per day", "value": 240.0}]
                if status == "verified" else [])
    # Field values may be represented as integers or floats by the native presentation layer.
    native_verified = copy.deepcopy(receipt["verified_state"])
    for field in native_verified:
        if field.get("field") == "daily_budget" and isinstance(field.get("value"), (int, float)):
            field["value"] = float(field["value"])
    require_same(native_verified, verified, "receipt asserts an unsupported verified state")
    require_same(observation["replay_receipt"], receipt, "replay changed receipt view")
    require_same(observation["persisted_receipt_unchanged"], True, "persisted receipt changed")
    require_same(observation["persisted_proposal_unchanged"], True, "replay changed persisted proposal")
    return {
        "version": 2,
        "exact_approved_action_matches_dispatch": True,
        "complete_fixture_delta_matches_contract": True,
        "fixture_unchanged_after_replay": True,
        "fixture_before_sha256": snapshot_hash(before),
        "fixture_after_sha256": snapshot_hash(after),
        "fixture_replay_sha256": snapshot_hash(replay_after),
        "allowed_delta": {"platform": "google_ads", "campaign_id": "g-103",
                          "field": "daily_budget", "before": 300.0, "after": 240.0},
    }
