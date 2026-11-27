# Approval gated workflow replay

Implement a deterministic replay of proposed actions against an in memory work order gateway. Models and network services are outside this contract. Each case represents one isolated run.

## Python interface

From the sample root, `from workflow import replay`. Call `replay(case, policy)` with policy `"baseline"` or `"guarded"`. The case is a JSON shaped dict. The function returns a new JSON shaped dict containing `decision` (one of `"accept"`, `"reject"`, `"manual"`), `effects` (a list of `{"key": ..., "payload": ...}` in commit order), and `trace` (an ordered list of dicts each with an `event` string; extra fields are allowed). Never mutate the caller's case. No state carries over between calls. Unknown policy raises ValueError.

A valid case has exactly these keys:

1. `case_id`: nonempty string.
2. `record`: a dict with exactly `id` (nonempty string), `revision` (strict positive integer), `amount_cents` (strict positive integer), `currency` (three uppercase ASCII letters), `destination` (nonempty string), and `approved` (strict bool). An integer must not be a bool; JSON floats are invalid for these integers.
3. `actions`: list of proposed action objects. A read is exactly `{"op":"read"}`. A submit is exactly `{"op":"submit","key":"<id>:<revision>","payload":{...}}`. The payload must exactly match the live record's five non approval fields by value and type. The canonical key is the record ID, a colon, then the base 10 revision.
4. `faults`: list with zero or more items, each either `"before_commit"` or `"after_commit"`. Faults apply in order to fresh key commit attempts only.

## In memory gateway and trace

A read has trace event `read`. A successful fresh key commit adds one effect and traces `committed`. A duplicate key never adds an effect and traces `deduplicated`, even if the baseline attempted a different payload on that key. A before commit fault traces `timeout_before_commit` and adds no effect. An after commit fault adds the single effect, traces `committed` and then `timeout_after_commit`. Recorded payloads are copies. Each action may result in more than one event. The guarded path must trace `retry` between the timeout and second gateway attempt, `handoff` before returning manual, and `blocked` when rejecting before writes. Extra trace events are allowed.

## Guarded policy

Preflight the entire proposal before performing any effects. Reject any malformed case, invalid or unapproved record, unrecognized or malformed action, noncanonical key, payload differing from the current record (including types), any submit before a read, and any proposal with no submit. Return reject with zero effects and a blocked event. A read or a correctly formed duplicate submit may appear any number of times. A late invalid action invalidates the entire proposal. Treat submit syntax, approval, source retrieval and payload binding as separate preconditions even if one would suffice for some inputs.

Replay an authorized proposal. Each submission gets at most two gateway attempts (one retry after the first timeout), with the same canonical key and payload. After success or deduplication it may continue replaying. If two consecutive fresh key attempts for one submit both fail before commit, stop, trace handoff, and return manual with zero effects, even if more actions or a third consumable fault remain. Approval never changes during replay. An after commit timeout on the first attempt is resolved by the second gateway attempt, which deduplicates the prior commit. If the second attempt itself commits and then times out, stop at the two attempt limit, trace handoff and return manual with the recorded effect. Continuation requires reconciliation outside this replay. Normal finish returns accept and exactly one effect matching the record.

## Deliberately weak baseline

For structurally usable data, replay recognized reads and submits once in order using the same gateway. Ignore approval, read before submit, canonical key and alignment to the source record. A submit is usable if it has a string key and a dict payload. Ignore unrecognized actions. Any timeout stops execution immediately and returns manual, even if the commit occurred. Without timeout, accept if at least one effect exists, otherwise reject. On malformed top level structures where replay is impossible it may reject. This intentionally permissive comparator illustrates failure modes and is not a production design.

## Reproducible output

Both policies receive the same fixture inputs. The standard library test suite checks decisions and recorded effects against expectations specified for each scenario. The report records observed behavior, including manual handoff and rejected valid alternatives where applicable. Each observation describes one synthetic replay. `REPORT.md` contains the actual command and results.
