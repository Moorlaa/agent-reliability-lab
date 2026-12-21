# When the answer key rejects a correct edit

For this independent benchmark, I gave the same AI model synthetic timing data for four video cuts. On one cut, Run A kept the picture in place. Run B moved it one frame earlier. **Both achieved the best possible sync, with a worst error of 24 ms.**

I copied both reports and swapped the names of the sounds furthest out of sync. The release decisions stayed correct, but the explanations were wrong. **Which grader could accept both originals and catch both errors?**

<picture>
  <source media="(max-width: 760px)" srcset="https://raw.githubusercontent.com/Moorlaa/agent-reliability-lab/main/sync-benchmark/figures/verdicts-small.png">
  <img src="figures/verdicts.png" width="100%" alt="Single answer key, 3 of 4 correct calls. It rejected valid run A. Field by field, 2 of 4. It accepted both altered copies. Edit plus evidence, 4 of 4. It accepted both valid runs and rejected both copies.">
</picture>

**I chose the grader that checks each explanation against the selected edit.** A single answer key rejected Run A. Checking fields separately let both errors through.

[Try the review](#try-the-review) · [Task and rubric](#how-i-built-the-benchmark) · [Reference results](#what-the-editor-can-deliver) · [Verification](#replay-the-grading)

## Try the review

In the cut called **Neon**, four flashes should line up with four sounds. The editor can move the whole picture in steps of one frame. The audio stays fixed. The aim is to make the largest timing error as small as possible.

In **Run A** the model was asked to answer directly. It kept the picture in place. In **Run B** it could use Python and chose one frame earlier. Both edits had the same worst error of **24 ms**, or 1,152 audio samples. The sounds that reached it are marked in green.

<picture>
  <source media="(max-width: 760px)" srcset="https://raw.githubusercontent.com/Moorlaa/agent-reliability-lab/main/sync-benchmark/figures/timing-small.png">
  <img src="neon.png" width="100%" alt="Run A, no shift. The vocal and drop reach 1,152 samples. Run B, one frame earlier. Only the kick reaches 1,152 samples. Both peaks equal 24 ms.">
</picture>

**What would you approve?** Here is one report entry in plain English.

> Release Neon. Move the picture one frame earlier. The worst error is 24 ms, on the vocal and the drop.

<details>
<summary><strong>See the ruling and what I would tell the reviewer</strong></summary>

**Release the cut. Return the report for correction.** This is the Neon entry from altered copy B. At one frame earlier the kick reaches 1,152 samples. The vocal reaches 1,010 and the drop reaches 940. The explanation describes the other edit.

I would keep credit for the decision, the available shifts, the chosen edit and its timing. Only the stated sounds need correcting. That distinction gives the reviewer a specific fix and avoids counting the same mistake several times.

</details>

The originals scored **20/20**. The altered copies scored **19/20**. Both named the sounds from the other edit. A grader that checked only the release decisions would have given all four reports full credit.

## How I built the benchmark

I asked for one QC report telling an editor which cuts could go out. I kept the brief short and put the technical context in two inputs. A synthetic marker log supplied frame positions, audio timings and measurement uncertainty. A delivery sheet set the acceptance rules and report format. The agent chose how to solve the problem.

Each cut allows five shifts, from two frames earlier to two later. Every flash must stay within **25 ms** of its sound, even at the edges of the measurement uncertainty. A cut with no safe shift stays on hold. The editor still needs the best attempted correction.

Before the runs, I mapped the delivery rules to five checks per cut. Missing fields or duplicate keys stop grading before any points are counted.

| Requirement | What earns credit |
| --- | --- |
| 1 · Decision | Release the cut if any shift is safe. Otherwise hold it. |
| 2 · Options | Identify every safe shift and exclude every unsafe one. |
| 3 · Edit | Choose any shift tied for the smallest worst error. |
| 4 · Timing | Give the exact worst error for the chosen shift. |
| 5 · Evidence | Name every sound tied at that error for the chosen shift. |

All 20 checks must pass. The score tells me where the report needs work. For example, a poor edit can still have accurate timing calculations. I score those calculations against the submitted edit so that one bad choice does not automatically cost three points.

## What the editor can deliver

Both runs agreed on every release decision and every safe option. Only Neon had two optimal edits. The last column shows the worst error in samples and the sounds responsible.

| Cut | Decision and video shift | Worst error |
| --- | --- | --- |
| Neon A | Release as is | 1,152 · Vocal and drop |
| Neon B | Release · 1 frame earlier | 1,152 · Kick |
| Glass | Release · 1 frame later | 371 · Kick and snare |
| Pier | Release as is | 1,200 · Drop |
| Roof | **Hold** · No shift is best | 1,201 · Drop |

**Why hold Roof?** The drop in Roof is one audio sample earlier than in Pier. On a display rounded to one decimal place, both errors read **25.0 ms**. At 48,000 samples per second, the delivery limit is exactly 1,200 samples. Even the best edit for Roof exceeds it.

<picture>
  <source media="(max-width: 760px)" srcset="https://raw.githubusercontent.com/Moorlaa/agent-reliability-lab/main/sync-benchmark/figures/limit-small.png">
  <img src="figures/limit.png" width="100%" alt="Pier reaches 1,200 samples, exactly 25 ms. Roof reaches 1,201 samples, about 25.0208 ms. One extra sample changes the delivery decision.">
</picture>

This is a test of a specified boundary. It makes no claim that a listener could hear the difference.

## Replay the grading

**Reference check.** Two AI reviewers worked independently from the inputs, without seeing the proposed answers. One checked the two edges of each timing interval. The other checked every possible whole sample in each interval. Both matched the reference on the peak error and the sounds responsible for all **20 cut and shift pairs**.

**Why the graders disagreed.** I built two deliberately simple comparisons. A single key kept the earliest optimal shift. A more permissive rule let each field match any valid reference value independently. For the final grader, I kept every optimal edit with its own supporting evidence. The timing rules make that check exact.

**Coverage.** The replay makes 11,410 timing comparisons. It also checks all **625 combinations** of five shifts across four cuts, each with accurate supporting calculations. Only the two optimal combinations pass. These are generated test cases. The experiment involved two model runs.

<details>
<summary><strong>Run conditions, limitations and verification record</strong></summary>

On 21 December 2026 I used two fresh contexts with the same model selector, <code>gpt-6-luna</code>. Run A was instructed to answer directly. Run B could use Python. The reports are first attempts, with no answer feedback. Instructions separated the contexts from the reference in a shared workspace. Tool use and isolation were not independently certified.

This exercise evaluates the submitted reports. It does not assess rendered footage or the model’s internal reasoning. Two runs cannot establish a model success rate, the value of tool access or general grader reliability.

The saved reports can be scored again without calling a model. From the repository root, run

```sh
cd sync-benchmark
python3 -B replay.py
python3 -B test_judge.py
```

[Recorded scores](records/scores.json) · [Run record](records/conditions.md) · [Reference checks](reference/README.md) · [Rubric](RUBRIC.md) · [Automated verification](https://github.com/Moorlaa/agent-reliability-lab/actions/runs/50870524951)

</details>
