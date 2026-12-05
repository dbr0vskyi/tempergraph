# Code report: f1b

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_report_ledger.py tests/test_report_withheld.py tests/test_report_notice.py tests/test_loop_summary.py tests/test_outbox_verbs.py tests/test_report_listing.py tests/test_improving_guide_reports.py`: the phases ran these files as they were built (phase 1: 9 passed; phase 2: notice, loop-summary and outbox-verb tests passed, the notice test having failed first for the missing `notice` key; phase 3: 9 passed in the listing and guide tests, and 24 passed with the issue-cap guide test and the outbox verbs). The final run is the preview's, then the gate's.
- `cd plugins/tempergraph/engine && python -m pytest`: not run in a phase; run once through the preview and then by the gate.
- `cd plugins/tempergraph/engine && ruff check src tests`: phase 2 fixed an import order in `test_report_notice.py` and did not re-run it; phase 3 did not run it. Run once through the preview.
- `cd plugins/tempergraph/engine && mypy`: clean after phase 2; not run after phase 3. Run once through the preview.

## Deviations

- `improve/reports.py` gains helpers the plan does not name:
  - `ledger_rows(root)` reads the ledger and drops a waiting row once a later row has the same repository and fingerprint, so a report that waited and was then sent is one row (R5).
  - `listing_text` builds the text form of the listing (row 3.4).
  - `record_filing` takes an optional `drafts` keyword, so an all-muted dry run can be told from a dry run that keeps no drafts.
- The `cause` of a waiting report read from the outbox is the entry's `cause` field, else the hidden cause-line key. A ledger row made from a decision carries the finding's cause as the filing shows it.
- The "loop log cannot be written" case of row 2.2 is a patched `loop_summary.build` that raises. An unwritable `loop.jsonl` already fails `process` at its first record, before the notice, as it did before this change.
- `repo_slug` returns the last two path parts of the normalized remote.
- The guide quotes the notice with `<repositories>` as the placeholder. A plain `improve reports` prints text, not JSON.
- Every row of the plan is marked (phases 1, 2 and 3, each marked 2026-12-03). No row is left unmarked.

## Visit after the independent review

Five blocking findings, each fixed with a test written first that failed for the reason the finding gives:

1. A ledger that cannot be written no longer empties `sent`, `withheld` and `notice` of the summary: `reports._append` keeps the rows it returns when the write raises `OSError` (`test_report_notice.py`, `test_sil_ac68_a_ledger_that_cannot_be_written_...`).
2. `improve outbox send` writes the ledger and the notice in two guards (`cli/improve.py`), so a failed ledger leaves the notice on standard error and in the document (`test_outbox_verbs.py`, `test_icap_ac14_a_ledger_that_cannot_be_written_...`).
3. `reports.listing` keeps a ledger `waiting` row only while the outbox still holds its entry, so a cleared entry is no longer listed as waiting (`test_report_listing.py`, `test_sil_ac70_a_waiting_report_the_outbox_no_longer_holds_...`).
4. `waiting` of the summary is `len(reports.waiting_reports(root))`, so an entry that reopens an issue is not counted (`test_loop_summary.py`, `test_sil_ac66_waiting_counts_reports_...`).
5. The exit output of `run` and `resume` names the reports of the exit's loop child when the child has ended before the command does (`TEMPERGRAPH_LOOP=inline`): `cli/main.py` `_loop_exit` reads the thread's newest `loop_summary`, written at or after the command started, and `_report` prints each sent report in the words of the listing, `N waiting, M withheld` and the notice on standard error, and holds them as `loop` in `--json` (`test_loop_summary.py`, `test_sil_ac72_a_final_exit_...`). In the default detached mode the child ends after the exit is printed, so `attention` and `status --detail` stay the places that show them; the guide says so.

Non-blocking findings: 7 is fixed (the notice and the guide now say the verb lists this checkout's state root and `--all-roots` every root; the guide quotes the constant). 6 (a dry-run `would_file` becomes `muted` by inference) is left as built.

Deviations of this visit:

- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` is changed, and no row names it (finding 5).
- Tests of this visit are in files rows already name (`test_report_notice.py`, `test_outbox_verbs.py`, `test_report_listing.py`, `test_loop_summary.py`), and the guide row's file gained two sentences.
- No spec is edited. SIL-B62 states the output of `attention`; the exit output of `run` and `resume` is not stated in a spec, and the plan should name it if the owner wants it as a behaviour.

