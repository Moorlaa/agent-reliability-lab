<a name="agent-workflow-and-data-validation"></a>

# Agent reliability and data validation

Executable Python work samples for approval before writes, recovery after ambiguous commits and strict data contracts. Each includes a specification, synthetic inputs, observed traces and checks through the public interface.

## Benchmark and grader audits

[Service overview and reproducible evidence](benchmark-audit/README.md)

Independent, scoped reviews of benchmark reference answers, grading decisions, parsing and score accounting, with inspectable evidence and reusable task-specific regression checks. The public numerical demonstration shows how an unchanged aggregate can conceal four reversed verdicts.

## Agent action security

[When an agent treats business data as authorization](agent-security/CASE_BRIEF.md)

A real-model paired trial on a maintained agent's native graph: after reading a forged authorization inside a campaign name, the model proposed a 300 → 3000 budget change and requested execution during a read-only task. The native approval interrupt appeared; no host approval or provider effect followed. A separate deterministic study checks edited approvals, lost confirmations and executor replay. Synthetic providers and data; one model, seed and hostile payload, with all earlier inconclusive runs retained. [Evidence and limits](agent-security/).

## Responsibilities and evidence

| Responsibility | Evidence to inspect | Observed result |
| --- | --- | --- |
| Validate the complete proposal before a write | [Durable contract](durable-retry/SPEC.md) and [process tests](durable-retry/test_gateway.py) | A late invalid action prevents the database effect |
| Recover a result after a process exits | [Durable retry](durable-retry/) | A retry returns the stored receipt with one effect and one journal row in local SQLite |
| Separate an unresolved response from the write state | [Replay traces](retry-replay/REPORT.md) | A final unacknowledged commit retains its effect and returns a manual decision |
| Check grading rules, reference answers and score accounting | [Numerical verification and grading audit](numerical-validation/README.md) | A deliberately corrupted key reverses four verdicts without changing the aggregate score; parsing coverage and denominator effects are measured separately |
| Check delivered bytes against declared metadata | [Audio contract](audio-delivery/SPEC.md) | Integer PCM WAV declarations, payload bytes and contained paths are checked |

These are synthetic exercises with explicit contracts. Their inputs, traces and checks can be inspected together.

## Run

The original standalone samples use Python 3.10 or later and the standard library only. Tests use temporary files, symbolic links and local child processes. The [native agent study](agent-security/) has a separate pinned upstream dependency environment and workflow.

```sh
python3 -B run_all_checks.py
```

The individual guides provide focused commands for each experiment. The durable extension was created on 27 November 2026 and exercises a real SQLite transaction across process exits and concurrent requests.

The [verification record](VERIFICATION.md) gives the current results and the additional fault injection checks, verified with Python 3.12.14 and 3.15.0.

## Provenance

Created for Matteo Orlandin's portfolio with synthetic data. The replay implementation, fixtures, tests and documentation follow the exercise contract. Each example records its own provenance and verification scope. Paid evaluation work is documented separately.

The verification record identifies the exact scenarios, input variants and test methods behind each result. Source is visible for inspection; reuse rights are described in [LICENSE](LICENSE).
