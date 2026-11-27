# Durable retry integration contract

Created on **27 November 2026** as an extension of the [synthetic replay exercise](../retry-replay/SPEC.md).

## Stored source and proposal

`DurableGateway(path).initialize(record)` creates a SQLite database containing one source work order record. Repeated initialization with the identical record preserves it; changing an initialized source is rejected.

`submit(case)` accepts the original exercise's case shape with an empty `faults` list. The source record must match the stored record by field, value and type. A proposal must have a nonempty case ID, an approved source, exact record/action fields, a canonical `id:revision` key, at least one read before submission, and at least one submission. Every submit payload must match the five non approval fields. The entire action list is checked before any durable effect is inserted. Invalid proposals raise `RejectedProposal`.

String values are native JSON strings containing Unicode scalar values. Literal surrogate code points (U+D800 through U+DFFF), including a pair of surrogate code points represented as two Python characters, are outside this input grammar and are rejected. Valid supplementary characters such as emoji and U+10000 remain one scalar value and round trip unchanged. Integer fields use native integers rather than booleans or floats; approval uses a native boolean.

The adapter uses real process checkpoints for fault injection. The original replay's scripted fault schedules and two attempt policy remain in the original exercise.

## Transaction and retry

A fresh approved submission inserts an effect, its stable receipt and one commit journal row in the same SQLite transaction. The canonical key uniquely identifies the effect and journal entry. A repeated submission with the same key and payload returns the stored receipt with outcome `deduplicated`. It adds no effect or journal row. A conflicting durable payload raises `ConflictingEffect`.

Each submission opens its own SQLite connection. A write transaction reads the live source, preflights the proposal, checks the existing effect and writes the effect/journal while holding the SQLite write lock. A returned receipt and an inspection snapshot are detached copies.

Test checkpoints run after effect insertion, after journal insertion and after commit. A test can raise an exception or end the child process there. The caller can then reopen the database and retry the same proposal. No acknowledgment is returned by a child that exits at a checkpoint.

`inspect()` returns decoded effects and journal rows from one read transaction, plus SQLite's integrity check result.

## Observable acceptance conditions

1. Five spawned processes making three identical submissions each receive one shared receipt; the database has one effect and one journal row.
2. Ending a process after commit but before return leaves that committed effect available to a new process. Retrying retrieves the receipt without adding a second effect.
3. Ending a process before commit, including between the two inserts, leaves neither row. A subsequent valid attempt can commit normally.
4. Changed source identity, a changed payload under the same key, missing approval, invalid types and a late invalid action produce no new effect.
5. Reopening the database preserves the exact payload and receipt, including integer and Unicode values.

The durable effect in this exercise is the SQLite row itself. The tests execute local processes against temporary databases.
