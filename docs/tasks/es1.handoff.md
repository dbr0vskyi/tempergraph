# Hand-off: es1

## Problem

Paid measurements (eval suites, seed gradings, scorings) lose what they paid for when they are interrupted, drop the judges' reasons and the material a person needs to grade, and report a state of `measured` that does not tell what was graded. Each suite trial also starts loop sessions that no figure counts.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/live-measurements.spec.md` (LVM-B1, LVM-B5, LVM-B6, LVM-B7), with `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B8, EVS-B40)
- G2: `plugins/tempergraph/docs/specs/live-measurements.spec.md` (LVM-B9 to LVM-B12)
- G3: `plugins/tempergraph/docs/specs/live-measurements.spec.md` (LVM-B13)
- G4: `plugins/tempergraph/docs/specs/live-measurements.spec.md` (LVM-B2, LVM-B3, LVM-B4)
- G5: `plugins/tempergraph/docs/specs/live-measurements.spec.md` (LVM-B17 to LVM-B19), with EVS-B16
- G6: `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B22, LOS-B7)
- G7: `plugins/tempergraph/docs/specs/executor-interface.spec.md` (EXI-B31)
- G8: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B41, EVS-AC23) and LVM-B14; SIL-B9 links the rule
- G9: `plugins/tempergraph/docs/adr/review-depth-follows-mode-and-signals-outside-eval-trials.adr.md`, a pointer line in the record it replaces, the link in `plugins/tempergraph/docs/specs/session-review.spec.md`, EVS-B41 and SIL-B9
- G10: `plugins/tempergraph/docs/specs/live-measurements.spec.md` (LVM-B15, LVM-B16), because the seed-grading spec has no room
- G11: `plugins/tempergraph/docs/specs/author-verify-report.spec.md` (AVR-B4 to AVR-B9)
- G12: `plugins/tempergraph/docs/specs/case-workspaces.spec.md` (CWS-B1 to CWS-B8), EVS-B30 in `plugins/tempergraph/docs/specs/eval-step-cases.spec.md`, PKG-B13 in `plugins/tempergraph/docs/specs/workflow-package.spec.md`
- G13: `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B32, JCL-B26), CWS-B9

## Uncertainties closed

