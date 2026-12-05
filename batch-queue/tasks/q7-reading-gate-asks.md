When a reading item of temperspec has spent its retry budget the run asks a person and does not end (issue: #391)

Ready (2026-12-04), small. PACKAGE (temperspec), `plugins/temperspec-tgraph`. Owner decision of 2026-12-04 (Q28): the reading step's gate asks a person when its retry budget is spent.

Generic first (owner, 2026-12-04; `HANDOVER.md`, "Decided 2026-12-04, gates and delegation"): nothing specific to one workflow is built into the engine. This request is PACKAGE (`plugins/temperspec-tgraph`): it changes one workflow's own criteria, checks, briefs and units and asks nothing of the engine that names this workflow. Where it needs something the engine does not do, it stops and states the need in workflow-neutral terms (EWB-B6, EWB-B7; record `the-engine-names-no-workflow`), as `h4` (#420) asks of discovery.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: the package's record `the-owner-is-asked-once-after-the-reading-sessions` (its subject is the owner's questions after the reading, not a spent budget; discovery confirms).

## What the engine gives

Exists, and is all this request relies on: a map item whose budget is spent pauses with kind `budget`, addressed by unit and item, under `on_budget_spent: ask`, the other items keeping their results; `retry` reruns that item alone and `proceed` lets the map go on (MAP-B10, and the behaviours after it on several pending item pauses).

## Measured

- The gates of the two reading maps (one item per gap, one per component folder) are declared `on_budget_spent="stop"` (`workflow/temperspec/__init__.py`), so one item that keeps failing ends the whole run with exit 5.
- Thread `temperspec/m4` ended that way on its first run (3.08 USD paid again in a new thread): 3 of 6 reading items were over the size of a finding. Findings over their size are kept whole since `2f297bb5`, so that cause no longer spends the budget; the stop remains for every other cause.
- A thread stopped at a spent retry budget cannot be re-opened (#413).

## Acceptance criteria

1. When an item of either reading map has spent its retry budget, the run pauses and asks a person, naming the item and why its attempts failed; it does not end.
2. The other items keep their results. `retry` runs that item alone again; `proceed` lets the writing step start and tells it which subject has no finding; `stop` ends the run as today.
3. The package's specs state it, and a test drives a fixture run through the pause and each of the three answers.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. The package is used on other repositories: no prompt, brief, rule file, check or fixture names a spec, record, behaviour id or folder of a particular repository (`tests/test_package_neutrality.py`).

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py tests/test_temperspec_generated.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `workflow/temperspec/__init__.py` (the two maps), package specs `parallel-reading.spec.md`, `read-gap.spec.md`, `read-component.spec.md`, `owner-questions.spec.md`; engine `map-unit.spec.md` (MAP-B10), `budgets-and-failures.spec.md`, `audit-rule-catalog.spec.md` (`every-retry-asks` fires only at a retry budget of 0). Discovery may choose otherwise and says why.

- One word per gate (`ask`), the specs' sentences, and what the writing step is told about a subject with no finding after `proceed`.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Re-opening a stopped thread (#413); the size of a finding (#391, landed); the other gates' `on_budget_spent`.

Likely files: `workflow/temperspec/__init__.py`, `prompts/discovery.md` and `prompts/setup.md` (one sentence each), `parallel-reading.spec.md`, `read-gap.spec.md`, `read-component.spec.md`, tests; the version files and one change note.

Must not run beside: a request that edits the package's `__init__.py`, `prompts/discovery.md` or the reading specs (`q5`, `q6`, `e3`, `r1-discovery`, `h4`, `i287`, `m2`). May run beside an engine-only run. Expected lane: quick if within the limits, else standard.

Order: slot 1, small: it takes the second slot beside an engine-only run in slot 1 from `q2` on (rule 2), or follows `q6`.
