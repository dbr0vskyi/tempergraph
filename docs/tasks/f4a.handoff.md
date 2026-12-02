# Hand-off: f4a

## Problem

A dry run keeps no text: a group that a filing would send as a new issue and one that it would send as a comment on an open loop issue both leave the same `would_file` record (repository, title, fingerprint, reason), and a pre-bind leaves a `would_bind` record with no text. The task asks for stored drafts that equal what a filing sends, so that later steps can be measured on them without a code host. Discovery wrote what a dry run leaves: a `would_comment` record for a group that matches an open loop issue, one draft for each write a filing would send, kept in an owner-only JSON file of the thread's run folder that its records name, never overwritten by a later exit, with the records still holding names, numbers and fixed words only.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B9 the draft and what it holds, LFS-B10 the record names it, LFS-B11 the record holds no text of it; LFS-AC9, LFS-AC10, LFS-AC11) and `plugins/tempergraph/docs/specs/cause-prebinding.spec.md` (PBD-B9 and PBD-AC8: the `would_bind` record names the draft of its comment)
- G2: `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B8 a matched group is a `would_comment`; LFS-B2's third scenario; LFS-AC8). The existing rule that such a group takes no place under the cap is read in `improve/filing.py` (833-834, 852) and now stated in `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md` (ICAP-B11 third scenario)
- G3: `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B12 kept on the machine in an owner-only file of the run folder, LFS-B13 later exits leave earlier drafts; LFS-AC12, LFS-AC13). SEC-B9 was read: it says nothing of drafts and a draft is no evidence file (see Left to the plan)
- G4: `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md` (ICAP-B11 third scenario and ICAP-AC11: a would-be comment and a pre-bind take no place under the cap) and LFS-B8 (the op that keeps a would-be comment apart from a would-be new issue). The loop summary is not edited: `improve/loop_summary.py` (24, 60-62) counts only `filed`, `commented` and `capped`, so SIL-B22, SIL-B53 and SIL-AC64 in `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` already give the figures that stay
- G5: `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B11 and LFS-AC11, which name ISS-B10 and put its canary on the dry-run records and the drafts). `plugins/tempergraph/docs/specs/loop-issues.spec.md` is not edited: ISS-B10's sentence is about every `## Run log` the loop writes, a draft's body included, so the behaviour holds as written; the spec had about 1.5 KB of room (29,199 of 30,720 bytes at `batch-queue/NEXT-ORDER.md` line 28) and a scenario edit would be collateral (`documents.rule.md`, rule 6)

## Uncertainties closed

