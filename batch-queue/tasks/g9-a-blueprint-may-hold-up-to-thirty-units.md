A blueprint may hold up to 30 units, and 31 fails as 21 does today (issues: none filed; owner decision of 2026-12-17)

Ready (2026-12-17), small, target 8 to 10 USD. ENGINE (generic), `plugins/tempergraph`: the criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, unit or criterion of a package.

If a criterion conflicts with an accepted decision record or spec, other than the number in SCF-B9 (changing that number is the work), stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Owner's decision (2026-12-17), the chosen option's words: "Raise the engine's limit."

## Need

The authoring blueprint accepts 1 to 20 units. One real workflow package of this repository has 20 units today and needs a 21st (a check-only script unit after its review step). The blueprint cannot list it, and the comparison of the blueprint with the built workflow then reports the missing unit. A blueprint may hold up to 30 units; one with 31 fails as one with 21 does today, with a message naming the limit. Everything else about a blueprint stays as it is.

## Measured

On `origin/dbr0vskyi/trunk` (9401bf303):

- The constant: `plugins/tempergraph/engine/src/tempergraph/author/blueprint.py` line 58, `MAX_UNITS = 20`. It is used at line 178 (`1 <= len(raw_units) <= MAX_UNITS`) and line 179, where the finding `blueprint-invalid` at `$.units` reads "must list 1 to {MAX_UNITS} units", so the message follows the constant.
- The spec: `plugins/tempergraph/docs/specs/blueprint-and-scaffold.spec.md` SCF-B9, line 79: "`units` (1 to 20 of ...)", and line 81: "GIVEN a blueprint with 21 units WHEN `blueprint check` runs THEN it fails with the path". The file is 30,411 bytes against the 30,720 limit, so the edit must keep its size (the numbers change in place).
- The skill reference: `plugins/tempergraph/skills/author/references/steps-and-executors.md` line 14: "A blueprint has at most 20 units."
- The test that pins 21 as failing: `plugins/tempergraph/engine/tests/test_blueprint.py` line 89, the first case of the parametrised refusal list: it appends 20 units to a one-unit blueprint (21 in all) and expects `blueprint-invalid`.
- No other statement of the number: a search of `plugins/tempergraph` (source, specs, skills, guides, docs, tests) and `site` for `MAX_UNITS`, "20 units", "1 to 20", "21 units" and "twenty" finds only the places above. The other 20s found are unrelated limits (map items, blockers, hooks, check facts).
- Other limits that depend on the unit count: none found. The only count of units in `author/blueprint.py` is line 178. A built workflow is validated by the model validation, which states no unit maximum; the scaffold, the diagram and the comparison read the units without a count limit (to be confirmed by the run's own reading before it changes anything: if a layout, sizing or cost rule does depend on the count, it is reported and not changed).
- Decision records: no record under `plugins/tempergraph/docs/adr` states the number 20 or a reason for it, and SCF-B9 states no reason either. So no new record is asked for; the run states in SCF-B9 or its research line why 30 is chosen (the owner's decision: a real workflow needs 21 units) and, if its reading finds a reason for 20 that is not written down, says so in the report.

## Acceptance criteria

1. A blueprint with 30 units is accepted by the blueprint check.
2. A blueprint with 31 units fails with `blueprint-invalid` at `$.units`, and the message names the limit (30).
3. A blueprint with 21 units and the workflow built from it (the scaffold) compare as equal through the blueprint comparison; no unit is reported missing.
4. Every repeated statement of the limit says 30: the SCF-B9 line and its GIVEN of 31 units in `blueprint-and-scaffold.spec.md` (staying within 30,720 bytes), the line of `steps-and-executors.md`, and any other place the run finds.
5. Nothing else about a blueprint changes: the existing blueprint and scaffold tests pass unchanged except the one at `test_blueprint.py` line 89, which pins 21 units as failing and now pins 31; the change is listed in the report with that reason. The engine names no workflow, unit or criterion of a package.

Each new test carries its behaviour id, goes through the public blueprint entry (the check and the compare), and the report says why it fails on the base.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

No criterion asks for a whole-suite measurement or any command outside `tempergraph.commands.json`.

Version: one engine note goes in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`, with the next free id (the file's last is `E0.12.1-10`, so read the file and take the one after the last), kind `behaviour` or `changed`, never `added`; `0.12.0.json` is released and never edited.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_blueprint.py tests/test_scaffold.py` (add each test file the run creates) and `cd plugins/tempergraph/engine && ruff check src tests`.

## Out of scope

- Any workflow package, including the one that needs the 21st unit.
- Composing a workflow of sub-workflows.
- Limits on a built workflow.
- Any other blueprint rule (summary length, sizing, flow shapes, release kinds).

Likely files: `plugins/tempergraph/engine/src/tempergraph/author/blueprint.py`, `plugins/tempergraph/docs/specs/blueprint-and-scaffold.spec.md`, `plugins/tempergraph/skills/author/references/steps-and-executors.md`, `plugins/tempergraph/engine/tests/test_blueprint.py`, `plugins/tempergraph/engine/tests/test_scaffold.py` (only if the compare test lives there), one change note in `0.12.1.json`.

Must not run beside: a run that edits `author/blueprint.py`.
