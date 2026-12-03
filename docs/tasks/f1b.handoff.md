# Hand-off: f1b

## Problem

The loop opens issues and adds comments in other repositories through the signed-in code-host account of whoever runs the engine, with no notice, no verb that lists what it sent, held back or left waiting, and an exit summary that names no target and no link. Discovery states the notice, the listing and the exit output in the engine's specs, in existing specs only.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B57, SIL-B58, SIL-B59), `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md` (ICAP-B14, the send by hand) and `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B15, the account the notice names). The notice is a member of the exit's summary, so its rules sit beside the summary and not in `loop-filing-state.spec.md`, where the triage note named the owner: the room of that spec is left for `f1a` and `f2a`, queued before this request.
- G2: `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B60, SIL-B61), with the facts a listed report rests on in `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B16, LFS-B17). `improve outbox list` (CLI-B21) is not changed. The triage note named `engine-cli.spec.md`, which the preview of this step measured at 32,806 bytes with these behaviours added, over its budget of 30,720, so that spec is left as it was.
- G3: `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B55, SIL-B56 for the summary, SIL-B62 for what `attention` prints of it).
- G4: `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B15 for the account, LFS-B16 for the facts a report leaves).

## Uncertainties closed

- U1: Answered: the send is made by the detached loop child after the run's exit output is printed (`plugins/tempergraph/engine/src/tempergraph/run/runner.py` lines 615-625; `plugins/tempergraph/engine/src/tempergraph/improve/child.py` lines 280-283 and 610-611); the one durable record of what an exit did is its `loop_summary` (`child.py` lines 632-639), read by `attention` (`plugins/tempergraph/engine/src/tempergraph/observe/attention.py` lines 132-149 and 173-180) and by `status <thread> --detail` (`plugins/tempergraph/engine/src/tempergraph/observe/detail.py` line 561). So the notice is a member of that summary (SIL-B57), `attention` shows it (SIL-B62), and a send by hand prints it (ICAP-B14).
- U2: Assumed: no document defines "withheld" (a search of the repository finds the word only in this task's files and in unrelated senses). A report is withheld when the filing rules decide that a finding is reported and the loop neither sends the report nor keeps it waiting, with the reason `autonomy_record`, `dry_run`, `muted`, `comment_capped` or `expired` (LFS-B17), words the code already writes (`child.py` line 600; `filing.py` lines 803, 876, 894, 931, 1251). A create kept for the cap or refused by the host is waiting (ICAP-B5; `filing.py` lines 724-730 and 1262-1265), and a finding recorded under a filing-rule reason is no report (FFD-B19). If wrong: the states and reasons of LFS-B17, the summary's `withheld` and the listing's rows are rewritten; no code is built yet.
- U3: Assumed: a report that waited and was later sent is one row, `sent`: the listing reads waiting rows from the outbox as it is now and sent and withheld rows from what the machine kept (LFS-B16, SIL-B60); a dry run's would-be report is a report withheld with the reason `dry_run`, counted once for a cause (drafts are one for each cause, LFS-B10). Read: `Outbox.take` deletes the file before a delivery and `Outbox.entries` lists what waits (`filing.py` lines 598-621), and a redelivery leaves a `redelivered` result with no repository and no number (`filing.py` line 948). If wrong: the listing shows two rows for a report that waited, or leaves a dry run's reports out; SIL-B60 and LFS-B17 change.
- U4: Answered: "kind of caller" is the term of PRV-B11 (person, agent, orchestrator, scheduler, pipeline, engine and unknown, never folded into a person; `plugins/tempergraph/docs/specs/caller-provenance.spec.md` lines 91-93), with a CI job as `pipeline` (PRV-B7, lines 67-71) and a call with no signal as `unknown` (PRV-B8, lines 73-77). No spec makes a notice vary by caller; criterion 1 says it does not, so SIL-B59 and ICAP-B14 state that the words are the same for every kind.
- U5: Assumed: the verb is `improve reports`, a new action of `improve`; no file names it, and `improve outbox list` (CLI-B21) stays as it is (assumption A4 of the triage note). `f4b` has not merged: `batch-queue/NEXT-ORDER.md` lines 9 and 41-42 place it after this request, and `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` holds judge grades only (lines 67 and 99-102), so the listing has no grade column. If wrong: the verb's name changes in SIL-B60, in the notice of SIL-B57 and in the guide.
- U8: Answered: criterion 1 (`batch-queue/tasks/f1b-notice-and-listing.md` line 13) says the notice never delays or stops a send, an exit or a run, so a notice that cannot be written leaves the send as it was (SIL-B58). The code's best-effort pattern is `improve/child.py` lines 604-607, 623-630 and 632-639 (SIL-B1); the call of `filing.file` (lines 610-611) and the loop that writes its results (lines 613-621) have no local guard, and `Outbox.add` has none for a store that cannot be written (`filing.py` lines 589-596), so where the notice is written is for the plan.

## Changed documents

- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md`: LFS-B15, LFS-B16, LFS-B17 and LFS-AC15 to LFS-AC17 added; `Depends on` rows extended (ICAP-B13, ISS-B18, SIL-B19, the code host's tool), one `Does not own` row added; one sentence added to the Purpose (collateral, not a behaviour)
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md`: SIL-B55 to SIL-B62 and SIL-AC66 to SIL-AC72 added; `Depends on` rows added or extended (PRV, CST-B8, LFS-B16 and LFS-B17, ICAP-B5, SEC-B9, SIL-B1); a `Does not own` section added; the Purpose names the new content (collateral, not a behaviour)
- `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md`: ICAP-B14 and ICAP-AC14 added; two `Depends on` rows added; the Purpose names the notice (collateral, not a behaviour)
- `docs/tasks/f1b.handoff.md`: this note

## Decisions

- The triage note lists no owner decision, and the run made no pause: the conversation setting and the answers file reached this step unfilled, so it ran as an unattended one. Each question that only the owner can settle is under Open questions with the option taken.
- No new spec: the overview spec has no room for its index line (30,709 of 30,720 bytes when `docs/tasks/f8.report.md` measured it, line 24, and `s1-overview-index` that frees room is queued), and `plugins/tempergraph/engine/tests/test_spec_form.py::test_the_overview_names_every_spec` asks for a line for every spec file. The behaviours go to the three specs above, each under its byte budget by the preview of this step; `engine-cli.spec.md` is not edited, so its `## Open questions` (a loop summary in `attention`) is untouched and the verb of SIL-B60 is stated beside the summary it reads.
- The notice is given once for each filing that sends to another repository (an exit's, or `improve outbox send`), not once for each report, and never once for a machine: criterion 1's fixture, two exits that each send, shows it twice either way (Open questions, O2).
- A repository "other than the run's" is judged as the triage note's A2 says, by comparing the target with the repository the run worked in; a run whose repository cannot be read counts as other (SIL-B57), as criterion 2 of `batch-queue/tasks/f1a-safe-form-and-modes.md` says for the same case.

## Inferred behaviours

- LFS-B15: read in `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` (lines 1-6, 129-152 and 220-228: every write is a call of `gh api` and the engine holds no credential) and in `filing.py` lines 1260-1265 (a refused write goes to the outbox); the task asks the notice to say it, not the rule itself
- LFS-B16: criterion 2 asks for the facts of the listing; that a send by hand keeps them too is read from `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` lines 502-513 (a hand send keeps no record today) and from ICAP-B13
- LFS-B17: the five reasons are read in `child.py` line 600, `filing.py` lines 803, 876, 894, 931, 1192-1194 and 1251 (the words `autonomy_record`, `comment_capped`, `expired`, `muted` and a dry run's would-be records); criterion 2 asks for "withheld (with the reason)" and names no reason
- SIL-B56: a report is counted once however many findings it carries, read in `filing.py` lines 1242-1274 (one write for the findings of a cause key, `grouped` records for the others) and LFS-B10
- SIL-B57, third scenario: a run whose repository cannot be read counts as other, from criterion 2 of `batch-queue/tasks/f1a-safe-form-and-modes.md` and `plugins/tempergraph/engine/src/tempergraph/identity.py` lines 39-45 (`repo_id` is None with no `origin`)
- SIL-B60, the option `--all-roots`: read in CLI-B6 and CLI-B12 and in `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` lines 197-211, for "the reports of the machine" of criterion 2

## Open questions

- O1: Which state roots does `improve reports` read when no option is given? Options: a) the current state root, and every root of the machine index with `--all-roots`, as `status` and `attention` do; b) every root of the machine index always. Until answered: a
- O2: What is the unit of the notice? Options: a) one notice for each filing that sends to another repository, naming each repository it sent to; b) one notice for each report sent. Until answered: a
- O3: Are the comments that a trial result (`plugins/tempergraph/engine/src/tempergraph/improve/trials.py` lines 474-497) and a cost measurement (`plugins/tempergraph/engine/src/tempergraph/improve/measure.py` lines 110-126) leave on an issue reports, with a notice and a row in the listing? Options: a) no, a report is written for a finding; b) yes. Until answered: a

