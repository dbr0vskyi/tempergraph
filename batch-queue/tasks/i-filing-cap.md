The loop opens at most a set number of new issues in one repository in one UTC day, counted on the code host; a create over the cap is kept and reported, not lost (issue: to be filed; the owner files it and its number replaces this note)

A replay of 2026-11-28 on one machine's records gave 12 would-be creates at the first filing run after the hold (1 actionable, 5 duplicates of person-filed issues, 2 misleading, 4 noise), and the review of run i196 counted 33 creates waiting in outboxes. Nothing bounds how many issues one filing run opens. The area is the engine only (`plugins/tempergraph`): specs `loop-issues` (28.7 KB of 30 KB), `loop-filing-state`, `run-settings-and-overrides`, the guide `improving-workflows`. The engine names no workflow.

What the code does today, on the trunk at `a1474dea`:

- `filing.file` (`improve/filing.py:671`) first redelivers every outbox entry (`_redeliver`), then sends one create or one comment for each cause key. Comments are bounded by `seen_again.max_per_issue_per_day` (ISS-B13), counted from `issue_commented` records of one state root (`comments_by_day`, `improve/filing.py:508`). Creates have no bound.
- `codehost.loop_issues` returns every issue with the loop's label, open or closed, with `created_at` (`improve/codehost.py:142-162`); `file` already reads the open list once per repository and call.
- A threshold of the loop is a constant in `improve/params.py`; no settings file changes one. A run setting such as `loop_autonomy` (`settings.py:212`) is read from the settings files again at each final exit (PRP-B31).
- `loop_summary` counts `filed` from the results `filed` and `commented` (`improve/loop_summary.py:23`).

The design this run builds: one run setting `loop_issue_cap`, a whole number from 0 to 50, default 3, read at each final exit as `loop_autonomy` is. The count of a repository and day is the number of issues with the loop's label, open or closed, whose `created_at` is on the UTC day of the filing, as the code host lists them, plus the creates this call has already sent. It is a count per repository, so two machines and two state roots share it.

Acceptance criteria:

1. `loop_issue_cap` is in the settings catalog at scope `run`, a whole number from 0 to 50 with the default 3; `config show` prints its value and the layer it came from, and any other value is refused before any spend, in the same words on `run` and `resume`.
2. A filing call sends a create only while the repository's count for the UTC day is under the cap. A test on the memory host with a cap of 2 and 5 cause keys that would each create gives 2 results `filed` and 3 results `capped`, in the order the decisions were given.
3. The count comes from the code host: with 2 loop issues created today by another state root already on the memory host and a cap of 3, a call with 3 creates sends 1. An issue created on the day before does not count, and a closed issue created today does.
4. A create over the cap is kept: its payload is added to the filing outbox with its first queue time (ISS-B18) and the result `capped` holds the repository, the fingerprint, the title, the cap and the day's count. Nothing about the finding is removed from the run's records.
5. A capped create is sent by a later filing call when the day's count is under the cap, oldest queue time first; before it is sent it is matched again against the open and closed issues as a waiting create is today, so one that now has an open issue becomes a comment.
6. Redelivery obeys the cap: with 12 creates waiting in the outbox and a cap of 3, the first filing call sends 3 and leaves 9 waiting, and a second call on the same UTC day sends none. The outbox's manual send verb obeys the same cap and prints how many stayed.
7. A cap of 0 sends no create and keeps every one as criterion 4 says; comments are not affected by the cap in any case.
8. When the read the count needs fails twice, no create is sent in that call for that repository: each is kept as criterion 4 says with the result `capped` and the note `count_unreadable`.
9. A dry run counts the same way with reads only: the first creates up to the cap give `would_file` and the rest give `would_file` with `capped: true`; a failed read gives `would_file` with the note `count_unreadable`.
10. The `loop_summary` record holds `capped`, the number of creates the exit kept for the cap, and `issue_cap`, the value in force; `status` shows both for a thread's latest final exit, in its text and in `--json`.
11. The outbox listing marks an entry kept for the cap, and an entry older than the outbox's expiry is dropped as today, with the result that names it.
12. Two filing calls that run at the same time on one machine do not together pass the cap: the count and the creates of one repository run under one lock in the engine's home folder. A test starts two calls against one memory host with a cap of 1 and 2 creates each and finds 1 issue.
13. `docs/guides/improving-workflows.guide.md` states the cap, its default, the setting, that it is per repository and UTC day, and where capped creates wait. `loop-issues` or a new spec states the behaviours with their criteria, within the spec budget and naming no workflow. Each new test carries the id of the spec criterion it proves, and the tests of `tests/test_loop_issues.py` and `tests/test_cause_bindings*.py` still pass, changed only where a criterion above changes the fact they assert.

Out of scope, each named in the report:

- Which findings file at all: the pattern rule and the base rates of detectors (request `i-filing-baserate`).
- Looking for a person-filed issue before a create (request `i196b`).
- The daily bound of comments, which stays per state root (review finding 4 on #196).
- A cap per workflow, per cause or per machine; a cap on pull requests of proposals.
- Two machines that file in the same second: the count is read before the create, and the host gives no lock.

Order and collisions: `improve/filing.py` (`file`, `_redeliver`) is also edited by `i196b` and `i-filing-baserate`; run one after the other. If `i196b` runs first, a group that pre-binds is a comment and is never counted.

Likely files: `plugins/tempergraph/engine/src/tempergraph/settings.py` (the catalog), `improve/filing.py`, `improve/child.py` (the ticket and the results), `improve/loop_summary.py`, `observe/detail.py` and the status text, the CLI of the outbox verbs, tests beside `tests/test_loop_issues.py`, the specs and the guide above. No file of a workflow package.
