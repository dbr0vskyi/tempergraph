The gate design rules exist as engine rule files, with ids and versions, that the authoring skill and the loop's proposer are given; the audit reports, for any workflow, the criteria that break the rules a program can decide (issue: #421)

Ready (2026-12-04). ENGINE (generic), `plugins/tempergraph`. Owner decisions of 2026-12-04: G2 (the rule files live in the engine; a package may be stricter), G4 (at most 5 criteria of its own per judge), G6 (a measured demotion is not a weakening). Source: `drafts/gate-design-guidance.md` (the rule tables: columns Id, Rule and Test), evidence in `drafts/gate-design-evidence.md`.

Generic first (owner, 2026-12-04; `HANDOVER.md`, "Decided 2026-12-04, gates and delegation"): nothing specific to one workflow is built into the engine. This request is ENGINE: every criterion is stated for any workflow (a unit, a gate, a check, a judge, a criterion, an artifact, a map, a route, an executor) and is proven with an engine fixture workflow that names no real workflow; a package applies the result under names of its own. Owned by the accepted record `the-engine-names-no-workflow` and `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6, EWB-B7); the engine suite already scans the engine's source for the names that found packages declare (EWB-B3 to EWB-B5, `tests/test_engine_workflow_boundary.py`). The evidence below was measured in one workflow and is marked "Example (one workflow)"; none of its names may reach engine source, an engine spec's behaviour, an engine skill or an engine test.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: the audit catalog is a fixed engine list that a workflow may ignore with a reason and cannot add to (`audit-rule-catalog.spec.md`, ARC-B6, ARC-B16; record `audit-rules-are-a-fixed-catalog-keyed-to-causes`, status `proposed`), which meets criterion 5; PRP-B2 and PRP-B14 class a blocker lowered to a warning as `weakening`, which meets the rule `msr-demote-on-noise` (G6).

## Measured

Example (one workflow), 69 threads, 2026-11-25 to 2026-12-04 (`drafts/gate-design-evidence.md`):

- 112 of 223 check fires (50 %) changed nothing of what the artifact says; 68 of 269 judge blocks (25 %) were about the judge's own reading (estimated). Retries cost 202 USD of 1,395 USD of session cost.
- 27 of 139 criteria are statements about the package itself that no run can meet or miss; one judge is shown 27 criteria to decide 5 and answers "not applicable" to 11 per judgement.
- 38 of 113 check criteria match prose; 6 read a structured field. Four of nine misreads of one week are a pattern matched in prose.
- The audit's only limit on a count is `oversized-step` (more than 8 blocker criteria, check and judge together; ARC-B8). No rule says what a check is for, counts a judge's own criteria, or flags a judge shown criteria that are not its own.
- The engine has no rule files for authors: the proposer's brief and the proposal judge's criteria are constants in `improve/proposals.py`.

## Acceptance criteria

1. The gate design rules exist as engine rule files: one record per rule with a stable id that is never reused, the rule's sentence, how it is tested, and the version of the rule set. No record names a workflow, a unit, a criterion or an artifact of a package.
2. The authoring skill and the improvement loop's proposer are given the rule set in force, rendered from those records with its version; a proposal's record holds the version it was written against.
3. For any workflow, the audit reports with the rule's id, the unit and the criterion: a check criterion with no stated consumer; a check criterion that matches prose where a structured field exists; a judge with more than 5 criteria of its own; a judge shown a criterion it can never decide; a criterion about the package itself that no run can meet or miss.
4. Each such finding is advisory at first: it is reported and ranked, and never fails validation, a start or the audit's exit code. A workflow can ignore a rule with a reason, as it can for the catalog's rules.
5. A package may declare stricter rules for its own workflow and never looser ones; the audit applies both and each finding says which set it comes from. One engine fixture workflow that breaks each of the five and one that breaks none prove criteria 3 to 5.

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives an engine fixture workflow that names no real workflow through `start` and `resume` with a scripted check and judge (never a record written by hand), nothing in the engine names a workflow, a unit, a criterion or an artifact of a package, and the engine suite files named below, `ruff` and `mypy` pass.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_audit.py tests/test_criteria_lint.py tests/test_engine_workflow_boundary.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `audit-rule-catalog.spec.md` (ARC-B6 to ARC-B9, ARC-B14, ARC-B16), `workflow-audit.spec.md`, `workflow-authoring.spec.md` (the criteria lint: `criterion-overlap`, `-compound`, `-vague`), `run-outcome.spec.md` (a criterion's fields; `verified_by` is `check`, `judge`, `person` or `none`), `improvement-proposals.spec.md` (PRP-B2, PRP-B14), `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6, EWB-B7); records `the-engine-names-no-workflow` (accepted), `audit-rules-are-a-fixed-catalog-keyed-to-causes`, `advisory-read-only-audit-verb-in-three-layers`, `steps-and-their-graders-change-apart` (the three `proposed`). Discovery may choose otherwise and says why.

- Home: engine data beside the audit catalog, as a second rule set next to the one `p1` builds from `drafts/structure-change-rules.md` (its section "Where the file lives when built"); whichever of the two requests lands first builds the home and the rendering into the proposer's brief.
- A program can tell the five of criterion 3 only from declared data. A criterion record needs optional fields a package fills: its consumer and the harm when the fact is false; the kind of source a check reads (a structured field or a prose pattern); whether it is about the package itself. "Can never decide" is read from the verifier (a criterion the gate's check decides, shown to the judge) and, once `q4` has landed, from a condition that no route of the workflow meets.
- Rules a program cannot decide stay author guidance and proposal-judge criteria; they are in the rule files and are not audit rules.
- Criterion 5 against ARC: a package's stricter rule is package data that the audit reads by one mechanism (EWB-B6); if discovery finds that "a workflow cannot add a rule" is owned by a decision, that is the conflict to put to the owner.
- `msr-demote-on-noise` is held as a rule's text only; the classifier that reads it is `p1`'s. How it stands beside PRP-B2 is put to the owner by whichever request builds the classifier.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Enforcing a rule (a finding that blocks); the measures per criterion and version (#395, `m5`); the capabilities the rules lean on (`q2`, `q3`, `q4`); changing any package's criteria (`q5`).

Likely files: `audit/catalog.py`, `audit/definition.py`, a rule data file under `data/`, `improve/proposals.py` (the proposer's brief), the author skill's references, `contracts.py` and `run/outcome.py` (optional criterion fields), `audit-rule-catalog.spec.md`, `workflow-audit.spec.md`, `run-outcome.spec.md`, a new spec for the rule set; tests; the version files and one change note.

Must not run beside: a request that edits `improve/proposals.py` (`m6`, `p1`, `i283`, `i282`, `i228a`); the audit's files or `audit-rule-catalog.spec.md` (`i134j`); `contracts.py` or `run-outcome.spec.md` (`q2`, `q3`, `q4`, `e1`); the author skill (`f1a` where it edits skills). May run beside a package-only run. Expected lane: standard.

After it lands: `tempergraph audit` is run on each found package and the count of findings per new rule is stated on #421 and on #277.

Order: slot 1, after `q3`. It follows `q4` because one of its five findings reads the conditions `q4` adds.
