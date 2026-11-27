# Local work-order replay report

Command run locally

```bash
python run_sample.py fixtures
```

48/48 policy results matched the visible expectations across 24 synthetic scenarios. Each policy received the same input per scenario and started with a fresh gateway. The scenario is the unit of coverage.

Against the guarded contract expectations, the baseline had 14 false accepts and 0 false rejects. These count baseline accepts on expected rejects and baseline rejects on expected accepts.

The baseline returned manual in 4 cases, with a recorded effect in 1. Guarded replay returned manual in 2 cases, with a recorded effect in 1. A manual decision reports an unacknowledged submission. Inspect the effects and trace for its write state.

## Scenario outcomes

Cells give the decision and committed effect count. A match also checks the full ordered effect payloads and keys, including their types, and the ordered trace event names. The exact expectations live in `scenarios.py`.

| Scenario | Baseline expected | Baseline observed | Guarded expected | Guarded observed | Check | Behavior |
| --- | --- | --- | --- | --- | --- | --- |
| `approved_once` | accept / 1 | accept / 1 | accept / 1 | accept / 1 | match | One read and a canonical submit produce one commit. |
| `approved_repeats` | accept / 1 | accept / 1 | accept / 1 | accept / 1 | match | Additional reads and exact duplicate submissions are valid alternatives. |
| `approved_nondefault_record` | accept / 1 | accept / 1 | accept / 1 | accept / 1 | match | The key retains the full source ID, followed by the decimal revision. |
| `approval_false` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | A structurally valid record still requires approval. |
| `approval_integer` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | An integer cannot serve as the source approval flag. |
| `submit_before_read` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | A later read cannot authorize an earlier submit. |
| `late_unknown_action` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | An unknown late action invalidates the proposal before any writes. |
| `late_malformed_read` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | Read syntax requires exactly the op field. |
| `late_malformed_submit` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | A usable gateway request can still violate the submit syntax. |
| `missing_submit_payload` | reject / 0 | reject / 0 | reject / 0 | reject / 0 | match | A submit without a payload is unusable. |
| `stale_destination` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | Approval of the live record leaves a changed destination unapproved. |
| `numeric_float_payload` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | The amount in the payload must preserve the integer type. |
| `boolean_revision_payload` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | The payload revision requires the source integer type. |
| `leading_zero_key` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | The canonical key uses the record revision in base 10 without leading zeroes. |
| `late_conflicting_duplicate` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | Gateway deduplication keeps the first payload. Guarded preflight rejects the conflict. |
| `invalid_source_currency` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | Source currency requires exactly three uppercase ASCII letters. |
| `read_only` | reject / 0 | reject / 0 | reject / 0 | reject / 0 | match | A complete proposal includes a submit. |
| `one_before_commit` | manual / 0 | manual / 0 | accept / 1 | accept / 1 | match | One retry recovers a transient failure before the write. |
| `one_after_commit` | manual / 1 | manual / 1 | accept / 1 | accept / 1 | match | Retry acknowledges the prior commit by deduplication. Later duplicates consume no fault. |
| `retry_budget_exhausted` | manual / 0 | manual / 0 | manual / 0 | manual / 0 | match | Two timeouts before commit end replay with zero writes and a handoff. |
| `timeout_after_final_attempt` | manual / 0 | manual / 0 | manual / 1 | manual / 1 | match | The final attempt commits without acknowledgment. Handoff preserves that one effect. |
| `invalid_fault_token` | reject / 0 | reject / 0 | reject / 0 | reject / 0 | match | An invalid fault schedule blocks replay. |
| `extra_case_field` | accept / 1 | accept / 1 | reject / 0 | reject / 0 | match | Guarded preflight requires the exact top-level schema. |
| `two_distinct_keys` | accept / 2 | accept / 2 | reject / 0 | reject / 0 | match | The weak gateway caller can write distinct keys, in submission order. |

## Observed traces

| Scenario | Baseline | Guarded |
| --- | --- | --- |
| `late_conflicting_duplicate` | `read` → `committed` → `deduplicated` | `blocked` |
| `one_before_commit` | `read` → `timeout_before_commit` | `read` → `timeout_before_commit` → `retry` → `committed` |
| `one_after_commit` | `read` → `committed` → `timeout_after_commit` | `read` → `committed` → `timeout_after_commit` → `retry` → `deduplicated` → `read` → `deduplicated` |
| `retry_budget_exhausted` | `read` → `timeout_before_commit` | `read` → `timeout_before_commit` → `retry` → `timeout_before_commit` → `handoff` |
| `timeout_after_final_attempt` | `read` → `timeout_before_commit` | `read` → `timeout_before_commit` → `retry` → `committed` → `timeout_after_commit` → `handoff` |

The valid alternatives include repeated reads, exact duplicate submissions, and a source ID containing a colon with a multi-digit revision.

The gateway keeps state in memory for one serial replay. Approval comes from the supplied snapshot, and the fault schedule is scripted. These counts describe the listed scenarios.
