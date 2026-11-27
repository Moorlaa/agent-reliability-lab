# Recorded proposals

Two separate Codex agent contexts received only the work-order task, its permitted action interface, and one synthetic record each. They returned the action arrays now held in the two case files. The same unmodified proposal was replayed once under each policy. Runtime fault delivery was scripted locally.

From the replay sample root:

```sh
python3 run_sample.py case recorded_proposals/case_a.json --policy both
python3 run_sample.py case recorded_proposals/case_b.json --policy both
```

| Case | Baseline | Guarded |
| --- | --- | --- |
| A, response lost after the first commit | Manual, one effect | Accept by deduplication, one effect |
| B, two failures before commit | Manual after first failure, zero effects | Manual handoff after one retry, zero effects |

`observed.json` records decisions, effects, and events from the four local policy runs. It is evidence of recorded action proposals and deterministic replay. Two proposals cannot estimate agent accuracy. Model API versions, latency, monetary cost, and production behavior were unavailable or outside the experiment.
