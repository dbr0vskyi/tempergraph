By default no daily cap limits the new issues the loop opens; a cap stays a setting an operator or a workflow package can set (issue: #398; closes #195 with its test)

Ready (2026-12-03), small. Owner decision of 2026-12-03 (D11, was Q3): "do not set cap." Slot 2, after `m4`. Engine only (`plugins/tempergraph`); the engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Known before the start: this request changes the default that `loop-issue-cap.spec.md` states (ICAP-B1, ICAP-B2) and its purpose line ("so that one filing run cannot flood a repository"); the spec has behaviours ICAP-B1 to ICAP-B13 (there is no ICAP-B14). No decision record states the cap.

Decision record (2026-12-04): `d2-loop-reporting-record` (#399) runs first and writes the record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`, which states the owner's decision this request builds. Once it has merged, this request follows that record, and where it rewrites a behaviour that carries the mark "changes with request <id>" naming this request, it removes the mark.

## Measured

Engine 0.11.0, `loop-issue-cap.spec.md` (from #271):

- `run.loop_issue_cap` is a whole number from 0 to 50, default 3, per repository and UTC day, counted on the code host (ICAP-B1, ICAP-B4); a settings file, a profile and the flag layer set it (`--set run.loop_issue_cap=<n>`); 51 is refused as `setting_value`.
- The value 0 means "send no create and keep every one in the outbox" (ICAP-B3, ICAP-AC3), and a comment is never bounded (ICAP-B9). No value means "no cap": 50 is the highest bound that can be set.
- With a cap in force, a count that cannot be read twice, or a repository lock that cannot be taken, keeps every create waiting with the note `count_unreadable` (ICAP-B7, ICAP-B12); a settings file that cannot be read gives the default (ICAP-B2).
- A workflow package cannot set the cap today: it is a run setting of the operator's layers only.

## Acceptance criteria

1. With no `loop_issue_cap` set by any layer, a filing sends every create it has: none waits in the outbox for a cap, no result is `capped`, and a count that cannot be read, a lock that cannot be taken or a settings file that cannot be read stops no create.
2. An operator, in a settings file, a profile or the flag layer, and a workflow package, in its declaration, can each set a cap; the operator's layers win over the package's. A set cap behaves as today in every case, the value 0 included.
3. `config show`, the `loop_summary` record, `status` and a dry run show "no cap" in a form that cannot be read as a number, and a set cap as today.
4. The spec states the new default within its byte budget, the guide `improving-workflows` says how to set a cap and what bounds the volume without one, each new test carries the id it proves, and nothing names a workflow.
5. Two overlapping filings of one cause against the memory code host leave one issue and one comment, with a cap set and with none (#195; owner, 2026-12-04, Q19 (d): a test with two overlapping filings of one cause, then the issue is closed). If the test fails with no cap in force, one filing at a time for a repository and cause is held without the cap's lock deciding it, and criterion 1 still holds: nothing waits for a cap.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_issue_cap.py tests/test_loop_issue_cap_setting.py tests/test_loop_issue_cap_outbox.py tests/test_loop_issue_cap_dry_run.py tests/test_loop_issue_cap_lock.py tests/test_loop_issue_cap_guide.py tests/test_loop_summary.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `loop-issue-cap.spec.md` (ICAP-B1 to ICAP-B13), `run-settings-and-overrides.spec.md` (RST-B9, RST-B22, RST-B27), `loop-summary-and-review-retries.spec.md`, `loop-issues.spec.md` (ISS-B3, ISS-B7, ISS-B13); `settings.py` (`CATALOG`), `run/runner.py` (`hand_to_loop`), `improve/filing.py`. Discovery may choose otherwise and says why.

- "No cap" is the absence of the key (the catalog default becomes "none"), not a number: 0 keeps its meaning. The count read and the lock are skipped when no cap is in force.
- The package's cap in the `improvement` block of its engine manifest, read as the lowest layer.

## Risks

What bounds the volume without a cap:

- One issue per distinct cause in a repository (ISS-B7); a cause seen again adds a comment, not an issue.
- At most one "seen again" comment a day per open issue (ISS-B13).
- The filing rule: a finding files only when it names a failing thing at one unit, and never one that records the system working (FFD-B17, FFD-B18); a repeat that only polished is not filed (`m4`).
- A closed issue: closed as not planned mutes its cause for 30 days; closed as completed links the next one as a possible regression (ISS-B3).

What does not:

- Many users or machines that file distinct causes on the same day: each distinct cause opens its issue, and nothing spreads them over days.
- A defect in the cause key that splits one cause into many (as #383 would be after a split per check id, #389): each key is an issue.
- A first filing after a long hold: every waiting create is sent at once.

## Until it lands

The default 3 is in force unless a run sets more. The highest value the setting allows is 50: `--set run.loop_issue_cap=50` on `run` and `resume`, or `run.loop_issue_cap` 50 in a settings file (read again at each final exit, ICAP-B2). The orchestrator starts runs with it.

## Out of scope

The bound of comments (ISS-B13); the outbox's expiry; a cap per cause or per machine.

Likely files: `settings.py`, `run/runner.py`, `improve/filing.py`, `improve/child.py`, `improve/loop_summary.py`, `package/manifest.py`, `loop-issue-cap.spec.md`, the guide, the test files above; the version files and one change note.

Must not run beside: a request that edits `improve/filing.py`, `improve/child.py`, `improve/loop_summary.py` or `settings.py` (`f1a`, `f1b`, `f2a`, `f2b`, `f5`, `f4b`, `m4`, `f10`, `i208b`, `i210b`, `i196c`). Expected lane: standard (5 criteria; more than 2 behaviour ids).

Order: slot 2, after `m4`.
