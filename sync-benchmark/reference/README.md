# Checking the reference

At 48,000 samples per second and 24,000/1,001 frames per second, one frame spans exactly **2,002 samples**. The allowed 25 ms spans **1,200 samples**.

For a flash at frame `f`, shift `s`, measured onset `a` and radius `r`, the furthest allowed onset has distance

```text
abs(2002 × (f + s) − a) + r
```

This follows from the two ends of the onset interval. For each shift, take the largest distance among the four cues. All shifts at or below 1,200 are safe. Keep every shift tied at the minimum and every cue tied at the maximum for that shift.

## A difference of one sample

The drop in Pier occurs at video frame 2,071. At zero shift that is sample 4,146,142. The audio marker is 4,145,038 with radius 96. The worst error is 1,104 + 96 = **1,200**.

Roof places the audio marker at 4,145,037 with the same radius. Its error reaches **1,201**. Moving either video a frame earlier takes the kick to 1,302. Every remaining shift is worse.

## Two different optimal edits

For Neon the cue errors at the two best shifts are

| Video shift | kick | snare | vocal | drop | Peak |
| ---: | ---: | ---: | ---: | ---: | ---: |
| −1 | **1,152** | 1,127 | 1,010 | 940 | 1,152 |
| 0 | 962 | 985 | **1,152** | **1,152** | 1,152 |

The remaining shifts have peaks of 3,154, 3,154 and 5,156 samples at −2, +1 and +2 respectively. The [reference file](gold.json) preserves the evidence for all 20 cut and shift pairs.

## Independent checks

Two fresh reviewers received the task files without the proposed answers or each other's work. One evaluated the interval endpoints. The other enumerated every integer onset position using rational arithmetic. Both agreed with the [reference implementation](solve.py) on all 20 peaks and their limiting cues. The starting indices were then made explicit in the instructions before the trial. The numbers did not change.

The [public replay](../replay.py) repeats the enumeration directly in seconds. There are 2,282 possible onset positions summed over the 16 marker intervals and five shifts, giving 11,410 comparisons. Checking each cue separately suffices because the report asks for the maximum error of any cue. An interior fractional onset cannot exceed both endpoint errors.

The grading command reads a [versioned manifest](inputs.sha256), compares the rebuilt reference to the stored one and stops if they disagree. File hashes detect accidental changes against this version. They do not authenticate the experiment.
