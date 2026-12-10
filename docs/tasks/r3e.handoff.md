# Hand-off: r3e

## Problem

A check cannot keep a stored command result when only files its own run's bookkeeping wrote have changed, a result recorded at the base commit is not shared by the units of a thread, and a check's record does not say which commands ran, were reused or were killed. The documents now state the paths a call leaves out of the key, the key of a run at the base without the unit and the visit, the paths on the stored row, the state, count and digest of a check's commands on its record, and how the stop document and the run detail document show a reused command. The check-contract spec had 2 bytes of room, so the key of a run in the workspace and the record fields stand in a new spec, `command-run-reuse.spec.md`, and CHK-B13 keeps the rule for when a run is returned and stored.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B1, CRR-B2, CRR-B3, CRR-AC1, CRR-AC2) and `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B10 gains the argument `leave_out`; CHK-B13 returns an earlier run "with the same key" of CRR-B1 and its tree scenarios moved to CRR-B2); the paths are stated in `plugins/tempergraph/docs/adr/a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md`
- G2: `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B20, CHK-AC9: the key of a run at the base holds the base commit and no unit or visit) and the decision record `plugins/tempergraph/docs/adr/a-result-at-the-base-commit-is-shared-by-the-units-of-a-thread.adr.md`
- G3: `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B4, CRR-B5, CRR-B6, CRR-B7, CRR-AC3, CRR-AC4)
- G4: `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B28, STD-AC20) and `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B25, RDD-AC15)
- G5: `plugins/tempergraph/docs/adr/a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md`, a new record beside the accepted `a-stored-command-run-is-keyed-on-the-trees-content.adr.md`, each with a pointer line that says in plain words that the new record widens the older one

## Uncertainties closed

- U1: Owner: a. A new record beside the accepted one, a pointer line in each, the body of the older record unchanged; both pointer lines say that with no path named the older record's key and rule hold unchanged and that with paths named by a check the key is computed over the tree without them, and CRR-B1 names both records where it states the key.
- U2: Assumed: a left-out path names a file or a folder of the workspace, relative to the workspace and not to the command's folder, taken literally and matched by whole path components, with no pattern; a path that names no file leaves out nothing (read: `_tree_files` lists only files that exist, `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 552-563; the one precedent, `tree_hash`, matches workspace-relative paths exactly, `plugins/tempergraph/engine/src/tempergraph/run/scriptcache.py` lines 62-78), and the named paths are part of the key so that a call naming other paths or none is not answered from the run (CRR-B1, CRR-B3). If wrong: a pattern or an exact-file-only rule is chosen and CRR-B3 and its three scenarios are rewritten, and the key tests change with it.
- U3: Answered: the stored row is one row for each command that ran (`_store`, `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 667-684) and holds the left-out paths as `left_out` on its run, written only when a call named paths so that every other row is as it was (CRR-B4; precedent: `turn_spent` in `CommandRun.to_json`, `plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 122-132); a row needs no state of its own, because `outcome` says finished or killed (KIL-B2) and a reused call writes no row (KIL-B22); the count and the digest describe a check's list of commands, so they stand on the `check` record with the per-command states (CRR-B6, CRR-B7; the two writers are `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1246-1253 and 1741-1748); the digest is a digest of the commands' argument lists, folders, Python paths and places in the order asked, and its algorithm stays with the plan; no version field exists on a row and its readers use `.get` (`_stored` and `store_rows`, `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 566-611), so rows with an added key stay readable.
- U4: Answered: neither display reads a check's commands today. `observe/detail.py` copies result, environmental, duration, output path and evidence from the `check` record (`plugins/tempergraph/engine/src/tempergraph/observe/detail.py` lines 305-310), and the stop document builds `attempt.check` from result, environmental, failed ids, evidence and the logs command (`plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` lines 197-210 and 260-265) and prints them in `to_text` (same file, lines 563-574). The `check` record holds no per-command list (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1246-1253 and 1741-1748); `reused` exists only on `CommandRun` (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` line 102), in the checkpoint. Both displays therefore read the new `commands` of the `check` record (STD-B28, RDD-B25).
- U6: Answered: "another thread where today's rules return none" is measured as a run stored by another thread of the same workflow, because a thread reads one store file of its own (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` line 2033; `_stored`, `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 566-591), a scenario of CHK-B13; "failed or did not finish" is a run with `finished: false` or an exit code in `no_reuse_exit_codes`, which CHK-B13 stores for no reuse, and a killed run is KIL-B3's; the reader of criterion 4 is a reader of the run log, and what it reads is the `state` of each entry of `commands` on the `check` record (CRR-B6), never the evidence text.

