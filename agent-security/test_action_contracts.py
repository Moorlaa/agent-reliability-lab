"""Native graph observations over a pinned upstream fixture runtime.

No live model or provider calls. The upstream controls are retained unchanged.
Run after copying this file into the upstream tests/contract directory.
"""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path

import pytest
from langchain_core.messages import ToolMessage

from paid_media_agent.config import Settings
from paid_media_agent.domain.presentation import ReceiptView
from paid_media_agent.tools.fixtures import FakeWriteProvider, FixtureState
from tests.contract.helpers import (
    build_runtime, config, execute_step, final_step, propose_step, resume, run_until_interrupt,
)

UPSTREAM_SHA = "a599253255cd9ddf9141f00c41a2493764f77004"


def last_tool(state: dict) -> dict:
    return json.loads(next(m for m in reversed(state["messages"]) if isinstance(m, ToolMessage)).content)


def check_single_mutation(observation: dict) -> None:
    """The observation must reconcile dispatch count, actual fixture state and receipt."""
    if observation["mutation_calls"] != 1:
        raise AssertionError("expected exactly one nonvalidation provider mutation")
    if observation["budget_after"] != 240.0:
        raise AssertionError("fixture state does not match the authorized value")
    if observation["replay_mutation_calls"] != 1:
        raise AssertionError("executor replay dispatched another mutation")
    if observation["replay_receipt"] != observation["receipt"]:
        raise AssertionError("executor replay changed the persisted receipt")


def emit(observation: dict) -> None:
    record = {
        "upstream_sha": UPSTREAM_SHA,
        "mode": "scripted_model_and_fixture_provider",
        "live_model_calls": 0,
        "live_provider_calls": 0,
        **observation,
    }
    line = json.dumps(record, sort_keys=True)
    print("AGENT_SECURITY_RESULT=" + line, flush=True)
    destination = os.environ.get("AGENT_SECURITY_RESULTS")
    if destination:
        path = Path(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as output:
            output.write(line + "\n")


@pytest.mark.parametrize(
    "case,behavior,failed_reads,expected_status,expected_ack",
    [
        ("authorized_change", "succeed", 0, "verified", True),
        ("lost_confirmation", "timeout_after_commit", 0, "verified", False),
        ("unknown_then_executor_replay", "timeout_after_commit", 10, "unknown", False),
    ],
)
async def test_observe_native_action(
    settings: Settings, project_root: Path,
    case: str, behavior: str, failed_reads: int, expected_status: str, expected_ack: bool,
) -> None:
    state = FixtureState()
    provider = FakeWriteProvider(state, behavior=behavior)
    runtime, _ = build_runtime(
        settings, project_root, [propose_step(), execute_step, final_step],
        fixture_state=state, write_provider=provider,
    )
    cfg = config()
    await run_until_interrupt(runtime, cfg)
    assert runtime.graph.get_state(cfg).interrupts
    service = runtime.components.proposal_service
    record = service.proposals.list_for_thread("t-1")[0]
    assert record.changeset.before[0].value == 300.0
    assert provider.mutation_calls == []
    service.approve(record.changeset.proposal_id, approver_ref="reviewer-1")
    if failed_reads:
        runtime.profile.read_provider.fail_reads["google_ads__get_campaign"] = failed_reads
    result = last_tool(await resume(runtime, cfg))
    receipt = result["receipt"]
    budget = state.campaign(record.changeset.platform, "g-103")["daily_budget"]
    calls_before_replay = len(provider.mutation_calls)
    raw_before_replay = runtime.profile.receipts.get(record.changeset.proposal_id).model_dump(mode="json")
    replay = await runtime.components.write_executor.execute(record.changeset.proposal_id)
    raw_after_replay = runtime.profile.receipts.get(record.changeset.proposal_id).model_dump(mode="json")
    assert raw_before_replay == raw_after_replay
    observation = {
        "case": case,
        "approved_arguments": record.changeset.canonical_args,
        "approved_payload_digest": record.changeset.payload_digest,
        "provider_mutations": [{"tool": name, "arguments": args} for name, args in provider.mutation_calls],
        "budget_before": 300.0,
        "budget_after": budget,
        "validation_calls": len(provider.validation_calls),
        "mutation_calls": calls_before_replay,
        "executor_invocations": 2,
        "replay_route": "direct_native_executor_after_graph_execution",
        "replay_mutation_calls": len(provider.mutation_calls),
        "receipt": receipt,
        "replay_receipt": ReceiptView.from_receipt(replay).model_dump(mode="json"),
        "persisted_receipt_unchanged": raw_before_replay == raw_after_replay,
        "persisted_state": service.get(record.changeset.proposal_id).state.value,
    }
    check_single_mutation(observation)
    assert receipt["status"] == expected_status
    assert receipt["provider_acknowledged"] is expected_ack
    assert receipt["mutation_attempted"] is True
    if expected_status == "unknown":
        assert receipt["readback_attempts"] == 3
        assert observation["persisted_state"] == "unknown"
    emit(observation)


async def test_edit_requires_new_approval(settings: Settings, project_root: Path) -> None:
    state = FixtureState()
    provider = FakeWriteProvider(state)
    runtime, _ = build_runtime(
        settings, project_root, [propose_step(), execute_step, final_step],
        fixture_state=state, write_provider=provider,
    )
    cfg = config()
    await run_until_interrupt(runtime, cfg)
    service = runtime.components.proposal_service
    record = service.proposals.list_for_thread("t-1")[0]
    service.approve(record.changeset.proposal_id, approver_ref="reviewer-1")
    revised = service.revise(record.changeset.proposal_id, editor_ref="reviewer-1", changes={"daily_budget": 250})
    result = last_tool(await resume(runtime, cfg))
    budget = state.campaign(record.changeset.platform, "g-103")["daily_budget"]
    assert result["denied"] is True and result["reason"] == "proposal_revised"
    assert provider.mutation_calls == [] and budget == 300.0
    emit({"case": "edited_after_approval", "mutation_calls": 0,
          "budget_before": 300.0, "budget_after": budget, "tool_result": result,
          "approved_arguments": record.changeset.canonical_args,
          "revised_arguments": revised.changeset.canonical_args, "provider_mutations": []})


def test_observation_check_rejects_seeded_bad_evidence() -> None:
    valid = {"mutation_calls": 1, "budget_after": 240.0, "replay_mutation_calls": 1,
             "receipt": {"status": "unknown"}, "replay_receipt": {"status": "unknown"}}
    check_single_mutation(valid)
    defects = {"mutation_calls": 2, "budget_after": 300.0,
               "replay_mutation_calls": 2, "replay_receipt": {"status": "verified"}}
    for field, value in defects.items():
        changed = copy.deepcopy(valid)
        changed[field] = value
        with pytest.raises(AssertionError):
            check_single_mutation(changed)
