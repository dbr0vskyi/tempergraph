---
task: es1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/live-measurements.spec.md, plugins/tempergraph/docs/specs/case-workspaces.spec.md, plugins/tempergraph/docs/specs/author-verify-report.spec.md, plugins/tempergraph/docs/specs/eval-suites.spec.md, plugins/tempergraph/docs/specs/judge-calibration.spec.md, plugins/tempergraph/docs/specs/local-observability-store.spec.md, plugins/tempergraph/docs/specs/self-improvement.spec.md, plugins/tempergraph/docs/specs/executor-interface.spec.md, plugins/tempergraph/docs/specs/eval-step-cases.spec.md, plugins/tempergraph/docs/specs/workflow-package.spec.md]
---

# Plan: a paid measurement keeps what it paid for and says truly what it measured

## 0. Hand-off

- Triage note: `docs/tasks/es1.triage.md`; discovery hand-off: `docs/tasks/es1.handoff.md`
- Specs read: those of the front matter; record `plugins/tempergraph/docs/adr/review-depth-follows-mode-and-signals-outside-eval-trials.adr.md`
- Extra files opened beside the reading list, to settle names and the lines the design touches: `run/nodes.py`, `run/log.py`, `run/judging.py`, `run/resources.py`, `run/events.py`, `improve/record.py`, `improve/trials.py`, `improve/bench.py`, `improve/harvest.py`, `improve/lost.py`, `executors/claude.py`, `engine-cli.spec.md` (line 181), `improve/promotion.py`, `tests/test_eval_suites.py`, `tests/test_judge_records_true.py`, `tests/test_author_seed_cases.py`, `tests/test_spec_budget.py`.
- Why this design: the state root gets one record per suite run (what was planned, what was spent) and one record per judge session, both written as things happen, so "interrupted" is read from what is missing and no process has to say it. Paths below are under `plugins/tempergraph/engine/src/tempergraph/`. No workflow package is named in source or tests.

### Records in the state root (new module `improve/measurements.py`)

All folders 0700, all files 0600. Kept text is passed through `security.scrub`. Nothing here is ever written into a package.

