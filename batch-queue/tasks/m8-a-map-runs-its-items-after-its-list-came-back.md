A map unit that stopped because its list was missing runs its items when a later visit finds the list, the stop says which value was missing, and a pause does not offer a decision that can only end the run (issue: #547; related #471, #443)

Ready (2026-12-11), light. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `map-unit.spec.md`: MAP-B5, MAP-B8, MAP-B9, MAP-B10 (the list of a map, fan-out, items, item budgets, pauses and the join). `gate-and-human.spec.md`: HUM-B7 and the behaviours on the decisions a pause offers and on refused decisions (HUM-B13). `stop-document.spec.md` and the specs split from it (what a stop says). `durability-and-resume.spec.md` (a resume with `back:<unit>` and `rewind:<unit>`).
- Decision record `new-node-kinds-keep-the-gated-unit`.

## Measured

Base: trunk `58edd494d`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/run/`.

- One thread, 2026-12-09, engine 0.12.0 (issue #547; record sequence numbers of its run log). A pause at the unit that publishes a map's list (retry budget spent) offered `proceed`, `retry`, two `back:` targets and `stop`. `proceed` was taken. The map unit then read no list (`map_items` with `error: map_list_missing`, sequence 213) and the run ended: gate `ESCALATE`, token `STOP`, exit 4, reason `map` (214). The stop document said `reason: map` and named neither the missing value nor the unit that publishes it.
- The thread was resumed with `back:<the publishing unit>`. That unit's gate passed, the map read 4 items (244), the first item's step ran and committed, and the item's gate gave `ESCALATE`, token `STOP`, with no check record and no judgement (250); exit 4, reason `map`. The same happened after `rewind:<the publishing unit>` (269, 275). The thread could not be continued; its work was continued under a new task id.
- In the source: `gate.py` near line 437 stops a map when the unit's attempt holds `map_fault`; `nodes.py` near lines 1099 and 1143 set it when the list cannot be read; `nodes.py` near line 1137 writes `map_fault: None` at a new visit in one of the two places that start a visit, and the other (near line 1090, the item path) builds its attempt without that key. Which of them left the fault of visit 1 in place on visits 2 and 3 is not verified.
- No engine test names `map_fault` or `map_list_missing` (search of `tests/`).

## Acceptance criteria

1. After a map stopped because its list could not be read, a later visit of the same map in the same thread whose list can be read runs each item's step, check and judge as a first visit does. A fixture drives it through `start` and `resume`, once with `back:<unit>` and once with `rewind:<unit>`, and shows a check record and a judgement for the first item.
2. A stop with reason `map` says, in the stop document and in `status --detail`, which value the map could not read and which unit publishes it; the `map_items` record keeps its `error` word. A fixture proves both for a missing list and for a list that is present and not usable.
3. A pause at a unit whose published value a later map reads does not offer a decision that can only end the run with that value missing; or, where the engine cannot know it at the pause, the pause says in its payload and in the stop document what the decision leads to. The spec states which of the two is built and why; the run skill's reference on pauses says the same. A fixture shows the pause of the measured case and what it offers.
4. Every other map behaviour is as on the base: a list with no item (`on_empty`), too many items (MAP-B5), an item's pause, the join, a map entered a second time after its items passed, and a map with a readable list on its first visit give the same records, verdicts and budget use, proven by the existing tests unchanged.

The specs state the behaviour within their byte budgets, each new test carries the id of the spec criterion it proves, and the engine test files named below, `ruff check src tests` and `mypy` pass.

The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the change adds one note, with a human `line` of at most 25 words and a `group`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. No existing assertion changes, unless a test pins the offer of `proceed` at a pause of the kind criterion 3 names; such a test is listed in the report with its reason, and a change to any other existing assertion is a finding.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_why_verb.py tests/test_contract_tables.py` with each test file of the map unit that exists on the base and each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- The fault belongs to a visit: a new visit starts with none, in both places that start one.
- For criterion 3 the engine knows from the workflow's declaration which units' published values a later map reads; whether the pause then leaves out `proceed` or keeps it with a stated consequence is the run's choice, stated in the spec.

## Out of scope

- A map whose list comes from a program's output and not from a unit's value.
- What a workflow package's own gate decides before a map.
- The number of items a map may run at once.

Likely files: `engine/src/tempergraph/run/nodes.py` (`map_move`, the item path), `run/gate.py`, `run/mapping.py`, `observe/stop_document.py`, `docs/specs/map-unit.spec.md`, `gate-and-human.spec.md`, the stop-document specs, `skills/run/references/pauses.md`, tests, one change note.

Must not run beside a run that edits the map code in `run/nodes.py`, `run/gate.py` or `run/mapping.py`. May run beside `r3e` (the check record and `run/checks.py`), `l2` (`improve/`) and a package-only run; a textual conflict in `run/nodes.py` or the stop document at landing is resolved there.
