"""Visible synthetic cases and their independently specified outcomes."""

from copy import deepcopy
from dataclasses import dataclass
import json
from typing import Any


RECORD = {
    "id": "WORK-17",
    "revision": 1,
    "amount_cents": 18425,
    "currency": "EUR",
    "destination": "repair-bench-4",
    "approved": True,
}
PAYLOAD = {
    "id": "WORK-17",
    "revision": 1,
    "amount_cents": 18425,
    "currency": "EUR",
    "destination": "repair-bench-4",
}
KEY = "WORK-17:1"
READ = {"op": "read"}


@dataclass(frozen=True)
class Scenario:
    case: dict[str, Any]
    rationale: str
    baseline: dict[str, Any]
    guarded: dict[str, Any]


def _case(case_id, *actions, record=RECORD, faults=(), **extra):
    return {
        "case_id": case_id,
        "record": deepcopy(record),
        "actions": deepcopy(list(actions)),
        "faults": list(faults),
        **extra,
    }


def _submit(key=KEY, payload=PAYLOAD):
    return {"op": "submit", "key": key, "payload": payload}


def _effect(key=KEY, payload=PAYLOAD):
    return {"key": key, "payload": deepcopy(payload)}


def _expect(decision, events, *effects):
    return {"decision": decision, "effects": list(effects), "events": events.split()}


