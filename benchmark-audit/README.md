# Independent benchmark and grader audits

**The score stayed at 2 out of 6. Four verdicts changed.** I ran the same grader on the same answers, then swapped two values in the answer key. The headline number gave me no reason to look twice.

I review the evidence behind benchmark scores for teams deciding whether to rely on an evaluation, change a grader or revisit a release.

[**See the comparison**](../docs/Grading-Audit.pdf) · [What you receive](#what-you-receive) · [Discuss a review](mailto:mattesell372@gmail.com)

## What the public evidence shows

I wrote eight responses to [one numerical task](../numerical-validation/README.md). Six could be scored. The other two failed to parse.

| Question | What happened |
| --- | --- |
| Can a wrong answer add up to the right total? | Two device values were swapped. A total-only check accepted the answer. Checking each device caught both errors. |
| Would the overall score reveal a bad answer key? | Two correct answers lost credit and two wrong ones gained it. Both runs reported 2 passes out of 6 scored responses. |
| Which attempts count? | The pass rate was 33.3% among the six parsed answers and 25% across all eight attempts. The grader parsed 75% of the responses. |

[Compare all eight responses](../numerical-validation/audit_demo_results.json) · [Inspect the inputs](../numerical-validation/inputs.json) · [Read the task](../numerical-validation/spec.md)

## What you receive

- **A findings report** ranks the issues by their effect on the decision your team needs to make.
- **An item review** connects each disputed answer to its source, grading rule and recommended correction.
- **A replay record** shows which archived responses changed verdict and how much the score moved.
- **Regression tests** let your team check the next grader version against the same cases.

## How an engagement works

We agree on the tasks, reference material, evaluator version and acceptance criteria. I check the reference answers independently, investigate the disputed decisions and report where the evidence leaves room for more than one interpretation.

With the original evaluator and responses, I can replay the grading and measure the historical impact. If only the specification is available, I can test the rules against new examples and identify which historical questions remain open.

## Where the approach can be applied

| Evaluation format | Questions I would check |
| --- | --- |
| Structured or numerical outputs | Can the right total hide a wrong component? Do valid units and equivalent formats receive credit? |
| Labels and extraction rules | Did an answer fail on its meaning or on how the grader read it? |
| Rubrics and agent traces | Does the evidence support each criterion? Could a different valid method earn full credit? |

For a worked example, see [how a voided shipment made a correct report fail](https://github.com/Moorlaa/evaluation-tooling-showcase/blob/main/benchmark-quality-case-study.md).

## Reproduce the public work sample

Run these commands from the repository root with Python 3.10 or later.

```sh
cd numerical-validation
python3 -B audit_demo.py --check
python3 -B test_audit_demo.py -v
```

The first command compares a fresh report with the saved one. The second checks the arithmetic, each verdict and the way the pass rates were calculated.

[Reproduction guide](../numerical-validation/README.md#reproduce-the-evidence) · [Verification record](../VERIFICATION.md) · [Review license](../LICENSE)

## Evidence and confidentiality

Client materials and results stay private. We agree on the scope, permitted use of the deliverables and any follow-up work before starting.

[Discuss an audit](mailto:mattesell372@gmail.com) · [LinkedIn](https://www.linkedin.com/in/matteo-orlandin-12414329a/) · [Plan an agent pilot](../action-checks/PILOT.md)
