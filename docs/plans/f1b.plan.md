---
task: f1b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/loop-filing-state.spec.md, plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md, plugins/tempergraph/docs/specs/loop-issue-cap.spec.md, plugins/tempergraph/docs/specs/caller-provenance.spec.md, plugins/tempergraph/docs/specs/central-run-stats.spec.md, plugins/tempergraph/docs/specs/security.spec.md]
---

# Plan: a notice at every upstream report, one verb that lists the machine's reports, and an exit that names what it sent

## 0. Hand-off

- Triage note: `docs/tasks/f1b.triage.md`; hand-off: `docs/tasks/f1b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B15 to LFS-B17, LFS-AC15 to LFS-AC17), `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B22, SIL-B52 to SIL-B62, SIL-AC66 to SIL-AC72) and `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md` (ICAP-B14, ICAP-AC14). The behaviours are already written and no spec is edited by this plan.
- Extra files opened beyond the hand-off's reading list, each for what the list does not answer: `improve/child.py` lines 150-230 (the ticket's members, to place the run's repository), `cli/improve.py` lines 60-160 (the parser, to place the new verb), `git.py` lines 60-84 (`main_checkout`, the checkout whose remote is read), `tests/test_loop_child.py`, `tests/test_loop_summary.py`, `tests/test_outbox_verbs.py` and `tests/test_loop_text_matrix.py` (the fixtures the new tests reuse, and which tests pin the shapes this change touches), `tests/test_loop_issue_cap_guide.py` (a test that reads the guide), `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands and outputs).
- Why this design: the facts of a report are kept in one new ledger file of the state root, beside the outbox, and the listing, the exit summary, `attention` and the send by hand take their words from one module, so that the listing and the exit output share one phrase source (U9). The ledger is written after a filing returns, from the filing's results joined to the findings that were decided and to a snapshot of the outbox taken before the filing; no result record changes shape, because `tests/test_outbox_delivery.py` pins `outbox_dropped` exactly. A3 of the triage note does not hold (a `redelivered` result holds no repository or number, a create result holds no number, a comment payload holds no cause), so the facts are kept in the ledger and not joined later from thread logs, which a removed run folder would take away.
- Complexity: `complex`, because phase 2 is heavy with the sign `large-context`. It reads `improve/child.py` (654 lines), `improve/loop_summary.py`, `cli/improve.py` (584), `observe/attention.py`, `observe/detail.py` (773) and `cli/observe_cli.py` (553), the ledger of phase 1, and three specs (SIL, LFS, ICAP). It also needs the run's repository, the notice text and the phrase source in one session. The change also needs more than 12 rows and more than 6 test rows (the notice, the facts, the withheld reasons, the verb, `attention`, the hand send and the guide each carry a test), so the expand step writes the rows and the proof table.
- Settled from the hand-off's `Left to the plan`:
  - U6: the listing has no default bound and no filter; SIL-B60 lists each report of the root. Covered by R7.
  - U7: a machine with no report prints a single line in text and an empty list in `--json`; a report sent before the ledger existed is not listed, and a waiting one is listed from the outbox with the cause read from its hidden cause line. Covered by R5 and R7.
  - U9: one module builds the text of a report's line and the notice; the listing, `attention` and the send by hand call it. Covered by R7, R10.
  - A3 and the records of a send by hand or a dropped entry: the ledger belongs to no thread, so a send by hand and a dropped entry write it too. Covered by R5, R6.
  - The notice text is a fixed constant naming what a report holds, the repositories it went to, the signed-in account, `improve reports` and the four switches of SIL-B57 (`--dry-run`, `loop_dry_run`, `TEMPERGRAPH_AUTONOMY=record`, `TEMPERGRAPH_LOOP=off`, each with where it applies, and `loop_autonomy` at `record` for a whole machine); it names no mode setting and no `review` mode (assumption A1 does not hold on this base). Covered by R1, R11.
  - Where the notice is written: in `child.process`, after the filing returns and inside the same best-effort block that writes the summary (SIL-B1, SIL-B58); the ledger write has a guard of its own. Covered by R2.
  - The run's repository (A2): the ticket gains the owner/name of the remote of the run's main checkout; none readable counts as another repository (SIL-B57). Covered by R1.
  - `filed` of the summary keeps counting `filed` and `commented` results (SIL-B22); `sent` is the members of SIL-B55. Covered by R9.
  - Withheld reports: only a decision whose action is to file counts for `autonomy_record`; a dry run's `would_file`, `would_comment` or `would_bind` of one cause is one `dry_run` report, and a `would_file` that holds neither `draft` nor `draft_failed` in a dry run that keeps drafts is a cause a filing would mute, reason `muted`. Covered by R6.
  - Not reports, so no notice and no row: a reopen in the outbox, a draft pull request, a trial's or a measurement's comment (O3, option a). Covered by R5.
  - A record file with an unreadable line is skipped, as `Outbox.entries` skips one. Covered by R7, R8.
  - The sentence "No notice is shown at the send yet" in `plugins/temperspec-tgraph/README.md` turns false; the request is engine only and no workflow package is touched, so that package's own run updates it and no row of this plan names it.
  - `TEMPERGRAPH_LOOP=off` hands nothing to the loop, so such an exit writes no summary and no notice; the guide says so beside the notice text. Covered by R11.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A loop child that sent a report to a repository other than the run's own writes `notice` in its `loop_summary`, once for each exit and naming each repository it sent to; the run's repository is read at the hand-off and one that cannot be read counts as another | SIL-B57, SIL-AC67, LFS-B15 |
