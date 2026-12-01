The switch between one code session and phases can be tried on a plan over its limits, records measures that exist when it runs, and holds its limits in one place (issue: #317)

Ready. Package only (`plugins/temperspec-tgraph`); no engine change. Slice 1 of #317: it makes the trial possible and adds the measures. No limit changes in this run.

Owner decision of 2026-12-01 (recorded on #317): the goal of the switch is quality first, reached at the lowest cost. Pauses and human touches may improve over time and are not the target of this change. No limit changes until a trial of 5 runs shows that quality holds; quality is measured per run as the findings of the independent review, the retries of the code gate, and the defects fixed at merge.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Spec `code-mode` holds two open questions this request touches: whether a run chooses its arm again after a trip back (criterion 6 keeps today's answer) and what a named `single` arm does on a plan with no task rows (criterion 1 answers it).

Measured, trunk at `b02c34c8` (paths under `plugins/temperspec-tgraph`; 43 runs reached the switch, 34 took `phases`, 9 `single`):

- The switch reads 7 facts of the plan check (`workflow/temperspec/checks.py:1502-1574`, `specfmt.plan_facts`): `phases`, `rows`, `test_rows`, `files`, `commands`, `reading_bytes`, `heavy_phases`. The limits exist three times: `routing/code_mode.json`, `specfmt.SIMPLE_MAX` (`workflow/temperspec/specfmt.py:74`, read by `ts-plan-size`) and the Complexity table of `rules/plan.rule.md`; CDM-AC7 compares two of the three.
- A plan that says `complex` carries no task rows (`rules/plan.rule.md`, Phases and task rows; CDM-B2, CDM-AC4), so `rows`, `test_rows` and `files` are 0 at the switch in 34 of 34 `phases` runs. They are real only for a `simple` plan (7 to 12 rows in the 9 `single` runs).
- `--arm code_mode=single` on a plan over a limit: the plan must say `complex` (`ts-plan-size`), has no rows, and the code gate fails `ts-code-rows` (`checks.py:1938`; spec `code-mode`, Open question 2). No run has used a named arm (0 of 43). The trial #317 names cannot pass today.
- At the switch: phases 3 in 5 runs, 4 in 6, 5 in 10, 6 in 9, 7 or 8 in 4; commands over 3 in 15; a heavy mark in 17.
- Limits of 4 phases and 5 commands would flip 6 of 34 on the switch's inputs (`i101`, `i148`, `i205`, `i206`, `i281`, `i306a`). Two of them delivered 24 and 23 code files. Their expanded plans hold 19 to 39 rows, 8 to 19 test rows, 7 to 32 files; no expanded plan of the 34 is inside the row limits (12, 6, 10).
- 7 of 34 `phases` runs delivered no more than the largest `single` run (4 code files, 374 code lines): `i196b`, `i197a`, `i21b`, `i274`, `i281`, `i295r`, `i306a`. Their expand and phase units cost a median 4.19 USD and 15 session-minutes, their whole build 5.56 USD and 26 sessions, against 1.79 USD, 15 min and 3 sessions for the code step of the 9 `single` runs. 4 of the 7 are in `phases` through a heavy mark, 2 through the limits proposed in #317.
- Phase gates: 43 failed checks in 21 runs (criteria named: `ts-phs-proof` 10, `ts-phs-rows` 4, `ts-phs-order` 1), 1 judge finding (`ts-phs-scope`); retries cost a median 0.26 USD a run. Each of those criteria is also a criterion of the code gate. The phase gate runs no command; `ts-code-verify` failed at the join in 9 of 34 runs.
- Stops: 12 of 34 `phases` runs (35%) and 1 of 9 `single` runs; the last pause before a stop was at a unit both arms share in 10 of the 12. 25 of the 82 pauses of `phases` runs were at phase or expand units.

## Acceptance criteria

1. A run started with the arm `single` on a plan that is over a limit reaches the code gate with a plan that carries its task rows and proof table, and that gate can pass. The `route` record still says `chosen_by: operator` and `would_choose: phases`.
2. For every plan, with or without task rows, the plan check records how many source files and how many test files the plan says the change will touch, counted from the plan's text by the check, and fails a plan that names none. The `route` record of the switch shows both numbers.
3. A plan that names a file to change that does not exist and is not marked new fails the plan check naming the file.
4. After the code step, a record says how many source and test files the run changed against the numbers of criterion 2, so that a report can compare them for finished runs.
5. The limits of the switch, of the plan check's `simple` rule and of the plan rule's table cannot differ: one test, carrying the id of its spec criterion, fails when any of the three differs from the others.
6. Nothing else about the choice changes: with no named arm every plan fixture of the package takes the arm it takes today, the arm of a run is kept after a trip back, and no limit has a new value.
7. Spec `code-mode` states which measures are real for which plans, drops or rewords the open question that criterion 1 answers, and names the trial below as a live check: 5 runs, the three quality measures (findings of the independent review per run, blocking and not; retry sessions of the code gate per run; defects fixed at merge per run), cost per run as the second figure, and the rule that no limit changes unless quality holds.
8. The package's own tests, `ruff check` and `mypy` pass; each new test carries the id of the spec criterion it proves; the package version follows the repository's version rules.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; no criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: spec `code-mode` (CDM-B2 to CDM-B5, CDM-B8, CDM-AC3, CDM-AC4, CDM-AC7), `plan`, `plan-rows`, `expand`, `code`; engine specs `complexity-routing` (CXR-B6, CXR-B7, CXR-B9, CXR-B10) and `run-settings-and-overrides` (RST-B19: the key `code_mode.arm`); `rules/plan.rule.md`. Discovery may choose otherwise and says why.

- Criterion 1: the plan prompt reads the named arm (the resolved setting is in the step's context) and writes rows for every phase when it is `single`; `ts-plan-size` then accepts `complex` with rows. The other way (the expand step, then one code session) needs a third arm and is left to the owner's answer.
- Criteria 2 and 3: a `Files` list in the plan's hand-off or phases section, one line per file with `new` where it applies; `specfmt.parse_plan` reads it; two more facts beside the seven. They are measures of the switch with no bound in the rules file yet.
- Criterion 4: a fact of the code check, from the changed paths it already reads.
- Criterion 5: `SIMPLE_MAX` is read from `routing/code_mode.json`, or a test parses all three.
- The trial, after the merge: 5 runs whose plan lists at most 4 source and 6 test files, started with `--set code_mode.arm=single`. Compared with the 7 measured `phases` runs of the same delivered size (build 5.56 USD, 26 sessions) and the 9 `single` runs (1.79 USD; retry sessions of the code step: median 0, max 2).
- Quality holds when, against those 7 runs, the 5 trial runs have no more blocking findings of the independent review per run at the median, no more than 1 retry session of the code gate at the median, no more than 1 of 5 returns from the code gate to the plan (history: 4 returns in 3 of 43 runs), and no more defects fixed at merge per run. The baseline of review findings and merge fixes of the 7 runs is read from their records when the trial starts; it is not measured in this draft. Cost is read only after quality: the lower build cost counts when quality holds.
- Pauses and human touches are recorded for the trial runs and decide nothing.

## Out of scope

- Any new limit value (phases 4, commands 5, a bound on listed files): the next slice, only when the trial shows quality holds.
- Fewer pauses or human touches as a goal of the switch.
- Whether a heavy mark alone still sends a run to `phases` (the only sign in 4 runs): an owner decision.
- A choice made after the expand step, parallel phases (#77), a cheaper model for phases (#66), the guide (#14).
- Re-choosing the arm after a trip back.
- Any engine change, and the quick lane.

## Later slices

- The switch's bounds read the listed files; phases and commands stop deciding alone.
- The report by arm (`report --switch`) gains the listed and changed file counts.

Likely files: `routing/code_mode.json`, `workflow/temperspec/specfmt.py`, `checks.py`, `__init__.py`; `rules/plan.rule.md` and its installed copy; `prompts/plan.md`, `judges/plan.md`; `docs/specs/code-mode.spec.md`, `plan.spec.md`; `docs/plans/live-checks.plan.md`; `evals/checks/plan`, `tests/`; `outcome.json`, the stamp; the plugin manifest and one change note.

Order: after `r6-lane-setting.md` (same check file), before any change to the limits. Not beside `i203b` (`rules/plan.rule.md`, `prompts/plan.md`, the row checks), `i307a`, `i83b`, `i83c`, `r1-discovery.md` (`checks.py`, `specfmt.py`, `outcome.json`). Expected lane: full.
