# Approval-gated workflow replay

This Python sample replays synthetic work-order proposals against an in-memory gateway. The baseline submits any usable request and stops on the first timeout. The guarded policy checks the full proposal for approval, valid action syntax, a preceding read, and exact binding to the source record. It allows one retry per submit.

## Run locally

Use Python 3.10 or later from this directory. The code uses the standard library.

```bash
python run_sample.py fixtures
python -m unittest -v
```

For a JSON file following [SPEC.md](SPEC.md), run both policies with the same case input. The command prints each decision, its committed effects, and its full event trace.

```bash
python run_sample.py case ./case.json --policy both
```

The same interface is available from Python.

```python
from scenarios import visible_scenarios
from workflow import replay

case = visible_scenarios()[0].case
result = replay(case, "guarded")
print(result)
```

## Verified behavior

The visible expectations are declared in [scenarios.py](scenarios.py). Each one specifies the decision, exact ordered effects, and trace event sequence for both policies. The fixture report compares those expectations with the actual results and treats each synthetic scenario as one unit of coverage. The recorded run is in [REPORT.md](REPORT.md).

The sample runs one serial replay at a time against a supplied approval snapshot. Each call starts with an empty gateway and a scripted fault sequence. The fixtures exercise rejection before writes, idempotent repeats, and timeout recovery. If the first attempt commits and times out, the retry acknowledges it by deduplication. If the final attempt commits and then times out, the result is `manual` and retains the recorded effect.

On Python 3.12.14 and 3.15.0, all 14 visible unittest methods passed and all 48 policy results matched across 24 synthetic scenarios. Four additional invariant methods exercise the fault and payload matrix described in [the verification record](../VERIFICATION.md).

## Attribution

OpenAI Codex generated the implementation, synthetic fixtures, tests, and documentation from the exercise contract. This sample is provided for local evaluation.