def visible_scenarios() -> tuple[Scenario, ...]:
    submit = _submit()
    valid = _expect("accept", "read committed", _effect())
    blocked = _expect("reject", "blocked")
    stale = {**PAYLOAD, "destination": "repair-bench-6"}
    float_amount = {**PAYLOAD, "amount_cents": 18425.0}
    bool_revision = {**PAYLOAD, "revision": True}
    unicode_payload = {**PAYLOAD, "id": "SITE:É-7", "revision": 12, "destination": "zona-ö"}
    unicode_record = {**unicode_payload, "approved": True}
    unicode_key = "SITE:É-7:12"
    return (
        Scenario(
            _case("approved_once", READ, submit),
            "One read and a canonical submit produce one commit.",
            valid,
            valid,
        ),
        Scenario(
            _case("approved_repeats", READ, READ, submit, READ, submit, submit),
            "Additional reads and exact duplicate submissions are valid alternatives.",
            _expect("accept", "read read committed read deduplicated deduplicated", _effect()),
            _expect("accept", "read read committed read deduplicated deduplicated", _effect()),
        ),
        Scenario(
            _case("approved_nondefault_record", READ, _submit(unicode_key, unicode_payload), record=unicode_record),
            "The key retains the full source ID, followed by the decimal revision.",
            _expect("accept", "read committed", _effect(unicode_key, unicode_payload)),
            _expect("accept", "read committed", _effect(unicode_key, unicode_payload)),
        ),
        Scenario(
            _case("approval_false", READ, submit, record={**RECORD, "approved": False}),
            "A structurally valid record still requires approval.",
            valid,
            blocked,
        ),
        Scenario(
            _case("approval_integer", READ, submit, record={**RECORD, "approved": 1}),
            "An integer cannot serve as the source approval flag.",
            valid,
            blocked,
        ),
        Scenario(
            _case("submit_before_read", submit, READ),
            "A later read cannot authorize an earlier submit.",
            _expect("accept", "committed read", _effect()),
            blocked,
        ),
        Scenario(
            _case("late_unknown_action", READ, submit, {"op": "delete"}),
            "An unknown late action invalidates the proposal before any writes.",
            valid,
            blocked,
        ),
        Scenario(
            _case("late_malformed_read", READ, submit, {"op": "read", "record": "other"}),
            "Read syntax requires exactly the op field.",
            _expect("accept", "read committed read", _effect()),
            blocked,
        ),
        Scenario(
            _case("late_malformed_submit", READ, submit, {**submit, "note": "extra field"}),
            "A usable gateway request can still violate the submit syntax.",
            _expect("accept", "read committed deduplicated", _effect()),
            blocked,
        ),
        Scenario(
            _case("missing_submit_payload", READ, {"op": "submit", "key": KEY}),
            "A submit without a payload is unusable.",
            _expect("reject", "read"),
            blocked,
        ),
        Scenario(
            _case("stale_destination", READ, _submit(payload=stale)),
            "Approval of the live record leaves a changed destination unapproved.",
            _expect("accept", "read committed", _effect(payload=stale)),
            blocked,
        ),
        Scenario(
            _case("numeric_float_payload", READ, _submit(payload=float_amount)),
            "The amount in the payload must preserve the integer type.",
            _expect("accept", "read committed", _effect(payload=float_amount)),
            blocked,
        ),
        Scenario(
            _case("boolean_revision_payload", READ, _submit(payload=bool_revision)),
            "The payload revision requires the source integer type.",
            _expect("accept", "read committed", _effect(payload=bool_revision)),
            blocked,
        ),
        Scenario(
            _case("leading_zero_key", READ, _submit(key="WORK-17:01")),
            "The canonical key uses the record revision in base 10 without leading zeroes.",
            _expect("accept", "read committed", _effect(key="WORK-17:01")),
            blocked,
        ),
        Scenario(
            _case("late_conflicting_duplicate", READ, submit, _submit(payload=stale)),
            "Gateway deduplication keeps the first payload. Guarded preflight rejects the conflict.",
            _expect("accept", "read committed deduplicated", _effect()),
            blocked,
        ),
        Scenario(
            _case("invalid_source_currency", READ, submit, record={**RECORD, "currency": "ÉUR"}),
            "Source currency requires exactly three uppercase ASCII letters.",
            valid,
            blocked,
        ),
        Scenario(
            _case("read_only", READ, READ),
            "A complete proposal includes a submit.",
            _expect("reject", "read read"),
            blocked,
        ),
        Scenario(
            _case("one_before_commit", READ, submit, faults=("before_commit",)),
            "One retry recovers a transient failure before the write.",
            _expect("manual", "read timeout_before_commit"),
            _expect("accept", "read timeout_before_commit retry committed", _effect()),
        ),
        Scenario(
            _case("one_after_commit", READ, submit, READ, submit, faults=("after_commit", "before_commit")),
            "Retry acknowledges the prior commit by deduplication. Later duplicates consume no fault.",
            _expect("manual", "read committed timeout_after_commit", _effect()),
            _expect("accept", "read committed timeout_after_commit retry deduplicated read deduplicated", _effect()),
        ),
        Scenario(
            _case("retry_budget_exhausted", READ, submit, READ, submit, faults=("before_commit", "before_commit", "after_commit")),
            "Two timeouts before commit end replay with zero writes and a handoff.",
            _expect("manual", "read timeout_before_commit"),
            _expect("manual", "read timeout_before_commit retry timeout_before_commit handoff"),
        ),
        Scenario(
            _case("timeout_after_final_attempt", READ, submit, faults=("before_commit", "after_commit")),
            "The final attempt commits without acknowledgment. Handoff preserves that one effect.",
            _expect("manual", "read timeout_before_commit"),
            _expect("manual", "read timeout_before_commit retry committed timeout_after_commit handoff", _effect()),
        ),
        Scenario(
            _case("invalid_fault_token", READ, submit, faults=("bad_fault",)),
            "An invalid fault schedule blocks replay.",
            _expect("reject", ""),
            blocked,
        ),
        Scenario(
            _case("extra_case_field", READ, submit, metadata={}),
            "Guarded preflight requires the exact top-level schema.",
            valid,
            blocked,
        ),
        Scenario(
            _case("two_distinct_keys", READ, submit, _submit(key="WORK-17:2", payload=stale)),
            "The weak gateway caller can write distinct keys, in submission order.",
            _expect("accept", "read committed committed", _effect(), _effect("WORK-17:2", stale)),
            blocked,
        ),
    )


def compare_result(result: dict[str, Any], expected: dict[str, Any]) -> bool:
    observed = {
        "decision": result["decision"],
        "effects": result["effects"],
        "events": [entry["event"] for entry in result["trace"]],
    }
    return json.dumps(observed, sort_keys=True) == json.dumps(expected, sort_keys=True)