## Left to the plan

- U6: the number of reports the listing shows by default, and whether it takes a bound or a filter; the specs state none.
- U7: what the listing shows when the machine holds no report, and for reports sent before the facts of LFS-B16 were kept (an older `issue_filed` record holds no issue number and no cause).
- U9: whether the exit output and the listing take their words from one source; SIL-B62 says "in the words of SIL-B60" and the plan chooses how.
- A3 of the triage note does not hold: a `redelivered` result holds the link and the fingerprint only (`filing.py` line 948), an `issue_filed` record holds no issue number and no cause (`filing.py` lines 1271-1273), and a comment payload holds no cause (`filing.py` lines 815-816 and 1130), where a create payload holds it (lines 1132-1136). The plan decides between new fields and a join with the thread's findings by fingerprint, and what survives the removal of a run folder.
- A send by hand and a waiting entry that is dropped leave no log today (`cli/improve.py` lines 509-513; the `outbox_dropped` result of `filing.py` lines 876 and 931 is written only by a loop child), so LFS-B16 needs a place for records that belong to no thread.
- The text of the notice: it names the setting and the values that switch reporting to `review` or `off`, which `f1a` defines and this base does not hold (a search for the setting finds none); the plan reads the names of `f1a` as merged, and stops if they are absent (assumption A1 of the triage note).
- Where the notice is written in `child.process`: after the send, never before it, and as a best-effort step like the summary (SIL-B58).
- `filed` of the summary counts the results `filed` and `commented` only (`improve/loop_summary.py` lines 26 and 72), so a redelivered report is in `sent` and not in `filed`; SIL-B22 words `filed` as "the issues this child opened or commented on".
- A report that the loop would send at the level `record` or in a dry run: `child.py` lines 599-601 record every decision with `autonomy_record`, those the filing rules would not report included, so only the decisions whose action is to file count as withheld reports.
- A reopen in the outbox (PRP-B29), a draft pull request (`improve/proposals.py` line 928, `package/upgrade.py` line 621) and the comments of O3 are not reports here; no notice and no row.
- Two filings that write at once while `improve reports` reads, and a record file that ends in a half-written line: the listing skips what it cannot read, as `Outbox.entries` does (`filing.py` lines 606-621).
- The guide `plugins/tempergraph/docs/guides/improving-workflows.guide.md` shows the notice text and the verb (criterion 4); the notice text is a fixed constant the guide quotes.

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 580-652, 791-823, 863-948 and 1183-1275): the one place the loop's issues and comments are sent and their results written; the facts of LFS-B16 come from it
- `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` (lines 129-152 and 220-228): the writer; `create` and `comment` return the link, and the account is whoever `gh` is signed in as
- `plugins/tempergraph/engine/src/tempergraph/observe/attention.py` (lines 132-149 and 173-180) and `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 197-211 and 460-481): `attention` builds and prints the loop block that SIL-B62 extends; `roots` gives `--all-roots`
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (line 561) and `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 196-203): read the newest summary, so `loop` shows the new members
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 570-625): `hand_to_loop` hands the thread to the child and knows the run's repository and caller
- `plugins/tempergraph/engine/src/tempergraph/identity.py` (lines 28-45): `normalize_remote` and `repo_id` give the repository of the run for the comparison of A2
- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 474-497), `improve/measure.py` (lines 110-126), `improve/release.py` (lines 55-60), `improve/proposals.py` (line 928) and `package/upgrade.py` (line 621): other writers that use the same code host and are not reports here (O3)