- U1: Assumed: a run is running while a process runs it, so `evals report` shows its unfinished suites `running` and a continuation of it is refused, as a running thread is (`plugins/tempergraph/engine/src/tempergraph/run/runner.py`, lines 966-971); a seed record reads `interrupted` from before the grading's first judge session until it finishes. If wrong: a second command repeats paid trials of a live run, or a reader takes a live grading for a dead one
- U2: Assumed: only a change of a planned case, or of the prompt, model or judge of what the run measures, refuses (each planned unit of a `step` run, each unit and the outcome judge of a `workflow` run, each planned gate's judge of a `judge` run); a changed check, tool list, script or executor version does not, an added case does not run, role, unit, trial count and executor are the run's own, and the cap is the continuation's when given (LVM-B9 to LVM-B11). If wrong: a continued run mixes trials graded under different conditions in one figure
- U3: Answered by the orchestrating agent, not confirmed by the owner: b, one judge session is the finished unit of a `judge` suite, gates and levels keeping their rows and reading partial while sessions are missing (LVM-B2, LVM-B8, LVM-B9)
- U4: Answered by the orchestrating agent, not confirmed by the owner: a, a general `installed_files` declaration in the manifest, with no package changed here (CWS-B1, CWS-B2, PKG-B13). The engine cannot tell without guessing that a package installs files and declares none, so no validation message names one
- U5: Answered by the orchestrating agent, not confirmed by the owner: c, only scores of packages that declare installed files read stale, from the declaration on and after an edit of a file (JCL-B32, JCL-B26, CWS-B9), so criterion 7's earlier score is one of such a package
- U6: Assumed: calibration cases, seeds and step trials hold the files; a step trial commits its repository from the case's `workspace/` (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 502-583), so files placed first are no change, while assertions and checks read the folder as it is, as in a run; a workflow trial runs in the real repository. If wrong: an installed file satisfies an assertion that the step's own work should have
- U7: Assumed: `evals run` of the live kinds, `evals score` and seed grading are the live measurements; `evals bench run`, the trial of `author verify` and judge replays keep their behaviour. If wrong: those commands lose or hide paid results as the suites did
- U8: Assumed: over a wait of twenty seconds or more on one session, processor time of the engine's own process of at most a twentieth of the wait (EXI-B31); the reading did not find where the measured 1.3 minutes go: the launcher wakes every 0.05 s (`plugins/tempergraph/engine/src/tempergraph/executors/launcher.py`, lines 150-282), the run log writes per event (`plugins/tempergraph/engine/src/tempergraph/run/log.py`, lines 448-490) and a sampler lists processes every 10 s (`plugins/tempergraph/engine/src/tempergraph/run/resources.py`). If wrong: the bound is too loose to help or too tight for a verbose session
- U9: Assumed: a seed grading that stops before it reached every seed pair reads `interrupted`, written before its first session so that a killed one leaves it; `not_measured` means there was no seed grading or no seed pair to reach; `measured` and `partly_measured` still tell the trial rung when every pair is as expected, a criterion with no seed reading `partly_measured`; and pairs graded otherwise have a status of their own (AVR-B5 to AVR-B8). If wrong: the closed set, the closing line and the record are rewritten

## Changed documents

- `plugins/tempergraph/docs/specs/live-measurements.spec.md`: new
- `plugins/tempergraph/docs/specs/case-workspaces.spec.md`: new
- `plugins/tempergraph/docs/specs/README.md`: two index lines
- `plugins/tempergraph/docs/specs/eval-suites.spec.md`: EVS-B4, EVS-B8, EVS-B16, EVS-B40, EVS-B41, EVS-AC4, EVS-AC23, rows of Depends on and Does not own
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: SIL-B9, one row of Depends on
- `plugins/tempergraph/docs/specs/runs-without-a-final-exit.spec.md`: SIL-B29 calls a lost runner's segment an exit, so SIL-B9 says whether it is final
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md`: one Depends on row
- `plugins/tempergraph/docs/specs/session-review.spec.md`: the record named in Purpose
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md`: LOS-B7, LOS-B22, LOS-AC8, one row of Depends on
- `plugins/tempergraph/docs/specs/executor-interface.spec.md`: EXI-B31, EXI-AC18
- `plugins/tempergraph/docs/specs/author-verify-report.spec.md`: AVR-B4 to AVR-B9, AVR-AC7 to AVR-AC11, Purpose (which defines a seed pair), one row of Depends on
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: JCL-B14, JCL-B26, JCL-B32, JCL-AC26, one row of Depends on
- `plugins/tempergraph/docs/specs/eval-step-cases.spec.md`: EVS-B30, one row of Depends on
- `plugins/tempergraph/docs/specs/workflow-package.spec.md`: PKG-B13 names `installed_files` and no function, one row of Depends on
- `plugins/tempergraph/docs/adr/review-depth-follows-mode-and-signals-outside-eval-trials.adr.md`: new
- `plugins/tempergraph/docs/adr/review-depth-follows-the-improvement-mode-and-named-signals.adr.md`: one pointer paragraph under the title
- `plugins/tempergraph/docs/adr/README.md`: the new record and the replaced one's status

## Decisions

- G9: answered a, by the orchestrating agent: a trial of an eval suite starts no loop session, a person can still ask for a review of a kept thread, and a new record replaces the one on review depth. That record's status field and the record index say `proposed`; `decision.rule.md` counts a record the base branch holds, and no record there replaces, as accepted whatever its status text says, so it was handled as accepted
- U3: answered b
- U4: answered a
- U5: answered c
- The four answers (G9, U3, U4, U5) were given by the orchestrating agent. The owner has not confirmed them
- What a paid measurement keeps and the files a case's workspace holds are two new specs, because the specs that own the neighbouring rules have little or no room (U11)

## Architectural behaviours

- EWB-B1: met. The engine places only the files a manifest declares (CWS-B1)
- EWB-B2: met. No new behaviour or criterion names a workflow, unit or criterion of a package, and the criteria use engine fixtures
- EWB-B6: met. The declaration is a mechanism any package can use, tested with a package that declares files and one that declares none (CWS-AC1, CWS-AC2)

## Inferred behaviours

- EVS-B41, its part on a version's first final exits: follows from the record that replaces the one on review depth; the criterion asks only that a suite trial start no session. The counts of final exits read trials too today (`plugins/tempergraph/engine/src/tempergraph/improve/review.py`, lines 103-108; `plugins/tempergraph/engine/src/tempergraph/improve/lenses.py`, lines 50-53)
- LVM-B7 and LVM-B12: from the assumption of U1; a running thread is refused the same way (`plugins/tempergraph/engine/src/tempergraph/run/runner.py`, lines 966-971)
- LVM-B3, its part on trial material: the publish boundary SEC-B9; the task asks it for the kept reasons only
- CWS-B2: its part on absolute paths and `..` follows PKG-B13's rule for `step_files`; refusing `.git` and `.tempergraph` is new, after the engine leaving both out of a case workspace it builds from a run (`plugins/tempergraph/engine/src/tempergraph/author/trial.py`, line 388)
- CWS-B5 to CWS-B8: read in `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 502-571) and `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 262-276, 2439-2544); criterion 7 asks the spec to say what differs
- CWS-B9: from SCF-B19, which keys a seed pass by the judge's binding; the code takes named parts of it (`plugins/tempergraph/engine/src/tempergraph/author/trial.py`, lines 74-85), so the installed files need naming. The answer on U5 speaks of scores only
- LVM-B4, its part on risk levels: JRK-B9 (`plugins/tempergraph/docs/specs/judge-model-by-risk.spec.md`) keeps a score per level. Its part on unfinished runs: from LVM-B2, which keeps each session as it ends
- LVM-B13, the status of a judge session: read in `plugins/tempergraph/engine/src/tempergraph/author/trial.py` (lines 174-183); a session gives a status per criterion and none of its own

