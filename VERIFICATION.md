# Verification record

Verified locally on macOS on 27 November 2026. Results below describe the included synthetic exercises and the enumerated test inputs.

| Check | Python 3.12.14 | Python 3.15.0 |
| --- | --- | --- |
| Replay: original unittest methods | 14 / 14 methods passed | 14 / 14 methods passed |
| Replay: original fixture report | 48 / 48 policy results matched across 24 scenarios | 48 / 48 policy results matched across 24 scenarios |
| Additional replay invariant methods | 4 / 4 methods passed | 4 / 4 methods passed |
| Numerical validation | 166 valid variants accepted; 24 seeded defects rejected | 166 valid variants accepted; 24 seeded defects rejected |
| Numerical boundary methods | 4 / 4 methods passed | 4 / 4 methods passed |
| Audio delivery unittest methods | 30 / 30 methods passed | 30 / 30 methods passed |
| Durable retry process methods | 16 / 16 methods passed | 16 / 16 methods passed |

## Additional replay checks

The four new methods in [checks/test_replay_invariants.py](checks/test_replay_invariants.py) construct new inputs from the public contract without importing the shipped scenarios or expected outputs:

1. 620 replays combine every before/after commit fault schedule of length zero through four with four record identities and five patterns of repeated reads/submissions.
2. 248 replays append invalid actions after otherwise valid proposals and require rejection before any write.
3. 310 replays vary exact payload types and record binding under the same fault schedules.
4. A returned result mutation must not alter a subsequent replay or the caller's input.

The first three enumerations check 1,178 bounded replay inputs. The replay uses a serial in memory gateway, fixed approval and scripted faults. Numerical checks vary one synthetic task; their generator and grader share reference values. Audio checks compare delivery metadata with ordinary integer PCM WAV bytes.

The new checks were created during the 27 November 2026 review, after inspecting the specification and implementation. Historical records in each example identify their original release; the table above records this copy. At that release, the root `run_all_checks.py` command ran ten check groups: sample suites, the invariant matrix, both numerical candidate exit checks and the durable process suite. The GitHub workflow runs that command on Python 3.12 and 3.13.

## Durable process proof

The [new durable extension](durable-retry/) uses a SQLite transaction for the effect and its journal receipt. Five spawned processes each submitted the same action three times: one response committed and fourteen returned the existing receipt, with one durable effect and one journal row. Tests also ended child processes before commit and immediately after commit, then reopened the database and checked rollback or retry reconciliation.

This proof was created on 27 November 2026 with synthetic inputs. The durable effect is the database row. [Process contract](durable-retry/SPEC.md).

## Grading audit extension — 15 December 2026

The [numerical audit demonstration](numerical-validation/README.md) adds two root check groups: report reproduction and three regression methods. These verify eight authored responses to one synthetic task, the deliberately corrupted reference (four verdict reversals with the same aggregate pass count), and the parsed/all-attempt denominators. No model calls or external benchmark results. The historical table above is unchanged.

The updated repository-wide runner passed all 12 check groups locally on Python 3.15.0.
