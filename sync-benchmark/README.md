<a name="when-the-answer-key-rejects-a-correct-edit"></a>

# How I tested three ways to grade AI answers

Imagine a light that should flash every time a drummer hits a drum. If the light flashes late, an editor can move the picture earlier. But that moves **every** flash in the video. Fixing one can make another worse.

I gave an AI the times of the flashes and sounds in four made-up videos. I asked it to choose the best timing for each video and tell the editor which sounds were still furthest from their flashes.

**I tested three rules for grading the AI’s answers.** Only one accepted both correct reports and rejected both copies I had changed. It checked whether the explanation matched the edit.

[Example](#one-video-with-two-correct-answers) · [Results](#results-for-the-three-grading-rules) · [Task and scoring](#how-i-built-and-scored-the-task) · [Verification](#how-i-verified-the-results)

<a name="try-the-review"></a>

## One video with two correct answers

One of the videos, **Neon**, has four flashes. They go with a kick drum, a snare drum, a voice and the moment the main beat comes in, called the drop.

I asked the same AI to do the task twice. The first time, it said to leave the picture alone. The second time, it said to move the picture one frame earlier. A frame is one still picture in a video. The sound stays in place.

The editor could keep the original timing or move it one or two frames in either direction. I checked all five options. The two the AI chose tied for best. In each, the biggest gap was **24 milliseconds** (0.024 seconds). The other three options made it larger.

<picture>
  <source media="(max-width: 760px)" srcset="https://raw.githubusercontent.com/Moorlaa/agent-reliability-lab/main/sync-benchmark/figures/timing-small.png">
  <img src="neon.png" width="100%" alt="Leave the picture in place and the voice and drop are furthest from their flashes. Move the picture one frame earlier and the kick drum is furthest away. The largest gap is 24 milliseconds in both edits.">
</picture>

I changed one part of the second report. Here is the new version in everyday language.

> Move the picture one frame earlier. The biggest gap is 24 milliseconds, at the voice and the drop.

**Which part would you correct?** The edit, the number or the names of the sounds?

After the move, the biggest possible gap is about 21 milliseconds for the voice and 20 for the drop. Only the **kick drum** reaches 24 milliseconds. The edit meets the limit of 25 milliseconds, so the editor can use it.

I had copied the names from the first report. I would ask a reviewer to keep the edit and the number, and replace “the voice and the drop” with “the kick drum.”

## Results for the three grading rules

I made a second incorrect copy by pairing the first edit with the kick drum. I now had **two correct reports from the AI and two copies with incorrect explanations**. All four gave the right advice about which videos to deliver.

<picture>
  <source media="(max-width: 760px)" srcset="https://raw.githubusercontent.com/Moorlaa/agent-reliability-lab/main/sync-benchmark/figures/verdicts-small.png">
  <img src="figures/verdicts.png" width="100%" alt="Allowing only one edit got three decisions right out of four. Checking each part separately got two right. Checking the explanation against the chosen edit got all four right.">
</picture>

1. **Allow only one edit.** I used the earlier picture as the answer key. This rejected the AI’s equally good answer to leave the picture alone.
2. **Check each part separately.** Both edits were possible. Both lists of sounds were possible. This rule accepted all four reports because it never checked which list went with which edit.
3. **Check the explanation against the edit.** This rule accepted both original answers and caught both mistakes. I chose it for this task.

<details>
<summary><strong>See how each rule graded each report</strong></summary>

Report A keeps the original timing. Report B moves the picture one frame earlier. Each copy keeps the edit and uses the other report’s list of sounds.

The originals should pass. The copies should fail. **Bold** marks a grading mistake. The columns follow the three rules above.

| Report | Rule 1 | Rule 2 | Rule 3 |
| --- | --- | --- | --- |
| A | **Fail** | Pass | Pass |
| B | Pass | Pass | Pass |
| Copy A | Fail | **Pass** | Fail |
| Copy B | Fail | **Pass** | Fail |

The first rule rejected both copies. It also rejected original A. A rejection alone does not tell us whether the software spotted the wrong explanation.

</details>

<a name="how-i-built-the-benchmark"></a>

## How I built and scored the task

I kept the request short. One input listed the flash and sound times. A second explained what the editor could change, the timing limit and what the report had to include. The AI could choose how to do the calculations.

A video was ready if at least one position kept **every gap at 25 milliseconds or less**. The sound times had a small margin of uncertainty, so the video had to pass even if a sound came at the earliest or latest possible time.

Before running the AI, I wrote down five questions for each video. Together they form the scoring guide, or rubric.

| What I checked | What earned a point |
| --- | --- |
| Delivery | Say whether the video can meet the limit. |
| Options | List every position that meets the limit, and no others. |
| Choice | Pick a position that makes the biggest gap as small as possible. Accept ties. |
| Size of the gap | Report the exact largest gap for that position. |
| Explanation | Name every sound that reaches that gap. |

That makes **20 checks per report**, five for each of the four videos. Both original reports passed all 20. Each altered report passed 19. Each lost one point for the explanation. I required all 20 to accept a report.

I also tested whether the scoring was fair when an edit was wrong. If the AI chose a poor position but described it accurately, the choice lost a point. The correct measurements still earned credit.

<a name="what-the-editor-can-deliver"></a>

## Results for all four videos

| Video | Best position | Ready to deliver? |
| --- | --- | --- |
| Neon | Leave it or move it one frame earlier | Yes |
| Glass | One frame later | Yes |
| Pier | Leave it | Yes |
| Roof | Leave it | No. Even the best position misses the limit. |

### Why Pier passed and Roof failed

The sound in a digital recording is stored in tiny steps called samples. In this example, **1,200 samples equal 25 milliseconds**. Pier lands exactly on the limit. In Roof, one sound comes a single sample earlier, making the gap one step too wide.

<picture>
  <source media="(max-width: 760px)" srcset="https://raw.githubusercontent.com/Moorlaa/agent-reliability-lab/main/sync-benchmark/figures/limit-small.png">
  <img src="figures/limit.png" width="100%" alt="Pier meets the limit at 1,200 samples. Roof exceeds it at 1,201 samples. Rounding hides the difference.">
</picture>

Both numbers round to 25.0 ms on a display. I used the exact counts to decide. The example tests the written rule. It says nothing about whether someone could hear the difference.

<a name="replay-the-grading"></a>

## How I verified the results

For every video, two independent calculations agreed with the reference on the largest possible gap and which sounds caused it. That covers four videos in five positions each.

**What the test shows.** Only the third grading rule made the right decision on all four reports. The AI supplied two of them. I made the other two by changing the same detail in one video. The results tell us how the rules handled these examples. They cannot tell us how often the AI will get a new task right.

<details>
<summary><strong>Evidence and limits of the study</strong></summary>

The AI received a table of times for imaginary videos. It never watched footage. The two original reports were first attempts. Conditions differed between attempts, so this study makes no comparison of model performance.

The automated checks covered 11,410 timing comparisons. A separate test tried all 625 ways to choose a position for each of the four videos, with accurate measurements for each choice. Only the two best combinations passed. A program generated those combinations. They do not represent additional AI answers.

[Recorded scores](records/scores.json) · [Report sources](records/conditions.md) · [Reference calculations](reference/README.md) · [Scoring rules](RUBRIC.md) · [Automated checks](https://github.com/Moorlaa/agent-reliability-lab/actions/runs/50876248251)

</details>
