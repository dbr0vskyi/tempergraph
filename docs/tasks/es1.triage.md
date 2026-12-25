# Triage: es1

## Task

Source: `batch-queue/tasks/es1-a-paid-measurement-keeps-every-result-it-paid-for-and-says-truly-what-it-measured.md`. A paid measurement (eval suites, seed gradings, scorings) keeps every result it paid for as it goes, with the judge's reasons, can be continued after an interruption, and says truly what it measured. Engine only, under `plugins/tempergraph`. The task file also holds `## Measured` facts from the operator's machine, the files to read, a change note and the verify commands.

## Acceptance criteria

1. Each finished trial of `evals run`, of every live suite kind, is recorded when it ends, with its cost, before the next one starts. A suite run that was interrupted by any cause, a killed process included, reads as interrupted in `evals report`, with its finished trials, their number out of the planned number, and its cost; its rates are shown as partial and never as the suite's result.
2. An interrupted suite run can be continued: the finished trials are not run again, the cap counts what was already spent, and the continuation belongs to the same run id. It is refused when the case, the step's prompt, the model or the judge changed since, naming what changed.
3. A live measurement says where it is: a line for each finished trial or grading (which one, out of how many, its status, the cost so far) on the error output in the text form and nowhere in the JSON.
4. The reasons are kept. For every judge session of a seed grading and of a scoring the engine keeps, in the state root and never in the package, the grade of each criterion with the judge's evidence, place and fix, its confidence and remarks, the case, the round, the model and the digests its score binds to, under the retention and private modes of a run's evidence. A reading verb prints for a gate the pairs not graded as expected with these reasons. No text of it goes into the package, an issue or a pull request. A trial that waits for a person keeps what a person needs to grade it (what the step was given, what it returned, the files it changed, the judge's words), in the state root under the retention and private modes of a run, and `evals grade` and `evals report` say where to read it; a row whose material is gone says so and stops being offered for grading. The suite process waits on a session without spending processor time of its own beyond a stated small bound. A trial of an eval suite starts no session of the improvement loop (a trial of a proposal keeps what its own specs ask for), and the cost a suite reports holds every session it started.
5. An interrupted seed grading keeps the passes it earned: a later run regrades only what was not yet graded as expected twice, as it does after a complete one.
6. `measured` tells the truth: a closed set of states tells apart not graded at all, graded with every pair as expected, graded with pairs not as expected (with the two counts), and interrupted; the closing line and the package's record follow it. `ok` and the exit code keep their meaning.
7. A judge of a case gets what a judge of a run gets: the package's rule files are placed in the case's workspace the way a run's repository holds them, when the package installs any; a case that brings its own keeps its own; the spec says what else differs from a run and why. A score recorded before this change reads stale by a named reason.
8. Tests, generic and model-free, with stand-in executors, each failing at the base: a suite killed after the second of three trials (two rows, read as interrupted, continued to three with no trial repeated); a continuation refused after a changed prompt; a cap that spans both parts; a seed grading with one wrong pair (reasons readable, state with counts, record updated); a killed seed grading; a package with rule files (present for the judge) and one without. No test starts a live model session or pins a fixed change note id.
9. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: money spent on measuring a package's judges and steps buys results that survive, that a person can read the reasons of, and that the engine does not overstate
- In scope: recording each trial and grading as it ends; reading and continuing an interrupted suite run; progress lines; keeping the judge's reasons and the material of a waiting trial in the state root, with a verb to read the reasons; no improvement-loop session in an eval trial; keeping seed passes; the `measured` states; rule files in a case's workspace and the stale reason that follows; bounded processor time while waiting; generic tests; one change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (next free id at the run's base, `line` within 25 words and 200 characters)
- Out of scope: what a case holds; what a judge is told; the acceptance bar; trials of proposals; any workflow package; a proof that tests fail at the base (made at the landing review)
- Assumptions:
  - A1: the cost of an interrupted suite is at least the cost of its finished trials and of every other session whose cost the engine had learned. If wrong: a session killed before it reported usage has a cost nothing can recover, and criterion 4's "every session" needs an estimate
  - A2: "a trial that waits for a person" is a trial whose status is `needs_person`, the only status `evals grade` takes. If wrong: paused trials need kept material too
  - A3: a seed with one grading done at the interruption is graded twice again, because a pass is two gradings in a row. If wrong: a single finished grading is carried and one session is saved
  - A4: the engine names no workflow, so every new declaration or record is a general capability tested on engine fixtures. If wrong: nothing, `engine-workflow-boundary.spec.md` requires it
  - A5: the pairs not graded as expected are, for a scoring, those whose status differs from the case's label. If wrong: the reading verb serves seed gradings only

## Existing documents

- `plugins/tempergraph/docs/specs/eval-suites.spec.md`: suite kinds, live suites, cap and result rows (EVS-B14, EVS-B6), grader order, figures, the run, report and grade verbs (EVS-B18), bench runs; says nothing of interruption, continuation, progress or kept material
- `plugins/tempergraph/docs/specs/eval-step-cases.spec.md`: step cases and step trials (EVS-B10, EVS-B30, STC-B1 to STC-B16); a trial runs in a fresh repository made from the case's `workspace/`
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: scoring (JCL-B14), a score record with no text (JCL-AC6), what a score holds (JCL-B25), the reasons a score is stale (JCL-B26)
- `plugins/tempergraph/docs/specs/author-verify-report.spec.md`: `measured` and the closing line (AVR-B4), records left untouched when unchanged (AVR-B3)
- `plugins/tempergraph/docs/specs/blueprint-and-scaffold.spec.md`: rung 8 judge seeds, `seeds_passed` and its key (SCF-B19)
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md`: state-root layout and the retention rule (LOS-B16)
- `plugins/tempergraph/docs/specs/security.spec.md`: the publish boundary is a file boundary (SEC-B9)
- `plugins/tempergraph/docs/specs/workflow-package.spec.md`: what a package declares, `step_files` among it (PKG-B13); no declaration of files installed into a repository was found
- `plugins/tempergraph/docs/specs/session-review.spec.md`: review plan and depth (SRV-B13, SRV-B14)
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural; the engine learns of a package only from its declarations (EWB-B1, EWB-B2, EWB-B6)
- `plugins/tempergraph/docs/adr/review-depth-follows-the-improvement-mode-and-named-signals.adr.md`: dev mode and probation read sessions at each final exit; no record replaces it
- `plugins/tempergraph/docs/adr/eval-graders-in-a-fixed-order-of-trust.adr.md`: code, then accepted judge, then person
- `plugins/tempergraph/docs/adr/the-loop-judges-the-findings-of-earlier-pauses-at-every-final-exit.adr.md`: which findings a loop is handed; not contradicted

## Architectural behaviours

- EWB-B1: meets. What rule files a package installs is read only from what the package declares
- EWB-B2: meets. Criterion 8 and the task ask for engine source and tests that name no package, unit or criterion
- EWB-B6: meets. Criterion 7 is a mechanism any package can use, tested with a package that has rule files and one that has none

## Uncertainties

- U1 life cycle: how does a reader tell a suite run or seed grading that is still running from one that was interrupted, and is a continuation of a running one refused? Shapes what `evals report` shows and when continuation is allowed. Route: code
- U2 data: what counts as a change that refuses a continuation: the case's files, cases added or removed, the step's check or tools, the executor, the engine's judge instructions, another `--trials`, `--role`, `--unit` or `--cap`; and does the cap of the continuation replace the first one? Shapes the refusal and cap behaviours. Route: docs
- U3 terms: in a `judge` suite, whose rows are one per gate and level from a whole scoring, what is the "finished trial" that is recorded, counted and not run again? Shapes the record and continuation behaviours of that kind. Route: owner
- U4 dependencies: how does the engine know which files a package installs into a repository and where, given that a package does this today in its own first unit and `step_files` names no target? Blocks the rule-file behaviour of criterion 7. Route: owner
- U5 life cycle: does every earlier score read stale, or only scores of packages that install rule files, and does a later change of a rule file make a score stale? Shapes the staleness behaviour. Route: owner
- U6 scope: which case workspaces receive the rule files (calibration scoring, seed grading, step trials, whose install unit never runs), and do the placed files stay out of the step's changed paths, assertions and checks? Shapes criterion 7's behaviours. Route: code
- U7 scope: do `evals score`, `evals bench run` and the trial of `author verify --trial` count as live measurements for criteria 1 and 3, beyond `evals run` and seed grading? Shapes which verbs print progress and record as they go. Route: docs
- U8 limits: what bound on the suite process's own processor time can be stated, and where is that time spent today? Shapes the behaviour and how its test decides it. Route: code
- U9 failures: how does `measured` read when seed grading stops at its cap or is killed, when no process is left to write the record, and how do the new states combine with the trial rung, which `measured`, `partly_measured` and `not_measured` tell today? Shapes the closed set of states. Route: docs
- U10 names: what are the command or flag that continues a run, the verb that prints the reasons, and the words of the new states? Detail of the interface. Route: plan
- U11 limits: `eval-suites.spec.md` and `judge-calibration.spec.md` may not have room for the new behaviours within 30,720 bytes. Detail of which spec is split or compressed. Route: plan

## Gaps

- G1 spec gap: recording each finished trial when it ends, and reading a run that did not end as interrupted, with finished of planned, cost and partial rates. Owner `eval-suites.spec.md`. Searched it for "interrupt": nothing. Findable
- G2 spec gap: continuing an interrupted run under its run id, with the spent cost under the cap and a refusal naming what changed. Owner `eval-suites.spec.md`. Searched it for "continu", "resume": nothing on suites. Findable
- G3 spec gap: progress lines of a live measurement on the error output. Owner `eval-suites.spec.md`, with rung 8 in `blueprint-and-scaffold.spec.md`. No behaviour of either states it. Findable
- G4 spec gap: keeping the reasons of each judge session of a seed grading and a scoring in the state root, and a verb that prints the pairs not as expected. Owner `judge-calibration.spec.md`; JCL-AC6 keeps text out of the score record only. Findable
- G5 spec gap: keeping the material of a trial that waits for a person, saying where it is, and no longer offering a row whose material is gone. Owner `eval-suites.spec.md` (EVS-B18 names the grade verb and no material). Findable
- G6 spec update: retention and private modes of the kept reasons and material. Owner `local-observability-store.spec.md`; LOS-B16 lists run files only. Findable
- G7 spec gap: the processor time an engine process spends while it waits on a session. Owner `executor-interface.spec.md`. Searched the specs for "processor time", "CPU": no behaviour states it. Findable
- G8 spec update: a suite trial starts no improvement-loop session, and a suite's cost holds every session it started. Owner `eval-suites.spec.md` (EVS-B14 logs and costs a session like a run's), with `session-review.spec.md` for the trial that its plan reads. Today a trial's exit hands to the loop (`plugins/tempergraph/engine/src/tempergraph/run/runner.py` lines 618-700). Findable
- G9 decision needed: criterion 4 (no improvement-loop session in an eval trial) against the accepted record `review-depth-follows-the-improvement-mode-and-named-signals.adr.md`, which reads every session of each final exit in dev mode and on probation. Owner decision
- G10 spec update: passes of an interrupted seed grading are kept. Owner `blueprint-and-scaffold.spec.md` (SCF-B19); the code writes `seeds_passed` only when the ladder ends (`plugins/tempergraph/engine/src/tempergraph/author/verify.py` lines 395-409). Findable
- G11 spec update: the closed set of `measured` states, the closing line and the record. Owner `author-verify-report.spec.md` (AVR-B4 tells rungs passed, not pairs as expected). Findable
- G12 spec gap: the package's rule files in a case's workspace, a case's own kept, and what else differs from a run. Owner `judge-calibration.spec.md`, with the step trial in `eval-step-cases.spec.md` and any declaration in `workflow-package.spec.md`. Searched the specs for "rule files", "rules/": nothing on case workspaces. Findable
- G13 spec update: the named reason by which an earlier score reads stale. Owner `judge-calibration.spec.md` (JCL-B26). Findable

## Owner decisions

- G9: Criterion 4 says a trial of an eval suite starts no session of the improvement loop. The accepted record `review-depth-follows-the-improvement-mode-and-named-signals.adr.md` reads every session of each final exit in dev mode and on probation. What holds?
  - Options: a) follow criterion 4 and, in the same run, replace the record with a new one that restates what still holds and excepts eval suite trials; b) keep the record and stop the run for a changed request
  - Default: b
  - If wrong: the run stops although the owner meant eval trials to be outside the record, and it has to be started again with that answer
- U3: In a `judge` suite, what is the finished trial that is recorded at once and not run again on a continuation?
  - Options: a) one gate and level's whole scoring, as the suite's rows are today; b) one judge session, so a continued scoring repeats none
  - Default: a
  - If wrong: an interrupted scoring loses the sessions of the gate in progress, which are paid for and graded again
- U4: How does the engine learn which rule files a package installs, and where a repository holds them?
  - Options: a) a new general declaration in the package's manifest (files and target folder), with no package changed in this run; b) the engine runs the package's own installing unit in the case's workspace, when the package marks one; c) place every `step_files` rule file at its package path
  - Default: a
  - If wrong: a shipped package's judges keep lacking their rules until it adds the declaration in a later task
- U5: Which earlier scores read stale, and do the rule files' contents belong to what a score binds to?
  - Options: a) every score recorded before the change reads stale once, and later rule edits do not stale it; b) every earlier score reads stale, and later rule edits stale it too; c) only scores of packages that install rule files read stale, and later rule edits stale them
  - Default: a
  - If wrong: a judge stays accepted after the rules it grades by changed, or packages with no rules pay for a rescore

## Route

- Deliver: code
- Route: discovery
