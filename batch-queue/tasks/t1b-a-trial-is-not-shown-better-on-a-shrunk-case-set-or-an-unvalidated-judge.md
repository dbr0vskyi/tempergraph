A trial of a change to a judge's brief is never reported as better when the change left a labelled case unscorable, and a trial on first-pass yield of a gate that has a judge waits for an accepted judge and no longer starts by default (issues: #590, #589; replaces the earlier draft `n2`)

Ready (2026-12-15), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-15, operator): the owner decided the direction of this request on 2026-12-15 (queue documents, the decisions of that day). Where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate.

Owner decision (2026-12-15). (a) For a trial of a judge's brief on labelled cases: "a patch that makes any labelled case unscorable can never be reported as shown better; the trial says 'not comparable: N cases unscorable' and a person relabels those cases first." (b) A trial on first-pass yield of a gate that has a judge waits for an accepted judge, as the judge-graded targets of PRP-B20 do, and a trial started with no target on a judged gate takes a target that needs no judge (run cost).

Known to bear on it, read before the plan:

- `improvement-proposals.spec.md` (30,666 bytes): PRP-B18, PRP-B19 (the decision rule and its three words), PRP-B6, PRP-B20, PRP-B8, PRP-B25. `proposal-case-isolation.spec.md` (28,782 bytes): PCI-B9 to PCI-B11 (unscorable cases are listed, not counted), PCI-B15 (reason words), PCI-B16, PCI-B17. `feedback-and-judge-reliability.spec.md` (`reliable`), `judge-calibration.spec.md` (`accepted`).
- PCI-B11 and PRP-B19 are spec behaviours this request narrows; the record `paired-trial-on-a-fixed-case-set` has status proposed, so no new record is needed; if the run finds an accepted record that states them, it stops and asks.

## Measured

Base: trunk `238876cc1`, engine 0.12.1 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/improve/`.

- `trials.py`: `DECISIONS` (near line 34) is `shown_better`, `not_shown`, `regressed`, `aborted`; there is no word `shown_worse`, the worse case is `regressed`. `decide` (near line 101) is shared by both trial kinds. `trial_grader` (near line 394) collects `lost` (cases arm A scores and arm B cannot score on every label) into `out["unscorable"]` near line 450 and then calls `decide` over the pairs that exist, so a patch that loses cases can still end `shown_better` (PCI-B11, as built by the earlier requests `n3c` and `n3d`).
- Readers of the word: `trials.py` near lines 330 and 407 (a trial starts only from `drafted`, `not_shown`, `aborted`) and `result_text` (near line 495); `proposals.py` near line 39 (`STATES`), near line 1088 (`open_pr` takes `shown_better` or `drafted`) and `report_body` (near line 1036); `autonomy.py` near lines 24 and 189 (a draft pull request only on `shown_better`); `loop_report.py` near lines 94 and 152 (the funnel); `cli/improve.py` near line 764.
- Default target and judge check: `trials.py` near line 337 (`first_pass_yield(<unit>)` when the proposal names a unit, else `run_cost`), `JUDGE_GRADED` near line 33 (three metrics), `_judge_ready` near line 307 (needs `reliable` and `accepted`), called near line 341 only for those three. Its refusal text names the judge and the grade but not the command that shows it. `calibration.judged_gates` (near line 151) lists the gates with a judge.
- Tests that pin today's default: `test_a_trial_decides_on_paired_cases` and `test_in_sample_case_is_reported_apart` (`tests/test_proposals.py`) run a default trial on a judged unit.

## Acceptance criteria

1. A trial of a proposal of side `grader` whose patch leaves at least one case unscorable for the patched arm (`unscorable.count` above 0) ends with a verdict of its own in the closed set, `not_comparable` with the reason `unscorable_cases`, never `shown_better`, `not_shown` or `regressed`, whatever the pairs that exist show; its pairs and counts are still recorded. No reader treats it as better: the loop opens no draft pull request for it, `improve open` refuses it as it refuses `not_shown`, the loop funnel counts it apart and not under `shown_better`, and a trial may start again after relabelling. A fixture drives `improve propose` (a person's patch), `improve trial` and the loop step, with a patch that rewords a criterion a label names and a scripted judge that wins every pair; it reads `shown_better` on the base (must-fail).
2. The verdict is shown with the count and the closed reason words of PCI-B15 exactly where the verdict is shown today: the output and `--json` of `improve trial`, `improve show`, the result comment of PRP-B25, the body of any pull request text built from the trial, and the loop report text and `--json`. No text holds a case id, label, criterion or fixture text. With no unscorable case those texts and records are as on the base.
3. A trial whose target is `first_pass_yield(unit)` for a unit whose gate has a judge is refused before spend (exit 2, no trial record, no case started) unless that judge is `reliable` and `accepted`, as for the three targets of PRP-B20. The message names the gate, which condition fails, the free command that shows it (`evals bar <workflow>`, `labels grades <workflow>`) and `run_cost` as a target that stays open. A gate with no judge keeps `first_pass_yield(unit)` as on the base, and so do `run_cost` and `label_agreement`. A scripted arm runner that records its calls proves nothing started.
4. A trial started with no target on a proposal whose unit's gate has a judge takes `run_cost`, not `first_pass_yield(unit)`; on a gate with no judge the default is `first_pass_yield(unit)` as on the base; a grader proposal keeps `label_agreement(gate)`. The trial record's `target_metric` shows which.
5. Everything else is as on the base: the decision of `decide` for a trial with no unscorable case, a trial on `run_cost`, the caps, the case set, stale base, weakening proposals, the guards, and every decision of the table of PRP-B6, proven by the existing tests unchanged.

Existing tests change by one rule: a test changes only where it pinned `shown_better` for a grader trial that lists unscorable cases, started a default trial on a judged unit, or pinned the exact text of a refusal this request rewords; each is named in the report with its reason, and any other changed assertion is a finding. Each new test carries its spec behaviour id and drives a real fixture through `improve trial` or the loop step, never `decide` on a hand-built list.

The specs stay within 30,720 bytes (`wc -c`): `improvement-proposals.spec.md` has 54 free and gets only a pointer in PRP-B19 and PRP-B20; the grader verdict goes to `proposal-case-isolation.spec.md` with a clause narrowing PCI-B11; the first-pass-yield rule and default target go to a spec of its own. Generated files stay as the generators write them. One change note, with a human `line` of at most 25 words and the `group` `Improvement loop`, goes in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_proposals.py tests/test_grader_trial_case_set.py tests/test_unscorable_counts.py tests/test_calibration.py` (add each new test file), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- Give `trial_grader` one more step after `decide`: when `unscorable.count` is above 0, replace `decision` and `reason`; add the word to `DECISIONS` and `STATES` and to the states a trial may start from.
- `first_pass_yield` with no unit named counts every gate: treat it as judged when any gate has a judge.

## Out of scope

- How a person relabels, the case set itself (#598, #599, #600), how a judge becomes `reliable` or `accepted`, the watch of PRP-B9.

Likely files: `improve/trials.py`, `improve/proposals.py`, `improve/autonomy.py`, `improve/loop_report.py`, `cli/improve.py`, `docs/specs/proposal-case-isolation.spec.md`, `docs/specs/improvement-proposals.spec.md` (pointers), a new trial-targets spec, tests beside them, one change note.

Must not run beside a request that edits `improve/trials.py`, `improve/proposals.py`, `improvement-proposals.spec.md` or `proposal-case-isolation.spec.md` (#598, #599, #600).
