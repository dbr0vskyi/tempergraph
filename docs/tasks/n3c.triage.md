# Triage: n3c

## Task

`batch-queue/tasks/n3c-a-grader-trial-keeps-its-case-set-and-says-what-it-lost.md` (issue #590, follow-up of n3): a grader trial scores the package's case set from before the patch and says which cases the patch left unscorable, records a digest of the cases it used, and the withheld `evals/` of a proposer session comes back whole.

## Acceptance criteria

1. The pairs of a grader trial are the cases arm A scores on the package before the patch, the same for both arms. A case the patch makes unscorable for arm B (`labels_stale`, `invalid`) is not dropped silently: the trial record, the output of `improve trial` and its `--json` give the count and the case ids with the JCL-B12 reason, and the spec says the PRP-B19 count is made on the pairs that exist. A fixture drives `improve trial` on a person's grader patch that (a) rewords a criterion whose label a reviewed case holds, (b) renames a criterion id, (c) both, and shows the listed cases, the count, and the same pair set as for a patch that changes neither. MUST-FAIL: on the base these cases are absent from the record, so the test fails there; the report says how that was shown (the run may run one test file on the base commit). OWNER QUESTION, not settled here and not by the run: whether PRP-B19 should count a listed case as a loss, or bar `shown_better`. If the run finds that stating the treatment needs that, it states "listed, not counted" and says so in its report.
2. A grader trial record holds `case_set_digest` of the cases it used: those of the package before the patch, with the labels and the fixture they held then. It is equal for two trials of one package state whatever their patches, differs after a case of the package is relabelled, and is the digest `judge-calibration` computes for those cases. A fixture runs `improve trial` for two grader patches, one of which changes `evals/`, and a third after a relabel. MUST-FAIL: the key is absent on the base; same report demand. Producer trials, `noise_floor` and the digest `improve aa` writes are as on the base.
3. After a proposer session ends, in failure too, `evals/` in the worktree is as it was before the session: every file with its bytes and mode, a symlink to a file or to a folder as a symlink, an empty folder, and nothing the session wrote is overwritten (PCI-B2). A fixture drives `improve propose` with a stand-in session over a package whose `evals/` holds a symlinked file, a symlink to a folder and an empty folder, and shows a `drafted` proposal when the session edits only a brief, no path under `evals/` in its patch, and the judge's worktree holding the same entries. MUST-FAIL: on the base that proposal is `refused` with `evals_touched`; same report demand.
4. Everything else is as on the base: the refusals of PRP-B16 and PCI-B1 to PCI-B3, producer trials, `improve aa`, the record of a trial whose cases all stay scorable, proven by the existing tests unchanged, the n3 test file included. Existing tests that change are, by rule, only those that pin the absence of a field in a grader trial's record; each is listed in the report with its reason, and a change to any other existing assertion is a finding.

## Intent

- Goal: a grader proposal's trial is graded on one fixed, recorded case set, so a patch cannot quietly shrink what it is scored on, and the proposer's session leaves the package's `evals/` exactly as it found it.
- In scope: pairs of a grader trial taken from the unpatched package for both arms; listing (count, case ids, JCL-B12 reason) of cases unscorable for arm B in the trial record, in `improve trial` output and in its `--json`; `case_set_digest` in the grader trial record; faithful restore of `evals/` after the proposer's session (symlinks, empty folders, modes, bytes); spec text in `proposal-case-isolation.spec.md` (within 30,720 bytes) and at most a pointer line in `improvement-proposals.spec.md`; one change note in `0.12.0.json`; new tests carrying behaviour ids.
- Out of scope: #589, #598 to #600, #596, #597, #607, #618, #612 to #616; reads outside the tools; whether a person's patch may touch `evals/`; the cause-analysis session and `improve propose --patch` by an agent (`n3b`); changing the PRP-B19 decision rule; running the new tests on the base commit (done at the landing review).
- Assumptions:
  - A1: the engine change is generic and names no workflow (EWB-B2, EWB-B6), with engine fixtures only. If wrong: the suite's boundary check fails and the test moves out of the engine.
  - A2: "listed, not counted" is the treatment until the owner answers U1. If wrong: PRP-B19's count or bar is changed in a follow-up request.
  - A3: the digest is the one `case_set_digest` of `judge-calibration` over the unpatched usable cases (`improve/calibration.py`). If wrong: a second digest would have to be specified.
  - A4: the proposed design (take the set from `cal.usable` of the unpatched package; restore `evals/` by moving it back) is not binding. If wrong: no cost; the plan may choose otherwise.

## Existing documents

- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`: PCI-B2 (session given no `evals/` file), PCI-B4 (both arms scored on the cases before the patch) and PCI-AC4; says nothing of listing cases unscorable for arm B, of a digest in the record, or of how `evals/` is restored after the session. PCI-B6 states the restore only for `improve analyse`. The spec is 5,681 bytes.
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B5 (grader proposals scored on labels), PRP-B18 (trial record and arms; names the digest for a trial), PRP-B19 (decision counts out-of-sample non-tied pairs), PRP-B20; 199 bytes free.
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: JCL-B9 (gold case set; a label naming an undeclared criterion makes the case invalid), JCL-B12 (stale labels and fixtures), JCL-B14 (score).
- `plugins/tempergraph/docs/adr/paired-trial-on-a-fixed-case-set.adr.md`: accepted, replaced by no record; decides on out-of-sample non-tied pairs. No criterion contradicts it: criterion 1 leaves the count rule as it is and only lists the cases.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architecture spec.

## Architectural behaviours

- EWB-B2: meets. The criteria name no workflow, suite or command; the fixtures are engine fixtures.
- EWB-B6: meets. The need is stated as a mechanism of the improvement loop usable by any workflow.

## Uncertainties

- U1 scope: should PRP-B19 count a case listed as unscorable for arm B as a loss, or bar `shown_better`? The task says only the owner settles it. Shapes the wording of PRP-B19-facing behaviour (whether a spec line says "listed, not counted"). Route: owner
- U2 failures: when the session itself wrote a path under `evals/` ("nothing the session wrote is overwritten"), what is the final state of `evals/` and the proposal outcome, given that `evals/` should also be as before the session? Shapes the restore behaviour and its scenarios. Route: code
- U3 names: the field names of the listing in the trial record and in `improve trial --json`, and its human line in the output. Others read these. Shapes which names the spec states. Route: code
- U4 life cycle: what the record holds when arm A scores no case on the unpatched package, or when no case is unscorable (field absent, empty or zero). Detail for the plan; the existing record of a trial whose cases stay scorable is as on the base (criterion 4). Route: plan
- U5 data: which cases count as "the cases it used" for the digest when a case is unusable already before the patch (they are not in the set `cal.usable` returns). Detail; the digest is that of the usable unpatched set. Route: plan

## Gaps

- G1 spec update: a grader trial lists the cases the patch left unscorable for arm B, with count and JCL-B12 reason, and states that the PRP-B19 count is made on the pairs that exist; owner spec `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B4 states the case set but not the listing). Searched `docs/specs` for "unscorable", "labels_stale", "skipped" next to a trial: nothing. Findable
- G2 spec update: a grader trial record holds the case-set digest of the unpatched cases; owner spec `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PRP-B18 names the digest only for a trial in general, and the grader trial record carries none). Searched `docs/specs` for `case_set_digest`: only the PRP-B18 and JCL-B14 lines state a digest. Findable
- G3 existing behaviour: the proposer's worktree gets `evals/` back after the session (moved beside, restored by `rglob` and `copy2` in `propose`); owner spec `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B2; PCI-B6 states it for the analysis only). Searched `docs/specs` for "restore", "put back" and "evals/" near a proposer session: no behaviour states what is restored, and code reading in `improve/proposals.py` is required. Findable
- G4 decision needed: whether PRP-B19 counts a listed case as a loss or bars `shown_better` (U1). Owner spec `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`; the task keeps PRP-B19 as accepted and asks only for "listed, not counted". Owner decision

## Owner decisions

- U1: Should a case that the patch makes unscorable for arm B count as a loss in PRP-B19, bar `shown_better`, or only be listed?
  - Options: a) listed, not counted (the PRP-B19 count is made on the pairs that exist); b) counted as a loss; c) bars `shown_better` while any case is listed
  - Default: a
  - If wrong: a patch that makes labelled cases unscorable can still be `shown_better`; a follow-up request changes PRP-B19 and the record's treatment
- G4: Same question as U1, as the gap of `improvement-proposals.spec.md`.
  - Options: a) listed, not counted; b) counted as a loss; c) bars `shown_better`
  - Default: a
  - If wrong: same as U1; the spec line "listed, not counted" is rewritten and the decision code changes

## Route

- Deliver: code
- Route: discovery
