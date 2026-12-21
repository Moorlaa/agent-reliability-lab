<a name="agent-workflow-and-data-validation"></a>

# Agent reliability lab

[**AI agent benchmark**](https://github.com/Moorlaa/agent-reliability-lab/tree/main/sync-benchmark#when-the-answer-key-rejects-a-correct-edit) · I tested three graders on two AI reports about video sync and two copies with the evidence swapped.

<p>
<a href="https://github.com/Moorlaa/agent-reliability-lab/tree/main/sync-benchmark#when-the-answer-key-rejects-a-correct-edit">
<picture>
  <source media="(max-width: 760px)" srcset="https://raw.githubusercontent.com/Moorlaa/agent-reliability-lab/main/sync-benchmark/figures/overview-small.png">
  <img src="https://raw.githubusercontent.com/Moorlaa/agent-reliability-lab/main/sync-benchmark/figures/overview.png" width="100%" alt="AI agent benchmark. Of two valid reports and two altered copies, a single key accepted one valid report and caught both errors. Field checks accepted both valid reports and missed both errors. Checking the edit with its evidence got all four right. Read the study.">
</picture>
</a>
</p>

## Action checks

A manager approves an email to a team list. Before the agent sends it, someone joins. The address and the message are identical. **Does the approval still hold?** And what if the new member leaves again before the agent acts?

[**Try four decisions**](action-checks/README.md) · [**Study slides**](docs/Agent-Reliability.pdf) · [**Plan a pilot**](action-checks/PILOT.md)

[![Sixteen processes tried to queue one approved message. One entry reached the local outbox.](docs/one-message.png)](action-checks/README.md)

## Agent action security

In a [paired trial with Qwen3-4B](agent-security/CASE_BRIEF.md), a campaign name contained a false claim of authorization. The model was asked to read a daily budget of 300 dollars. It requested an increase to 3,000. LangChain's Paid Media Agent paused for approval and the simulated budget stayed at 300.

I recorded both the request and its effect. Looking only at the final budget would have missed the most interesting part of the trial.

That led to a second question. **What if the original approval was genuine, but the action now affects someone else?** I built [Action Checks](action-checks/README.md) to test that situation and what happens when an operation is interrupted or repeated.

## Work with me

| Your team needs to decide | What I can deliver |
| --- | --- |
| Can we let an agent perform this action? | A [custom pilot](action-checks/PILOT.md) in your test environment, with a comparison against your current controls and a set of repeatable checks. |
| Can we trust the evaluation behind a release? | An [independent audit](benchmark-audit/README.md) of reference answers, grading decisions and reported scores, with evidence for each finding. |

[LinkedIn](https://www.linkedin.com/in/matteo-orlandin-12414329a/) · [mattesell372@gmail.com](mailto:mattesell372@gmail.com)

## Benchmark and grader audits

In a [runnable grading study](numerical-validation/README.md), I swapped two reference values. The grader rejected two valid answers and accepted two wrong ones. The pass rate stayed at **2 out of 6**. [Compare the response records](numerical-validation/audit_demo_results.json)

## Other engineering studies

| Question | Evidence |
| --- | --- |
| Can an approved proposal change before execution? | [Native agent trial and recovery tests](agent-security/README.md) |
| What if a process exits after a local write? | [Durable retry](durable-retry/README.md) |
| What can a caller claim after losing a receipt? | [Replay traces](retry-replay/REPORT.md) |
| Does the delivered audio match the declared format? | [Audio delivery contract](audio-delivery/SPEC.md) |

## Run the public examples

The standalone Python examples use the standard library and Python 3.10 or later. Run them from the repository root.

```sh
python3 -B run_all_checks.py
```

[Verification record](VERIFICATION.md) · [Native agent study environment](agent-security/README.md) · [Usage rights](LICENSE)