- U1: Answered: criteria 1 and 3 both hold when the text is in a file that the record names. SEC-B9 (`plugins/tempergraph/docs/specs/security.spec.md`, lines 56-58) keeps ledger rows to names, counts, hashes and fixed words, so a body or a comment text cannot sit in a `loop.jsonl` record, and the task's own design says the same (`batch-queue/tasks/f4a-dry-run-record.md`, line 26). `title` stays in `would_file`: LFS-AC7 requires it and `title()` holds only the workflow and the cause (`improve/filing.py`, 265-267). Written as LFS-B10 and LFS-B11
- U2: Assumed: a would-be comment is op `would_comment` (the task's word); a would-be new issue stays `would_file` and a pre-bind stays `would_bind`. No file fixes the name: the ops are written only at `improve/filing.py` 849 and 868, and no reader looks at them (`improve/loop_summary.py` 24, 60-62; `improve/child.py` 611). If wrong: one word changes in LFS-B2, LFS-B8, ICAP-B11 and the tests, and no reader moves
- U3: Answered: no reader counts `would_file` or `would_bind`. `improve/loop_summary.py` (24, 60-62) counts ops `filed`, `commented` and `capped`; the cap tally is local to `_dry_group` (`improve/filing.py` 826, 852-867) and is raised for a would-be create only (a matched group is skipped at 833-834 and 852, a muted cause at 859-861). A new op therefore changes no figure; "counted apart" is the op itself, and ICAP-B11 and ICAP-AC11 state that a would-be comment and a pre-bind take no place under the cap. The summary spec is unchanged
- U4: Answered for where and who: the thread's run folder (LOS-B8, `plugins/tempergraph/docs/specs/local-observability-store.spec.md` line 44) and owner-only modes (LOS-B7, line 38; written by `improve/record.py` 167-172 and `docs.py` 29-41). Assumed for the format: a JSON document with the members of the filing's own payloads (`op`, `repo`, `title`, `labels`, `body` for an issue; `op`, `repo`, `number`, `body` for a comment; `improve/filing.py` 1020-1026). The file name is left to the plan. If wrong: member names change in LFS-B12 and LFS-AC12 only
- U5: Assumed: a draft is kept for each exit and never overwritten, so a record of an earlier exit still names the draft it named. Read: the thread's `loop.jsonl` is appended at every exit (`improve/child.py` 89-90, 450-453, 618) and a resumed thread may run dry at several exits (LFS-B3). If wrong (an overwrite is wanted): earlier records name drafts of a later exit; keeping costs one set of small files for each dry-run exit

## Changed documents

- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md`: edited. Purpose, `Depends on` (four rows added, two reworded), `Does not own` (one row reworded, two added), the third scenario of LFS-B2; new LFS-B8 to LFS-B13 and LFS-AC8 to LFS-AC13
- `plugins/tempergraph/docs/specs/cause-prebinding.spec.md`: edited. PBD-B9 and its scenario, PBD-AC8, one `Depends on` row, one `Does not own` row
- `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md`: edited. The third scenario of ICAP-B11, ICAP-AC11, one `Depends on` row

## Decisions

- The triage note lists no owner decision and the prompt carried no answers file (no pause), so no owner decision was closed and none is open. The conversation value was not filled in; nothing blocks planning, so the run went on as `never` would
- The would-be text is a file that the record names, not a part of the record (the task's design, adopted for the reasons under U1)
- No decision record or research note was written: every gap was a spec gap, a spec update or an existing behaviour, and no decision record was edited or contradicted: the new lines name no workflow (triage A3, which I took from the note and did not re-read in the record). Triage A2 holds on reading (one code path): `title`, `body`, `comment_body`, `_labels` and `prebinding.opening_sentence` (`improve/filing.py` 265, 407, 430, 451; `improve/prebinding.py` 106) are the builders both paths can call, and `_dry_group` already holds the inputs the filing gives `body`: `related` is `found.numbers` (845-850) and the regression link comes from `last` (855-858, as 976-977 does). Triage A1 is followed (a file the record names, `would_comment`) and A4 holds: the labels are `_labels` (`improve/filing.py` 451-462, 1023)

## Inferred behaviours

- LFS-B13 (a later exit leaves the earlier drafts as they were): read in `improve/child.py` (89-90, 450-453, 618: the thread's log is appended at each exit) and LFS-B3 (a thread may run dry at several exits); the task states no life cycle
- LFS-B9 third scenario (a create the cap keeps has its draft, a cause a filing would mute has none): read in `improve/filing.py` (859-863: the mute and the cap branches; 1027-1031: a kept create is the same payload) and ICAP-B11's fourth scenario
- LFS-B8 field set (`repo`, `number`, `fingerprint`, `reason`): the fields of today's record for the same findings (`improve/filing.py` 868-870) plus the matched issue's number (833)
- LFS-B10 (one path for every finding of one cause): `improve/filing.py` 868-870 returns one record for each finding and a filing sends one write for the group (ISS-B7)
- LFS-B12 members of the draft (`op` with the words `create` and `comment`, as the outbox entries use): `improve/filing.py` 1020-1026, 532-538
- ICAP-B11 third scenario (a cause that matches an open loop issue counts as no create): read in `improve/filing.py` (833-834, 852) and ICAP-B9

## Open questions

- Should a dry run decide as a filing does for a cause bound to a target by a closed duplicate (BND-B1) and for a comment over the day's bound (ISS-B13)? Today it does neither (`improve/filing.py` 815-870 has no `bindings.learn` and no `comments_today`), so for those groups a draft is not what a filing sends. Options: a) no, the dry run decides as it does; b) yes, in a later request. Until answered: a. It does not block planning, and `plugins/tempergraph/docs/specs/cause-prebinding.spec.md` already keeps the sibling question about closed issues open

## Left to the plan

- U6 (Detail), the byte budgets: `loop-filing-state.spec.md` grew by about 9 KB (my count of its lines puts it near 21 KB of 30,720, from about 12 KB), `cause-prebinding.spec.md` by about 0.4 KB (about 16 KB before), `loop-issue-cap.spec.md` by about 0.5 KB. These are counts by hand, nothing was measured, this step has no shell: run `engine/tests/test_spec_budget.py` (`test_every_spec_within_budget`). `self-improvement.spec.md` (30,705 bytes) and `loop-issues.spec.md` (29,199) are untouched
- U7 (Detail), failures: a `would_file` that carries the note `search_failed`, `prebind_search_failed` or `count_unreadable` has a draft, since a filing opens a new issue with no candidate and no regression link in those cases (`improve/filing.py` 938-940, 985-986) and keeps it for the count (ICAP-B7); what a record holds when its draft cannot be written is not stated (the loop is best effort, SIL-B1, `improve/child.py` 605, 635): the plan settles it, a failed write must not stop the next group or the summary
- Names: the folder and file name of a draft (the spec says only inside the thread's run folder and one file for each draft of each exit, `draft` relative to that folder), the JSON layout, and what makes a name unique for an exit (`ticket_id`, `improve/child.py` 203, 450); write it atomically so that no record names a half-written file (`docs.write_json`, `docs.py` 29-41, gives 0600 files and 0700 folders)
- Where the draft is built and written: `filing.file` is given no state root and returns records only; `improve/child.py` (607-618) knows the run folder. A `would_comment` must stay a `loop_result` record (kind mapping at `improve/child.py` 611), never `issue_commented`, which `comments_by_day` counts for ISS-B13 (`improve/filing.py` 629-650), and its op must stay outside `FILED_OPS` (`improve/loop_summary.py` 24)
- The dry run's own decisions stay as they are (no criterion asks for more): no bound target (`tests/test_cause_bindings_run.py` 194-201 pins that a dry run reads no binding), no comment bound, no redelivery of the outbox's waiting creates (`improve/filing.py` 918-920); a muted cause stays a `would_file` record with no draft (ICAP-B11 fourth scenario, `improve/filing.py` 859-861); the draft is of the group as the dry run classifies it, so for a bound or comment-capped cause it is not what a filing sends (the open question above)
- Equality scope: a body shows the machine's Python, operating system and architecture (`improve/issue_context.py` 122-123) and holds no clock time, so a dry-run draft and a filing's body are equal on one machine, which is criterion 2's "one fixture"
- SEC-B8 says text that is persisted or published is scrubbed first; a filing builds its text from ids and sends it with no scrubber (no `scrub` in `improve/filing.py`, `improve/issue_context.py` or `improve/codehost.py`, searched), so the draft, equal byte for byte, has none either; if a later check changes what a filing sends, the draft follows because it comes from the same code
- The drafts' folder is not `evidence/`: SEC-B9 and SEC-AC3 keep the evidence file closed to filing code, and a draft is the loop's own write
- Existing tests that pin the old shape and move with the spec: `tests/test_cause_prebinding.py` 518 (exact key set of a `would_bind` row) and 535-543 (a matched cause stays `would_file`). The other dry-run tests assert ops of new-issue, pre-bind and muted causes and stay valid (`tests/test_loop_issue_cap_dry_run.py` 53, 62, 69, 81, 94; `tests/test_filing.py` 171, 201; `tests/test_loop_filing_state.py` 135-150); the first two call `filing.file(dry_run=True)` with a temporary folder as the outbox root and no run folder, and one asserts that the dry run creates no file there (line 56). A `loop_summary` test with a `would_comment` result carries SIL-AC14 and SIL-AC64 (no spec change)
- The guide `plugins/tempergraph/docs/guides/improving-workflows.guide.md` line 31 says every other finding that would file is a `would_file` record and names no draft: it is false for a matched cause once LFS-B8 holds and must gain the drafts (the project note keeps guides true); `tests/test_hold_filing_guide.py` line 53 asserts that it names `would_file`
- LOS-B8 (`local-observability-store.spec.md` line 44) lists what the run folder holds; LFS-B12 states the drafts' place without editing it (its list already omits the loop's own `loop/` folder, `improve/child.py` 522). The plan may add the drafts' folder there if that spec has room (not measured). LOS-B16 (line 123) names no draft, so `store prune` is not asked to touch them
- On Windows the state root's ACL grants the current user only (WIN-B4, `plugins/tempergraph/docs/specs/windows-support.spec.md` line 46), which covers the drafts under it; LFS-B12's modes are the POSIX case

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py` (24, 51-69): builds the summary from the results; its figures must stay as they are
- `plugins/tempergraph/engine/src/tempergraph/improve/prebinding.py` (106-116, 119-130): the pre-bind opening sentence, the `## Possibly related` lines and the read the dry run shares with a filing
- `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py` (19-66, 122-123): the context of a body and of a comment, with the machine's facts
- `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` (360-505): `MemoryCodeHost.create` and `.comment` receive what equality is measured against
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (167-172) and `plugins/tempergraph/engine/src/tempergraph/docs.py` (25-54): the owner-only write helpers
- `plugins/tempergraph/engine/src/tempergraph/store/layout.py` (123-124): `run_dir`, the thread's run folder
- `plugins/tempergraph/engine/src/tempergraph/settings.py` (221): the comment on `loop_dry_run` says it writes `would_file`
- `plugins/temperspec-tgraph/tests/test_loop_filing_hold.py` (134-150): a workflow package's own test reads the `would_file` records of a dry-run exit and their titles; it must stay green, and the engine specs and engine tests must not name that package

## Reading list

- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B2, LFS-B8 to LFS-B13, LFS-AC8 to LFS-AC13): the behaviours the plan implements
- `plugins/tempergraph/docs/specs/cause-prebinding.spec.md` (PBD-B4, PBD-B9, PBD-AC8): the pre-bind comment and its record
- `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md` (ICAP-B5, ICAP-B7, ICAP-B9, ICAP-B11, ICAP-AC11): what a dry run counts under the cap
- `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B1, ISS-B2, ISS-B7, ISS-B10, ISS-AC10): the labels, the body, the comment and the canary the draft inherits
- `plugins/tempergraph/docs/specs/security.spec.md` (SEC-B9, lines 56-60; SEC-AC3, line 110): what a record may hold and why a draft is no evidence file
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B7 line 38, LOS-B8 line 44, LOS-B16 line 123): the run folder, its modes, what prune touches
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B22, SIL-B53, SIL-AC14, SIL-AC64): the summary figures that stay
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (265-267, 407-462, 532-538, 815-870, 873-898, 929-1047): the builders, `_dry_group` and the filing path whose text the draft must equal
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (89-90, 443-453, 597-640): where the results become records and where a draft file can be written
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py` (24, 51-69): the counts that must not move
- `plugins/tempergraph/engine/src/tempergraph/improve/prebinding.py` (106-130): the pre-bind sentence and reads
- `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` (360-505): the memory host the equality test compares with
- `plugins/tempergraph/engine/src/tempergraph/docs.py` (25-54) and `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (167-172): the private, atomic write helpers
- `plugins/tempergraph/engine/src/tempergraph/store/layout.py` (123-124): the run folder path
- `plugins/tempergraph/engine/tests/test_cause_prebinding.py` (480-576): the dry-run tests with a recording host, two of which pin the old shape
- `plugins/tempergraph/engine/tests/test_loop_issue_cap_dry_run.py` (46-96): the dry-run cap tests, which call `filing.file(dry_run=True)` with no run folder and check that no file is made
- `plugins/tempergraph/engine/tests/test_cause_bindings_run.py` (194-201): pins that a dry run reads no binding, so a draft cannot rest on one
- `plugins/tempergraph/engine/tests/test_filing.py` (16, 150-217): the canary word and the dry-run tests of `filing.file`
- `plugins/tempergraph/engine/tests/test_spec_budget.py` (45-52): the size check of every spec
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (31): the sentence on what a dry run records that must gain the drafts
- `batch-queue/tasks/f4a-dry-run-record.md` (13-20, 22-27): the criteria and the verification commands
