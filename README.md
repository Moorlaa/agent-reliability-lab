# Agent workflow and data validation

Executable Python work samples for approval-bound actions, ambiguous commit outcomes and strict data contracts. Each includes a specification, synthetic inputs, observed traces and checks through the public interface.

| Example | What it demonstrates | Start here |
| --- | --- | --- |
| [Retry replay](retry-replay/) | A write succeeds, but its acknowledgment is lost. Retrying with the same key confirms the result without a second write. | [Contract](retry-replay/SPEC.md), [observed traces](retry-replay/REPORT.md) |
| [Durable retry](durable-retry/) | Concurrent processes and commit/acknowledgment crashes share one SQLite effect and receipt. | [Contract](durable-retry/SPEC.md), [process tests](durable-retry/test_gateway.py) |
| [Numerical validation](numerical-validation/) | Two component values are swapped while their total stays correct. Checking only the total accepts the wrong answer. | [English guide](numerical-validation/README.md), [grader](numerical-validation/grader.py) |
| [Audio delivery](audio-delivery/) | WAV metadata looks correct while the underlying bytes, encoding or declared duration disagree. | [Guide](audio-delivery/README.md), [contract](audio-delivery/SPEC.md) |

## Engineering focus

- **Validate before acting.** A complete proposal is checked before any write, including proposals with a valid prefix followed by an invalid action. Approval, record identity and payload stay bound through retry.
- **Distinguish failure outcomes.** The replay separates failure before commit from a lost acknowledgment after commit. The trace records when a retry confirms the existing write and when the final state needs a decision.
- **Check the underlying data.** Numerical grading verifies individual components even when an incorrect answer preserves the total. Audio validation compares the delivery manifest with encoded WAV bytes, paths and duration.

## Run

Python 3.10 or later; standard library only. Tests use temporary files, symbolic links and local child processes.

```sh
python3 -B run_all_checks.py
```

The individual guides provide focused commands for each experiment. The durable extension was created on 27 November 2026 and exercises a real SQLite transaction across process exits and concurrent requests.

The [verification record](VERIFICATION.md) gives the current results and the additional fault-injection checks, verified with Python 3.12.14 and 3.15.0.

## Provenance

Created for Matteo Orlandin's portfolio with synthetic data and AI assistance. Codex generated the replay implementation, fixtures, tests and documentation from the exercise contract; the other examples retain their AI-assistance disclosures. Paid evaluation work is documented separately.

The verification record identifies the exact scenarios, input variants and test methods behind each result. Source is visible for inspection; reuse rights are described in [LICENSE](LICENSE).
