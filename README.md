<a name="agent-workflow-and-data-validation"></a>

# Agent reliability and data validation

Executable Python work samples for approval before writes, recovery after ambiguous commits and strict data contracts. Each includes a specification, synthetic inputs, observed traces and checks through the public interface.

## Agent action security

[What happens when an agent loses confirmation of a business action?](agent-security/)

A measured case on a maintained agent's native graph and executor: four fixture episodes trace approval, provider dispatch, actual state and reported outcome. Edited proposals were refused; interrupted confirmation and a repeated executor call produced no additional mutation in the measured cases. The public record includes exact inputs, receipts and successful CI. Scripted model and synthetic provider; no live model or account calls.

## Responsibilities and evidence

| Responsibility | Evidence to inspect | Observed result |
| --- | --- | --- |
| Validate the complete proposal before a write | [Durable contract](durable-retry/SPEC.md) and [process tests](durable-retry/test_gateway.py) | A late invalid action prevents the database effect |
| Recover a result after a process exits | [Durable retry](durable-retry/) | A retry returns the stored receipt with one effect and one journal row in local SQLite |
| Separate an unresolved response from the write state | [Replay traces](retry-replay/REPORT.md) | A final unacknowledged commit retains its effect and returns a manual decision |
| Check components when a total still matches | [Numerical guide](numerical-validation/README.md) | Swapped component values are rejected in the synthetic integration task |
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

Created for Matteo Orlandin's portfolio with synthetic data and AI assistance. Codex generated the replay implementation, fixtures, tests and documentation from the exercise contract. Each example records its own provenance and verification scope. Paid evaluation work is documented separately.

The verification record identifies the exact scenarios, input variants and test methods behind each result. Source is visible for inspection; reuse rights are described in [LICENSE](LICENSE).
