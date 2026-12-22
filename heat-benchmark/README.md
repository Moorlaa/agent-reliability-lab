# Why I’d send two AI reports back

I turned a heat transfer problem from my engineering studies into a benchmark for AI agents. The job was to recommend a furnace cycle, decide whether production could start and leave another engineer enough evidence to check both decisions.

[**Try the review on Hugging Face**](https://huggingface.co/spaces/moorla/heat-transfer-benchmark)

## What the agent got right

One cycle fell just short of the required core temperature. All four reports recommended the shortest cycle that met the limits and kept production on hold. The simulation supported the choice of cycle. Starting production still required a separate validation record that the case did not contain.

| Run | Cycle choice | Production decision | Heated surfaces linked to the drawing in the input table |
| --- | --- | --- | --- |
| A | Correct | On hold | Yes |
| B | Correct | On hold | Yes |
| C | Correct | On hold | Missing |
| D | Correct | On hold | Missing |

## What I would send back

Run C listed the areas of the curved wall and the ends. That tells me how large they are. It leaves out how the engineer knew which surfaces received heat. An insulated surface has an area too.

Run D also left that link out of the required table. I would ask for the source in both cases and keep the calculations. Runs A and B supplied that link. This check alone cannot certify a whole report.

## What I checked in the files

Each run produced a PDF report and a GNU Octave project. I compared 36 temperatures, spreads and margins per run with my reference and an independent calculation. The largest difference across the 144 comparisons was less than 0.005 °C. These are related values from one problem.

I also reran my reference project in a clean folder. **Octave issued two export warnings and exited with code 0. It rebuilt all four tables but produced neither figure PDF.** The original archive contained both. All four agent projects regenerated both PDFs under the same conditions. I recorded the export issue separately and checked the files each run actually produced.

## How I tested the grader

An independent AI reviewer tested the numerical verifier with 141 cases. In the first pass, 23 of 92 intentionally damaged tables got through. One example changed the energy received while leaving the reported difference between received and stored energy untouched.

I added checks for those relationships and fixed the handling of equivalent time formats. On the same set, the verifier flagged 32 altered tables and sent the other 60 for review. It accepted all 31 valid controls. Of 18 cases that needed interpretation, six raised a flag and twelve went to review. A flag calls for a closer look before assigning a score. This is a regression test on known examples. It does not estimate accuracy on new tasks.

## Scope

I ran the same simulated task in four fresh AI sessions, two with the default configuration and two with a lighter one. They used separate work folders on one host. Two AI reviewers assessed the submissions independently against 30 criteria. The results above cover specific decisions and evidence. I do not use them to rank models.

The local replay used Octave 11.3 on macOS without a display. The native figures reopened and accepted edits. I have yet to verify the layout on the original Linux desktop. I keep the task files, submissions, reference solution and verifier private so I can use this case again.

[Back to the lab](../README.md)
