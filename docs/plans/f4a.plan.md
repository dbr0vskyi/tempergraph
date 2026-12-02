---
task: f4a
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/loop-filing-state.spec.md, plugins/tempergraph/docs/specs/cause-prebinding.spec.md, plugins/tempergraph/docs/specs/loop-issue-cap.spec.md, plugins/tempergraph/docs/specs/loop-issues.spec.md]
---

# Plan: a dry run keeps a draft of each write a filing would send

## 0. Hand-off

- Triage note: `docs/tasks/f4a.triage.md`; hand-off: `docs/tasks/f4a.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B2, LFS-B8 to LFS-B13, LFS-AC8 to LFS-AC13), `plugins/tempergraph/docs/specs/cause-prebinding.spec.md` (PBD-B4, PBD-B9, PBD-AC8), `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md` (ICAP-B11, ICAP-AC11), `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B10, through the hand-off's list). The three edited specs are already written by discovery; no row edits a spec.
- Extra files opened beyond the hand-off's list, each for what the list did not answer: `engine/tests/test_cause_bindings_run.py` (`run_one`, `rows_of`: the helpers a child-level dry-run test reuses), `engine/tests/test_loop_issue_context.py` (the canary fixture of ISS-AC10), `engine/tests/test_loop_child.py` (the existing dry-run test through `child.drain`), `engine/tests/test_hold_filing_guide.py` (what the guide test pins), `tempergraph.commands.json` and `tempergraph.regenerations.json` (the commands and the bookkeeping list).
- Why this design: a draft equals what a filing sends only if it comes from the same builders, so `_dry_group` in `engine/src/tempergraph/improve/filing.py` calls `title`, `body`, `comment_body`, `_labels` and `prebinding.opening_sentence` with the inputs `_file` gives them (`related` from `found.numbers`, the regression link from the newest closed loop issue closed as completed, no source because a dry run reads no binding). The records stay ids, enums and numbers (LFS-B11); the text goes to a file the record names, written with `docs.write_json` (0600, atomic).
- Names settled here (LFS-B10 leaves them to the plan): `filing.py` gains a small keeper (`Drafts`, holding the run folder and a stem) that `filing.file` takes as the optional argument `drafts` and passes to `_file` and `_dry_group`. The draft's file is `<run folder>/loop/drafts/<stem>-<k>.json`, with `<stem>` the ticket id (`exit` when it has none) and `<k>` the first number from 1 whose file does not exist, so no exit overwrites another (LFS-B13). The record's `draft` is that path relative to the run folder, written with `/`. Each folder from the run folder down to `drafts` is made with mode 0o700, one `mkdir` for each (`docs.write_json` makes only the last folder with that mode, `docs.py` 25-26). With `drafts` not given, as in the dry-run tests of `filing.file`, no draft and no folder is made and no record holds `draft`.
- U6 (byte budgets): settled by the existing `engine/tests/test_spec_budget.py`, which the verification runs (R6).
- U7 (failures): a `would_file` with a note (`search_failed`, `prebind_search_failed`, `count_unreadable`) and a create the cap keeps have a draft, as LFS-B9 says; a muted cause has none. A write that fails (an `OSError`) leaves the record with no `draft`, writes nothing else, and does not stop the next group or the summary: the loop is best effort (SIL-B1); R3 covers it.
- Hand-off lines settled without a row: the dry run's own decisions (no bound target, no comment bound, no redelivery) stay as they are, so no test of them moves (`engine/tests/test_cause_bindings_run.py` 194-201 stays); the equality scope is one machine (criterion 2's one fixture); a `would_comment` keeps the `loop_result` kind and stays outside `FILED_OPS` (`improve/loop_summary.py` 24), so `improve/loop_summary.py` and the cap tally need no change (R5); the code comment of `loop_dry_run` in `engine/src/tempergraph/settings.py` (221) stays true for a new issue and has no row; `store prune` and LOS-B8 are not touched (the draft's place is stated in LFS-B12); records written before this change hold no `draft` and stay as they are. The workflow package test `plugins/temperspec-tgraph/tests/test_loop_filing_hold.py` reads `would_file` records of causes that match no open issue, so it stays green and is not edited.
- Tests that pin the old shape and move: `engine/tests/test_cause_prebinding.py` (the exact key set of a `would_bind` row near line 518 gains `draft`; the test near 535 named "a cause an open loop issue matches stays would_file" becomes `would_comment`) and `engine/tests/test_loop_issues.py` (the assertion near 434 that a dry run on a matched cause gives `would_file`). No other test constructs or compares these records by position (read in the hand-off, checked again in `test_loop_issue_cap_dry_run.py`, `test_filing.py` 171 and 201, `test_loop_child.py` 147). Tests that keep the old shape and stay as they are: `engine/tests/test_loop_issue_cap_dry_run.py`, `engine/tests/test_filing.py`.
- Test files the expand step names: a new `engine/tests/test_dry_run_drafts.py` for the filing-level behaviours (LFS-AC8, LFS-AC9, LFS-AC10, the member sets of LFS-AC12, PBD-AC8, ICAP-AC11) against `MemoryCodeHost`, and a new `engine/tests/test_dry_run_draft_records.py` for the child-level ones through `child.process` (LFS-AC11, the modes and the no-write host of LFS-AC12, LFS-AC13, the canary of ISS-B10 and the summary figures of R5). Each test carries its criterion's id in its name or a comment.
- The engine's version files, the change note, stamps and the diagram are bookkeeping or regeneration outputs; no row names them.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A dry run of a group that a filing would send as a new issue leaves one `would_file` record for each finding and a draft that says `create` and holds the repository, title, labels and body; a group that matches an open loop issue leaves one `would_comment` record for each finding (repository, issue number, fingerprint, reason, no `would_file`) and a draft that says `comment` and holds the repository, number and comment text; a pre-bind leaves its `would_bind` record and a draft of its comment text | LFS-B2, LFS-B8, LFS-B9, LFS-AC8, PBD-B9, PBD-AC8 |
| R2 | AC 2 | For one fixture the repository, title, labels and body of a new issue's draft, and the number and text of a comment's or a pre-bind's draft, equal byte for byte what a filing of the same findings sends to a memory code host, because the draft is built by the builders the filing uses; a create the cap keeps has its draft and a cause a filing would mute has none | LFS-B9, LFS-AC9, LFS-AC10 |
| R3 | AC 2 | Each draft is a JSON file of its own in the thread's run folder, mode 0600 in folders of mode 0700, written to no code host, and a later final exit leaves the drafts of earlier exits as they were; a draft that cannot be written leaves its records with no `draft` and stops no later group (SIL-B1) | LFS-B12, LFS-B13, LFS-AC12, LFS-AC13 |
| R4 | AC 3 | Every dry-run record names its draft in `draft` (a path inside the run folder, the same for all findings of one cause) and holds ids, enums, numbers and that path only; the canary of ISS-B10 is in no record and in no draft | LFS-B10, LFS-B11, LFS-AC11, ISS-B10 |
| R5 | AC 3 | Readers of dry-run records give the figures they gave before: the loop summary counts `filed`, `commented` and `capped` as it did, and a `would_comment` and a `would_bind` take no place under the cap and count as no create, so new issues and comments are counted apart by their ops | ICAP-B11, ICAP-AC11, LFS-B8 |
| R6 | AC 4 | The behaviour is stated within the byte budgets of the three edited specs, the guide that names what a dry run records says it, each new or moved test carries its criterion's id, and the engine suite, `ruff check src tests` and `mypy` pass | LFS-AC8, LFS-AC9, LFS-AC10, LFS-AC11, LFS-AC12, LFS-AC13, PBD-AC8, ICAP-AC11 |

## 2. Phases

### Phase 1: The dry run builds and keeps its drafts

Goal: `filing.file(dry_run=True, drafts=...)` records `would_comment` for a matched group, builds the draft of each would-be write with the filing's own builders, writes it as an owner-only JSON file that never replaces another and names it in the records (R1, R2, R3), checked against a memory code host.
Weight: medium

### Phase 2: The loop child keeps the drafts of a thread's dry run

Goal: the loop child gives a dry run's filing the thread's run folder and the ticket id, so that every record in `loop.jsonl` names its draft and holds no text, the loop summary and the cap keep their figures, the drafts of two exits stay, and the two tests that pinned the old shape say `would_comment` and the `draft` field (R3, R4, R5).
Weight: medium

### Phase 3: The guide says what a dry run leaves

Goal: the guide names the `would_comment` record, the drafts and where they are kept, as the project note keeps the guides true to the engine (R6).
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_dry_run_drafts.py tests/test_dry_run_draft_records.py tests/test_filing.py tests/test_loop_issue_cap_dry_run.py tests/test_cause_prebinding.py tests/test_loop_issues.py tests/test_loop_summary.py tests/test_loop_child.py tests/test_cause_bindings_run.py tests/test_hold_filing_guide.py tests/test_spec_budget.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: the paragraph of the section on holds (line 31) says every finding that would file and is not pre-bound is a `would_file` record and names no draft; once LFS-B8 and LFS-B9 hold, a finding of a cause that matches an open loop issue is a `would_comment` record and each write has a draft in the run folder. The text keeps the word `would_file` that `engine/tests/test_hold_filing_guide.py` asserts.
