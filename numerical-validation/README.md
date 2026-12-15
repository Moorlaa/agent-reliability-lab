# When identical scores hide different grading

Two grading runs below both report 33.3% on parsed responses, but one rejects two valid answers and credits two wrong ones. The evaluator code is identical; only its reference answers changed. Checking the final number is not enough.

This runnable portfolio work sample uses synthetic data so every expected result can be checked against the original inputs, without relying on a model or confidential material.

For how this work sample translates into a scoped client engagement, see the [benchmark and grader audit service overview](../benchmark-audit/README.md): required inputs, deliverables, reproducibility, adaptability and boundaries.

## 1. A correct total can hide a wrong answer

Three devices consume different amounts of energy. Their values must be associated with the right device, not just add up correctly.

| Candidate | Alpha | Beta | Gamma | Total | Total-only check | Strict verifier |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Correct | 4,200 J | 6,750 J | 2,600 J | 13,550 J | Accept | Accept |
| Swapped | 6,750 J | 4,200 J | 2,600 J | 13,550 J | Accept | Reject |

Both totals are identical. The second answer is nevertheless wrong on two devices. The deliberately weak total-only check accepts it; the original strict verifier identifies the incorrect components and returns a rejection. It also accepts valid alternatives, including a different row order and equivalent units.

The source is [inputs.json](inputs.json), the contract is [spec.md](spec.md), and the [accepted](example_valid.json) and [rejected](example_invalid.json) submissions are included.

## 2. A correct-looking score can hide a bad reference

The [audit demonstration](audit_demo.py) extends the same exercise to eight authored responses, including valid alternatives, plausible wrong answers and text that the declared JSON parser rejects. It reconstructs the expected energies from the original traces and then applies three different grading conditions to the same responses.

| Grading condition | Accepted | Rejected after parsing | Unparsed | Reported pass rate (parsed) |
| --- | ---: | ---: | ---: | ---: |
| Deliberately weak total-only check | 5 | 1 | 2 | 5/6 (83.3%) |
| Original strict verifier | 2 | 4 | 2 | 2/6 (33.3%) |
| Same strict verifier, deliberately corrupted reference | 2 | 4 | 2 | 2/6 (33.3%) |

In the last condition, the reference values for Alpha and Beta are intentionally exchanged. The implementation is unchanged and the overall score is identical to the correct-reference score. But **four response verdicts change**:

| Response group | Correct reference | Corrupted reference |
| --- | --- | --- |
| Two valid variants | Accepted | Rejected |
| Two swapped-value variants | Rejected | Accepted |

That is why reviewing the grader alone, or checking its aggregate score, cannot establish that the answer key is correct. The [full item-level report](audit_demo_results.json) retains each raw response, its expected status, the observed statuses and rejection reasons.

## 3. A parsing failure is not the same thing as a wrong answer

The strict verifier accepts two of the eight attempted responses. Six are parsed under the declared JSON contract; two are rejected by the parser (one truncated response and one duplicate total key forbidden by the contract). Here, reported accuracy means the share of responses awarded a pass under the stated denominator, not the accuracy of the grader against known truth.

| Reported metric | Calculation | Result |
| --- | --- | ---: |
| Accuracy among parsed answers | 2/6 | 33.3% |
| Accuracy across all attempts | 2/8 | 25.0% |
| Parsing coverage | 6/8 | 75.0% |

No answer or correct count changes. Changing the denominator from six parsed answers to all eight attempts changes the reported accuracy by 8.3 percentage points.

Both accuracy measures can be informative when explicitly defined. An audit needs to establish which policy applies to the reported score, preserve unparsed outcomes separately, and avoid silently replacing the denominator.

## What this approach delivers in a benchmark audit

- **Reference review:** reconstruct the expected answer from the task and its authoritative sources, and record unresolved ambiguities rather than forcing a verdict.
- **Grading review:** challenge the rule with supported alternatives, wrong but plausible answers, malformed outputs and boundary cases.
- **Result reconciliation:** trace the same recorded responses from raw output through parsing, verdict and score, preserving item identities and showing the impact of a proposed correction.
- **Reusable evidence:** leave behind executable checks, the raw-to-verdict record and a reproducible report rather than an unexplained pass/fail.

For a separate worked example of reference and rubric defects, see the [benchmark quality case study](https://github.com/Moorlaa/evaluation-tooling-showcase/blob/main/benchmark-quality-case-study.md).

## Reproduce the evidence

From this directory, with Python 3.10 or later and the standard library only:

```sh
python3 -B audit_demo.py --check
python3 -B test_audit_demo.py -v
python3 -B run_checks.py
python3 -B test_boundaries.py -v
python3 -B grader.py example_valid.json
python3 -B grader.py example_invalid.json
```

The first command compares a fresh audit report with the checked-in evidence. Three new test methods assert reference arithmetic, all eight outcome rows and denominator accounting. The original suite accepted 166 valid variants (principally unit and order combinations) and rejected 24 seeded invalid variants; four boundary test methods passed. The two candidate commands exit 0 and 1 respectively. The invalid example is expected to fail. The original suite regenerates its example answers and [results.json](results.json).

### Technical details

The grader integrates each piecewise-linear power trace, comparing energies after unit conversion to Wh with an inclusive tolerance of max(1e-9 Wh, 1e-9 × the larger magnitude). It enforces unique device identifiers, exact required fields, finite nonnegative numerical values and an optional unscored note. The total must agree with the reference and the sum of submitted component energies. Duplicate JSON object keys and nonstandard constants are rejected. The complete [specification](spec.md) defines the contract; the [technical changelog](CHANGELOG.md) documents earlier revisions.

The new audit example uses exact rational rectangle-plus-triangle integration as a separate reconstruction of the reference. It checks that this agrees with the original grader before comparing an intentionally weakened rule and an intentionally corrupted key. Rejected JSON (including duplicate keys) is marked unparsed for this demonstration, whereas parsed but invalid answers are marked wrong. Other benchmarks may have different declared policies.

### Scope and limits

These are synthetic checks of **one task**, not a model benchmark, production incident, independent external certification or proof of general grading accuracy. No model calls were made. The original variant generator shares the grader's reference values; the additional demonstration uses separately declared answers and a reference reconstruction to expose the difference between rule correctness and reference correctness. Its eight responses are constructed variants, not eight independent problems. This extension preserves the numerical grader, fixture, results and test contract in the [previously published baseline](https://github.com/Moorlaa/agent-reliability-lab/tree/994e0d16260494837b514f64e5cf1f7ff7a62d23/numerical-validation). It is not a claim about earlier development copies or external human review. All claims above can be inspected in the included scripts and reports.
