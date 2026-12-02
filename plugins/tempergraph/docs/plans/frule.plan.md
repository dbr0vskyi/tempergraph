---
task: frule
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md, plugins/tempergraph/docs/specs/friction-causes.spec.md, plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md, plugins/tempergraph/docs/specs/self-improvement.spec.md]
---

# Plan: the loop files a friction finding only when it names a failing thing at one unit

## 0. Hand-off

- Triage note: `plugins/tempergraph/docs/tasks/frule.triage.md`; hand-off: `plugins/tempergraph/docs/tasks/frule.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B7, FFD-B10 to FFD-B13, FFD-B17 to FFD-B19, FFD-AC17 to FFD-AC20), `plugins/tempergraph/docs/specs/friction-causes.spec.md` (FRC-B1, FRC-B14, FRC-B19, FRC-B20 and their criteria), `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B54, SIL-AC65, through the hand-off's list and a search). The collateral specs the hand-off names (`self-improvement.spec.md`, `supervision-metrics.spec.md`, `session-review.spec.md`, `runs-without-a-final-exit.spec.md`) were edited by discovery; no row of this plan edits any spec.
- Code read: `improve/filing.py` (`decide` 197-265, `_file` 1053-1089, the paths that send queued entries 680-794, `_decide` 887-979, `_dry_records` 982-1022), `improve/causes.py` (the catalog 29-145, `_answers` 164-255, `derive` 258-416), `improve/child.py` (568-642), `improve/loop_summary.py` (51-69), `improve/record.py` (210-305), `tests/test_friction_causes.py` (255-333) and `tests/test_loop_child.py` (133).
- Extra files opened beyond the hand-off's list: `improve/lenses.py` (22-74), to settle the reader of class `fault` (the friction lens); `docs/guides/improving-workflows.guide.md` (lines 7-11), to find the document the rule makes false; `tempergraph.commands.json` and `tempergraph.regenerations.json`, for the verification commands and the generated outputs (none of this plan's files is one).
- Why this design: `decide` already records any class other than `fault` under its class word, so the four working causes need only the reclassification of FRC-B1, FRC-B14, FRC-B19 and FRC-B20 in `causes.py`; the filing rule is one test on a decision that would have filed, placed after every existing reason, so a finding that would not file keeps its reason and only a removed filing is recorded `no_failing_thing`. A held-back finding is a `recorded` result already, so a dry run, the "seen again" comment path and the summary's count need no second mechanism: `_file` sends only `file` decisions to the shared `_decide`, and the summary counts the `recorded` results by reason.
- Settled from the hand-off's "Left to the plan":
  - U7, the byte budgets: no row adds text to a spec. No shell is open in this step, so the sizes are the hand-off's figures (the friction causes spec about 29.1 KB, the friction filing decisions spec about 27.7 KB, both under 30,720 bytes); the gate measures them. A figure above the budget is discovery's defect and goes back to it.
  - The tests whose fixtures file a finding that names nothing: Phase 2, test rows only, so they pass before and after the rule.
  - The field that holds the id of a failed check finding or criterion: the rule reads the finding's `failed` (a non-empty list of ids, the check record's own name in CHK-B26) and its `criteria` (FRC-B8's mapping of ids to counts). The request `f-body-dropped-facts` writes `failed` onto `check_fail` findings; until then a `check_fail` finding is recorded `no_failing_thing` (A4).
  - A unit is named when the finding's `unit` is not empty; `from_unit` never counts as a second unit (hand-off U1).
  - Entries queued before the rule: no row. `_redeliver` and `_comment_bound` send a queued entry without `decide`, and an entry of a finding now held back leaves by the expiry of ISS-B18; FFD-B19 states nothing about earlier entries.
  - `tool_access:unclassified`: no row. FFD-B17 lists the code `tool_access:<refusal class>` and states no exception, so a `tool_access` finding with any detail names a failing thing.
  - The friction judge is still asked about a finding the rule holds back, and `status --detail` and `attention` show no `held_back`: neither is asked, no row.
  - A judgement with no gate record after it is not followed by a trip back, so its finding is class `fault` (FRC-B19): a test row of Phase 1.
  - Readers of class `fault` (the dev-mode friction lens at `improve/lenses.py` 62, clusters at `improve/proposals.py` 140 and 181, fault counts at `improve/promotion.py` 317): they read the class and change nothing; Phase 2 checks their tests for a fixture that relies on a reclassified cause. `STABLE_FRICTION` in `lenses.py` keeps `loop_budget_spent`; the tuple is matched against faults only, so the entry no longer matches, and no row removes it.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A friction finding that its judge's answers decide files, as an issue or as a "seen again" comment, only when it names a unit and a failing thing (a criterion id, a tool name, a refusal class, a capability, or a failed id it holds); otherwise it is recorded `no_failing_thing`, nothing is sent or queued, and it stays in the thread's findings with its class and count | FFD-B17, FFD-B12, FFD-B19, FFD-AC17 |
| R2 | AC 2 | The causes that record the system working have class `designed`: a trip back, a spent loop budget, an operator's `proceed` over a failure the check marked environmental, and a judge block whose every judgement the gate of the same unit and item answered by sending the run back; a judge block with any judgement not so answered stays `fault` | FRC-B1, FRC-B14, FRC-B19, FRC-B20, FRC-AC1, FRC-AC14, FRC-AC19, FRC-AC20 |
| R3 | AC 2 | A finding of class `designed` is recorded `designed` and files nothing, whatever its judge answered and whether it answered; FFD-B7's pattern-rule-alone decision holds for class `fault` only | FFD-B18, FFD-B7, FFD-AC18 |
| R4 | AC 3 | A dry run decides each held-back finding as a filing does: it leaves a `loop_result` record with the reason and no `would_file`, `would_comment` or `would_bind` record, no draft and no write to the host | FFD-B19, FFD-AC19 |
| R5 | AC 3 | The `loop_summary` record holds `held_back`, the findings recorded instead of filed at the exit counted by reason (`autonomy_record` included), empty when none, in a dry run as in a filing | SIL-B54, SIL-AC65 |
| R6 | AC 4 | A replay through the loop child of one thread holding a trip back, a judge block then a trip back, a `proceed` over an environmental FAIL, a spent loop budget, a judge block then a retry, and one finding that names a criterion at one unit, files one issue for the judge block then retry and records the other four `designed`, and in a dry run leaves one `would_file` record and writes nothing to the host | FFD-AC20, FFD-B17, FFD-B18, FFD-B19 |
| R7 | AC 2 | The rule reads cause classes, cause codes, gate verdicts and reason words only: no engine source or engine test fixture of the rule names a workflow, a workflow's unit or a workflow's criterion | FFD-B17, FFD-B18, FRC-B19 |
| R8 | AC 4 | The engine suite, `ruff check src tests` and `mypy` pass; each new test carries the id of the criterion it proves; the user guide states the rule | FFD-AC17, FFD-AC18, FFD-AC19, FFD-AC20, SIL-AC65 |

## 2. Phases

### Phase 1: The causes that record the system working are designed

Goal: findings of a trip back, a spent loop budget, a `proceed` over an environmental failure and a judge block that the gate answered by sending the run back have class `designed`, and a judge block with any judgement not so answered, or with no gate after it, has class `fault`.
Weight: light

### Phase 2: Existing fixtures name a failing thing

Goal: every test that files an issue or a comment from a fixture finding, in the files `test_filing.py`, `test_friction_replay.py`, `test_friction_base_rate.py`, `test_pause_findings_at_final_exit.py`, `test_pause_hand_on.py`, `test_review_corroboration.py`, `test_loop_issues.py`, `test_loop_child.py`, `test_loop_summary.py` and any other test file whose fixture files a finding that names nothing, uses a finding that names a unit and a failing thing, keeping its assertions, so that the tests pass before and after the rule.
Weight: heavy (many-tests)

### Phase 3: The loop's decision holds back a finding that names no failing thing

Goal: `decide` records `no_failing_thing` for a friction finding that would file and names no unit or no failing thing, records a class `designed` finding `designed` in a filing and in a dry run with the comment path and the queue untouched, and limits FFD-B7 to class `fault`.
Weight: medium

### Phase 4: The summary counts the findings held back

Goal: the `loop_summary` record holds `held_back`, counted by reason from the findings recorded instead of filed, in a filing, in a dry run and under autonomy `record`.
Weight: light

### Phase 5: A replay gives exactly the filings the rule says

Goal: a replay through the loop child of fixture records holding the four working cases, a judge block followed by a retry and a finding that names a criterion at one unit files one issue and records four `designed`, in a filing and in a dry run.
Weight: medium

### Phase 6: The guide is true and the gates pass

Goal: the user guide describes the filing rule, the four designed causes and the held-back count, and the engine suite, lint and types pass.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_friction_causes.py tests/test_improve.py tests/test_filing.py tests/test_answer_filing.py tests/test_friction_base_rate.py tests/test_friction_replay.py tests/test_loop_child.py tests/test_loop_summary.py tests/test_dry_run_matches_filing.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: its "What happens on its own" section says the job files one de-duplicated issue per cause for the findings it judges, and that `answer_overrode:<kind>` (a `proceed` over a failed check, environment, gap or budget) is class `fault` that files by its count; after the rule a finding files only when it names a unit and a failing thing, `answer_overrode:environment` and the other causes that record the system working (a trip back, a judge block the gate sent back, a spent loop budget) are `designed` and file nothing, and the loop's summary counts what it held back by reason
