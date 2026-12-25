# Hand-off: jm1

## Problem

The loop measures no judge from the runs already paid for: a judge's reason for a grade that is not a failing blocker is not kept, the first pass of a re-read is lost, and a judge's repeatable faults (a pause for an unread place, an unverifiable grade, a blocker repeated across visits, a flip) reach the loop only as catch-all causes that name no criterion and so can never file. The specs now state what a run keeps, a model-free table per gate and criterion with its window and its too-few-cases rule, the verb and the loop-report line that read it, named program-decided findings with a stable fingerprint, the facts of a repeated block, the link to an issue filed under the catch-all cause, and the privacy rule with its canary.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/gate-judgement-files.spec.md` (GJF-B1 changed to keep every grade that is not met, of any severity; GJF-B2 and GJF-B3 follow it; GJF-B10 keeps the first grades a re-read replaced, marked `replaced`) and `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` (JDG-B23 changed: the `reread` of the `judgement` record holds `first`, the first statuses, so the table can count a re-read's change from run records alone)
- G2: `plugins/tempergraph/docs/specs/judge-behaviour-counts.spec.md` (JBC-B1 to JBC-B11, JBC-B15, JBC-B18): a new spec, beside FBK-B11 and not in it, because FBK counts labels per binding and this counts runs per criterion; it defines graded, the five statuses, the six faults, the fault share, the window and the too-few-cases rule
- G3: `plugins/tempergraph/docs/specs/judge-behaviour-counts.spec.md` (JBC-B1 names the verb `report --judges`; JBC-B12 labels it a count from runs; JBC-B13 leaves `evals bar` unchanged; JBC-B14 is the loop report's three largest shares; JBC-B16 and JBC-B17 state no text, no model, no host and the time). The loop report's owner is `improvement-data.spec.md` (IMD-B22), not `loop-report-fields.spec.md`, which covers the report sent upstream; the new member is stated in the spec that owns its figure, as CRV-B16 does for `clusters`, so IMD-B22 and IMD-B29 are untouched
- G4: `plugins/tempergraph/docs/specs/gate-judgement-files.spec.md` (GJF-B11: `the judge gave none` against `not recorded`; GJF-B12: `status --detail` holds every grade that is not met, in the pause block and in each judged attempt) and `plugins/tempergraph/docs/specs/stop-document-full.spec.md` (SDF-B12: `why --full` holds them whole). `run-detail-document.spec.md` is left as it is, because it has no room under 30 KB (a first draft of the rule there put it at 32,518 bytes); `judge-unopened-places.spec.md` is not edited, because JUO-B7 and JUO-B10 stay the unread-place pause's own files
- G5: `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md` (JFF-B1 to JFF-B4): a new spec, because `friction-causes.spec.md` (30,190 bytes) and `friction-filing-decisions.spec.md` (30,717 bytes) have no room under the 30 KB limit; JFF-B4 states the attribution rule by FFD-B7's pattern and links FFD-B7 and FFD-B17
- G6: `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md` (JFF-B5 to JFF-B9): the digest, the files, the answer's operator reason, no verdict on a side, and the cluster's sums
- G7: `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md` (JFF-B11 the link rule, JFF-B10 the catch-all findings that keep their fingerprint); no decision record, because the matching of ISS-B7 and the decisions behind it are not changed
- G8: `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md` (JFF-B12, with JFF-AC7's canary) and `plugins/tempergraph/docs/specs/judge-behaviour-counts.spec.md` (JBC-B16); `loop-issue-text.spec.md` is not edited because LIT-B1 to LIT-B5 are about the first line, `@` and a cause detail that is not an id, and the general rule is FRC-B18 and SEC-B9, which JFF-B12 links
- G9: `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md` (JFF-B10 extracts the catch-all causes `gap_escalation` and `escalation:<reason>`, read in `improve/causes.py`); the verdicts of an UNVERIFIABLE or PARTIAL blocker and of a warning are already stated by JDG-B13, JDG-B26 and JUO-B5 and are not written again

## Uncertainties closed

- U1: Assumed: the window is the one `report` takes (`7d`, `24h`, `30d`, `all`, default `30d`: `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` line 44 and OBS-B15), and a figure whose denominator is under `judge_counts.min_cases`, default 10, shows `too few cases` and no percentage (JBC-B9, JBC-B11). The 10 follows `rate.min_runs` (CRV-B7 in `plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md`, lines 79-81 and 167) and the limit is a named parameter with provenance as IMD-B23 asks. If wrong: the default window and the number are values in JBC-B9, JBC-B11, JBC-AC1 and JBC-AC5 only
- U2: Assumed: the read verb is `report --judges <workflow>`, a mode of `report` beside `--risk <workflow>` (`cli/observe_cli.py` lines 43-51 and `plugins/tempergraph/docs/specs/judge-model-by-risk.spec.md` line 84), not a new verb: `VERBS` in `cli/main.py` lines 36-40 is a closed list with help groups (CLI-B28), and `evals` groups calibration, which these counts are not (JBC-B12, JBC-B13). If wrong: the name changes in JBC-B1, JBC-B11, JBC-B12, JBC-B16, JBC-B17 and the help text, and no figure changes
- U3: Answered: "the files it names" is the files a finding cites as JUO-B1 reads them (`plugins/tempergraph/docs/specs/judge-unopened-places.spec.md`, lines 32-38) and "a later gate contradicted a met grade" is the gate escape of OBS-B15 (`plugins/tempergraph/docs/specs/observability-and-cost.spec.md`, line 128). Assumed: "fault share" is the share of graded judgements that at least one of the six figures counts, each once (JBC-B10, taken from A3 of the triage note), and a flip is JBC-B6 with the rule that a grade citing no file is not a flip and is not in the denominator. If wrong: JBC-B6 and JBC-B10 are rewritten and JFF-B2 follows, because it takes its definition from JBC-B6
- U4: Answered: no accepted record covers kept evidence or the catch-all cause. `plugins/tempergraph/docs/adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md` (lines 53-55 and 74) decides that a run only flags a criterion and changes none; this change keeps, counts and files and changes no criterion, grade, verdict or route, so no criterion conflicts with it and no record is written. The records on matching (`a-closed-loop-issue-mutes-its-fingerprint-or-links-a-regression.adr.md` line 17, `one-loop-issue-per-cause-read-from-the-label-list.adr.md` line 25) are not changed: JFF-B11 adds lines to match on and keeps their rules
- U5: Answered: the word is on the ledger row of the answer (CLI-B24, `plugins/tempergraph/docs/specs/decision-reasons.spec.md`, lines 14-19) and `plugins/tempergraph/engine/src/tempergraph/improve/pause_facts.py` (lines 102-113) reads it, giving `not given` for a row with none; a person may give none (CLI-B30). JBC-B7 and JFF-B7 count `not given` inside the denominator and `not answered` for a pause no decision answered
- U6: Answered: the writer keeps failing blockers only and an empty text as an empty string (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 2693-2720), so a grade kept before this change cannot say whether the judge left a field empty. GJF-B11 reads such a field `not recorded` and JBC-B15 leaves a judgement with no `first` statuses out of the re-read denominator under `not recorded`; no record is migrated
- U7: Assumed: the catch-all finding of a pause is still made beside the named findings (JFF-B10), and a named finding matches the issue of that catch-all finding by its fingerprint and cause key as well as by its own (JFF-B11), for an open issue, a mute and a regression link alike. Read: `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` lines 1544-1551 (`_match_open`), ISS-B7 and `improve/causes.py` lines 580-593. If wrong: should the catch-all finding stop, a fix record of its fingerprint would read "not seen again" (FFR-B12) for a fault that goes on under the named cause, and JFF-B10 and JFF-B11 are rewritten

## Changed documents

- `plugins/tempergraph/docs/specs/judge-behaviour-counts.spec.md`: new
- `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md`: new
- `plugins/tempergraph/docs/specs/gate-judgement-files.spec.md`: edited (Purpose, GJF-B1, GJF-B3, new GJF-B10, GJF-B11 and GJF-B12, GJF-AC1, new GJF-AC6 to GJF-AC8, one `Depends on` row and one `Does not own` row)
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md`: edited (JDG-B23, its first scenario and JDG-AC15)
- `plugins/tempergraph/docs/specs/stop-document-full.spec.md`: edited (new SDF-B12 and SDF-AC13, one `Depends on` row)
- `plugins/tempergraph/docs/specs/README.md`: edited (one line for each new spec, as its first paragraph asks)