## Reading list

- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B15, LFS-B16, LFS-B17, LFS-AC15 to LFS-AC17; LFS-B5 to LFS-B8, LFS-B14): the account, the facts and the withheld reasons the plan implements
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B55 to SIL-B62, SIL-AC66 to SIL-AC72; SIL-B22, SIL-B52 to SIL-B54): the exit's summary, the notice, the verb `improve reports` and what `attention` prints
- `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B6, CLI-B20, CLI-B21, CLI-AC10, CLI-AC12, and its `## Open questions` at the end): the neighbours of the new verb and of the `attention` block; not edited
- `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md` (ICAP-B14, ICAP-AC14; ICAP-B5, ICAP-B10, ICAP-B13): the send by hand and the waiting entries
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 580-652, 724-730, 791-823, 863-948, 1183-1275): `Outbox`, `_deliver`, `_redeliver`, `file` and the result records to extend
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 280-304 and 595-643): launch and drain, the filing, the result log and the summary write
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py` (lines 26 and 63-82): `build` gains `sent`, `waiting`, `withheld` and `notice`
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 103-156, 355-367 and 459-514): the parsers, the dispatch of `improve` and `_outbox`, where the verb and the hand send's notice go
- `plugins/tempergraph/engine/src/tempergraph/observe/attention.py` (lines 132-149 and 173-180) and `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 197-211 and 460-481): the text and `--json` of `attention`
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (line 561) and `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 196-203): the detail document's `loop` block and the status row
- `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` (lines 129-152 and 220-228): the writer and the link it returns
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 570-625) and `plugins/tempergraph/engine/src/tempergraph/identity.py` (lines 28-45): the run's repository and the comparison with a target
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 5-41): where the notice text and the verb are shown (criterion 4)
- `plugins/tempergraph/engine/tests/test_filing.py`, `plugins/tempergraph/engine/tests/test_loop_summary.py`, `plugins/tempergraph/engine/tests/test_operator_surface.py`, `plugins/tempergraph/engine/tests/test_source_rules.py`: the test files the task's verify line names
- `plugins/tempergraph/engine/tests/test_spec_budget.py` and `plugins/tempergraph/engine/tests/test_spec_form.py`: the byte budget and the overview's index of specs
- `batch-queue/tasks/f1a-safe-form-and-modes.md` (criteria 2 and 4): the modes `review` and `off` and the rule for a run whose repository cannot be read
