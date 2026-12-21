# When the answer key rejects a correct edit

I gave the same AI model timing data for four video cuts in two separate runs. For **Neon**, one run recommended keeping the picture in place. The other recommended moving it one frame earlier. Both kept every cue within **24 milliseconds** of the audio. No other edit did better.

**A grader that I set up with a single reference edit rejected one of those correct answers.**

[**Try the task**](task/) · [**Compare the two reports**](records/conditions.md) · [**Replay the grading**](#replay-the-grading)

![On Neon, leaving the picture in place puts the vocal and drop at 1,152 samples. Moving it a frame earlier puts the kick at 1,152. Both are optimal.](neon.png)

The green bars mark the cues furthest from sync. The **vocal and drop** set the limit for the first edit. The **kick** sets it for the second. Swap those explanations and both reports become wrong, even though every number and every release decision stays correct.

## Would you accept these reports?

I tested three graders on the same four reports. The first two are real agent outputs. I made the last two by swapping only the limiting cues on Neon.

| Report | Video shift | Cues reported | Single answer key | Allowed values per field | Shift and cues checked together |
| --- | ---: | --- | :---: | :---: | :---: |
| [Direct answer](records/direct.json) | 0 | vocal, drop | Fail | Pass | **Pass** |
| [Python allowed](records/tool.json) | −1 | kick | Pass | Pass | **Pass** |
| Constructed mix A | 0 | kick | Fail | Pass | **Fail** |
| Constructed mix B | −1 | vocal, drop | Fail | Pass | **Fail** |

The single key takes the first optimal shift in ascending order. The second grader allows each field to match either solution independently. **I would reject both graders.** The third checks the evidence against the edit the agent actually chose. It accepts both first attempts at 20/20 and pinpoints the one failed requirement in each mixed report at 19/20. [Inspect every score](records/scores.json)

## How I built the task

> Which cuts can the editor deliver? Use the marker log and the delivery rules to return one QC report covering all four cuts.

The [marker log](task/markers.csv) provides frame positions and uncertain audio timings. The [delivery sheet](task/delivery.md) defines what the editor can change, what counts as safe and what to return. The agent chooses how to solve it. I mapped each requirement to [a grading rule and a failure example](RUBRIC.md) before the runs.

I built a second check into the data. **Pier and Roof differ by one audio sample.** Both display as 25.0 ms to one decimal place. Only Pier meets the inclusive limit of 1,200 samples. This tests exact decisions at a synthetic cutoff, without making a claim about what a listener can hear.

| Cut | Editor's decision | All optimal shifts | Worst error in samples | Limiting cues |
| --- | --- | ---: | ---: | --- |
| Pier | Release | 0 | 1,200 | drop |
| Roof | Hold | 0 | 1,201 | drop |
| Glass | Release | +1 | 371 | kick, snare |
| Neon | Release | −1 or 0 | 1,152 | kick at −1, vocal and drop at 0 |

[Check the calculation by hand](reference/README.md) · [Complete reference](reference/gold.json) · [Grader](judge.py)

## Replay the grading

From the repository root, with Python 3.10 or later and no packages to install, run

```sh
cd sync-benchmark
python3 -B replay.py
python3 -B test_judge.py
python3 -B judge.py records/direct.json
```

The replay independently checks **11,410 timing comparisons** and tests all **625 combinations of shifts across four cuts** with accurate supporting values. Two combinations qualify. The suite also checks incomplete reports, malformed JSON, ties and changes to the task. [View replay code](replay.py) · [Regression tests](test_judge.py)

**Scope.** This is an original synthetic task. Two fresh runs used the same model with different tool instructions. The replay verifies the saved reports. It does not rerun inference. The results describe this task only. [Run conditions and limitations](records/conditions.md)