## Open questions

- None

## Left to the plan

- The command or flag that continues a run, the command that prints the reasons and the words of the new `measured` states (U10)
- Which specs hold the new rules, settled by two new specs (U11)
- How a count of final exits tells an eval suite trial from a proposal's trial, both being of origin `trial`; and a suite trial's thread that a person resumes
- A package with no `authoring.json` records no seed pass
- The `seeds_shown` of an interrupted grading is lost, while progress lines showed the statuses
- Printing the reasons of holdout cases shows them to a person who edits the gate (JCL-B11): whether the reading command marks them
- What the reading command prints when no record is kept, never graded or pruned
- Two measurements or continuations of one run at once; continuing a finished or unknown run id
- Which run a report takes as latest when an older one is continued after a newer run
- A judge record pruned before a continuation: whether that session is graded anew
- `store usage` leaves `evals/` out of its sizes today: whether it counts kept records
- `needs_person` rows written before this change hold no material and read as gone; whether `evals grade` also refuses such a row
- A case built from a trial's workspace may take installed files as its own (`plugins/tempergraph/engine/src/tempergraph/author/trial.py`, lines 359-394)
- A grading that ends with the content the record held before: whether `authoring.json` keeps its earlier `verify.at` (AVR-B3)
- Whether step and workflow results bind the installed files (`suites.py`, lines 306-336), and whether the content digest holds them (VER-B15)
- An `installed_files` glob that matches nothing, two entries that place one file name in a folder, and a file where a folder is needed
- A package that drops its `installed_files` declaration: whether its earlier scores read stale
- An installed file edited between the parts of a run: LVM-B11 refuses a changed case, prompt, model or judge and says nothing of it
- The number of judge sessions a seed grading plans, which its progress lines state: today it is not known before the gates are built one by one (`plugins/tempergraph/engine/src/tempergraph/author/trial.py`, lines 130-162)
- A process that waits on several sessions at once: EXI-B31 speaks of one
- Graduation (EVS-B8) from the trials of an interrupted run
- The package that installs rule files needs the declaration in a change of its own; files it generates are not its package files and no declaration covers them
- One change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id at the run's base

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 639-712): hands a finished run to the loop
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (lines 345-397): computes the lenses at a final exit
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (lines 89-108): `auto` plans `full` for a trial, and probation counts final exits from the ledger
- `plugins/tempergraph/engine/src/tempergraph/improve/lenses.py` (lines 50-95, 140-150): the periodic turns count the same rows
- `plugins/tempergraph/engine/src/tempergraph/improve/aims.py` (lines 231-253): aim warnings read finished runs by exit code
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 143-231): writes the hand-over ticket
- `plugins/tempergraph/engine/src/tempergraph/improve/lost.py` (line 140): a lost runner's run goes to the loop
- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 277-298): proposal trials share origin `trial` and keep their behaviour
- `plugins/tempergraph/engine/src/tempergraph/improve/promotion.py` (line 334): reads the suite report's states
- `plugins/tempergraph/engine/src/tempergraph/improve/harvest.py` (line 214): runs a judge session on a case
- `plugins/tempergraph/engine/src/tempergraph/improve/bench.py` (lines 276-326): runs workflow trials with rows of its own
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 262-276, 2439-2544): what a run's judge is given
- `plugins/tempergraph/engine/src/tempergraph/executors/launcher.py` (lines 150-282): the loop that waits on a session
- `plugins/tempergraph/engine/src/tempergraph/package/manifest.py` (lines 112-243): reads manifest fields and warns on unknown ones
- `plugins/tempergraph/engine/src/tempergraph/store/logs.py` (lines 201-320): prune, usage and export
- `plugins/tempergraph/skills/author/SKILL.md` (line 67): lists the words of the closing line
- `plugins/tempergraph/skills/author/references/approve-scaffold-verify.md` (line 38): explains them to a person