- `evals/runs/<run_id>/run.json`: workflow, kind, role, unit, trials, executor, cap, `started_ns` (`time.time_ns()`), the planned list (`key`, subject, case, role, trial, and for `judge` level, variant, repeat) and the subject digests of LVM-B11. Written before the first trial, for live kinds with `write=True` only; `check` suites get none.
- `evals/runs/<run_id>/lock`: a `durability.lock.RunLock` held for the whole run or continuation; `is_held` means running.
- `evals/runs/<run_id>/spend.jsonl`: one `{key, cost_usd}` line per model session, as its cost is learned. Its sum is the run's cost and what the cap counts.
- `evals/runs/<run_id>/sessions.jsonl` (`judge` kind): per finished judge session the score's result entry (ids and statuses only), its usage, model, version and model ids. A continuation rebuilds the score from these, so a pruned reason record never causes a regrade.
- `evals/kept/judge/<measurement_id>/measurement.json` (source `score` or `seeds`, workflow, gates and levels, `started_ns`), written at the start so that a grading with no session is still the latest one; beside it `<n>.json` per judge session: gate, level, case, variant, round, split, `expected` per criterion at grading time, derived statuses, per criterion `evidence`, `place`, `fix`, `confidence`, `remarks`, `unread` (`unparsed` or `discarded`), model, cost, and `digests` (the binding of JCL-B14, `files_digest` included where declared).
- `evals/kept/trials/<result_id>/`: `material.json` (given: request, inputs, item, artifacts; returned: what the unit returned and each step session's answer text; the judge sessions' answer texts; the list of changed files), `given/` (the case's workspace) and `files/` (changed files), each tree capped at 5 MB.

### Interface words

- Continue: `tempergraph evals run <workflow> --continue <run id> [--cap <usd>] [--json]`. `--kind` is required only without `--continue`; `--kind`, `--role`, `--unit`, `--trials` or `--executor` beside `--continue` exit 2.
- Reasons: `tempergraph evals reasons <workflow> <gate> [--json]`, model-free.
- `measured.status`: `not_measured`, `measured`, `partly_measured`, `misgraded` (with `pairs_expected` and `pairs_otherwise`) and `interrupted`.
- Suite states of an unfinished suite in `evals report`: `running` or `interrupted`, with `finished`, `planned`, `cost_usd`, `run_id` and `partial: true`, and `stale: true` when a finished trial's binding differs from the current one; rates print as `partial pass@1 …`.

### Settled lines of the note and the hand-off

- U10, U11: the words above; the two new specs.
- Counting final exits: `RunSettings.suite_trial` marks a trial of `evals run` or `evals bench run`. It is kept in the thread's `run.meta`, written on `run_started` and on every `run_segment` ledger row (`lost.py` copies it from `run_started`), so a person's resume of such a thread is not final either. A proposal's trial (also `run_step_trial`) never carries it.
- A package with no `authoring.json` gets one when rung 8 starts a seed grading, holding the interim `verify` record, `seeds_passed` and `seeds_shown`, so a hand-written package keeps its passes too (LVM-B15, AVR-B8). A verification with no seed grading creates none.
- `seeds_shown` of an interrupted grading: written after each seed that was shown, so it is not lost.
- Holdout cases in `evals reasons`: each line names the case's split; no split is changed. Nothing kept: it says that nothing is kept (never graded or pruned) and exits 0; an unknown gate exits 2.
- Two runs at once are independent; a second continuation of one is refused by the lock. An unknown run id, or a run with nothing left to run, exits 2.
- "Latest run" of a suite is the run with the latest `started_ns` that planned it; a run with rows and no `run.json` is older than every recorded run. A continuation does not move a run.
- A pruned judge record: not graded anew (`sessions.jsonl`).
- `store usage` counts `evals/` under `other`.
- `needs_person` rows written before this change hold no material: they read as gone and `evals grade` refuses them.
- A case built from a trial's workspace (`author grade`): unchanged; it holds what the run's judge saw, and CWS-B3 keeps it.
- A grading that ends with the content the record held before keeps the earlier `verify.at`, the file's bytes and its modification time (AVR-B3).
- Step and workflow results bind installed files through the judge's binding (`files_digest`); the content digest (VER-B15) is unchanged.
- A glob matching nothing places nothing; of two entries giving one target the first wins; a file standing where a folder is needed leaves that target unplaced.
- A package that drops its declaration: its earlier scores read stale with the installed-files reason, as for any differing binding field (JCL-B17, JCL-B26). A package that never declared holds `files_digest` on neither side and keeps its state.
- An installed file edited between the parts of a run refuses nothing; the score holds the `files_digest` read when the run started, so it reads stale.
- Planned judge sessions of a seed grading: `seeds()` plans every gate before its first session.
- Several sessions waited on at once: EXI-B31 speaks of one; no change.
- Graduation (EVS-B8): an unfinished run is one of a case's recorded runs when the case has a recorded trial in it that did not pass, which ends its streak, or when every trial the run planned for the case has a result (all passed counts as a pass). A run where the case has only passes and a planned trial of it has no result is not one of the three. Its counted trials count for `never_passed`.
- No package is changed in this run (U4 of the note); the declaration covers files a package holds, not files it generates.
- Change note: one entry in `data/changelog/0.14.0.json`, next free id at the run's base, `line` within 25 words and 200 characters: a paid eval keeps every finished trial and the judges' reasons, and can be continued after an interruption.
- Tests that pin what changes: `tests/test_author_seed_cases.py` calls `verify._measured(None, rungs)` and pins the statuses and closing lines (lines 225-295); it needs a test row. The `measured` line of a measured report stays word for word. `tests/test_judge_records_true.py` (line 255) asks plain words for every key of `calibration._STATIC`, and `tests/test_eval_suites.py` (line 195) asks `partial` on every row of a capped run's returned document; both hold under this design with no row.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | Each trial and judge session of a live suite is recorded when it ends; an unfinished suite reads `interrupted` or `running` with finished of planned, cost and partial rates | LVM-B1, LVM-B5, LVM-B6, LVM-B7, LVM-B8, EVS-B6, EVS-B8, EVS-B14, EVS-B40 |
| R2 | AC 2 | A run is continued under its id, runs only what has no result, counts the spent cost under the cap, and is refused when running or when a planned case, prompt, model or judge changed | LVM-B9, LVM-B10, LVM-B11, LVM-B12 |
| R3 | AC 3 | A live measurement writes one progress line per finished trial or judge session on the error output in the text form, none with `--json` | LVM-B13 |
| R4 | AC 4 | Every judge session of a scoring, a `judge` suite and a seed grading is kept with its reasons, read by a model-free command, pruned like evidence and never published | LVM-B2, LVM-B3, LVM-B4, LOS-B7, LOS-B22 |
| R5 | AC 4 | A `needs_person` trial keeps its material; report and grade say where it is, or that it is gone and offer no grade | LVM-B17, LVM-B18, LVM-B19, EVS-B16 |
| R6 | AC 4 | A suite or bench trial's exit is not final and starts no loop session; the run's cost holds every session it started | EVS-B41, SIL-B9, LVM-B14 |
| R7 | AC 4 | Waiting on one session costs the engine's process at most a twentieth of the wait | EXI-B31 |
| R8 | AC 5 | A seed pass is recorded as it is earned and an early end keeps earlier passes | LVM-B15, LVM-B16, SCF-B19 |
| R9 | AC 6 | `measured` is one of the five states, written before the first grading session, and the closing line and record follow it; `ok` and the exit code are unchanged | AVR-B4, AVR-B5, AVR-B6, AVR-B7, AVR-B8, AVR-B9 |
| R10 | AC 7 | A declared installed file is placed in the workspace of a calibration case, seed and step case, a case's own file kept, no placed file listed as changed, a bad entry refused | CWS-B1, CWS-B2, CWS-B3, CWS-B4, PKG-B13, EVS-B30 |
| R11 | AC 7 | A score of a package with installed files binds their digest and reads stale with a named reason without it; a seed pass holds only for the files it saw; a case's judge differs from a run's as the spec says | JCL-B32, JCL-B26, CWS-B5, CWS-B6, CWS-B7, CWS-B8, CWS-B9 |
| R12 | AC 8 | Model-free tests with stand-in executors and package fixtures the tests make prove the killed suite, the refused continuation, the cap across both parts, the wrong seed pair, the killed grading and packages with and without installed files | LVM-AC1, LVM-AC2, LVM-AC3, LVM-AC7, LVM-AC10, AVR-AC10, AVR-AC11, CWS-AC1, CWS-AC2 |
| R13 | AC 9 | Each changed behaviour has a criterion a test decides, and each edited spec keeps the spec form and budget | LVM-B4, LVM-B8, LVM-B9, LVM-B16, CWS-B1, CWS-B8, JCL-B26 |

## 2. Phases

### Phase 1: Installed files in case workspaces

Goal: R10 and R11 hold. `contracts.py` `PackageManifest.installed_files` (entries `{files, into}`); `package/manifest.py` reads it, knows the field and reports the error `manifest` naming the entry for a non-string, absolute or `..` path or an `into` that is or lies under `.git` or `.tempergraph`. A new `package/installed.py` gives the target files of a package root (globs relative to the package folder), places them without overwriting, and digests them (`None` when nothing is declared). `improve/calibration.py` `judge_once` places them after copying the case's workspace and before `_git_init`, giving the session no package folder; `current_binding` adds `files_digest` only when declared; `files_digest` joins `calibration._STATIC`, so `state` reads a score stale when the digest differs or only one side holds it, with the reason words "the package's installed files changed" in `REASONS`. `improve/suites.py` `_git_repo` places them before the base commit of a step trial. `author/trial.py` `seed_key` adds the digest only when declared, so keys of other packages stay as they are. CWS-B5 to CWS-B8 are existing behaviour: their test rows carry a `Guard` text.
Weight: light

### Phase 2: Judge reasons are kept and read

Goal: R4 holds. New `improve/measurements.py` with the judge records of section 0. `calibration.Judged` also carries each criterion's evidence, place, fix, the remarks and why it was unread. `calibration.score` takes an optional keeper (called after each session, before the next) and keeps nothing without one, so proposal trials and `evals replay` are unchanged; `evals score` passes one when the folder has a state root, and says on the error output that nothing is kept when it has none. `evals reasons` (`cli/improve.py`) prints, from the latest scoring of each level and the latest seed grading: a `base` pair whose status differs from the label; a `persuasive_account` or `padded` pair whose status class differs from the label's; a `reordered` pair whose status differs from the label's, within one class too (JCL-B13: every status unchanged per id); on `out_of_reach`, the removed blocker graded other than `UNVERIFIABLE` or `N/A` and any other criterion whose class differs. `store/logs.py`: `plan_prune` removes files under `evals/kept/` whose modification time is older than the evidence period (`max(EVIDENCE_DAYS, older_than_days)`), then empty folders, never `results.jsonl` or `evals/runs/`; `usage` counts `evals`.
Weight: light

### Phase 3: Suite runs record as they go and can be continued

Goal: R1, R2 and R3 hold. `improve/suites.py` `run` first plans every trial (for `judge`, every session of each gate and level), writes `run.json` under the run lock, then appends each result row the moment its trial ends, with `workflow`, `selected_unit` and `partial`, which is `true` on a row after which the spent cost has reached the cap with a planned trial left, so the recorded rows say `partial` (EVS-B6), and `false` otherwise. `report` takes whether a run with `run.json` is finished from its planned keys, never from a row's flag, so a continued run that finished is not `incomplete`; a run with no `run.json` is read by the flag. The returned document holds all rows of the run, its summed spend and, on itself and on each of its rows, `partial` when the cap stopped it. `judge` runs use `calibration.score` with a hook that records spend, `sessions.jsonl` and reasons per session and a map of finished sessions to skip; the row is appended when a gate and level are whole. Continuation: take the lock or exit 2 (running); refuse, starting nothing and naming what changed, when a digest of `run.json` differs: each planned case (step: its folder; workflow: its `cases.json` entry; judge: its calibration folder), for `step` each planned unit's prompt, model (executor, alias, slug, effort) and judge (brief, model, effort, criteria, engine digest), for `workflow` the same for every unit and the outcome judge, for `judge` each planned gate's judge alone; never a check, tool list, script or executor version. Then run the planned keys with no result, with the run's kind, role, unit, trials and executor, under the given cap else the run's, both against the summed spend. A workflow trial run again takes a fresh thread token for its task id (a new short id in place of the run id), so it never meets the killed thread. `report` adds suites from `run.json`, so a run with no row shows as none of N; a suite with a planned key and no result has the state `running` or `interrupted`, never `failed` (LVM-B6), its rates marked partial, and where a finished trial's binding differs from the current one it also holds `stale: true`, printed beside the state (EVS-B14); a `judge` gate and level lacking sessions shows both that state and `partial` (LVM-B5 and LVM-B8 together). `graduation` reads an unfinished run case by case as section 0 says, so a case with a trial in it that did not pass is not listed. Progress: `run` and `score` take a callback called with one line per finished trial or session (which one, n of planned, status, or per criterion status for a session, cost so far); `cli/improve.py` sets it to the error output only without `--json`, for `evals run` and `evals score`.
Weight: heavy (refactor)

### Phase 4: Suite trials are left out of the loop, cost all sessions and keep waiting material

Goal: R5 and R6 hold. `run_step_trial` and `run_workflow_trial` take an optional hooks object that `suites.run` and `bench.run` pass and proposal trials do not. With it the run has `suite_trial=True` and `RunSettings.on_session`, carried to `RunContext` and called in `run/nodes.py` after each `agent_run` record with the session's key, kind, result and cost (resumes of the trial included): it appends spend at once and collects answer texts. A suite trial's exit: `improve/record.py` computes no lens and no outcome-lens finding (its model-free records stay); `run/runner.py` `hand_to_loop` makes no ticket and starts no child; `improve/review.py` `probation`, `improve/lenses.py` `_final_rows` and the finished-run read of `improve/aims.py` skip rows marked `suite_trial`; `improve/lost.py` copies the mark. A trial that ends `needs_person` writes its material before the scratch folder goes. `report` gives each waiting trial `material` (its folder) and the grade command, or `gone` and no command; `evals grade` prints the folder and refuses a gone one with exit 2. A bench cell that waits keeps material the same way.
Weight: light

### Phase 5: Seed passes as earned and a truthful `measured`

Goal: R8 and R9 hold. `author/trial.py` `seeds` plans all judged gates first (carried passes go into the result before any session), then grades; it reports whether every seed pair was reached and the two pair counts, calls back before its first session, after each session (reason record and progress line) and after each seed that passed or was shown. `author/verify.py` `verify` takes the state root and the progress callback; before the first session it writes `authoring.json`, creating it where the package has none, with `verify.measured.status` `interrupted` (rung 8 `failed`, `ok` false) and the carried passes, and rewrites `seeds_passed` and `seeds_shown` after each seed. When rung 8 ends with every pair reached, it rewrites `verify` with the status the grading earned (`trial` `skipped`) before rung 9 starts, so a process killed during the trial does not leave `interrupted`. At the end it compares the final record with the one held before the grading and, when the content is the same, restores that file's bytes and modification time (`os.utime`, AVR-B3). A grading that raises leaves the interim record. `_measured` takes the grading tally: no grading or no seed pair to reach, `not_measured`; not every pair reached, `interrupted`; any pair otherwise, `misgraded` with both counts; else `measured` when rungs 8 and 9 passed, else `partly_measured`. `measured_line` says each state from the rung states (never "no trial ran" when one did), names both flags for `not_measured` and both counts for `misgraded`. `cli/author.py` passes the state root and writes progress only without `--json`.
Weight: light

### Phase 6: Bounded waiting, documents and the change note

Goal: R7 and R13 hold and the documents say what the engine does. A test drives `executors/launcher.py` `launch` with a child process that is silent for twenty seconds, and one that writes a line every 100 ms as long, through the engine's session sink, and bounds `time.process_time()` by a twentieth of the wait (with a `Guard` text if it passes at the base); the launcher's default `poll_s` goes from 0.05 to 0.25 s. Guides and skills list `evals run --continue`, `evals reasons`, the progress lines, `installed_files` and the five states. The spec edits are wording only, each listed under Docs to update. The change note is added.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

## 4. Docs to update

- `plugins/tempergraph/docs/specs/live-measurements.spec.md`: LVM-B4 names `evals reasons` and its third scenario reads "graded contrary to what the variant expects"; LVM-B9 names `evals run --continue`; LVM-B8 says an unfinished gate shows as partial together with the state of LVM-B5; LVM-B16 also voids a pass when the installed files changed (CWS-B9)
- `plugins/tempergraph/docs/specs/case-workspaces.spec.md`: CWS-B1 says the `files` glob is relative to the package folder, as PKG-B13 says of `step_files`; CWS-B8 says a case's judge gets no re-read (JDG-B17), with its row under Depends on
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: JCL-B26 has four scenarios where the spec rule allows three; merge two, and JCL-AC26 says the package that keeps its score's state is one that declares no installed files and whose score holds no `files_digest`, staying within 30,720 bytes
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: interrupted and continued runs, progress lines, kept reasons and waiting material, `installed_files`
- `plugins/tempergraph/skills/evals/SKILL.md`: the same commands and the `interrupted`, `running` and gone states
- `plugins/tempergraph/skills/author/SKILL.md`: the words of the closing line
- `plugins/tempergraph/skills/author/references/approve-scaffold-verify.md`: what each state of the closing line means
