# Independent benchmark and grader audits

A benchmark can be reproducible and still be wrong. I review the evaluation instrument itself: its reference answers, grading rules, parsing behavior and score accounting. The aim is to establish which verdicts are supported by the declared task and evidence, not simply reproduce the same headline number.

This is a scoped engineering service. The public work sample below shows the kinds of failures the review is designed to expose. It is not a packaged scoring product or a claim that a real client's benchmark has already been audited.

## What the public evidence shows

[**Runnable grading audit and numerical verifier**](../numerical-validation/README.md)

| Problem | Observed result in the synthetic demonstration |
| --- | --- |
| A correct total hides incorrect components | A total-only check accepts an answer with two swapped device values. The strict verifier rejects it and identifies both incorrect components. |
| A bad reference key hides behind an unchanged score | Deliberately exchanging two reference values reverses four verdicts (two false passes and two false rejections). The reported pass rate stays at 2/6 (33.3%) of parsed responses. |
| Parsing changes what a reported score means | The same two accepted responses give 2/6 (33.3%) among parsed answers, 2/8 (25.0%) across all attempts, and 6/8 (75%) parsing coverage. |

The four reversals are visible at the response level: two valid variants change from Accepted to Rejected and two incorrect swapped-value variants change in the opposite direction. The [full report](../numerical-validation/audit_demo_results.json) retains all eight original response records.

The demonstration contains eight authored responses to **one synthetic numerical task**, not eight independent benchmark tasks. The figures are reported acceptance rates under specified grading rules, not model accuracy or grader-classification accuracy. No model calls, confidential data or production certification are involved.

Inspect the [raw inputs](../numerical-validation/inputs.json), [task contract](../numerical-validation/spec.md), [item-level evidence and rejection reasons](../numerical-validation/audit_demo_results.json), [runnable demonstration](../numerical-validation/audit_demo.py) and [verification record](../VERIFICATION.md).

## How an engagement works

| Stage | What is established |
| --- | --- |
| Agree and freeze the scope | Identify the bank (set of benchmark tasks), reference sources, evaluator and parsing/aggregation rules, and the matching raw-response archive. Agree access, versions and acceptance criteria before work starts. |
| Review the reference and grading decisions | Check each required item against its declared rules and sources. Challenge the evaluator with valid alternatives and plausible invalid or unparseable answers; mark evidence gaps and ambiguous requirements explicitly. |
| Reconcile results | Replay the agreed archived responses where the matching evaluator is available. Link any disagreements to the affected items, parsing coverage, denominators and reported score. Distinguish observed historical effects from hypothetical sensitivity tests. |
| Deliver and verify | Provide a documented evidence package and runnable regression checks for the agreed scope. Include the deterministic reruns and corrections to my deliverables needed to complete the agreed scope. |

The engagement covers the agreed bank and archive rather than an arbitrary test quota. New evaluation runs, substantial changes to the agreed inputs, remediation or specialist adjudication can be scoped separately in advance.

## What you receive

- **Item-level reference evidence:** a disposition for each item, supporting source or reason for uncertainty, expected and observed behavior, and recommended action.
- **Replay evidence:** a machine-readable record of how the agreed responses map to parsed outcomes, verdicts and aggregated figures, with any differences or missing evidence visible.
- **Reusable checks:** editable, executable task-specific regression fixtures and run instructions, without reliance on my private tooling. Access to the agreed evaluator may still be required.
- **Concise findings report:** prioritized issues, affected results, recommendations, limitations and the evidence needed to reproduce the review.

The review is complete when the agreed evidence and checks are delivered, even if no defects are confirmed. If the original evaluator or raw responses are unavailable, the scope must distinguish an independent specification-based check from a replay of the actual historical grading process.

## Where the approach can be applied

| Evaluation format | Review focus |
| --- | --- |
| Structured or numerical outputs | Required fields, units, tolerances, component correctness and valid alternative representations (demonstrated in the public example). |
| Discrete label and rule-based tasks | Declared label meanings, answer extraction, grading boundaries and score accounting (applicable with the matching bank and evaluator). |
| Rubric-based or trace-based tasks | Whether observable evidence supports each criterion; alternative valid solutions and ambiguous cases. Domain-specific judgment or inaccessible evidence must be explicitly handled rather than inferred. |

Different banks require different task-specific checks and explicit handling of empty or non-evaluable denominators. The public example assumes its fixed, trusted input fixture. This is not a claim that the numerical verifier implements every possible scoring method or provides legal, safety or regulatory certification.

## Reproduce the public work sample

From the repository root, using Python 3.10+ and the standard library:

```sh
cd numerical-validation
python3 -B audit_demo.py --check
python3 -B test_audit_demo.py -v
```

The first command compares a freshly computed report with the checked-in evidence; the second asserts the reference arithmetic, all eight response outcomes and the denominator accounting. The original task also has 166 valid variants accepted, 24 seeded invalid variants rejected and four boundary test methods. Those variants are not separate tasks. See the [full reproduction guide](../numerical-validation/README.md#reproduce-the-evidence) for the original checks, and the [repository-wide verification](../VERIFICATION.md) for the broader test suite.

## Evidence and confidentiality

The public verifier is deliberately inspectable synthetic evidence, provided under the repository's [evaluation and review license](../LICENSE). Engagement-specific materials, unpublished tools and implementation details, and client results are handled privately under agreed terms. Client deliverables and their permitted use are agreed in writing; publication is not assumed. No proprietary client data is included in this work sample.

For a separate methodological example of reference and rubric defects, see the [benchmark quality case study](https://github.com/Moorlaa/evaluation-tooling-showcase/blob/main/benchmark-quality-case-study.md).
