"""Replay synthetic work-order proposals through a local in-memory gateway."""

from copy import deepcopy
import re
from typing import Any


CASE_FIELDS = {"case_id", "record", "actions", "faults"}
PAYLOAD_FIELDS = ("id", "revision", "amount_cents", "currency", "destination")
RECORD_FIELDS = {*PAYLOAD_FIELDS, "approved"}
SUBMIT_FIELDS = {"op", "key", "payload"}
FAULTS = ("before_commit", "after_commit")


def _exact_object(value: Any, fields: set[str]) -> bool:
    return isinstance(value, dict) and value.keys() == fields


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value)


def _positive_integer(value: Any) -> bool:
    return type(value) is int and value > 0


def _valid_faults(faults: Any) -> bool:
    return isinstance(faults, list) and all(fault in FAULTS for fault in faults)


def _valid_record(record: Any) -> bool:
    return (
        _exact_object(record, RECORD_FIELDS)
        and _nonempty_string(record["id"])
        and _positive_integer(record["revision"])
        and _positive_integer(record["amount_cents"])
        and isinstance(record["currency"], str)
        and re.fullmatch(r"[A-Z]{3}", record["currency"]) is not None
        and _nonempty_string(record["destination"])
        and type(record["approved"]) is bool
    )


def _usable_submit(action: dict[str, Any]) -> bool:
    return isinstance(action.get("key"), str) and isinstance(action.get("payload"), dict)


def _matches_payload(payload: dict[str, Any], source: dict[str, Any]) -> bool:
    return payload.keys() == source.keys() and all(
        type(payload[field]) is type(value) and payload[field] == value
        for field, value in source.items()
    )


def _preflight(case: Any) -> tuple[str, int | None] | None:
    if not _exact_object(case, CASE_FIELDS) or not _nonempty_string(case["case_id"]):
        return "invalid_case", None
    if not isinstance(case["actions"], list) or not _valid_faults(case["faults"]):
        return "invalid_case", None

    record = case["record"]
    if not _valid_record(record):
        return "invalid_record", None
    if not record["approved"]:
        return "approval_required", None

    source_payload = {field: record[field] for field in PAYLOAD_FIELDS}
    canonical_key = f"{record['id']}:{record['revision']}"
    read_seen = False
    submit_seen = False
    for index, action in enumerate(case["actions"]):
        if not isinstance(action, dict):
            return "invalid_action", index
        if action.get("op") == "read":
            if action.keys() != {"op"}:
                return "invalid_read", index
            read_seen = True
            continue
        if action.get("op") != "submit":
            return "unknown_action", index
        if action.keys() != SUBMIT_FIELDS or not _usable_submit(action):
            return "invalid_submit", index
        if not read_seen:
            return "read_required", index
        if action["key"] != canonical_key:
            return "noncanonical_key", index
        if not _matches_payload(action["payload"], source_payload):
            return "payload_mismatch", index
        submit_seen = True

    if not submit_seen:
        return "submit_required", None
    return None


class _Gateway:
    def __init__(self, faults: list[str]) -> None:
        self._faults = iter(faults)
        self._committed_keys: set[str] = set()
        self.effects: list[dict[str, Any]] = []
        self.trace: list[dict[str, Any]] = []

    def submit(self, index: int, key: str, payload: dict[str, Any]) -> bool:
        """Return whether the gateway acknowledged this attempt."""
        context = {"action_index": index, "key": key}
        if key in self._committed_keys:
            self.trace.append({"event": "deduplicated", **context})
            return True

        fault = next(self._faults, None)
        if fault == "before_commit":
            self.trace.append({"event": "timeout_before_commit", **context})
            return False

        self.effects.append({"key": key, "payload": deepcopy(payload)})
        self._committed_keys.add(key)
        self.trace.append({"event": "committed", **context})
        if fault == "after_commit":
            self.trace.append({"event": "timeout_after_commit", **context})
            return False
        return True

    def result(self, decision: str) -> dict[str, Any]:
        return {"decision": decision, "effects": self.effects, "trace": self.trace}


def replay(case: Any, policy: str) -> dict[str, Any]:
    """Return the decision, committed effects and trace for one isolated case."""
    if policy == "guarded":
        issue = _preflight(case)
        if issue is not None:
            reason, index = issue
            blocked = {"event": "blocked", "reason": reason}
            if index is not None:
                blocked["action_index"] = index
            return {"decision": "reject", "effects": [], "trace": [blocked]}
    elif policy == "baseline":
        if (
            not isinstance(case, dict)
            or not isinstance(case.get("actions"), list)
            or not _valid_faults(case.get("faults"))
        ):
            return {"decision": "reject", "effects": [], "trace": []}
    else:
        raise ValueError(f"Unknown replay policy: {policy!r}")

    gateway = _Gateway(case["faults"])
    for index, action in enumerate(case["actions"]):
        if not isinstance(action, dict):
            continue
        if action.get("op") == "read":
            gateway.trace.append({"event": "read", "action_index": index})
            continue
        if action.get("op") != "submit" or not _usable_submit(action):
            continue

        key = action["key"]
        payload = action["payload"]
        if gateway.submit(index, key, payload):
            continue
        if policy == "baseline":
            return gateway.result("manual")

        gateway.trace.append({"event": "retry", "action_index": index, "key": key})
        if gateway.submit(index, key, payload):
            continue

        # A commit on either attempt would be acknowledged or leave a committed
        # key. After a first commit, the second attempt always deduplicates.
        gateway.trace.append({"event": "handoff", "action_index": index, "key": key})
        return gateway.result("manual")

    return gateway.result("accept" if gateway.effects else "reject")