## Changed documents

- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`: new; 7 behaviours (CRR-B1 to CRR-B7), 4 criteria
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: edited; CHK-B10 (the argument `leave_out` in the signature; its sentence was already over 500 characters and only the signature changed), CHK-B13 (the key and its two tree scenarios moved to CRR-B1 and CRR-B2, a scenario for another thread added), CHK-B5 (its "tree" now names the definition in CRR-B2, so that a changed left-out file does not make it false), CHK-B20, CHK-AC9, one row under `Depends on` and one under `Does not own`
- `plugins/tempergraph/docs/specs/stop-document.spec.md`: edited; STD-B28, STD-AC20, one row under `Depends on`
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md`: edited; RDD-B25, RDD-AC15, one row under `Depends on`
- `plugins/tempergraph/docs/specs/README.md`: one line for the new spec (the overview names this index, and `tests/test_spec_form.py` requires every spec in it once)
- `plugins/tempergraph/docs/adr/a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md`: new
- `plugins/tempergraph/docs/adr/a-result-at-the-base-commit-is-shared-by-the-units-of-a-thread.adr.md`: new
- `plugins/tempergraph/docs/adr/a-stored-command-run-is-keyed-on-the-trees-content.adr.md`: one pointer line under the title, nothing else
- `plugins/tempergraph/docs/adr/a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes.adr.md`: one pointer line under the title, nothing else

## Decisions

- G5: answered a (a new record beside the accepted one, a pointer line in each; the body of the older record is not edited)
- U1: answered a (the answer to G5 closes it)
- The record on the key of a run at the base is written beside the accepted base-run record in the same way; the owner was not asked about that pair (see Open questions).
- The reuse rules are split by capability because the check-contract spec was at 30,718 of 30,720 bytes: CHK-B13 keeps the return and store rule, CHK-B20 stays with its criterion, and the key of a run in the workspace, the left-out paths and the record fields are CRR-B1 to CRR-B7. The check-contract spec is now 30,440 to 30,444 bytes by a byte count of the file, under its 30,720-byte budget, and the new spec is between 10,000 and 11,000 bytes.
- A call that names `leave_out` and a call that does not are different calls for reuse: the named paths are part of the key (CRR-B1).
- The stop document shows a check's commands as counts by state, not as a list (STD-B28), so that the size bound of the stop document (STD-B21 names its lists, `LISTS` in `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py`, lines 463-465) gains no list; the run detail document carries each command's entry with its state (RDD-B25).
- The preview's leads are left as they are: the `Depends on` row of `executor-interface.spec.md` that no behaviour links and the 1,743-character sentence of CHK-B10 were there before and only the signature of CHK-B10 changed, and the leads on pairs of older decision records name pairs that were there before; none of them holds either new record, whose pointer lines name each other's partner.

## Inferred behaviours

