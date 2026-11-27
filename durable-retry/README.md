# Durable retry across processes

A small SQLite integration proof for an approved action whose commit can outlive its acknowledgment. The experiment measures local operating-system process exits and SQLite transaction state; the durable effect is the database row.

This extends the [in-memory replay](../retry-replay/) with a real transaction boundary. The gateway validates the complete proposal against a stored source record, then stores the effect and its receipt together with a commit-journal row. Separate processes can retry the same approved request and recover the same receipt.

## Run

From this directory:

```sh
python3 -B -m unittest -v
```

Standard library only. Tests create their databases and child processes inside temporary directories.

## What the tests exercise

| Experiment | Property checked |
| --- | --- |
| Five spawned processes, three submissions each | One durable effect and journal entry; all fifteen responses carry the same receipt |
| Child exits immediately after commit | A reopened gateway retrieves the existing receipt on retry |
| Child exits before commit, including between inserts | Effect and journal remain atomic and a later attempt can complete |
| Changed record or payload under the existing key | The request is rejected without an additional effect |
| A malformed action appears after a valid submission | Full-proposal validation prevents the earlier write |
| Database reopen and returned-object mutation | Exact stored values survive reopening and response copies remain isolated |
| Unicode scalar input grammar | Supplementary characters retain their values through keys, source storage and receipts |

On **27 November 2026**, all **16 test methods passed on Python 3.12.14 and 3.15.0**. The process experiment returned one committed response and fourteen deduplicated responses, with one durable effect and one journal entry. Each child-exit experiment reached its selected transaction boundary before the store was reopened and inspected.

[Contract](SPEC.md) · [Gateway](gateway.py) · [Process tests](test_gateway.py)

Created for Matteo Orlandin's portfolio on **27 November 2026**, with synthetic data and AI assistance. This is new verification work; it is separate from paid client evaluation and earlier project history. The repository's [local-evaluation permission](../LICENSE) applies.
