---
task: t1b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/trial-comparability.spec.md, plugins/tempergraph/docs/specs/trial-targets.spec.md, plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md, plugins/tempergraph/docs/specs/improvement-proposals.spec.md]
---

# Plan: a grader trial that loses a case is not comparable, and a judge-graded first-pass-yield trial waits for its judge

## 0. Hand-off

- Triage note: `docs/tasks/t1b.triage.md`; hand-off: `docs/tasks/t1b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/trial-comparability.spec.md` (TCO-B1 to TCO-B3, TCO-AC1, TCO-AC2), `plugins/tempergraph/docs/specs/trial-targets.spec.md` (TGT-B1 to TGT-B4, TGT-AC1 to TGT-AC4), `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B9 to PCI-B11, PCI-B14 to PCI-B17, PCI-AC12, PCI-AC19), `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B5, PRP-B6, PRP-B8, PRP-B13, PRP-B18 to PRP-B20, PRP-B25)
- Files opened beyond the hand-off's reading list: `plugins/tempergraph/engine/tests/test_proposal_case_isolation.py` (lines 258-369, the fixture that drives `improve propose --patch` and `improve trial` through the CLI, which the new test file reuses), `plugins/tempergraph/engine/tests/fixtures/packages.py` (the minimal package's `draft` gate has a judge), `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` and `0.12.0.json` (the shape of a change note), `tempergraph.commands.json` and `tempergraph.regenerations.json`.
- Why this design: the engine already carries the verdict and the count through its output, `improve show`, the result comment, the pull request body and the funnel; the readers compare the decision with enumerated lists. So the verdict is one new word, set in `trial_grader` after `decide`, added to the closed set, the proposal states and the two start states; `improve open` and the loop already refuse or skip every word but `shown_better`. The target rules live in `trial()` beside the existing judge check, which gains a "has a judge" test built on the gates the workflow declares and a message that names the way on.
- Complexity: complex. Measured from the phases below: 13 task rows (limit 12) over 12 files (limit 10); the expand step writes the rows.
- Settled from the hand-off's `Left to the plan`:
  - U1: a gate has a judge when the unit is among the gates the workflow declares a judge for; the test never raises for an undeclared unit, the outcome gate or no unit (R5, R6, R7). A bare `first_pass_yield` (no unit) is named by no behaviour, so it stays as on the base and no row changes it.
  - U3: stored records are not rewritten and no row reads them differently. A stored `shown_better` trial that lists cases still counts in `shown_better_unscorable` and its pull request body still states the count (R3, R4, R8); a proposal in `not_shown` is trialled as before; a record with no new word reads as before.
  - U4: the refusal of a judge-graded target gives one message for every refusal: the gate, the grade or state that fails (the grade first when both fail, as the check reads it), `labels grades <workflow>` for a grade, `evals bar <workflow>` for a state and `run_cost` as an open target; the words `judge-graded target refused before spend` stay its start, so the unchanged test of PRP-B20 keeps matching. A target with no judge to read (`unscored` today) keeps its words and gains the same tail (R5).
  - A grader proposal whose cluster names no unit: no behaviour written, unchanged.
  - The loop's own trial passes no target, so on a judged unit it takes `run_cost` through R7; `autonomy.py` needs no row because its pull request opens on `shown_better` only and `not_comparable` is not among its live states (R2, proven by the loop test).
  - Existing tests that change, each by the task's one rule: `test_a_trial_decides_on_paired_cases` and `test_in_sample_case_is_reported_apart` (`tests/test_proposals.py`, a default trial on a judged unit; they move to a package whose gate has no judge, so PRP-B6 stays proven), `test_pci_ac12_a_listed_case_is_counted_nowhere` (`tests/test_grader_trial_case_set.py`, pinned `shown_better` for a trial that lists cases), `test_pci_ac19_the_loop_report_gives_listed_cases_of_shown_better_trials` (`tests/test_unscorable_counts.py`, hand-written `shown_better` records that list cases) and the decision cases of `tests/test_autonomy.py`, which gain `not_comparable`. Any other changed assertion is a finding.
  - `bench.py` `decide` for `evals bench report --pair` (EVS-B28) is not touched.
  - The change note goes in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` (group `Improvement loop`, `line` of at most 25 words); generated files (stamps, diagrams) are regenerations and get no row.
- Open question (a) of the hand-off: the record `paired-trial-on-a-fixed-case-set` is read as not contradicted; no row depends on it.
- Verification: the full engine suite is run because 18 test files carry ids of the specs of this run, 6 more test the form or budget of every spec, and 6 name a file a row changes by its path; ruff and mypy are the repository's lint and types.
- No row names a file under `.claude/`; no person's edit is needed there.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A trial of a proposal of side `grader` that lists at least one case under `unscorable` is recorded with the decision `not_comparable` and the reason `unscorable_cases`, whatever its pairs show, its pairs and counts recorded as for any trial; `not_comparable` is in the closed set of decisions and the proposal states | TCO-B1, TCO-AC1, PCI-B11, PCI-AC12 |
| R2 | AC 1 | A trial that ends `not_comparable` leads to no draft pull request: the loop opens none, `improve open` refuses the proposal with exit 2, and `improve trial` runs for the proposal as for a drafted one | TCO-B2, TCO-B3, TCO-AC2, PRP-B8 |
| R3 | AC 1 | `report --loop` counts the trials that ended `not_comparable` apart from `shown_better`, with the cases they list, in `--json` and in the text line | PCI-B17, PCI-AC19 |
| R4 | AC 2 | The verdict, its reason and the number of listed cases appear where a verdict shows today (the output and `--json` of `improve trial`, `improve show`, the result comment, the pull request body text, the loop report) with reason words and counts only and no case id, label, criterion or fixture text; a trial that lists no case gives the texts and records it gave | TCO-AC1, PCI-B10, PCI-B16, PRP-B25 |
| R5 | AC 3 | `improve trial` on `first_pass_yield(unit)` for a unit whose gate has a judge exits 2 before spend, with no trial record and no case started, unless that judge is `reliable` and `accepted`; the message names the gate, the grade or state that fails, `labels grades <workflow>` or `evals bar <workflow>`, and `run_cost` | TGT-B1, TGT-B2, TGT-AC1, TGT-AC2 |
| R6 | AC 3 | `first_pass_yield(unit)` for a unit whose gate has no judge, `run_cost` and `label_agreement(gate)` are not refused for a judge's grade or state | TGT-B1, TGT-B3, TGT-AC1, TGT-AC3 |
| R7 | AC 4 | A trial started with no target takes `run_cost` for a producer proposal whose unit's gate has a judge or that names no unit, `first_pass_yield(unit)` for one whose unit's gate has no judge, and `label_agreement(gate)` for a grader proposal; the record's `target_metric` shows it | TGT-B4, TGT-AC4 |
| R8 | AC 5 | Every other behaviour stays: the decision of a trial that lists no case, a trial on `run_cost`, the caps, the case set, stale base, weakening proposals, the guards and each decision of PRP-B6, proven by the existing tests unchanged except as section 0 names | PRP-B6, PRP-B19, PRP-B20, PRP-AC3 |

## 2. Phases

### Phase 1: The verdict `not_comparable` and its readers

Goal: a grader trial that lists an unscorable case ends `not_comparable` with `unscorable_cases` and keeps its pairs and counts, the loop and `improve open` open no pull request for it, the loop funnel counts it apart from `shown_better`, and its proposal can be trialled again; the new test file drives `improve propose`, `improve trial`, `improve open` and the loop step with a patch that rewords a criterion a label names and a judge that wins every pair.
Weight: medium

### Phase 2: A judge-graded first-pass-yield target and the default target

Goal: `improve trial` on `first_pass_yield(unit)` of a judged gate is refused before spend unless the judge is `reliable` and `accepted`, with a message that names the way on; a trial with no target takes `run_cost` on a judged gate and `first_pass_yield(unit)` on a gate with no judge; the new test file records the calls of a scripted arm runner to prove that nothing started, and the two tests that ran a default trial on a judged unit move to a unit with no judge.
Weight: medium

### Phase 3: The guide and the change note

Goal: the paragraph of the improving guide that states the decision, the unscorable cases and the funnel, and the guide's words on the default target, say what the engine now does, and one change note in `0.12.1.json` states the two changes.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The proof table (one row for each of AC 1 to AC 5, with its test file and the command above that runs it) is written by the expand step.

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: the paragraph on unscorable cases says the decision counts the pairs that exist only and that `report --loop` gives `shown_better_unscorable` beside `shown_better`; a trial that lists a case now ends `not_comparable`, the loop report counts it apart, and the target a trial takes with no target depends on whether its unit's gate has a judge