| R2 | AC 1 | The notice never waits for input and never delays or stops a send, an exit or a run, also when the loop log or the ledger cannot be written | SIL-B58, SIL-AC68 |
| R3 | AC 1 | The notice has the same words for a person, an agent, a pipeline job and a caller of kind `unknown` | SIL-B59, SIL-AC69 |
| R4 | AC 1 | `improve outbox send` prints the notice on standard error and carries `notice` in its document when it sends to a repository other than the one of the checkout it runs in, with the same words for every kind of caller | ICAP-B14, ICAP-AC14 |
| R5 | AC 2 | A filing at an exit and `improve outbox send` keep, for each report sent or kept waiting, its kind (`new issue` or `comment`), repository, cause and time, with the number and link of a sent one, in a ledger of the state root; a report that waited and was then sent is one row | LFS-B16, LFS-AC16 |
| R6 | AC 2 | A report the filing rules decide to send and the loop neither sends nor keeps waiting is kept as withheld with one reason: `autonomy_record`, `dry_run`, `muted`, `comment_capped` or `expired`; a create kept for the cap is waiting and not withheld | LFS-B17, LFS-AC17 |
| R7 | AC 2 | `improve reports [--json] [--all-roots]` lists each report once, newest first, with state, kind, repository, cause, time, and number and link when sent or reason when withheld, in text and in one `--json` document holding the same facts | SIL-B60, SIL-AC70 |
| R8 | AC 2 | `improve reports` makes no request to a code host and leaves the state root unchanged | SIL-B61, SIL-AC71 |
| R9 | AC 3 | The `loop_summary` of an exit holds `sent` (each report sent at that exit, in order, with kind, repository, issue number and link), `waiting` (the outbox's entries when the child ended) and `withheld` (reports withheld at that exit, each counted once), and `status <thread> --detail` shows them in its `loop` block | SIL-B55, SIL-B56, SIL-AC66 |
| R10 | AC 1, AC 3 | `attention` names each report an exit sent with its link, the numbers waiting and withheld and the notice when the summary holds one, in the words of the listing, and carries `sent`, `waiting`, `withheld` and `notice` in each `loop[]` entry with `--json` | SIL-B62, SIL-AC72 |
| R11 | AC 4 | The guide `improving-workflows` shows the notice text and the verb `improve reports` | SIL-B57, SIL-B60 |
| R12 | AC 4 | Each new test carries the id of the criterion it proves, the engine suite, `ruff check src tests` and `mypy` pass, and the specs stay within their byte budgets | LFS-AC15, LFS-AC16, LFS-AC17, SIL-AC66, SIL-AC67, SIL-AC68, SIL-AC69, SIL-AC70, SIL-AC71, SIL-AC72, ICAP-AC14 |

## 2. Phases

### Phase 1: The facts a report leaves

Goal: a filing at an exit and a send by hand keep, in the state root, each report's kind, repository, cause and time, its number and link when sent and its reason when withheld, and the outbox's entries read as waiting reports.
Weight: medium

### Phase 2: The notice and the exit's summary

Goal: a loop child that sent to another repository writes the notice and the sent, waiting and withheld members into its summary without ever holding anything up, `improve outbox send` gives the same notice, and `status --detail` and `attention` show them.
Weight: heavy (large-context)

### Phase 3: The listing verb and the guide

Goal: `improve reports` lists the reports of the state root, or of every root of the machine index, newest first and read-only, in text and `--json`, and the guide shows the notice text and the verb.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: it names `improve outbox list` and `improve outbox send` as the only reads and sends of reports and shows no notice and no listing of what was sent; it gains the notice text, the verb `improve reports` and the effect of each switch
