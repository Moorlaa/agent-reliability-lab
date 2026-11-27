"""Run the visible replay scenarios or a JSON case from disk."""

import argparse
import json
from pathlib import Path
from typing import Any

from scenarios import compare_result, visible_scenarios
from workflow import replay


POLICIES = ("baseline", "guarded")
TRACE_EXAMPLES = (
    "late_conflicting_duplicate",
    "one_before_commit",
    "one_after_commit",
    "retry_budget_exhausted",
    "timeout_after_final_attempt",
)


def _outcome(result: dict[str, Any]) -> str:
    return f"{result['decision']} / {len(result['effects'])}"


def _events(result: dict[str, Any]) -> str:
    return " → ".join(f"`{entry['event']}`" for entry in result["trace"])


def fixture_report() -> tuple[str, bool]:
    scenarios = visible_scenarios()
    outcomes = {}
    table = []
    matches = 0
    false_accepts = 0
    false_rejects = 0
    baseline_manual = 0
    baseline_manual_with_effect = 0
    guarded_manual = 0
    guarded_manual_with_effect = 0
    for scenario in scenarios:
        case_id = scenario.case["case_id"]
        baseline = replay(scenario.case, "baseline")
        guarded = replay(scenario.case, "guarded")
        outcomes[case_id] = {"baseline": baseline, "guarded": guarded}
        baseline_checks = compare_result(baseline, scenario.baseline)
        guarded_checks = compare_result(guarded, scenario.guarded)
        matches += baseline_checks + guarded_checks
        baseline_decision = baseline["decision"]
        guarded_decision = guarded["decision"]
        target_decision = scenario.guarded["decision"]
        false_accepts += baseline_decision == "accept" and target_decision == "reject"
        false_rejects += baseline_decision == "reject" and target_decision == "accept"
        baseline_manual += baseline_decision == "manual"
        baseline_manual_with_effect += baseline_decision == "manual" and bool(baseline["effects"])
        guarded_manual += guarded_decision == "manual"
        guarded_manual_with_effect += guarded_decision == "manual" and bool(guarded["effects"])
        check = "match" if baseline_checks and guarded_checks else "**mismatch**"
        table.append(
            f"| `{case_id}` | {_outcome(scenario.baseline)} | {_outcome(baseline)} | "
            f"{_outcome(scenario.guarded)} | {_outcome(guarded)} | {check} | {scenario.rationale} |"
        )

    total = len(scenarios) * len(POLICIES)
    lines = [
        "# Local work-order replay report",
        "",
        "Command run locally",
        "",
        "```bash",
        "python run_sample.py fixtures",
        "```",
        "",
        f"{matches}/{total} policy results matched the visible expectations across "
        f"{len(scenarios)} synthetic scenarios. Each policy received the same input per scenario "
        "and started with a fresh gateway. The scenario is the unit of coverage.",
        "",
        f"Against the guarded contract expectations, the baseline had {false_accepts} false "
        f"accepts and {false_rejects} false rejects. These count baseline accepts on expected "
        "rejects and baseline rejects on expected accepts.",
        "",
        f"The baseline returned manual in {baseline_manual} cases, with a recorded effect in "
        f"{baseline_manual_with_effect}. Guarded replay returned manual in {guarded_manual} "
        f"cases, with a recorded effect in {guarded_manual_with_effect}. A manual decision "
        "reports an unacknowledged submission. Inspect the effects and trace for its write state.",
        "",
        "## Scenario outcomes",
        "",
        "Cells give the decision and committed effect count. A match also checks the full ordered "
        "effect payloads and keys, including their types, and the ordered trace event names. "
        "The exact expectations live in `scenarios.py`.",
        "",
        "| Scenario | Baseline expected | Baseline observed | Guarded expected | Guarded observed | Check | Behavior |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        *table,
        "",
        "## Observed traces",
        "",
        "| Scenario | Baseline | Guarded |",
        "| --- | --- | --- |",
    ]
    for case_id in TRACE_EXAMPLES:
        result = outcomes[case_id]
        lines.append(f"| `{case_id}` | {_events(result['baseline'])} | {_events(result['guarded'])} |")
    lines.extend(
        [
            "",
            "The valid alternatives include repeated reads, exact duplicate submissions, and a "
            "source ID containing a colon with a multi-digit revision.",
            "",
            "The gateway keeps state in memory for one serial replay. Approval comes from the "
            "supplied snapshot, and the fault schedule is scripted. These counts describe the "
            "listed scenarios.",
        ]
    )
    return "\n".join(lines), matches == total


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fixtures", help="replay visible scenarios and print a Markdown report")
    case_command = commands.add_parser("case", help="replay one JSON case and print full results")
    case_command.add_argument("path", type=Path)
    case_command.add_argument("--policy", default="both", choices=(*POLICIES, "both"))
    args = parser.parse_args()

    if args.command == "fixtures":
        report, matches = fixture_report()
        print(report)
        return 0 if matches else 1

    try:
        with args.path.open(encoding="utf-8") as case_file:
            case = json.load(case_file)
    except (OSError, ValueError) as error:
        parser.error(f"Could not read case JSON: {error}")

    policies = POLICIES if args.policy == "both" else (args.policy,)
    results = {policy: replay(case, policy) for policy in policies}
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
