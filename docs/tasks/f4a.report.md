# Code report: f4a

## Verification

The three phases ran in earlier visits; every row of the plan carried its mark when this visit began, so this visit built no row. It set the plan's status to `completed`, wrote this report and ran the plan's commands once through the check preview.

- Phase 1 (`tests/test_dry_run_drafts.py`, `tests/test_loop_issue_cap_dry_run.py`, `tests/test_filing.py`): passed; `ruff check` clean on `filing.py` and the new test file; `mypy` not run in the phase.
- Phase 2 (`tests/test_dry_run_draft_records.py`, `tests/test_cause_prebinding.py`, `tests/test_cause_bindings_run.py`, `tests/test_loop_child.py`, `tests/test_loop_summary.py`, `tests/test_filing.py`, `tests/test_loop_issue_cap_dry_run.py`, `tests/test_dry_run_drafts.py`, `tests/test_loop_issues.py`): passed.
- Phase 3 (`tests/test_hold_filing_guide.py`): 8 passed; the edited test failed first on the missing `would_comment`, then passed after the guide edit.
- The plan's four verification commands: run once through the check preview after this report; the gate runs them itself.

Specs read for step 7 outside the plan's front matter: `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B9, FFD-AC9, FFD-AC16 and the lines at 52, 89, 144) and `plugins/tempergraph/docs/specs/run-options.spec.md` (lines 87, 121, ROP-AC8, ROP-AC12). They name `would_file` for a finding that would file a new issue; the change keeps that, and only a finding of a cause an open loop issue matches is now `would_comment`. None is made false.

## Deviations

- Row 2.1: the plan says the records hold no `title` key, but `would_file` keeps `title` (LFS-AC7). The test forbids the keys `body`, `text`, `comment` and `labels` only.
- Row 2.2: the test asserts mode 0700 only on `loop/drafts`. The run folder and `loop/` exist earlier with their default mode and `Drafts.keep` leaves them alone, so LFS-AC12's "folders of mode 0700" holds only for folders the draft step creates. The spec or plan wording may be too wide; the owner may want to look at it.
- Row 1.5 (fix of the independent review's finding, `filing.py` `_dry_group`): the dry run now reads the closed loop issues before it looks for a pre-bind, and a cause a filing would mute (latest closed loop issue not planned or duplicate inside `mute.days`) returns its `would_file` records with no draft and no `would_bind`, as a filing sends no comment for it. A pre-bound group now costs one more read (`loop_closed`). Tests: `test_lfs_ac9_a_muted_cause_with_one_candidate_issue_is_not_pre_bound_and_has_no_draft` (new, in `tests/test_dry_run_drafts.py`, compares with a real filing on the same host) and `tests/test_cause_prebinding.py` `test_pbd_ac8_a_dry_run_reads_the_lists_and_comments_and_writes_nothing` (its pinned read list gains `loop_closed`). Those test files ran in this visit and passed (`-n 0`: `test_dry_run_drafts.py`, `test_dry_run_draft_records.py`, `test_filing.py`, `test_loop_issue_cap_dry_run.py`, `test_cause_prebinding.py`, `test_loop_issues.py`, `test_cause_bindings_run.py`, `test_loop_child.py`, `test_loop_summary.py`).
- Spec wording that this fix makes partly stale, not edited by the code step: the open question at the end of `plugins/tempergraph/docs/specs/cause-prebinding.spec.md` (line 108) says a dry run decides a pre-bind "from the open issues alone" until the owner answers; the dry run now also reads the closed list for the mute (a cause bound to a target by a closed duplicate is still decided from the open issues alone, as the open question of `loop-filing-state.spec.md` says). PBD-B10 and PBD-AC8 list the reads and are still true (a read of the closed list is added, no write). The plan's row 2.4 named the pinned read list as unchanged; it moved.
- Row 2.2: the no-write host raises on comment and reopen, and on create only after seeding.
- Phase 1 step 7 and phase 2 step 7 were not done in those visits; this visit did the search above.
- Row 2.5: `test_seen_again_comments_are_bounded_per_issue_per_day` carries LFS-AC8 in a comment (added in a later visit to fix a finding of the proof check).
- Finding `ts-code-order` (phase 1: `filing.py` changed before `tests/test_dry_run_drafts.py`), from the visit that fixed the muted-cause finding: that visit's two files, `filing.py` and `tests/test_dry_run_drafts.py`, are both in its commit, and the test for the fix was already in the file's history from phase 1. History cannot be reordered. This visit changed no source or test file: it only added this line to the report and ran the preview.
