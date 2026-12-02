Each waiting item of the attention document can be answered by a program: an id per pause, a fillable answer, the deadline (issue: #352)

Ready (2026-12-02), to start once `o1c-stop-document-3.md` has merged. Engine only (`plugins/tempergraph`); the engine names no workflow. `o1c` (#319 slice 2 part 2) makes `attention` print the stop document's facts per waiting thread and moves the lost-runner write to a verb of its own, so the read verbs write nothing. This request adds what a program needs to answer an item and `o1c` does not state. Readers: the attention page (#354, `a3-attention-page-file.md`), the monitor's "needs you" (#249), a script.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Owner decision of 2026-12-02

- The read verbs write nothing; the lost-runner write is a verb named for it (recorded on #319, built by `o1c`). This request relies on it and adds no write.
- The page and the question store are engine verbs under `attention`; this document is their one source.
- Order: right after the operator requests, before `i307b` and `r3-suite-reuse`.

## Measured

- `attention --json` on engine 0.8.0 gives per item `thread_id, workflow, alias, unit, item, kind, waiting_since, age_s, reason, decisions, command, state_root` (`observe/attention.py`): no id, no deadline, and `command` is a text with `<a|b>` placeholders that a program cannot fill safely.
- 90 pauses were answered between 2026-11-25 and 12-01 (42 runs); one run of 2026-12-02 needed 14 answers.

## Acceptance criteria

1. Each item of the attention document has an id that stays the same while its pause is open and differs for the next pause of the same unit, so an answer can name the pause it answers.
2. Each item states its answer in a form a program fills without parsing a command text: the verb, the thread, the unit when two gates wait, the decision words, and for an ask each question's name, kind and allowed values. The printed command stays for people.
3. An item with a deadline gives the time and what applies at it (ASK-B10, FLX-B8), and an item with a schedule or orchestration parent names it; a fact that is not recorded is null, never a default (CON-B1).
4. The pause facts that `o1c` puts in `attention` are held once per item, with the fields of criteria 1 to 3 on the same item, inside a stated size bound with what is left out counted; the read still writes nothing and starts nothing (file hashes of the state root and the home store unchanged).
5. Every text is scrubbed as the stop document's is; the engine names no workflow and the fixtures are engine fixtures; for each of criteria 1 to 4 at least one test reads state that a real run wrote; each new test carries the id of the criterion it proves; the specs state the behaviour within their byte budgets; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_schedule_attention.py tests/test_read_only_contract.py tests/test_operator_surface.py tests/test_engine_workflow_boundary.py tests/test_cli.py` (add each test file the run creates; the full suite runs at the code gate), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked at drafting of the issue: `engine-cli.spec.md` (CLI-B6, CLI-B12, CLI-B20), `stop-document.spec.md` (STD-B1 to STD-B23), `gate-and-human.spec.md` (HUM-B2, HUM-B20, HUM-B22), `ask-unit.spec.md` (ASK-B4, ASK-B8), `run-detail-document.spec.md` (RDD-B23), `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6). Discovery may choose otherwise and says why.

- No second document: the `items[]` of `attention --json` gain `id`, `answer` (`{verb, workflow, task, unit, decisions[], questions[]}`), `deadline_at`, `on_deadline`, `parent`; whether `schema_version` rises follows the engine's rule for its other documents.
- `id`: a digest of thread id, unit, item and the `seq` of the `pause` record.
- A lost runner is an item that names the hand-over verb `o1c` adds; this read hands nothing over.
- No new spec: the behaviours go into `engine-cli.spec.md` or `stop-document.spec.md`, whichever has room.
- An accepted decision record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The explanation, option text and recommended option of a question (`a2-question-shape.md`, #353); the page (`a3-attention-page-file.md`, #354); serving and answering (#355); questions that are not run pauses (#357); hook facts (#358); the monitor mod; any workflow package.

Likely files: `engine/src/tempergraph/observe/attention.py`, `observe/stop_document.py` (read helpers), `cli/observe_cli.py`, `docs/specs/engine-cli.spec.md`, `stop-document.spec.md`, tests beside them, the version files and one change note. Not `run/nodes.py`, not `run/runner.py`.

Must not run beside: `o1b`, `o1c`, `o2`, `o2b`, `o3`, `a2-question-shape.md`, `a3-attention-page-file.md`, `a3b-attention-page-progress.md` (`observe/attention.py`, `observe/stop_document.py`, `cli/`, `engine-cli.spec.md`); `i295b`, `i296`, `i277c-cost-signal.md`, `i256`, `i228a`, `i282` (`cli/main.py`, `observe/`, `engine-cli.spec.md`). May run beside `i307b` (package only), `i134`, `i303` and `r3-suite-reuse.md` (no record changes). Expected lane: standard.

Order: after `o1c` has merged; before `a2` and `a3`.