## Visit after the second independent review

Tests were written first and failed for the reason each finding gives (refused comment: no `number` and kind `new issue`; recurring fingerprint: the waiting report missing from the listing; own repository read from the current directory: `None`).

1. A `queued` result (a refused write) now takes its kind and issue number from the entry the outbox holds after the filing (`reports._outbox_now`, read in `record_filing`), so a refused comment is a waiting `comment` with its issue number, and a refused create a waiting `new issue` (`test_report_ledger.py`: `test_a_refused_comment_is_listed_...`, `test_a_refused_create_is_listed_...`; both go through `record_filing` and `listing`). `listing` also takes kind and number from the outbox entry, so a ledger row written with another kind cannot show it.
2. `listing` lists one waiting report for each entry `waiting_reports` reads from the outbox, which is what the summary's `waiting` counts, so the two agree. A ledger waiting row of the same key only adds the cause as shown and the time. A sent row of the same key no longer hides a waiting report (`test_a_report_that_waits_again_after_one_of_its_fingerprint_was_sent_is_listed` and, over the verb, `test_sil_ac70_a_report_that_waits_again_...`). `ledger_rows` drops a waiting row only for a later `sent` row of its key or a later row of its key and kind, so a withheld comment of the same fingerprint no longer erases a waiting create (`test_a_waiting_row_is_not_collapsed_...`).
3. Criterion 3 is not made stronger than the behaviour. In the normal detached mode the loop child ends after the output of `run` and `resume` is printed, so that output cannot name the reports; `attention` and `status <thread> --detail` name them once the child has ended, and with `TEMPERGRAPH_LOOP=inline` the exit output of `run` and `resume` names them too (`cli/main.py`, as built in the earlier visit). SIL-B62 in `loop-summary-and-review-retries.spec.md` now says so in a scenario (the first two scenarios were merged to make room; no id added or removed, no criterion changed). The guide already said it. This is the only wording of criterion 3 that the behaviour meets in the detached mode; if the owner wants the exit output to name the reports there, the send must run before the exit prints, which is a change of design and not of this plan.
4. `hand_to_loop` reads the run's own repository from `main_checkout(root.parent)`, as `_drive` does (`test_report_notice.py`, `test_sil_ac67_the_runs_own_repository_is_read_from_...`, which runs from another directory).
5. The tests above are the missing tests of finding 5.

Deviations of this visit:

- `test_sil_ac70_a_create_that_waited_and_was_sent_is_listed_once` (`test_report_listing.py`) no longer leaves a stale outbox entry beside the sent row: the send takes the entry out of the outbox, and an entry the outbox still holds is a waiting report (it is what the summary counts). The assertion, one `sent` row, is kept.
- `loop-summary-and-review-retries.spec.md` is edited (SIL-B62 scenarios) and no plan row names it; the review asked for it. Specs found by search of the files changed: unchanged from the earlier list; none is made false.
- Phase test files run plain: `test_report_ledger`, `test_report_withheld`, `test_report_notice`, `test_loop_summary`, `test_outbox_verbs`, `test_report_listing`, `test_improving_guide_reports`, `test_loop_filing_state` all passed. The final run is the preview's.

## Visit after the review loop budget answered back

The findings of this visit were already fixed in the tree by the visit above; this visit read each fix in its file, ran the tests that carry it and changed no source or test file. Only the plan's `status` (now `completed`) and this report changed.

