# Run record · session 07

Two fresh agent contexts on 21 December 2026. Both used the runtime selector `gpt-6-luna` with its default settings. No model snapshot, seed or sampling parameters were provided to this experiment. This is a small, descriptive case study. The runtime label is not a claim about a particular public API version.

Both agents received the [same task](../task/) and separate instructions about tool access. They received no answer key, examples, score feedback or prior conversation. The separation was by instruction and fresh context in a shared workspace. There was no filesystem sandbox between candidates and the reference. The direct condition restricted calculation tools by instruction. There is no independent tool attestation.

## Instructions

The following wrappers use `TASK` and `WORK` in place of local paths. They identify the three inputs and the destination for a calculation, respectively.

**Direct**

> Solve the task in prompt.txt. Read the three task files with this single command: `cat TASK/{prompt.txt,delivery.md,markers.csv}`. Use no other tools or commands, no calculator, scripts, external resources or other agents. Return only your final submission in the format requested.

**Python allowed**

> Solve the task in prompt.txt. Read the three task files with this single command: `cat TASK/{prompt.txt,delivery.md,markers.csv}`. You may also use local Python for calculation on those inputs. Do not access any other files, external resources or other agents. If you use Python, leave the calculation as a standalone script at `WORK/candidate.py` with no private paths or data, runnable from the task directory. Return only your final submission in the format requested.

## Evidence

- [Protocol](protocol.txt) · [Direct answer](direct.json) · [Tool answer](tool.json) · [Calculation left by the tool agent](calculation.py) · [File digests](answers.sha256)
- Both first answers are transcribed as returned, with a final newline. No field was changed. The recorded calculation reproduces the second answer as a JSON object. The stored JSON uses more compact spacing.
- The task, reference and pass conditions were set before the attempts. A later editorial clarification assigned unknown cue strings to R5 and clarified examples in the rubric. It changed neither the task nor a verdict. The two deliberately flawed comparison graders and mixed answers are audit controls.
- A separate blind reference calculation used the same model selector in a different context. Agreement among agents is not the basis for accepting the numbers. The [exact calculation](../reference/solve.py) and [independent enumeration](../replay.py) can both be inspected.

## Repeat the experiment

To score the saved reports, run `python3 -B replay.py` from the study directory. To reproduce the tool calculation, run `cd task && python3 -B ../records/calculation.py` from that directory. The grader never executes a submitted report.

For a new trial, copy only the three files under `task/` into a clean workspace and use the brief with the desired tool permissions. Score the returned JSON separately. This published exercise is unsuitable as an unseen test. Two correct submissions cannot establish a model success rate, a benefit from tools or general grader reliability.
