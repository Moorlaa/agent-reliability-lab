# What counts as a correct handoff?

**A cut can be safe to deliver even when the report about it is wrong.** Decide whether to accept the report separately from the four delivery decisions.

## Requirements

The [brief](task/prompt.txt) asks for one report. The [marker log](task/markers.csv) defines the cuts and cue names. The [delivery sheet](task/delivery.md) defines the clock, uncertainty, shift range, threshold and output contract. No particular algorithm or explanation is required.

| ID | Evidence in the submission | Acceptance rule | Example of a defect |
| --- | --- | --- | --- |
| R0 | Report | Exactly the requested JSON layout, cut and field names, value types, domains and unique entries. | A key is repeated with a different value. |
| R1 | decision | RELEASE exactly when the reference has at least one safe shift. | A rounded value clears a cut over the limit. |
| R2 | safe_frames | Set equality with every safe whole-frame shift for this cut. | A second safe option is missing. |
| R3 | shift | Member of the full set of minimizing shifts, including on HOLD. | A nonoptimal shift is chosen despite a better one. |
| R4 | worst_samples | Exact worst error for the submitted shift. | The onset radius is ignored. |
| R5 | limiting_cues | Complete set of worst cues for the submitted shift. | A cue belongs to a different optimum. |

## Scoring and review

R0 is a gate. Reject a malformed report without inventing field scores. R0 checks the decision vocabulary, shift range and nonnegative error. An empty cue list or an unknown cue string is a content error under R5. For structurally valid submissions, check R1–R5 separately for each cut. A report passes only with all 20 matches. Report the four R1 decisions separately. The match count is diagnostic. There are no partial release credits or weights.

Compare R1 and R2 directly with the verified reference, even if the submitted fields contradict each other. Evaluate R4 and R5 at the submitted shift, even when R3 fails. This isolates a bad choice from accurate arithmetic about that choice. If the task or stored reference has changed, stop scoring until it is reconciled.

## Reviewer calibration

- **At the boundary** · An error of 25 ms qualifies under the inclusive rule. Decide in samples before formatting time.
- **Two optima** · A reviewer who expects only one example answer can reject a correct report. Check the evidence for the shift the editor actually selected.
- **One missing tie** · A correct release decision can have incomplete evidence. Record the missing cue under R5 and preserve R1.
- **Scope** · Grade the submitted report. A correct report alone cannot establish the reasoning used to produce it or the quality of a rendered video.