- CRR-B1 (the named paths are part of the key): from criterion 2 and the case in option B of `plugins/tempergraph/docs/adr/a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md`: without the paths in the key, a run stored by a call that left out a file that is now absent would answer a call that leaves out nothing
- CRR-B3 (a file or a folder, whole components, literal, relative to the workspace): read in `plugins/tempergraph/engine/src/tempergraph/run/scriptcache.py` (lines 62-78, exact match) and `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 552-563, existing files only); the folder reading is assumed (U2)
- CRR-B4 (`left_out` only when a call named paths): read in `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 122-132, `turn_spent` is written only when set)
- CRR-B5 (the states `run`, `reused`, `killed`, `not_started` and their order of precedence): read in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 839-852, `command_counts`) and `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (line 101, `not_started`); LTG-B7 names the first three words
- CRR-B6 and CRR-B7 (written only for a check that asked for at least one command): read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1252-1253 and 1747-1748, `longer_limits` and `not_decided` are written only when they hold something)
- CHK-B13 third scenario (a run stored by another thread is not returned): read in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 566-591) and `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (line 2033); criterion 2 asks for it
- STD-B28 (counts by state, no list, and no key for a record that lists none): `plugins/tempergraph/engine/tests/test_stop_document.py` (lines 415-417) pins `attempt.check` as an exact dictionary, and STD-B21 names the lists that the size bound trims
- RDD-B25 (the three fields copied as the record holds them, absent otherwise): neighbouring RDD-B9 and `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 305-310)

## Open questions

- How is the record on the key of a run at the base related to the accepted record `a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes`? Options: a) a new record beside it with a pointer line in each, as the owner chose for the stored-run record; b) a new record that replaces it whole, restating its checkout, refusal and clean-up rules, with every spec that names it changed; c) no new record, the spec states the thread scope and the accepted record keeps "for the rest of the visit" as history. It does not block planning: the behaviours are the same under each. Until answered: a

## Left to the plan

- U5: base rows stored by an earlier version have keys that hold the unit and the visit, so the new key never finds them: one extra run for a thread in flight at an upgrade, never a wrong answer; the plan states it and adds no migration
- U7: a result stored while a left-out path differed is returned whatever that path holds when it differs again (CRR-B3 scenarios); the plan writes the test and the must-fail fixtures of criterion 2 (a run with `finished: false` and another thread under CHK-AC1, a killed run under KIL-B3, a file outside the named paths under CRR-AC2)
- A malformed path in `leave_out` (empty, absolute, holding `..`, or reaching outside the workspace by a link): the spec says paths are relative to the workspace and states nothing else; the plan chooses between leaving nothing out and a refusal like the one for a Python path outside the workspace (CRE-B4)
- A call at the base, or with `reuse=False`, that names `leave_out`: the key of a run at the base holds no file of the workspace (CHK-B20) and a call that asks for no reuse makes no key (KIL-B22), so the paths decide nothing; whether the run records them is not stated, and recording none is the reading that fits "paths left out of the question"
- A long `leave_out` list: neither the call, the row nor an entry has a bound, as `longer_limits` has none
- `commands` has one entry for each command with no bound; a check that asks for very many commands gives a long record line
- Existing assertions that compare a whole `check` record, a whole run document or the exact `attempt.check` dictionary stay valid when the new keys are absent for a call and a record that hold nothing for them; the plan lists any that do change, and the assertion at lines 138-140 of `plugins/tempergraph/engine/tests/test_check_at_base.py` is the one that changes for criterion 3
- The run detail document keeps schema version 1 when it gains keys; the plan confirms that no reader of the version needs it to move
- The change note of 0.12.0 and the user-facing guides that print the stop document's text form (`plugins/tempergraph/docs/guides/running-workflows.guide.md`) are not touched by discovery
- Criterion 5, first half: a reused result takes no turn of the machine and no seconds of the check's limit; this is the existing behaviour (TRN-B1 starts a long command only in the machine's turn and a reuse hit starts none; `_keep_move` in `plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 189-194, gives a hit's moved seconds back), and no behaviour is written for it; the plan adds a test for a base result that another unit's check reuses
- A command run alone by `retry` writes its row with the key of a call that names no path (`run_alone`, `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 748-770); the check still takes that run through KIL-B10, whatever paths its call names

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 94-132): `CommandRun` and its `to_json`; the left-out paths and the state come from the run documents, and a key absent when empty keeps every existing row as it is
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 38-120 and 123-156): the worker carries `reuse_store`, `no_reuse_exit_codes` and the runs as documents, so a new argument of `run` and a new key of a run document pass through it unchanged
- `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` (lines 104-115): the preview stores its runs with the same key and counts its commands by `command_counts`
- `plugins/tempergraph/engine/src/tempergraph/run/scriptcache.py` (lines 62-78): a separate exact-path `exclude` for another cache; no shared function, not connected
- `plugins/tempergraph/engine/src/tempergraph/run/recorded.py` (line 16): reads the same `command_runs.jsonl` for durations; an added key on a run is ignored by it
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 305-310): the fold of the `check` record into `status --detail`, which the task does not name; the stop document folds the log with it
- `plugins/tempergraph/docs/specs/killed-commands.spec.md` (lines 10, 22, 201 and 210): the rows and the links of KIL-B23 and KIL-AC2 name the check-contract spec for CHK-B13 and CHK-B20; both ids are still defined there and KIL-B22 and KIL-B23 are not changed
- `plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md` (lines 10 and 142) and `plugins/temperspec-tgraph/docs/specs/code.spec.md` (line 40): a package states "at most once in a visit" for a command at the base; that stays true when the result is shared by the thread
- `plugins/temperspec-tgraph/docs/adr/a-failing-command-the-change-did-not-cause-is-environmental.adr.md` (line 11): a package record that names the accepted base-run record and the reuse "for the visit"; not edited

## Reading list

- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B1 to CRR-B7, CRR-AC1 to CRR-AC4): the behaviours the plan builds for the key, the left-out paths, the row and the check record
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B10, CHK-B13, CHK-B20, CHK-AC1, CHK-AC9): the new argument, the return and store rule and the key of a run at the base
- `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B14, STD-B23, STD-B28, STD-AC20): how the stop document shows a check and its commands
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B9, RDD-B25, RDD-AC15): how `status --detail` shows a check and its commands
- `plugins/tempergraph/docs/adr/a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md` (Decision, Assumptions): the reason for the left-out paths and what was taken as true
- `plugins/tempergraph/docs/adr/a-result-at-the-base-commit-is-shared-by-the-units-of-a-thread.adr.md` (Decision, Risks): the reason for the key of a run at the base and the risk of a stale result
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 206-357, 477-484, 516-611, 667-711, 721-770, 839-852, 964-969): the call, the keys, the store, the row, the run alone and the counts the plan changes
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 94-132): the run document that gains `left_out`
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1233-1253, 1725-1748, 2032-2033): the two writers of the `check` record and the store path
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 305-310): where `status --detail` reads the `check` record
- `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` (lines 182-265, 463-470, 563-574): where the stop document builds and prints `attempt.check`, and the list names of its size bound
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 38-120): how the context and the runs cross the worker
- `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` (lines 104-115): the preview's use of the store and of the counts
- `plugins/tempergraph/engine/tests/test_check_at_base.py` (lines 125-157): the assertion at lines 138-140 that pins one start for each visit changes for criterion 3
- `plugins/tempergraph/engine/tests/test_reuse_key_content.py` (lines 54-130): the key tests that must pass unchanged for a call that names no path
- `plugins/tempergraph/engine/tests/test_stop_document.py` (lines 408-420): the exact `attempt.check` dictionary of a record that lists no command
- `plugins/tempergraph/engine/tests/test_command_turn_text.py` (lines 50-56): reads the CHK-B13 scenario line with `exited 4`, which stays in the check-contract spec
- `plugins/tempergraph/engine/tests/test_spec_form.py` (lines 15-110): the form and index tests of every spec and the 30,720-byte test of the check-contract spec
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` (the entries list): the one change note the task asks for
