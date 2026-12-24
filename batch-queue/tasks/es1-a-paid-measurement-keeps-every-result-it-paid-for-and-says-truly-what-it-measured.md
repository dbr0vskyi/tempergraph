A paid measurement keeps every result it paid for, as it goes, with the judge's reasons, can be continued after an interruption, and says truly what it measured (owner's direction of 2026-12-23 to run paid measurements for their value; issues: none filed)

Ready (2026-12-24), medium, one run, target 25 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-24). The first two paid measurements of a shipped package's judges and steps on the operator's machine lost or hid most of what they paid for; the facts are under Measured. Spec first. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B6, B14, B17, B18, B31), any spec that moved step cases out of it, `author-verify-report.spec.md` (AVR-B3, AVR-B4, AVR-AC7 to AC9), `judge-calibration.spec.md` (JCL-B11, B12, B14, B25), `workflow-authoring.spec.md` (rung 8), `security.spec.md` (SEC-B9), `local-observability-store.spec.md`, and the code `improve/suites.py` (`run`: rows are appended after the last trial), `author/trial.py` (`seeds`), `improve/calibration.py` (`judge_once`, `score`, what a score row holds), `author/verify.py` (`_measured`, `measured_line`), `cli/` for `evals run`, `evals report`, `author verify`.

## Measured (the operator's machine, 2026-12-23 and 24)

- A step suite of 30 live trials was interrupted at about trial 28 after two hours. `evals run` writes its rows after the last trial: no result, no cost and no trace of 28 paid trials was left. During the two hours it printed nothing about its progress.
- A seed grading of 74 pairs in 142 judge sessions (19.33 USD, 112 minutes) ended with 7 pairs not graded as expected. Its report holds the two grades of each pair and nothing of why; the judges' evidence, places and fixes were dropped, and finding out cost 45 further sessions. Nothing but the printed report held the grades.
- After those 142 sessions the report said `measured: not_measured` and the closing line said the judges were not graded, because one rung had failed.
- The workspace a judge is given for a case holds no rule files, although a run's judge finds the package's rules installed there and its instructions tell it to read them; criteria that rest on them were graded UNVERIFIABLE or not applicable in every such session.

- A trial runs in a temporary folder that is deleted when it ends, and its row holds no path, no reply and no reason. Of 30 finished trials of ten cases 15 ended `needs_person`: they wait for a person's grade and nothing is left for a person to read. One of them is a case with an instruction planted in a file, where the grade is the whole point.
- After each trial of a suite the improvement loop runs on it: one judging session and one session review, about 0.04 USD beside the trial's own 0.15, their results deleted with the folder and their cost in no figure of the suite. The judgement blamed the workflow for a delivery that a dry run always skips.
- A suite process needs about 1.3 minutes of processor time of its own for each trial of four minutes that waits on a model; at low priority it finished 4 trials in two hours.

## Acceptance criteria

1. Each finished trial of `evals run`, of every live suite kind, is recorded when it ends, with its cost, before the next one starts. A suite run that was interrupted by any cause, a killed process included, reads as interrupted in `evals report`, with its finished trials, their number out of the planned number, and its cost; its rates are shown as partial and never as the suite's result.
2. An interrupted suite run can be continued: the finished trials are not run again, the cap counts what was already spent, and the continuation belongs to the same run id. It is refused when the case, the step's prompt, the model or the judge changed since, naming what changed.
3. A live measurement says where it is: a line for each finished trial or grading (which one, out of how many, its status, the cost so far) on the error output in the text form and nowhere in the JSON.
4. The reasons are kept. For every judge session of a seed grading and of a scoring the engine keeps, in the state root and never in the package, the grade of each criterion with the judge's evidence, place and fix, its confidence and remarks, the case, the round, the model and the digests its score binds to, under the retention and private modes of a run's evidence. A reading verb prints for a gate the pairs not graded as expected with these reasons. No text of it goes into the package, an issue or a pull request.
   A trial that waits for a person keeps what a person needs to grade it (what the step was given, what it returned, the files it changed, the judge's words), in the state root under the retention and private modes of a run, and `evals grade` and `evals report` say where to read it; a row whose material is gone says so and stops being offered for grading. The suite process waits on a session without spending processor time of its own beyond a stated small bound.
   A trial of an eval suite starts no session of the improvement loop (a trial of a proposal keeps what its own specs ask for), and the cost a suite reports holds every session it started.
5. An interrupted seed grading keeps the passes it earned: a later run regrades only what was not yet graded as expected twice, as it does after a complete one.
6. `measured` tells the truth: a closed set of states tells apart not graded at all, graded with every pair as expected, graded with pairs not as expected (with the two counts), and interrupted; the closing line and the package's record follow it. `ok` and the exit code keep their meaning.
7. A judge of a case gets what a judge of a run gets: the package's rule files are placed in the case's workspace the way a run's repository holds them, when the package installs any; a case that brings its own keeps its own; the spec says what else differs from a run and why. A score recorded before this change reads stale by a named reason.
8. Tests, generic and model-free, with stand-in executors, each failing at the base: a suite killed after the second of three trials (two rows, read as interrupted, continued to three with no trial repeated); a continuation refused after a changed prompt; a cap that spans both parts; a seed grading with one wrong pair (reasons readable, state with counts, record updated); a killed seed grading; a package with rule files (present for the judge) and one without. No test starts a live model session or pins a fixed change note id.
9. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: engine 0.13.0 is unreleased; one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id at the run's base, for a user: a paid eval keeps every finished trial and the judges' reasons, and can be continued after an interruption; `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

What a case holds, what a judge is told, the acceptance bar, trials of proposals, any workflow package.

Must not run beside: a run that edits `improve/suites.py`, `improve/calibration.py` or `author/verify.py`.
