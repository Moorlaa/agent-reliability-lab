# Portfolio edition: 27 November 2026

This edition preserves decimal input quantities through exact comparisons and unit conversion. Its contract checks individual component values and the submitted total.

Coverage includes inclusive tolerance boundaries, values outside those boundaries, total consistency and bounded numeric inputs. The current verification accepts 166 valid variants and rejects 24 seeded invalid variants on Python 3.12.14 and 3.15.0.

[Current verification](../VERIFICATION.md) · [Contract](spec.md)

## 15 December 2026: grading audit demonstration

Added a separate synthetic audit of eight authored responses to the existing numerical task: a total-only comparator, the original strict grader, a deliberately corrupted reference and two denominator definitions. The original published grader, inputs, tests and result file remain unchanged. The new report is checked by `audit_demo.py --check` and three regression methods.
