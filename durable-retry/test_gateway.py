"""Actual process-level tests for the synthetic SQLite gateway."""

from copy import deepcopy
import multiprocessing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest

from gateway import ConflictingEffect, DurableGateway, RejectedProposal


RECORD = {
    "id": "synthetic-work-17", "revision": 3, "amount_cents": 3200,
    "currency": "EUR", "destination": "synthetic-sink/音/🎵", "approved": True,
}


def proposal(record=None):
    record = deepcopy(RECORD if record is None else record)
    payload = {key: value for key, value in record.items() if key != "approved"}
    return {
        "case_id": "durable-proof-2026-11-27", "record": record, "faults": [],
        "actions": [{"op": "read"}, {"op": "submit", "key": f"{record['id']}:{record['revision']}", "payload": payload}],
    }


def concurrent_worker(path, case, ready, start, results):
    ready.put(True)
    if not start.wait(15):
        results.put({"error": "start barrier timed out"})
        return
    try:
        gateway = DurableGateway(path)
        responses = [gateway.submit(case) for _ in range(3)]
        results.put({"responses": responses})
    except BaseException as error:
        results.put({"error": f"{type(error).__name__}: {error}"})


def exit_worker(path, case, stage):
    def checkpoint(observed):
        if observed == stage:
            os._exit(23)
    DurableGateway(path).submit(case, checkpoint=checkpoint)
    os._exit(24)


class DurableGatewayTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="durable-retry-")
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / "gateway.sqlite3"
        self.gateway = DurableGateway(self.path)
        self.gateway.initialize(RECORD)
        self.case = proposal()

    def assert_snapshot(self, count):
        state = DurableGateway(self.path).inspect()
        self.assertEqual(state["integrity"], "ok")
        self.assertEqual(len(state["effects"]), count)
        self.assertEqual(len(state["journal"]), count)
        if count:
            self.assertEqual(state["effects"][0]["key"], self.case["actions"][1]["key"])
            self.assertEqual(state["effects"][0]["payload"], self.case["actions"][1]["payload"])
            self.assertEqual(state["journal"], [{"key": self.case["actions"][1]["key"], "event": "committed"}])
        return state

    def run_exit(self, stage):
        context = multiprocessing.get_context("spawn")
        child = context.Process(target=exit_worker, args=(str(self.path), self.case, stage))
        child.start()
        try:
            child.join(15)
            self.assertFalse(child.is_alive(), "child did not reach the checkpoint")
            self.assertEqual(child.exitcode, 23)
        finally:
            if child.is_alive():
                child.terminate()
                child.join(5)
            child.close()

    def test_concurrent_process_retries_have_one_durable_effect(self):
        context = multiprocessing.get_context("spawn")
        ready, results, start = context.Queue(), context.Queue(), context.Event()
        children = [context.Process(target=concurrent_worker, args=(str(self.path), self.case, ready, start, results)) for _ in range(5)]
        for child in children:
            child.start()
        try:
            self.assertTrue(all(ready.get(timeout=15) for _ in children))
            start.set()
            batches = [results.get(timeout=20) for _ in children]
            self.assertTrue(all("error" not in batch for batch in batches), batches)
            responses = [response for batch in batches for response in batch["responses"]]
            self.assertEqual(len(responses), 15)
            self.assertEqual(sum(response["outcome"] == "committed" for response in responses), 1)
            self.assertEqual(sum(response["outcome"] == "deduplicated" for response in responses), 14)
            self.assertTrue(all(response["receipt"] == responses[0]["receipt"] for response in responses))
            for child in children:
                child.join(5)
                self.assertEqual(child.exitcode, 0)
            self.assert_snapshot(1)
        finally:
            for child in children:
                if child.is_alive():
                    child.terminate()
                    child.join(5)
                child.close()
            ready.close()
            results.close()

    def test_exit_after_commit_before_acknowledgment_recovers_receipt(self):
        self.run_exit("after_commit")
        before_retry = self.assert_snapshot(1)
        response = DurableGateway(self.path).submit(self.case)
        self.assertEqual(response["outcome"], "deduplicated")
        self.assertEqual(response["receipt"], before_retry["effects"][0]["receipt"])
        self.assertEqual(self.assert_snapshot(1), before_retry)

    def test_exit_between_effect_and_journal_rolls_back_both(self):
        self.run_exit("after_effect_insert")
        self.assert_snapshot(0)
        self.assertEqual(self.gateway.submit(self.case)["outcome"], "committed")
        self.assert_snapshot(1)

    def test_exit_after_journal_before_commit_rolls_back_both(self):
        self.run_exit("after_journal_insert")
        self.assert_snapshot(0)
        self.assertEqual(self.gateway.submit(self.case)["outcome"], "committed")
        self.assert_snapshot(1)

    def test_exception_before_commit_rolls_back_effect_and_journal(self):
        def fail_before_commit(stage):
            if stage == "after_journal_insert":
                raise RuntimeError("injected before commit")
        with self.assertRaisesRegex(RuntimeError, "injected"):
            self.gateway.submit(self.case, checkpoint=fail_before_commit)
        self.assert_snapshot(0)
        self.gateway.submit(self.case)
        self.assert_snapshot(1)

    def test_reopened_store_retains_exact_payload_and_receipt(self):
        response = self.gateway.submit(self.case)
        reopened = DurableGateway(self.path)
        replayed = reopened.submit(deepcopy(self.case))
        self.assertEqual(replayed["receipt"], response["receipt"])
        self.assertEqual(replayed["receipt"]["payload"]["destination"], RECORD["destination"])
        self.assertIs(type(replayed["receipt"]["payload"]["amount_cents"]), int)
        self.assert_snapshot(1)

        astral_record = {**RECORD, "id": "scalar-record/\U00010000/🎵", "destination": "scalar-code-point/\U00010000/🎵"}
        astral = DurableGateway(Path(self.temporary.name) / "astral.sqlite3")
        astral.initialize(astral_record)
        astral_case = proposal(astral_record)
        expected = astral.submit(astral_case)["receipt"]
        self.assertEqual(astral.submit(astral_case)["receipt"], expected)
        self.assertEqual(expected["key"], astral_case["actions"][1]["key"])
        self.assertEqual(astral.inspect()["effects"][0]["payload"]["destination"], astral_record["destination"])

    def test_surrogate_source_strings_are_rejected_before_store_creation(self):
        for index, invalid in enumerate(["\ud800", "\udc00", "\ud800\udc00"]):
            for field in ["id", "destination", "currency"]:
                with self.subTest(value=index, field=field):
                    path = Path(self.temporary.name) / f"invalid-{index}-{field}.sqlite3"
                    gateway = DurableGateway(path)
                    with self.assertRaisesRegex(ValueError, "invalid source record"):
                        gateway.initialize({**RECORD, field: invalid})
                    self.assertFalse(path.exists())

    def test_surrogate_proposals_are_rejected_without_changing_state(self):
        for index, invalid in enumerate(["\ud800", "\udc00", "\ud800\udc00"]):
            changes = [
                ("case_id",), ("record", "id"), ("record", "destination"),
                ("record", "currency"), ("actions", 1, "key"),
                ("actions", 0, "op"),
                ("actions", 1, "payload", "id"),
                ("actions", 1, "payload", "destination"),
            ]
            for target in changes:
                with self.subTest(value=index, target=target):
                    changed = deepcopy(self.case)
                    destination = changed
                    for part in target[:-1]:
                        destination = destination[part]
                    destination[target[-1]] = invalid
                    before = deepcopy(changed)
                    with self.assertRaises(RejectedProposal):
                        self.gateway.submit(changed)
                    self.assertEqual(changed, before)
        self.assert_snapshot(0)

    def test_same_key_with_changed_source_or_payload_is_rejected(self):
        self.gateway.submit(self.case)
        before = self.assert_snapshot(1)
        for field, value in [("amount_cents", 3201), ("destination", "different-sink"), ("id", "different-record")]:
            with self.subTest(field=field):
                changed = deepcopy(self.case)
                changed["record"][field] = value
                changed["actions"][1]["payload"][field] = value
                with self.assertRaises(RejectedProposal):
                    self.gateway.submit(changed)
        changed = deepcopy(self.case)
        changed["actions"][1]["payload"]["amount_cents"] = 3201
        with self.assertRaisesRegex(RejectedProposal, "payload_mismatch"):
            self.gateway.submit(changed)
        self.assertEqual(self.assert_snapshot(1), before)

    def test_conflicting_durable_key_is_not_silently_deduplicated(self):
        self.gateway.submit(self.case)
        connection = sqlite3.connect(self.path)
        try:
            with connection:
                connection.execute("UPDATE effects SET payload_json = '{}' WHERE effect_key = ?", (self.case["actions"][1]["key"],))
        finally:
            connection.close()
        with self.assertRaises(ConflictingEffect):
            self.gateway.submit(self.case)
        connection = sqlite3.connect(self.path)
        try:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM effects").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM commit_journal").fetchone()[0], 1)
        finally:
            connection.close()

    def test_late_invalid_action_blocks_every_write(self):
        self.case["actions"].append({"op": "delete"})
        with self.assertRaisesRegex(RejectedProposal, "invalid_action"):
            self.gateway.submit(self.case)
        self.assert_snapshot(0)

    def test_read_approval_and_exact_types_are_enforced(self):
        bad_cases = []
        no_read = deepcopy(self.case)
        no_read["actions"] = no_read["actions"][1:]
        bad_cases.append(no_read)
        for field in ["revision", "amount_cents"]:
            for value in [True, 3.0]:
                changed = deepcopy(self.case)
                changed["record"][field] = value
                bad_cases.append(changed)
        unapproved = deepcopy(self.case)
        unapproved["record"]["approved"] = False
        bad_cases.append(unapproved)
        payload_bool = deepcopy(self.case)
        payload_bool["actions"][1]["payload"]["revision"] = True
        bad_cases.append(payload_bool)
        for index, changed in enumerate(bad_cases):
            with self.subTest(case=index), self.assertRaises(RejectedProposal):
                self.gateway.submit(changed)
        self.assert_snapshot(0)

    def test_unapproved_live_source_cannot_be_self_approved(self):
        path = Path(self.temporary.name) / "unapproved.sqlite3"
        unapproved = {**RECORD, "approved": False}
        gateway = DurableGateway(path)
        gateway.initialize(unapproved)
        with self.assertRaisesRegex(RejectedProposal, "approval_required"):
            gateway.submit(proposal(unapproved))
        with self.assertRaisesRegex(RejectedProposal, "record_mismatch"):
            gateway.submit(self.case)
        self.assertEqual(gateway.inspect()["effects"], [])

    def test_duplicate_actions_and_response_mutation_preserve_receipt(self):
        self.case["actions"] *= 4
        original = deepcopy(self.case)
        response = self.gateway.submit(self.case)
        saved = deepcopy(response["receipt"])
        response["receipt"]["payload"]["destination"] = "mutated response"
        self.assertEqual(self.gateway.submit(self.case)["receipt"], saved)
        self.assertEqual(self.case, original)
        self.assert_snapshot(1)

    def test_initialization_preserves_existing_source(self):
        self.gateway.initialize(deepcopy(RECORD))
        with self.assertRaisesRegex(ValueError, "differently"):
            self.gateway.initialize({**RECORD, "amount_cents": 9999})
        self.gateway.submit(self.case)
        self.assert_snapshot(1)

    def test_noncanonical_key_and_extra_fields_are_rejected(self):
        invalid_cases = []
        changed = deepcopy(self.case)
        changed["actions"][1]["key"] = "another-key"
        invalid_cases.append(changed)
        changed = deepcopy(self.case)
        changed["actions"][1]["extra"] = True
        invalid_cases.append(changed)
        changed = deepcopy(self.case)
        changed["faults"] = ["after_commit"]
        invalid_cases.append(changed)
        changed = deepcopy(self.case)
        changed["extra"] = True
        invalid_cases.append(changed)
        for index, changed in enumerate(invalid_cases):
            with self.subTest(case=index), self.assertRaises(RejectedProposal):
                self.gateway.submit(changed)
        self.assert_snapshot(0)


if __name__ == "__main__":
    unittest.main()