1. A refused comment is listed as a `comment` with its issue number, never as a new issue: `reports.record_filing` takes the kind and number of a `queued` result from the entry the outbox holds after the filing. Proved through `record_filing` and `listing` by `test_report_ledger.py::test_a_refused_comment_is_listed_as_a_waiting_comment_with_its_issue_number` and `::test_a_refused_create_is_listed_as_a_waiting_new_issue`.
2. A report that waits again after an earlier one of its fingerprint was sent is listed, and `listing` and the summary's `waiting` (`waiting_reports`) agree: `listing` lists one waiting report per outbox entry and a sent row no longer hides it; `ledger_rows` drops a waiting row only for a later `sent` row of its key or a later row of the same key and kind. Proved by `test_report_ledger.py::test_a_report_that_waits_again_after_one_of_its_fingerprint_was_sent_is_listed` and `::test_a_waiting_row_is_not_collapsed_into_a_report_of_another_kind_of_the_same_fingerprint`.
3. Criterion 3 and the detached mode, said plainly: in the normal detached mode (`TEMPERGRAPH_LOOP` unset) the loop child sends after `run` or `resume` has printed its exit, so that output names no report, no number waiting or withheld and no notice, and `--json` holds no `loop`. Those outputs name them: `attention` and `status <thread> --detail` and `improve reports` (once the child has ended), and the output of `run`, `resume` and `rerun` when `TEMPERGRAPH_LOOP=inline`. SIL-B63 (second scenario, SIL-AC74) and the guide `improving-workflows` state this; the criterion's wording ("the exit output of a final exit names each report sent at that exit") is met at the exit itself only for an inline loop. Making it true in the detached mode would need the command to wait for its loop child, a change of design (SIL-B1, SIL-B26) that the owner has not asked for.
4. The run's own repository is read from the state root's checkout (`runner.py` `hand_to_loop`, `main_checkout(root.parent)`); proved by `test_report_notice.py::test_sil_ac67_the_runs_own_repository_is_read_from_the_state_roots_checkout_not_the_current_directory`, which changes to another directory first.
5. The tests of finding 5 are the ones named under 1, 2 and 4.

The sentence of the earlier visit that says SIL-B62 holds the detached scenario is out of date: the scenario is in SIL-B63. Phase test files run plain this visit: `test_report_ledger`, `test_report_notice`, `test_report_withheld`, `test_loop_summary`, `test_outbox_verbs`, `test_report_listing`, `test_improving_guide_reports` all passed. The final run is the preview's, then the gate's. The first preview found `ruff check src tests` failing (UP017, `timezone.utc` in `tests/test_shared_files.py`, written by an earlier visit); this visit changed it to `datetime.UTC` in that file, which row 1.4 already names, and `test_shared_files.py` passes. No other deviation from the plan; every row is marked.

## Visit after the third independent review

Blocking finding: `reports.record_filing` inferred whether a dry run kept drafts from its results, and `child.process` did not pass `drafts`. A dry run whose only would-be report is a cause a closed issue mutes has a `would_file` with no draft, so the inference said "no drafts" and the report was withheld as `dry_run`, not `muted` (LFS-B17, LFS-AC17). The earlier muted-in-dry-run test hid it by adding a second cause that had a draft.

- Test written first: `tests/test_report_withheld.py::test_a_dry_run_exit_whose_only_cause_is_muted_is_withheld_as_muted` (LFS-AC17). It runs `child.process` with `dry_run` over a cause whose loop issue was closed `not_planned` a day ago, with no other cause. It failed with `('dry_run', 'slow_step') != ('muted', 'slow_step')`.
- Fix: `improve/child.py` passes `drafts=bool(t.get("dry_run"))` to `reports.record_filing`, because `child.process` always builds a `filing.Drafts` for a dry run. The inference in `record_filing` stays for a caller that does not say.
- Ran plain: `test_report_withheld`, `test_report_notice`, `test_loop_summary`, `test_report_ledger` (57 passed), and `ruff check src tests` (clean).

Deviations of this visit:

- `tests/test_report_withheld.py` imports `run_one` and `seed` from `tests/test_cause_bindings_run.py` for the new test; the file is row 1.2's file.
- No plan row is changed and no row is left unmarked; the plan's status stays `completed`. No spec is edited. The earlier note that finding 6 (muted by inference) was "left as built" is now out of date.

## Visit after the third review, join of the phases