## Decisions

- The triage note lists no owner decision (`Owner decisions: None`), so no `answered` or `default taken` line applies. The prompt carried neither a conversation value nor owner answers (both were left unfilled) and no pause was made, so each question the reading could not answer is closed above as `Assumed:` with its cost
- The word "a few seconds" of criterion 4 is read as 5 seconds on a state root of 5,000 `judgement` records (JBC-B17); the size comes from the 4,723 records of the task's survey

## Architectural behaviours

- EWB-B2: met. The table, the causes and the findings take gate and criterion ids from the records at run time; the specs name no workflow, unit or criterion of a package
- EWB-B6: met. The need is stated as a general engine capability in two specs that name no workflow

## Inferred behaviours

- JFF-B10: read in `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` lines 580-581 and 592-593 (the final branch gives `escalation:<reason>`); the task asks only for the named causes. It is the existing behaviour that G9 and criterion 7 need stated
- JBC-B6, the part that a grade citing no file is not a flip: a design rule of this run, from JUO-B1 (a finding that cites no file has nothing to compare)
- JBC-B9 and JBC-B11, the default minimum 10 and the default window `30d`: neighbouring CRV-B7 (`cause-rates-by-version.spec.md` lines 79-81) and OBS-B15
- JBC-B15, JBC-B18 and the ties of JBC-B10: the rule of CON-B1 (a missing fact is never zero) and the task's "largest fault share first"; the tie order is this run's
- JBC-B17: the task's "a few seconds on a store of this size", taken as 5 seconds on 5,000 records
- JFF-B7, the words `not given` (as FRC-B13 writes it) and `not answered`: read in `improve/pause_facts.py` lines 96 and 112-113; `not answered` is this run's word for a pause no decision answered
- JFF-B8: criterion 6 asks that the finding carry what a program can tell and no more; the member list is the rule
- GJF-B12 and SDF-B12: criterion 1 asks that `status --detail` and `why --full` show them; GJF-B12 sits in the judgement-files spec because the run detail document spec is at its size limit

