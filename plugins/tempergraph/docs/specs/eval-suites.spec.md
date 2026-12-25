# Eval suites for checks, steps and workflows

## Purpose

Judges are graded by [JCL](judge-calibration.spec.md). This spec covers everything else a workflow is evaluated on: its deterministic checks (do they fail what they should, and only that), its steps (does a step's prompt produce work that passes its gate, and how consistently), and the whole workflow (does a fixed set of real cases keep ending well). It fixes the order in which graders are trusted (code first, then an accepted judge, then a person, [ADR `eval-graders-in-a-fixed-order-of-trust`](../adr/eval-graders-in-a-fixed-order-of-trust.adr.md)), how live suites are run and capped, the split between regression and capability suites, and the rule that a rate graded by a judge is shown with that judge's measured error ([ADR `judge-graded-rates-carry-the-judges-error`](../adr/judge-graded-rates-carry-the-judges-error.adr.md)). It extends the eval tooling of [LIF](lifecycle-and-evals.spec.md) and reuses the case-set format of [PRP](improvement-proposals.spec.md) for workflow cases, so one reviewed case serves both a release check and a paired trial. The gaps it closes are E10, E12 to E14 and E17 of [research `eval-and-judge-gap-analysis`](../research/eval-and-judge-gap-analysis.rsrch.md); notes are in [research `rationale-carried-from-the-engine-specs`](../research/rationale-carried-from-the-engine-specs.rsrch.md). Workflow authors, the eval skill and `upgrade-check --stamp` depend on it.

## Depends on

- `budgets-and-failures.spec.md`: an infrastructure failure ends a run with exit 5 reason `infra` (BUD-B8)
- `caller-provenance.spec.md`: caller provenance
- `eval-step-cases.spec.md`: step cases, step trials, their expected ends and the grading of a unit with no judge (EVS-B10, EVS-B32, STC-B10, STC-B13)
- `executor-interface.spec.md`: executor interface
- `improvement-proposals.spec.md`: the paired trial's decision rule (PRP-B19)
- `judge-calibration.spec.md`: acceptance state (JCL-B17)
- `lifecycle-and-evals.spec.md`: stamp only when clean (LIF-B2); executor conformance in the eval set (LIF-B4)
- `live-measurements.spec.md`: finished suites and a waiting trial's kept material (LVM-B5, LVM-B19)
- `observability-and-cost.spec.md`: observability and cost
- `security.spec.md`: what a result row may hold (SEC-B9)
- `self-improvement.spec.md`: which exits are final (SIL-B9)
- `run-settings-and-overrides.spec.md`: setting keys, values and profiles of a bench setup (RST-B8, RST-B17)
- `supervision-metrics.spec.md`: supervision metrics
- `workspace-and-concurrency.spec.md`: workspace and concurrency

## Does not own

- The fields of a step case, how a step trial runs, which of its ends are graded and what its rows name: `eval-step-cases.spec.md`
- How a step trial of a case with an expected end counts in `first_attempt_pass` and `mean_attempts`: `eval-step-cases.spec.md`
- What a live suite run keeps as it goes, and how an interrupted run reads and is continued: `live-measurements.spec.md`

## Behaviours

### EVS-B8 Suites and roles

WHEN a workflow package holds suites THE engine SHALL read each with one kind, `check` (one gate's deterministic check on fixture artifacts, model-free, graded by the expected check result), `judge` (one gate's judge on its gold set, graded by gold labels), `step` (one step session or script and its gate on a fixed input and workspace) or `workflow` (a whole run on a fixed case as a dry run), the last two graded by the grader order, and one role, `regression` (every case must pass, one failing case failing a suite that is finished in its latest run, [LVM-B5](live-measurements.spec.md)) or `capability` (tracked as a rate, never failing a suite), listing for graduation a capability case that passed in each of its last three recorded runs on the current binding, for a person to move to `regression` ([research `evaluating-llm-judges-public-practice`](../research/evaluating-llm-judges-public-practice.rsrch.md) F12).

- GIVEN a capability case passing three recorded runs in a row WHEN reported THEN it is listed for graduation

### EVS-B9 Check cases

WHEN check cases are read from `evals/checks/<unit>/must-pass|must-fail/` THE engine SHALL take each fixture's artifacts, workspace state and git facts, expect `PASS`, `MAYBE` or `FAIL` (for `FAIL` the criterion id the evidence must name). A fixture's git facts are the fields of `GitFacts` in a `git.json` at the top of its folder (`base`, `changed_paths`, and the rest); the file is neither an artifact nor a file of the check's workspace, a fixture with no `git.json` gets the default facts, and a `git.json` that is not a JSON object of `GitFacts` fields is an error that names it.

- GIVEN a must-fail case WHEN its check returns `FAIL` naming another criterion THEN the case fails
- GIVEN a fixture folder whose `git.json` names a `base` and `changed_paths` WHEN its check runs THEN the check's git facts carry that base and its changed paths; a fixture with no `git.json` gives the check the default facts

### EVS-B2 Line endings

WHEN a check suite runs THE engine SHALL run each fixture once with LF and once with CRLF line endings, a different result between the two failing the case.

- GIVEN a check case whose fixture table counts rows WHEN the suite runs THEN it runs with LF and CRLF and a different result fails it

### EVS-B1 Checks are tested both ways

WHEN a workflow whose check has only must-pass cases is validated THE engine SHALL warn `check_without_fail_case` naming the gate.

- GIVEN a check with no must-fail case WHEN validated THEN it warns `check_without_fail_case`

### EVS-B11 Assertions

WHEN an `expect` or `end_state` assertion is read THE engine SHALL accept `{path}` (exists), `{path, absent}`, `{path, pattern}`, `{path, heading}` and `{changed_within: [globs]}`, `covered: true` saying the assertions cover the case so code decides a pass.

- GIVEN `{path: "docs/x.md", heading: "Plan"}` WHEN the file lacks that heading THEN the assertion fails

### EVS-B39 An assertion that cannot be checked fails

WHEN an assertion names a `path` that leads outside the workspace, or names no `path`, no `changed_within` and, in a step case, no `value` (STC-B13) THE engine SHALL count the assertion as failed.

- GIVEN `{"path": "../notes.md"}` and that file beside the workspace WHEN it is read THEN it fails
- GIVEN `{"exists": "notes.md"}` WHEN it is read THEN it fails, although `notes.md` is there

### EVS-B12 Workflow cases and trials

WHEN workflow cases are read from the entries of `evals/cases.json` (the case-set fields of PRP plus `role`, `end_state[]`, optional `answers[]`, optional `max_level`, `covered` and `trials`, `k` 1 by default and 3 for regression cases of a workflow declaring `stable`) THE engine SHALL run each trial as a dry-run item that pushes, files and comments nothing ([WSP](workspace-and-concurrency.spec.md)), apply recorded answers per pause in order with caller `pipeline` and `caller_app: evals` ([PRV](caller-provenance.spec.md)), end a trial that stops for a person for any reason other than a spent budget as `paused`, counted in no rate, fail a trial above `max_level` ([SUP](supervision-metrics.spec.md)), keep eval runs out of production supervision figures, list a case whose base commit is missing as invalid while running the rest, and pass a trial when the run ends with exit 0 and every `end_state` assertion holds, with the outcome gate passing too where the workflow declares one.

- GIVEN a case whose base commit is missing WHEN the suite runs THEN it is listed invalid and the rest run

### EVS-B13 Model-free and live suites

WHEN suites run THE engine SHALL run `check` suites, prompt lint, deterministic scenarios and any suite on scripted stand-in executors ([LIF-B4](lifecycle-and-evals.spec.md)) in the test suite and CI, and refuse with exit 2, starting no session, a `judge`, `step` or `workflow` suite on a real executor under the test runner's marker unless `TEMPERGRAPH_LIVE=1` lifts it, so no test starts a live model session.

- GIVEN a live suite under the test marker WHEN started THEN it exits 2 and no session starts

### EVS-B14 Cap, binding and logging

WHEN a live suite runs THE engine SHALL take `--cap <usd>` (default from the operator config, else $20) and start no new session at the cap while running sessions finish and the record is `partial`, refuse a step case whose executor cannot provide the step's tools before spend ([EXI](executor-interface.spec.md)), record each session's binding (executor, version, alias, model slug, prompt and brief digests) so a result whose binding differs from the current one reads `stale`, log and cost every session like a run's ([OBS](observability-and-cost.spec.md)), and write results as rows of `evals/results.jsonl` under the state root holding ids, statuses, counts and digests only; `evals run --kind judge` scores every judged gate and risk level under the one cap.

- GIVEN a result whose judge alias was rebound WHEN reported THEN it reads `stale`

### EVS-B6 Cap stops cleanly

WHEN a workflow suite run with `--cap 20` reaches an estimated $20 after 4 of 7 cases THE engine SHALL start no fifth case, let the fourth finish, and record `partial` with 4 results.

- GIVEN $20 reached after 4 of 7 cases WHEN the cap is reached THEN the record is `partial` with 4 results

### EVS-B15 Judge-graded rates carry the judge's error

WHEN a report shows a rate that counts judge statuses or judge-derived verdicts (per-criterion and gate pass rates of [OBS](observability-and-cost.spec.md), step-suite pass rates, judge-graded trial targets) THE engine SHALL show the raw rate with the judge's state ([JCL-B17](judge-calibration.spec.md)) and, for `accepted` or `provisional`, the corrected rate `θ = (p + c − 1) / (c + g − 1)` clipped to [0, 1] (`p` the raw pass rate, `c` the judge's `catch_rate`, `g` its `clean_rate`) labelled `corrected`; the raw rate only labelled `uncorrectable` when `c + g − 1` is below 0.2; the raw rate only labelled `uncorrected` with the state for `unscored`, `stale`, `below_bar` or `contradicted`; never hiding the raw rate or storing the corrected one in its place ([research `evaluating-llm-judges-public-practice`](../research/evaluating-llm-judges-public-practice.rsrch.md) F4).