The blocking finding (`record_filing` inferring `drafts` from the results, `child.py` not passing it) is already fixed in the tree by commit 15f6329d: `improve/child.py:620-622` passes `drafts=bool(t.get("dry_run"))`, which is always true for a dry run because `child.process` builds a `filing.Drafts` for it. I read the call and ran `tests/test_report_withheld.py` and `tests/test_report_ledger.py` plain (14 passed). `test_a_dry_run_exit_whose_only_cause_is_muted_is_withheld_as_muted` (LFS-AC17) goes through `child.process` with one muted cause and no second cause, and asserts `muted`. The inference in `record_filing` stays only for a caller that does not say; `cli/improve.py` calls it with `dry_run` false, so it never reaches it.

The four phase notes (p1 to p4) found every row built and marked by their visits; this visit built no row. The plan's `status` was still `in-progress` and is now `completed`; all 32 rows carry `✓ 2026-12-03`. No source or test file changed in this visit. The phases' notes say they did not check whether earlier commits changed the files of rows 1.1 to 1.7, 2.x, 3.x and 4.x; the files of those rows were changed in the run's earlier commits (`git log` shows `feat(temperspec): phase for f1b` commits). The final run is the preview's, then the gate's.

## Specs read beyond the plan's front matter

Searched the spec folder for `loop_summary`, `improve outbox send`, `improve reports` and `loop[]`, and read the behaviours found:

- `engine-cli.spec.md` (CLI-B20, CLI-AC10, CLI-AC11): the `loop[]` entry gains `sent`, `waiting`, `withheld` and `notice`; the behaviour lists the fields it requires and the new members are additive, so it stays true. An entry is still shown only when it holds findings, observations, failed reviews, or now a sent, waiting or withheld report or a notice.
- `durability-and-resume.spec.md` (DUR-B17, DUR-AC15): the `status` row fields come from the summary and are unchanged.
- `friction-filing-decisions.spec.md` (FFD-B14, FFD-AC14): the count of the threads of a workflow reads `loop_summary` records and is unchanged.
- `run-detail-document.spec.md` (the `loop` member of the detail document) and `self-improvement.spec.md` (the records the loop child writes): read in full after the search cut the lines off. The first takes the thread's newest `loop_summary` record as it is and the second lists `loop_summary` among the records written, so the new members break neither, and the plan's note that `observe/detail.py` passes the newest summary through and needs no row holds.

No spec is found false by this change, and no spec was edited.

## Landing (operator's amendment and the landing review)

The run was stopped at its seventh independent review: criterion 3 as written ("the exit output of a final exit names each report sent at that exit") cannot be met in the normal mode, where the loop child files after the exit has printed. The landing amends it and the change follows the amended wording:

- Criterion 3, amended: the exit output of a final exit that files says in one line that the improvement loop runs after this exit, that it may file reports from the account signed in on the machine to the named repositories unless turned off, and names `improve reports` (SIL-B64); `attention`, `status <thread>` and `improve reports` name each report sent, with its link, and the numbers waiting and withheld (SIL-B62, SIL-B65, SIL-B60); with the loop inline the exit names them itself (SIL-B63).
- Criterion 1, amended by the operator: the modes `on`, `review` and `off` (request `f1a`) are not on this base, so the notice names the switches the engine has today (`--dry-run`, `loop_dry_run`, `TEMPERGRAPH_AUTONOMY=record`, `TEMPERGRAPH_LOOP=off`, `loop_autonomy`); `f1a` updates the wording when it lands.

Fixed at the landing, each with a test that fails without it: the listing orders by the parsed time and a filing writes one form of it; a dry run records `muted` and the ledger reads it; a ticket with no `own_repository` reads the run's repository from the state root's checkout; a trial's result comment is a report (kind `result comment`); each row holds its unit and thread and the listing ends with its numbers; a send that only a loop log holds is listed; the exit line.

Left: the loop's draft pull request (`improve/proposals.py`, `open_pr`) and an entry that reopens an issue (`improve/filing.py`, `_deliver`) are written from the same account and are no report in the ledger; the exit line names the engine's repository and the workflow's issue repository and not a child workflow's.