## Open questions

- Criterion 6 names three sides, the request, the judge and the step, and the engine records six operator words (CLI-B24), none of which is "the step". The finding holds the recorded words as they are (JFF-B7) and groups none. Options: a) hold the six words as recorded; b) group them into request (`request`), judge (`judge_error`) and the others. Until answered: a

## Left to the plan

- U8: what a pause shows for a grade whose record predates the change: the specs say `not recorded` (GJF-B11, JBC-B15); the plan settles the line the text form of `why` and the pause block print
- The form of a kept grade in `evidence/judgements/<unit>/<visit>.<attempt>.json`: the proposed design keeps the non-blocker grades under a second key; the plan settles the keys, `schema_version`, how a replaced first grade and the judge's silence are marked, and that `judgement_files.py` still reads the blockers it reads
- Which run record gives "a file changed between two attempts or visits" for a flip (JBC-B6, JFF-B2) and a repeated block (JFF-B6): the `judgement` record's `cited` holds counts of blockers only (JUO-B8) and `head_commit` and `dirty` say nothing of a file; the plan decides the fact to record, and a kept grade pruned after 90 days (IMD-B14) reads `not recorded`
- The statuses the table reads: `statuses` of the `judgement` record hold the criteria a judge graded with their number and the criteria a check decided without one (`run/judging.py` lines 461-463); JBC-B1 leaves the check's out
- Where a flip is found (at the segment's exit, as FRC-B10 is) and how a flip is paired across visits, items of a mapped unit and a retry that pauses
- The type of the four new cause codes' detail (an id, like `judge_blocked`; `improve/causes.py` lines 32-37, LRF-B9), their fixed remedies, and their entry in the filing code's list of causes that name a failing thing (`improve/filing.py` line 45): JFF-B1 gives them `failed`, so FFD-B17 already admits them
- Where a program-decided finding leaves the friction judge's path (`improve/filing.py` lines 313-346) and what the loop records for a finding it did not ask about (SIL-B35, SIL-B36)
- The extra fingerprint and cause-key lines for JFF-B11 in `_match_open` and in the closed-issue match (`improve/filing.py` lines 1544-1551 and 1889-1897), and whether the matching by cause token in `cause-prebinding.spec.md` line 37 and `cause-bindings.spec.md` line 108 follows
- Whether the reading folder of a cluster whose cause is one of JFF-B1 or JFF-B2 gets judgement files: GJF-B2 and GJF-B6 read a cause that names a criterion by FRC-B19 (`judge_blocked:<criterion id>`) alone, so these four causes name none for them until a spec says so
- The registration of `judge_counts.min_cases` beside `rate.min_runs` in `improve/params.py` lines 84-86 and its provenance line in the output (IMD-B4), and the JSON names of the figures of a row (`graded`, `statuses`, `unsure`, and the others), which the specs leave to the plan except `judge_faults` and `repeat_facts`
- "flip" is already a calibration word (`improve/calibration.py` lines 712-723 and 765, `flip_rate`: a status that differs across repeats of a case); the plan keeps the new figure's key apart from it
- The timing method of JBC-AC9 (a fixed bound on a fixture of 5,000 records; RDD-AC2 times against the parse of the same log), the one `added` note in `0.13.0.json` at the next free id (A4), and the canary fixtures of JFF-AC7
- `friction-causes.spec.md`, `friction-filing-decisions.spec.md` and `run-detail-document.spec.md` hold no room under 30 KB, and `judge-and-verdict.spec.md` about 200 bytes: a later change to any of them splits it first; `no_place` also falls to `escalation:<reason>` and is not stated by JFF-B10, which holds the three reasons the named findings link to

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/judgement_files.py` (lines 74-126): reads the kept JSON and builds the session files and the index (GJF-B2 to GJF-B5); a change of the kept file must keep it reading
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 714-736): `_add_evidence` reads the kept blockers into the run detail document; GJF-B12 adds the grades beside them
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (lines 274-299): the repeat words read `judgement` records' blockers and marks, a second reader of the records the table reads
- `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` (lines 295-318): reads `judgement` records per gate, a reader a table could share
- `plugins/tempergraph/engine/src/tempergraph/observe/report.py` (lines 291-309): counts per-criterion UNVERIFIABLE and gate escapes for OBS-B15
- `plugins/tempergraph/engine/src/tempergraph/improve/digest.py` (lines 315 and 480-489): the changed paths of an attempt's judge, the nearest record of "a file changed"
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 295-353): builds the pause's `blockers` and `not_opened`
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 1681-1691): writes the ledger row with `operator_reason`
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 36-65 and 1603-1618): the verb list, the help groups and the dispatch table

## Reading list

- `plugins/tempergraph/docs/specs/judge-behaviour-counts.spec.md` (JBC-B1 to JBC-B18, JBC-AC1 to JBC-AC9): the table, its figures, its window, the verb and the loop report line the plan builds
- `plugins/tempergraph/docs/specs/judge-fault-findings.spec.md` (JFF-B1 to JFF-B12, JFF-AC1 to JFF-AC7): the named causes, the attribution, the repeat facts, the link to the catch-all issue and the canary
- `plugins/tempergraph/docs/specs/gate-judgement-files.spec.md` (GJF-B1, GJF-B2, GJF-B3, GJF-B10, GJF-B11, GJF-B12, GJF-AC1, GJF-AC6, GJF-AC7, GJF-AC8): what a run keeps and the detail document shows
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` (JDG-B13, JDG-B17, JDG-B19, JDG-B23, JDG-B25, JDG-B29, JDG-AC15): the verdict, the re-read and the `judgement` record
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B15, RDD-B22): the clip and the `pause` block that GJF-B12 adds `grades` to; the spec is at its size limit and is not edited
- `plugins/tempergraph/docs/specs/stop-document-full.spec.md` (SDF-B5, SDF-B12, SDF-AC13): the grades in `why --full`
- `plugins/tempergraph/docs/specs/judge-unopened-places.spec.md` (JUO-B1, JUO-B3, JUO-B5, JUO-B8): the files a grade cites and the unread-place pause
- `plugins/tempergraph/docs/specs/repeated-block-pause.spec.md` (RBP-B1, RBP-B2, RBP-B5): the repeated-block pause and its payload
- `plugins/tempergraph/docs/specs/friction-causes.spec.md` (FRC-B13, FRC-B18, FRC-B19): how causes are made and read no text
- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B7, FFD-B17, FFD-B20): the pattern-rule precedent and the failing thing
- `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B3, ISS-B4, ISS-B7): the match of a finding to an issue
- `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B22, IMD-B23, IMD-B27, IMD-B29, IMD-B30): the loop report and its parameters
- `plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md` (CRV-B7, CRV-B16, CRV-AC6): the too-few rule and the per-workflow member precedent
- `plugins/tempergraph/docs/specs/observability-and-cost.spec.md` (OBS-B15): the `report` verb, its window and the gate escape
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B15, JCL-B16, JCL-B18): the bar the counts leave unchanged
- `plugins/tempergraph/docs/specs/decision-reasons.spec.md` (CLI-B24, CLI-B30, CLI-B35): the operator reason of an answer
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 442-508): `derive` builds `statuses`, notes and blockers
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 2465-2490, 2562-2585, 2693-2720): the re-read, the `judgement` record and the writer of kept evidence
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (lines 32-37, 541-546, 580-593): the causes of a judgement and of a pause
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 45, 302-346, 1544-1551): the failing thing, the judged path and the match
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (lines 153-154): the fingerprint
- `plugins/tempergraph/engine/src/tempergraph/improve/pause_facts.py` (lines 82-121): the answer of a pause and its operator reason
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 109-230): where the per-workflow line sits
- `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 43-51, 214-240): the `report` options and `report --loop`
