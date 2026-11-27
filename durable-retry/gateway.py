"""A small SQLite gateway for the synthetic approved work-order contract.

Created for this portfolio on 2026-11-27. No network or external side effects.
"""

from copy import deepcopy
import json
from pathlib import Path
import re
import sqlite3
from typing import Callable


FIELDS = ("id", "revision", "amount_cents", "currency", "destination")
RECORD_FIELDS = {*FIELDS, "approved"}
CASE_FIELDS = {"case_id", "record", "actions", "faults"}


class RejectedProposal(ValueError):
    """The proposal does not authorize a write against the live record."""


class ConflictingEffect(ValueError):
    """An existing key is bound to a different durable payload."""


def _encoded(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _scalar_string(value):
    return (
        type(value) is str
        and bool(value)
        and all(not 0xD800 <= ord(character) <= 0xDFFF for character in value)
    )


def _valid_record(record):
    return (
        isinstance(record, dict)
        and record.keys() == RECORD_FIELDS
        and _scalar_string(record["id"])
        and type(record["revision"]) is int and record["revision"] > 0
        and type(record["amount_cents"]) is int and record["amount_cents"] > 0
        and _scalar_string(record["currency"])
        and re.fullmatch(r"[A-Z]{3}", record["currency"]) is not None
        and _scalar_string(record["destination"])
        and type(record["approved"]) is bool
    )


def _equal_values(left, right):
    return (
        isinstance(left, dict)
        and left.keys() == right.keys()
        and all(type(left[key]) is type(value) and left[key] == value for key, value in right.items())
    )


def _preflight(case, live):
    if not isinstance(case, dict) or case.keys() != CASE_FIELDS:
        raise RejectedProposal("invalid_case")
    if not _scalar_string(case["case_id"]):
        raise RejectedProposal("invalid_case")
    if not isinstance(case["actions"], list) or type(case["faults"]) is not list or case["faults"]:
        raise RejectedProposal("use_process_checkpoints_with_fault_free_proposals")
    if not _valid_record(case["record"]):
        raise RejectedProposal("invalid_record")
    if not _equal_values(case["record"], live):
        raise RejectedProposal("record_mismatch")
    if not live["approved"]:
        raise RejectedProposal("approval_required")

    key = f"{live['id']}:{live['revision']}"
    payload = {field: live[field] for field in FIELDS}
    read_seen = False
    submit_seen = False
    for action in case["actions"]:
        if not isinstance(action, dict) or not _scalar_string(action.get("op")):
            raise RejectedProposal("invalid_action")
        if action.get("op") == "read" and action.keys() == {"op"}:
            read_seen = True
        elif action.get("op") == "submit" and action.keys() == {"op", "key", "payload"}:
            if not read_seen:
                raise RejectedProposal("read_required")
            if not _scalar_string(action["key"]) or action["key"] != key:
                raise RejectedProposal("noncanonical_key")
            if not _equal_values(action["payload"], payload):
                raise RejectedProposal("payload_mismatch")
            submit_seen = True
        else:
            raise RejectedProposal("invalid_action")
    if not submit_seen:
        raise RejectedProposal("submit_required")
    return key, payload


class DurableGateway:
    """Bind one approved source record to a persistent effect and commit journal."""

    def __init__(self, path):
        self.path = Path(path)

    def _connect(self):
        connection = sqlite3.connect(self.path, isolation_level=None, timeout=15)
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA synchronous = FULL")
        return connection

    def initialize(self, record):
        """Create the demo store, or confirm an identical existing source record."""
        if not _valid_record(record):
            raise ValueError("invalid source record")
        source = _encoded(deepcopy(record))
        connection = self._connect()
        try:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS source_record (
                    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                    record_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS effects (
                    effect_key TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    result_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS commit_journal (
                    effect_key TEXT PRIMARY KEY REFERENCES effects(effect_key),
                    event TEXT NOT NULL CHECK (event = 'committed')
                );
            """)
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute("SELECT record_json FROM source_record WHERE singleton = 1").fetchone()
            if existing is None:
                connection.execute("INSERT INTO source_record VALUES (1, ?)", (source,))
            elif existing[0] != source:
                raise ValueError("source record is already initialized differently")
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def submit(self, case, *, checkpoint: Callable[[str], None] | None = None):
        """Commit once or retrieve the identical stored receipt on a retry.

        Test checkpoints expose three boundaries: after_effect_insert,
        after_journal_insert and after_commit. The caller handles a lost
        acknowledgment by making another submission with the same proposal.
        """
        proposal = deepcopy(case)
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT record_json FROM source_record WHERE singleton = 1").fetchone()
            if row is None:
                raise RejectedProposal("source_record_required")
            live = json.loads(row[0])
            key, payload = _preflight(proposal, live)
            payload_json = _encoded(payload)
            existing = connection.execute(
                "SELECT payload_json, result_json FROM effects WHERE effect_key = ?", (key,)
            ).fetchone()
            if existing is not None:
                if existing[0] != payload_json:
                    raise ConflictingEffect("key is bound to a different payload")
                connection.commit()
                return {"outcome": "deduplicated", "receipt": json.loads(existing[1])}

            receipt = {"effect_id": key, "key": key, "payload": payload}
            connection.execute("INSERT INTO effects VALUES (?, ?, ?)", (key, payload_json, _encoded(receipt)))
            if checkpoint is not None:
                checkpoint("after_effect_insert")
            connection.execute("INSERT INTO commit_journal VALUES (?, 'committed')", (key,))
            if checkpoint is not None:
                checkpoint("after_journal_insert")
            connection.commit()
            if checkpoint is not None:
                checkpoint("after_commit")
            return {"outcome": "committed", "receipt": deepcopy(receipt)}
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def inspect(self):
        """Return a fresh decoded snapshot, including a SQLite integrity check."""
        connection = self._connect()
        try:
            connection.execute("BEGIN")
            effects = [
                {"key": key, "payload": json.loads(payload), "receipt": json.loads(receipt)}
                for key, payload, receipt in connection.execute(
                    "SELECT effect_key, payload_json, result_json FROM effects ORDER BY effect_key"
                )
            ]
            journal = [
                {"key": key, "event": event}
                for key, event in connection.execute("SELECT effect_key, event FROM commit_journal ORDER BY effect_key")
            ]
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            connection.commit()
            return {"effects": effects, "journal": journal, "integrity": integrity}
        finally:
            connection.close()
