A question of an ask can carry its explanation, a text per option and a recommended option (issue: #353)

Ready (2026-12-02), to start once `a1-attention-document.md` has merged (it needs no behaviour of `a1`; the two share files). Engine only (`plugins/tempergraph`); the engine names no workflow. A workflow package that moves its own explanation text into the list its step writes does so in a change of its own, stated in its own docs (EWB-B6, EWB-B7).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Owner decision of 2026-12-02

- Order: right after the operator requests and `a1`, before `a3`, `i307b` and `r3-suite-reuse`.

## Measured

- The question shape is `name, text, kind, choices, required, default` (`contracts.py`, `AskQuestion`; ASK-B2, ASK-B5). It has no explanation, no text per option and no recommendation; `default` means "taken at the deadline".
- Of the 90 pauses answered between 2026-11-25 and 12-01, 7 were asks, all answered `proceed` on the defaults: the pause gave the operator nothing to weigh the options with.

## Acceptance criteria

1. A question, declared or listed by a step, may carry an explanation, a text per option, one recommended option and a text on what a wrong answer costs; a list that carries none of them is valid as it is today.
2. A malformed field stops the unit before the pause as a malformed list does today (ASK-B2), and a recommended value that is not among the choices is refused.
3. The pause payload, the stop document and the attention document give those fields for each open question, scrubbed and bounded as the question's text is (STD-B20), with what is cut counted; the stop document's text form keeps its size bound.
4. The fields change nothing in how an answer is validated, stored or defaulted at a deadline.
5. Proved by engine fixtures, with at least one test per criterion that reads state a real run wrote; no engine source holds a field value or a name a package declares; each new test carries the id of the criterion it proves; the specs state the behaviour within their byte budgets; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_ask_wait.py tests/test_stop_document.py tests/test_detail_pause_block.py tests/test_pause_blockers.py tests/test_engine_workflow_boundary.py tests/test_source_rules.py` (add each test file the run creates; the full suite runs at the code gate), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked at drafting of the issue: `ask-unit.spec.md` (ASK-B2, ASK-B5, ASK-B8, ASK-B13), `stop-document.spec.md` (STD-B12, STD-B20 to STD-B22), `gate-and-human.spec.md` (HUM-B22), `security.spec.md` (SEC-B8), `engine-workflow-boundary.spec.md`; decision record `ask-unit-takes-a-persons-input-as-an-artifact` (status text: proposed). Discovery may choose otherwise and says why.

- Optional fields on the question: `why` (text, at most 1,000 characters), `options` (a list of `{value, label, detail}` beside `choices`, same values), `recommended` (a choice value), `if_wrong` (text).
- Defaults taken, owner may overrule: a recommendation is optional and a workflow decides whether it gives one; a gate escalation carries no such explanation.
- No new spec. An accepted decision record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Any workflow package's questions or skills; the page (`a3`, #354); the fillable answer and the id (`a1`, #352); explanations on a gate escalation.

Likely files: `engine/src/tempergraph/contracts.py`, `run/gate.py` (`pause_payload`), `run/nodes.py` (the listed questions), `observe/stop_document.py`, `observe/attention.py`, `docs/specs/ask-unit.spec.md`, `stop-document.spec.md`, tests beside them, the version files and one change note.

Must not run beside: `i300`, `i303`, `i211a`, `i255b`, `r3-suite-reuse.md` (`run/nodes.py`, as for `o1c`); `o1b`, `o1c`, `o2`, `a1-attention-document.md`, `a3-attention-page-file.md`, `a3b-attention-page-progress.md` (`observe/stop_document.py`, `observe/attention.py`, the stop document spec); `i228a` (`observe/`). May run beside `i307b` (package only) and `i134`. Expected lane: standard.

Order: after `a1` has merged; before `a3`.
