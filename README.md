# Reliability checks that can be rerun

Python work samples covering idempotent retry, numerical grading and audio delivery validation. Each pairs an explicit contract with runnable synthetic inputs and checks through its public interface.

| Example | What it demonstrates | Start here |
| --- | --- | --- |
| [Retry replay](retry-replay/) | A write succeeds, but its acknowledgment is lost. Retrying with the same key confirms the result without a second write. | [Contract](retry-replay/SPEC.md), [observed traces](retry-replay/REPORT.md) |
| [Numerical validation](numerical-validation/) | Two component values are swapped while their total stays correct. Checking only the total accepts the wrong answer. | [English guide](numerical-validation/README.md), [grader](numerical-validation/grader.py) |
| [Audio delivery](audio-delivery/) | WAV metadata looks correct while the underlying bytes, encoding or declared duration disagree. | [Guide](audio-delivery/README.md), [contract](audio-delivery/SPEC.md) |

## Run

Python 3.10 or later; standard library only. The audio tests use temporary files and symbolic links and were run on macOS.

Run the complete set from the repository root:

```sh
python3 -B run_all_checks.py
```

Or inspect the examples individually:

```sh
cd retry-replay
python3 -B run_sample.py fixtures
python3 -B -m unittest -v
cd ..
python3 -B checks/test_replay_invariants.py -v
cd numerical-validation
python3 -B run_checks.py
python3 -B test_boundaries.py -v
cd ../audio-delivery
python3 -B test_validator.py --validator validate_delivery.py
python3 -B validate_delivery.py sample/delivery.json --json
```

The [verification record](VERIFICATION.md) gives the current results and the additional fault-injection checks, verified with Python 3.12.14 and 3.15.0.

## Provenance

Created for Matteo Orlandin's portfolio with synthetic data and AI assistance. Codex generated the replay implementation, fixtures, tests and documentation from the exercise contract; the other examples retain their AI-assistance disclosures. Paid evaluation work is documented separately.

The verification record identifies the exact scenarios, input variants and test methods behind each result. Source is visible for inspection; reuse rights are described in [LICENSE](LICENSE).
