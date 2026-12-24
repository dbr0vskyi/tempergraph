# A result at the base commit is shared by the units of a thread

Widens [`a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes`](a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes.adr.md): with the same unit and visit, that record's reuse of the result holds unchanged; for another unit or visit of the thread at the same base commit, the result is returned too.

Stands beside [`a-command-that-reads-a-commit-is-keyed-on-that-commit`](a-command-that-reads-a-commit-is-keyed-on-that-commit.adr.md): a result at the base is still shared as this record decides, under a key that also holds the commits the command reads there.

## Context

[The accepted record](a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes.adr.md) lets a check run a command at the run's base commit and reuses the result for the rest of the visit. Criterion 3 of `batch-queue/tasks/r3e-a-stored-command-result-survives-changes-a-check-names.md` asks that a result recorded at the base by one unit's check be returned to another unit's check of the same thread that asks for the same command at the same base commit. This record states that decision. It widens the accepted record and does not replace it: the checkout, the refusals and the clean-up it decides stand, and its reuse holds for the unit and visit that made the run; the result is returned to the other units and visits of the thread as well.

The need was measured on one of four finished threads of one workflow (same task, section Measured): a later gate ran a suite of 2,150 s at the base commit again, after an earlier gate of the thread had run it there, because the key of a run at the base holds the unit. The rules are in CHK-B20 of [`check-contract-and-command-runs.spec.md`](../specs/check-contract-and-command-runs.spec.md).

## Current state

- The key of a run at the base is made by `base_reuse_key` in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 516-524) from argv, the command's folder, the resolved program, the base commit, the unit, the visit and `python_path` when given.
- A run at the base looks up its key only when `reuse` is asked, and a hit makes no checkout (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 311-317).
- A run killed at the base leaves a row whose `outcome` is `killed` and that `_stored` never returns (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 350-354 and 582-583; KIL-B3 in `plugins/tempergraph/docs/specs/killed-commands.spec.md`).
- The thread's store is one file for all its units (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, line 2033), and a row holds the unit that wrote it beside the key (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, line 676).
- The test that pins one start for each visit at the base is `test_a_run_at_the_base_is_reused_in_the_visit` in `plugins/tempergraph/engine/tests/test_check_at_base.py` (lines 125-142).
- The accepted record's Decision reuses the result "for the rest of the visit" and its Consequences count "one per command per visit" (`plugins/tempergraph/docs/adr/a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes.adr.md`).

## Forces

- C1 (constraint): The key of a run at the base holds nothing of the workspace, so a result is valid for any unit that asks for the same command, program, Python path and base commit. Source: CHK-B18 and CHK-B20 in `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`
- C2 (constraint): A run killed at its limit, or one that did not finish, is never returned as reused. Source: KIL-B3 in `plugins/tempergraph/docs/specs/killed-commands.spec.md`, and CHK-B13
- C3 (constraint): Only the thread's own store is read; no result crosses threads or machines. Source: `batch-queue/tasks/r3e-a-stored-command-result-survives-changes-a-check-names.md`, section Out of scope
- C4 (constraint): The engine names no workflow. Source: `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md` (EWB)
- F1: A command run at the base once for each unit costs its seconds again and the turn of the other threads.
- F2: A result stored before a person repaired the environment is returned for more than the visit.
- F3: The key is easy to state: the command, the program, the Python path and the base commit.

## Options considered

### A. Drop the unit and the visit from the key of a run at the base (chosen)

How it works: the key is a digest of argv, the command's folder, the resolved program, the base commit and `python_path` when given; a row keeps the unit it was written by, as a record and not as part of the key.
For: the key holds nothing of the workspace or the asker (C1), a killed row is still skipped (C2), the thread's store is the one read (C3), no workflow is named (C4), a later unit starts no process (F1), the key is four things (F3). Against: a failure stored before a repair of the environment is returned for the rest of the thread (F2).

### B. Keep the unit and drop the visit

How it works: a result is shared by the visits of one unit and by no other unit.
For: a repair made while one unit is paused is not hidden from another unit's first run (F2). Against: another unit's check still starts the command (F1), which is the repeat that was measured.

### C. Keep the key and let the workflow's check carry the result to later units in a fact

How it works: the first check records the result as a fact, and later checks read `ctx.facts` and ask for no run at the base.
For: nothing changes in the engine's key (C1). Against: a fact holds a short scrubbed value, and the engine's reuse cannot see what the workflow carries, so the rule becomes each workflow's own bookkeeping (F3), as the accepted record's option B says of the visit rule.

### D. Keep the reuse for the visit

How it works: nothing changes.
For: the bound on a stale result stays a visit (F2). Against: each unit that asks starts the command at the base again (F1).

## Decision

We will return a result recorded at the base commit to any unit's check of the same thread that asks for the same command, program and Python path at the same base commit. The key of a run at the base is a digest of argv, the command's folder, the resolved program, the base commit and `python_path` when given, and holds no unit and no visit. A run killed at its limit, or one that did not finish, is still never returned. A call that asks for no reuse still starts the command.

## Decision rationale

- C1 is met: the key holds nothing of the workspace and nothing of the asker.
- C2 is met: a killed row, and a row of a run that did not finish, is skipped as before.
- C3 is met: the store read is the thread's own file.
- C4 is met: the rule names no workflow, and the proofs use an engine fixture.
- F1 is met: a unit that asks after another unit starts no process and makes no checkout.
- F2 is given up in part: a failure stored before a repair is returned for the rest of the thread. It is limited by the key holding the resolved program and the Python path, and by a check that asks for the command with no reuse.
- F3 is met: the key is the command, its folder, the program, the Python path and the base commit.

## Consequences

- A command asked for at the same base commit by a later unit, or in a later visit, starts no process and makes no checkout, and its run reads `reused: true`.
- Rows of runs at the base stored with a key that held the unit and the visit are not found: one extra run for a run in flight at an upgrade, never a wrong answer.
- The assertion that a new visit starts the command at the base changes, and no other assertion does.
- The reuse of CHK-B13 in the workspace is untouched.

## Risks

- A base result stored before an environment repair is returned for the rest of the thread. Limited by: the key holds the resolved program and the Python path, a run killed or not finished is never stored for reuse, and a check asks for a command it wants measured afresh with no reuse. Noticed by: `reused: true` on a run with `at_base` true, and the state `reused` on a base entry of a `check` record.
- A command's result at the base depends on the unit that asks. Limited by: a check asks for such a command with no reuse. Noticed by: two units that get different results for one command at one base commit.

## Assumptions

- A1: the key keeps argv, the resolved program, the Python path and the base commit and drops the unit and the visit, and a killed or unfinished run is still never reused. Check: the fixtures that prove one start for two units and a start after a kill. If wrong: the scenarios of CHK-B20 are written differently.
- A2: the relation to the accepted record is the one the owner chose for the record on the stored-run key, a new record with a pointer line in each; the owner was not asked about this pair. Check: the owner reads the open question of the hand-off. If wrong: this record is rewritten to replace the accepted record whole and the specs that name them change.
- A3: nothing in a command's result at the base commit depends on the unit that asks. Check: the commands the first workflows ask for at the base. If wrong: those checks ask for them with no reuse.

## Revisit when

A unit's check is returned a base result that was stored before the environment was repaired, found in a `check` record whose base entry is `reused`.
Issue #189 is closed