## Reading list

- `plugins/tempergraph/docs/specs/live-measurements.spec.md` (LVM-B1 to LVM-B19): the behaviours of recording, continuing, reasons, progress, cost, seed passes and waiting trials
- `plugins/tempergraph/docs/specs/case-workspaces.spec.md` (CWS-B1 to CWS-B9): installed files and how a case's judge differs
- `plugins/tempergraph/docs/specs/author-verify-report.spec.md` (AVR-B4 to AVR-B9): the `measured` states and closing line
- `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B4, EVS-B8, EVS-B16, EVS-B40, EVS-B41): the suite rules that changed
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B14, JCL-B26, JCL-B32): the score binding and stale reasons
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B7, LOS-B22): where kept records live and how long
- `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B9): which exits are final
- `plugins/tempergraph/docs/specs/executor-interface.spec.md` (EXI-B31): the processor-time bound
- `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (EVS-B30): the step trial's repository
- `plugins/tempergraph/docs/specs/judge-model-by-risk.spec.md` (JRK-B9): the score kept per risk level, which LVM-B4 reads
- `plugins/tempergraph/docs/adr/review-depth-follows-mode-and-signals-outside-eval-trials.adr.md` (Current state, Decision): why a suite trial has no final exit
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 639-712, 966-971): the handover to the loop and the running refusal
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (lines 89-108): review depth and probation
- `plugins/tempergraph/engine/src/tempergraph/improve/lenses.py` (lines 50-95): the counts of final exits
- `plugins/tempergraph/engine/src/tempergraph/executors/launcher.py` (lines 150-282): the wait on a session
- `plugins/tempergraph/engine/src/tempergraph/package/manifest.py` (lines 112-243): where the new declaration is read
- `plugins/tempergraph/engine/src/tempergraph/store/logs.py` (lines 201-320): prune and usage
- `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 495-869): run, trials, rows, report and grade
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 394-465, 502-636, 877-958): binding, judge session, score and stale words
- `plugins/tempergraph/engine/src/tempergraph/author/trial.py` (lines 56-197): seed keys, grading and passes
- `plugins/tempergraph/engine/src/tempergraph/author/verify.py` (lines 235-413): `measured`, the closing line and the record
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 54-65, 262-308, 525-546): `evals run`, `report` and `score` output
- `plugins/tempergraph/engine/src/tempergraph/cli/author.py` (lines 234-282): `author verify` text and JSON
