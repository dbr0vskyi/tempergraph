# Code report: m4b

## Verification

The commands below are the plan's, each run once through the check preview after the last phase. The phases' own runs were plain commands over the test files each phase names (all with `-n 0`).

- Phase 1: `tests/test_repeat_records.py` passed, 8 tests.
- Phase 2: `test_repeat_classes.py`, `test_friction_causes.py`, `test_friction_rate_causes.py` and `test_improve.py` passed; `ruff check src tests` and `mypy` were clean.
- Phase 3: `test_environment_causes.py` and `test_answer_findings.py` passed.
- Phase 4: `test_filing_rule_from_runs.py`, `test_filing.py`, `test_friction_base_rate.py`, `test_loop_summary.py` and `test_friction_replay.py` passed.
- Phase 5: `test_loop_failure_facts.py` passed, 63 tests.
- Phase 6: `test_repeat_classes_live_issues.py` passed, 4 tests.
- Phase 7: `test_spec_budget.py`, `test_spec_form.py`, `test_engine_workflow_boundary.py` and `test_hold_filing_guide.py` passed, 19 tests.
- Plan verification commands (section 3): the result of the preview run is the gate's evidence; this report does not wait for it.

Specs read for step 7 beyond the plan's front matter (searched for `recovered` and for `designed` next to the changed causes): `review-repeats.spec.md` (line 17), `central-run-stats.spec.md` (lines 90 and 96), `self-improvement.spec.md` (lines 53, 110, 180 to 181, 225), and the guide `improving-workflows.guide.md` (lines 7 and 11). None is made false: they use `designed` for causes that stay `designed` (a person's input or approval, `request_ambiguous`, `agent_decided`) or for the class of an earlier history line, and no spec outside the plan holds `recovered`.

## Deviations

- Phase 2: in `cause_of`, `answer_overrode:environment` became class `infra`, side `workflow`, with a remedy naming the check and the environment, as row 2.4 asserts; row 3.5 names the same change, so the tests that pinned `designed` for it were rewritten in phase 3 and phase 4. Judge-block findings out of `derive` carry no `class` key (the catalog gives `fault`), so older asserts read `f.get("class", "fault")` in `test_friction_causes.py` and `test_filing_rule_from_runs.py`.
- Phase 3: `infra` is accepted in `_names_failing_thing` directly and not added to `NAMING_CAUSES`; `cause_of` gives `infra:<cause>` a remedy naming the session cause; infra findings of side `host` now record the reason `host` (was `infra`).
- Phase 4: row 4.1 moved an old infra `counted` assertion to class `designed`. Row 4.3's repaired-judge-block test needs a step that writes a new untracked file on each run, so the retry counts as `repaired`, the finding is `polish` or `undecided`, recorded, and nothing is filed. Row 4.4's fixture had a budget pause that named no failed id, so one environmental check FAIL record on `gate_c` naming `c-c` was added; the replay files 3 issues and the dry run gives 3 `would_file`.
- Phase 5: the count check `len(ids) == 11` in `test_loop_failure_facts.py` became 12, because `loop-failure-facts.spec.md` now holds LFF-AC12.
- Phase 6: `repeat_class` is asserted on the findings (child results do not carry it); a dry run's `would_file` result carries reason `fault` and a filed result carries none, so reasons are compared on recorded results only and that difference is asserted. Ops are compared with `filed` read as `would_file`.
- Row 6.1, after the independent review (blocking finding 1: the fixture was three invented units and showed nothing of the live issues' causes): `test_repeat_classes_live_issues.py` is rebuilt as one segment of three groups of old-shape records, one for each of #382, #383 and #384, with the shape and counts the task measured and generic ids (the task and R9 forbid naming the workflow, a unit or a criterion). #382's cause is a block of one criterion over 34 items of a mapped unit, 32 cleared by the next judgement and 2 blocked again; #384's is 38 items, 27 cleared and 11 blocked again; #383's is one check that fails two ids and passes on the next check. The test shows `signals` `repeated` 2 and `unrecorded` 32 for #382 and `repeated` 11 and `unrecorded` 27 for #384, so both are `avoidable` and file (`would_file` in the dry run); #383 is `undecided`, recorded and not filed. The pause of each repeated block's item also makes a `gap_escalation` finding at each unit, recorded `no_failing_thing`, so the summary's `recorded` is 5 and `held_back` is `undecided` 1 and `no_failing_thing` 1. Plain runs: that file passed (4 tests), `ruff check src tests` and `mypy` were clean. The non-blocking findings 2 to 7 of the review are not part of this visit's reason and are not changed.
- Phase 7: the guide test was edited before the guide; it was not run against the old guide to see it fail.
- Join visit: the first preview found `ruff` F841 (an unused `f` in `filing._judged`, removed) and `test_a_failed_id_that_is_no_id_is_left_out_of_the_finding_and_the_report[False]` failing, because row 5.2 put the repeat clause after the facts and the issue line no longer ended in ``failed `c-ok`.``. In `_figures` of `filing.py` the repeat clause now comes before the facts, so the existing test keeps its assertion; no spec fixes the order of the clauses. Both fixed files pass `ruff check src tests`, `mypy` and `tests/test_filing_rule_from_runs.py` with `tests/test_loop_failure_facts.py` (plain runs).
- Row 1.1's test of a switch unit (no step session, `changed` none, EVT-AC14) was added in a later visit; the code from the earlier attempt already gave it, so it did not fail first.
- No row is left unmarked. No spec was found false by this change.