- GIVEN a judge with catch 0.55 and clean 0.60 WHEN a rate is shown THEN it is raw only, labelled `uncorrectable`

### EVS-B5 Corrected rate

WHEN the per-criterion report runs for a criterion with a raw pass rate of 0.80 over 50 runs THE engine SHALL show, for an `accepted` judge with `catch_rate` 0.90 and `clean_rate` 0.95, raw 0.80 and corrected (0.80 + 0.90 − 1) / (0.90 + 0.95 − 1) = 0.82 labelled `corrected`, and for a `stale` judge 0.80 labelled `uncorrected (stale)`.

- GIVEN an `accepted` judge with catch 0.90 and clean 0.95 WHEN reported THEN the corrected rate is 0.82
- GIVEN the judge `stale` WHEN reported THEN 0.80 shows labelled `uncorrected (stale)`

### EVS-B16 Grader order

WHEN a suite run grades a step or workflow case THE engine SHALL take the first grader that can decide it: code (`expect`, `end_state`, the gate's check) when an assertion or check fails, or the case is `covered`, has an `expect_end` (STC-B10) or is of a unit with no judge (EVS-B32); then the gate's judge or the outcome judge when `accepted`; otherwise a person, the result `needs_person`, counted in no rate until graded and leaving a finished regression suite `incomplete`.

- GIVEN a failing assertion WHEN graded THEN code decides and no judge is read
- GIVEN a `needs_person` result whose kept material can be read WHEN reported THEN it is listed with its grade command ([LVM-B19](live-measurements.spec.md))

### EVS-B4 Unaccepted judge defers to a person

WHEN a suite run grades a trial of a step case with no `expect` assertions and no `expect_end`, whose gate judge is `below_bar`, and the gate passes (PROCEED) THE engine SHALL record `needs_person`, not `passed`, and read a finished regression suite holding it `incomplete`.

- GIVEN a `below_bar` judge and PROCEED WHEN graded THEN the result is `needs_person`

### EVS-B17 Figures

WHEN suite figures are computed THE engine SHALL compute `pass_at_1` (passing trials over trials), `pass_hat_k` (cases whose `k` trials all passed over cases, [research `evaluating-llm-judges-public-practice`](../research/evaluating-llm-judges-public-practice.rsrch.md) F11), `first_attempt_pass` (trials whose gate passed on attempt 1), `mean_attempts` (attempts to PROCEED over passing trials), `cost_per_pass` (estimated cost of all trials over passing trials) and `never_passed` (cases with 0 passing trials over at least 5, listed as "check the case first", F13).

- GIVEN a case with 0 of 6 trials passing WHEN reported THEN it is listed under `never_passed`

### EVS-B3 Consistency over a lucky pass

WHEN results come in for a step suite of 6 cases at `k` = 3 with trials passed 3, 2, 3, 0, 3 and 1 THE engine SHALL compute `pass_at_1` 12 / 18 = 0.67 and `pass_hat_k` 3 / 6 = 0.50, counting for `pass_hat_k` only the cases with all three trials passing.

- GIVEN those trials WHEN computed THEN `pass_at_1` is 0.67 and `pass_hat_k` is 0.50

### EVS-B18 Eval verbs

WHEN `evals run <workflow> --kind <kind> [--role <role>] [--unit <unit>] [--trials k] [--executor <name>] [--cap <usd>]`, `evals report <workflow> [--json]` or `evals grade <result> --pass|--fail --reason <text>` runs THE engine SHALL run and record suites, or print figures per suite and case (bench rows left to `evals bench report`), graduation, stale and `needs_person` results, or record a person's grade for such a trial as a row beside the results, calling a model only for live suites.

- GIVEN `evals report` WHEN run THEN no model is called

### EVS-B34 A unit filter runs one unit's step cases

WHEN `evals run <workflow> --kind step` is given `--unit <unit>` THE engine SHALL run the step cases of that unit only, `--role` and `--trials` applying to them as they do without it.

- GIVEN step cases of units `a` and `b` WHEN `evals run` is given `--kind step --unit a` THEN only the cases of `a` run
- GIVEN `--unit a --role capability --trials 2` WHEN it runs THEN only the `capability` cases of `a` run, each twice

### EVS-B35 A unit with no step case is refused

WHEN `--unit` names a unit that has no step case THE engine SHALL refuse the run with exit 2 before it starts a session or writes a row, naming the units that have step cases.

- GIVEN step cases of `a` only WHEN `evals run` is given `--kind step --unit b` THEN it exits 2 naming `a` and no session starts

### EVS-B36 A unit filter is for step suites

WHEN `evals run` is given `--unit` with a `--kind` other than `step` THE engine SHALL refuse it with exit 2 before it runs a check or starts a session.

- GIVEN `--kind check --unit a` WHEN run THEN it exits 2 and no fixture is checked

### EVS-B37 A run's record names its selected unit

WHEN a step suite run given `--unit` records its results THE engine SHALL name that unit as the selection in the document that `evals run --json` prints and in every row the run writes.

- GIVEN `--unit a` WHEN the run ends THEN the document and each row name `a` as selected
- GIVEN no `--unit` WHEN the run ends THEN neither names a selected unit

### EVS-B38 A failed regression row fails the command

WHEN `evals run` has recorded its rows THE engine SHALL exit 1 when a row of role `regression` is `failed` or `invalid`, and 0 when none is.

- GIVEN a `regression` case graded `failed` WHEN the run ends THEN it exits 1
- GIVEN rows `passed`, `needs_person` and `paused` and a step case that is only listed invalid WHEN the run ends THEN it exits 0
- GIVEN a `capability` case graded `failed` WHEN the run ends THEN it exits 0

### EVS-B40 A trial lost to infrastructure leaves a regression suite incomplete

WHEN a `regression` suite that is finished in its latest run and holds a trial `infra_failed` and none `failed` or `invalid` is reported THE engine SHALL show it `incomplete`, never `passed`.

- GIVEN a `regression` step suite with one trial `passed` and one `infra_failed` WHEN `evals report` runs THEN the suite is `incomplete`
- GIVEN one trial `failed` and one `infra_failed` WHEN `evals report` runs THEN the suite is `failed`

### EVS-B41 A suite trial's exit is not final

WHEN a trial of a `step` or `workflow` suite run or of a bench run ends THE engine SHALL treat its exit as not final ([SIL-B9](self-improvement.spec.md)) and no count of runs, rate or measure of a version SHALL include it.

- GIVEN the loop switched on WHEN a step trial ends with exit 4, or `handover` records a killed workflow trial of a suite, THEN no lens of a final exit runs and no loop child starts for it
- GIVEN a stable-mode version whose only exits are those of five suite trials WHEN its first other run ends with exit 0 THEN its review plan is `full`, that exit being the version's first final one
- GIVEN a state root with one ordinary run and one suite trial of the same gate WHEN the judge's counts, a version's run figures or the outcome measures are read THEN they hold the ordinary run alone
- GIVEN a suite trial's thread WHEN `status` lists it THEN the thread reads `suite_trial` true, and the supervision report leaves it out

### EVS-B19 Bench suites

WHEN a workflow package holds `evals/suites/<name>.json` THE engine SHALL read it as one bench suite: `cases` (ids of the workflow cases of EVS-B12), `setups` (each a `name` and any of a `profile`, a `settings` map of setting keys to values, an `executor`, a `model` and an `effort`, the last three being the settings `steps.executor`, `steps.model` and `steps.effort`, [RST-B8, RST-B17](run-settings-and-overrides.spec.md)) and `k` (repetitions of each case under each setup, 1 by default), one case under one setup once being a cell.

- GIVEN a suite of two cases, setups `a` and `b` and `k` 2 WHEN read THEN it has eight cells
- GIVEN a suite of one setup WHEN checked THEN it is valid: a baseline of its cases

### EVS-B20 Suite check

WHEN `evals suite check <workflow> <suite>` runs THE engine SHALL make no model call and exit 2 naming each cause for a suite with no case, a case id that is not a reviewed workflow case, a case whose base commit the repository does not hold, a profile that no settings file and not the workflow holds, a setup name given twice, a setup key or value the settings catalog refuses, a setup that sets the workspace or the worktree base, or an executor that is not registered; otherwise it exits 0 and prints the cells.

- GIVEN a setup that sets `steps.colour` WHEN checked THEN it exits 2 naming the setup and the key
- GIVEN two setups named `a` WHEN checked THEN it exits 2 naming `a`

### EVS-B21 Bench runs

WHEN `evals bench run <workflow> <suite> [--cap <usd>]` runs a suite that passes EVS-B20 but for missing bases THE engine SHALL run each cell, case by case, as a workflow trial of EVS-B12 in a worktree of its own at the case's base, the setup's profile and settings applied as `--profile` and `--set` are, and write one row of kind `bench` per cell to `evals/results.jsonl` naming the suite, the setup and its digest, the repetition, the thread, the status, the cost, the wall time, the exit code, the outcome verdict, the binding and the cap.

- GIVEN setups `small` with `model: small` and `deep` with a profile setting `steps.effort` WHEN a case runs under both THEN the sessions of the first are on alias `small` and those of the second at effort `high`
- GIVEN a case whose base commit is missing WHEN the bench runs THEN its cells are rows `invalid` and the rest run

### EVS-B22 Bench rows hold no text

WHEN a bench row is written THE engine SHALL hold in it ids, names from the suite, statuses, numbers and digests only, never the case's request, an output or a setting's value ([SEC-B9](security.spec.md)).

- GIVEN a case request holding a marker text WHEN the bench runs THEN no row holds the marker

### EVS-B23 Bench dry run

WHEN `evals bench run --check` runs THE engine SHALL start nothing and print every cell with its case, setup, repetition and whether it is invalid, already has a row, or would run, and an estimate: the median cost of the workflow's ended runs recorded under the state root times the cells that would run, or `unknown` when it has none.

- GIVEN a workflow with recorded runs of median cost 0.04 and three cells to run WHEN checked THEN the estimate is 0.12 and no thread is started

### EVS-B24 Bench cap

WHEN the cost a bench run has spent, plus the median recorded cost of one cell where the workflow has ended runs, would pass the cap (default as EVS-B14) THE engine SHALL start no further cell, write a row `not_run` with reason `cap` for each cell left, and exit 5.

- GIVEN cells of 0.04 each and a cap of 0.10 WHEN two cells have run THEN the third is `not_run` and the verb exits 5

### EVS-B25 A bench rerun skips cells that have a row

WHEN `evals bench run` runs a suite whose cell already has a row on the same setup digest whose status is neither `not_run` nor `invalid` THE engine SHALL skip that cell, unless `--again` is given, when it runs every cell again.

- GIVEN a run stopped by its cap WHEN rerun with a higher cap THEN only the `not_run` cells run

### EVS-B26 A stopped cell is no loss

WHEN a cell's run ends at a pause with no recorded answer left or with exit 5 reason `infra` ([BUD-B8](budgets-and-failures.spec.md)) THE engine SHALL record the cell `paused` or `infra_failed`, counted in no rate.

- GIVEN a cell whose sessions fail for infrastructure WHEN it ends THEN its row is `infra_failed`, not `failed`

### EVS-B27 Bench report

WHEN `evals bench report <workflow> <suite> [--json]` runs THE engine SHALL print with no model call, from the latest row of each cell (one `not_run` only where the cell has no other), for each setup the cases run, the end-state pass rate, the outcome-met share, the median and total wall time, the total cost, the cost per pass, the pass rate of each repetition and the cases whose repetitions differ, each cell `paused`, `infra_failed`, `not_run`, `invalid` or `needs_person` listed apart and counted in no rate.

- GIVEN a setup whose cells passed once, failed once and failed for infrastructure once WHEN reported THEN its end-state pass rate is 0.50 and the third cell is listed apart

### EVS-B28 Paired result of two setups

WHEN `evals bench report` is given `--pair <a> <b>` THE engine SHALL score each case that both setups completed by its share of passing repetitions, count `b` above `a` a win, below a loss and level a tie, and decide `b` against `a` by the paired trial's rule with no guard ([PRP-B19](improvement-proposals.spec.md)): `not_shown` with the counts under 8 non-tied pairs.

- GIVEN two cases that both setups completed, `b` ahead on both WHEN paired THEN the result is `not_shown`, reason `too_few_pairs`, with 2 wins

### EVS-B29 The same rows give the same report

WHEN `evals bench report` reads rows it has read before THE engine SHALL print the same output.

- GIVEN no new row WHEN the report runs twice THEN both outputs are equal

### EVS-B7 Stamp needs green model-free regression suites

WHEN `upgrade-check --stamp` runs for a workflow whose `check` regression suite has one failing case THE engine SHALL write no stamp and print the failing case ([LIF-B2](lifecycle-and-evals.spec.md)).

- GIVEN one failing check regression case WHEN `upgrade-check --stamp` runs THEN no stamp is written

## Acceptance criteria

- EVS-AC1 (EVS-B3, EVS-B17): Every scenario of EVS-B3 is reproduced by the figures function
- EVS-AC2 (EVS-B5, EVS-B15): The corrected rate of EVS-B5 is reproduced, and every label of EVS-B15 appears for its states in a fixture report
- EVS-AC3 (EVS-B13): No live suite can start under the test marker
- EVS-AC4 (EVS-B16, EVS-B4): A `needs_person` result counts in no rate and leaves a finished regression suite `incomplete`
- EVS-AC5 (EVS-B14): A live suite record contains no request, output or model text, by a canary test
- EVS-AC6 (EVS-B18): `evals report` and `evals grade` make no model call
- EVS-AC7 (EVS-B1, EVS-B2, EVS-B6, EVS-B7, EVS-B8, EVS-B9, EVS-B10, EVS-B11, EVS-B12): Fixtures cover a check without a fail case, both line endings, a fixture's git facts, step and workflow trials, each assertion form, graduation, the cap and the stamp refusal
- EVS-AC8 (EVS-B19, EVS-B20): On an engine fixture workflow `evals suite check` exits 2 naming the cause for each fault of EVS-B20, exits 0 for a suite of one setup, and no executor is called
- EVS-AC9 (EVS-B21, EVS-B23): On an engine fixture workflow with a stand-in executor, `evals bench run --check` lists every cell with an estimate and starts no thread, and `evals bench run` starts each valid cell in its own worktree under its setup's settings and writes one `bench` row per cell
- EVS-AC10 (EVS-B24, EVS-B25): A bench run whose cap stops it exits 5 with `not_run` rows for the cells left, and its rerun runs those cells only, all cells with `--again`
- EVS-AC11 (EVS-B26): A cell that pauses and a cell that fails for infrastructure are rows `paused` and `infra_failed`, neither `failed`
- EVS-AC12 (EVS-B22, EVS-B18): No bench row holds the case's request, by a canary test, and `evals report` lists no bench row as a suite
- EVS-AC13 (EVS-B27, EVS-B29): On an engine fixture suite of three setups run by `evals bench run`, `evals bench report` prints each figure of EVS-B27 per setup, lists the `infra_failed` cells apart from every rate, calls no executor and prints the same text and JSON when run twice
- EVS-AC14 (EVS-B28): `--pair` on that suite prints `not_shown` with reason `too_few_pairs` and the counts of wins, losses and ties
- EVS-AC15 (EVS-B10, EVS-B32): Against a fixture package with a step case of a unit whose gate has no judge and a step case of a mapped step that holds an `item`, `evals run --kind step` reads both and lists neither invalid, renders the item as a map renders one, and grades a step trial of the first by code alone with no judge state read, `passed` when its check passes and its assertions hold and `failed`, not `needs_person`, when its check never passes within the budget; [the step-case spec](eval-step-cases.spec.md) owns the behaviours
- EVS-AC16 (EVS-B10, EVS-B30, EVS-B31): A step trial runs in a fresh repository made from the case's `workspace/` with its gate's fallback removed, and its back targets too for a case with no `expect_end`, one that is refused, stops at a pause that is no end of its step or fails for infrastructure is recorded `invalid`, `paused` or `infra_failed` and counted in no rate of the suite run, and `evals run --kind step` runs a case as many times as its `trials` field says
- EVS-AC17 (EVS-B10, EVS-B33): Against a fixture package with a mapped step, a plain step and cases of both, a stand-in executor that records its calls is called once for each trial of a mapped step's case with the item's id handed to the unit's check, a plain step's case runs with no source unit, and a mapped step's case with no item or a wrong one and a plain step's case with an item are listed invalid
- EVS-AC18 (EVS-B34, EVS-B37): On a fixture package with step cases of two units, `evals run --kind step --unit` runs only the named unit's cases, under `--role` and `--trials`, and its `--json` document and every row name the unit, while a run with no `--unit` names none
- EVS-AC19 (EVS-B35, EVS-B36): `--unit` naming a unit with no step case exits 2 naming the units that have cases, and `--unit` with `--kind check` exits 2, and neither starts a session or writes a row
- EVS-AC20 (EVS-B38): `evals run` exits 1 when a `regression` row is `failed` or `invalid`, and 0 when the rows are `passed`, `needs_person` or `paused`, a `capability` row is `failed` or a step case is only listed invalid
- EVS-AC21 (EVS-B39): An assertion whose `path` leads outside the workspace and one that names no form both fail, although the file that each means exists
- EVS-AC22 (EVS-B40): On a fixture package, `evals report` shows a regression step suite that holds a `passed` trial and an `infra_failed` trial as `incomplete`
- EVS-AC23 (EVS-B41): On a fixture package with the improvement loop on, a step trial that ends with exit 4, a workflow trial and a bench cell start no judging session and no session review, the exit of a proposal's trial is final as any run's is, and the first run after five suite trials of a new stable-mode version is planned `full`

## Open questions

- Should a workflow declaring `stable` also need a live regression suite result on its current binding, not only green model-free suites? Until answered: not in the first release, because live suites cost money and need the owner's run. Owner: owner.
- The default cap of $20 per live suite run is low: a full replay of a workflow's cases costs far more, and workflow suites will usually need a higher cap set by the operator. Owner: owner.
- Not built yet: `max_level` of a workflow case is not enforced, a test-result assertion does not exist, and the per-criterion pass rates of `report` do not yet carry the judge's state (the step suite's rate does), so EVS-AC2 is not met. Owner: engine owner.
