A stop can be read where it happens and read back after it was answered: in the command's own output, in `attention`, and through a verb for an answered pause and for the post-run digest (issue: #319, slice 2, part 2, read surfaces)

Ready (2026-12-02), to start once `o1b-stop-document-2.md` and `o2-wait-for-agents.md` are merged. Engine only (`plugins/tempergraph`); the engine names no workflow. This is what is left of slice 2 of #319 after `o1b`: each need here takes a new record or changes what a verb prints or writes.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Note of 2026-12-11 (start of the run): this request is the slice `o1c1`, split before launch: it holds the read surfaces only (criteria 1 to 3 below). The lost-runner criterion (a hand-over verb, read verbs that never write for a thread whose runner was lost) is the separate request `o1c2`: nothing of it is built, asked about or graded here, and its absence is not a finding. `o1b`, `o2` and `o2b` are merged (trunk `58edd494d`, engine 0.12.0 unreleased), so the order condition holds; `wait` now prints the stop documents of the threads that stopped, and its timeout exits 124. Facts under "Measured" date from 2026-12-02 and are measured again at discovery on the base; line numbers have moved; a criterion already met on the base is shown met by a test, not built again. The change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` with a human `line` of at most 25 words and a `group`; its id is assigned at merge. A change to an existing assertion is listed in the report with its reason.

## Owner decision of 2026-12-02

The write that `status` and `attention` do for a thread whose runner was lost (`improve/lost.py`: a ledger row, records, one loop child, which can spend) moves to a verb named for it. The read verbs write nothing: CLI-B12 holds without exception. Recorded on #319. Criterion 4 states it.

## Acceptance criteria

1. An operator who starts or resumes a run reads why it stopped in that command's own output at exit 3, 4 and 5, and for every waiting thread in the output of `attention`, with the same facts as the stop document and within its size bound.
2. A pause that has been answered can be read back through a verb after the thread moved on: its blockers, question texts and refused tool access, and the decision that answered it with its reason word (#314, #272).
3. The post-run digest needs no file read: the failed criterion ids of a step's preview of its gate, and how long each check ran, are readable through a verb without the full run log.
4. Every text is scrubbed as the detail document's is; no prompt, transcript or model text is added to a record; for each criterion at least one test reads state that a real run wrote; the specs state the behaviour within their byte budgets; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_detail.py tests/test_detail_pause_block.py tests/test_lost_runner.py tests/test_read_only_contract.py tests/test_status_finalizer.py tests/test_operator_surface.py tests/test_cli.py` (add each test file the run creates; the full suite runs at the code gate), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Not checked at drafting; discovery reads them and may choose otherwise, saying why: `stop-document.spec.md`, `engine-cli.spec.md` (CLI-B12, CLI-B27), `run-events.spec.md`, `gate-and-human.spec.md` (HUM-B16, HUM-B22), `runs-without-a-final-exit.spec.md` (SIL-B29), `improvement-data.spec.md` (IMD-B23); decision records `a-thread-that-ends-without-a-final-exit-is-handed-to-the-loop`, `a-supervision-journal-written-by-the-host-not-by-read-only-verbs` (both proposed).

- The `pause` record, or a file beside the run log, keeps the scrubbed and bounded payload of the pause; the `human` record keeps the reason word; the `check` record keeps a duration; the `self_check` record keeps its failed ids.
- The new verb takes the name discovery finds fits the engine's verbs; `status`, `attention` and `why` print it where they report a lost runner (STD-B5 changes from naming `status <thread>`).
- Both decision records named above are proposed, so they may be changed. An accepted record is never rewritten: a pointer or a superseding record, or ask the owner.
- If triage finds five criteria too many for one run, the request file is split before launch (hand-over rule 16): criterion 4 becomes a request of its own. The run does not slice it.

## Out of scope

`attention --follow`; the monitor pane; `wait` (`o2` and `o2b`).

Likely files: `run/nodes.py`, `run/runner.py`, `run/events.py`, `observe/stop_document.py`, `observe/detail.py`, `cli/main.py`, `improve/lost.py`, `durability/status.py`, `docs/specs/stop-document.spec.md`, `engine-cli.spec.md`, `run-events.spec.md`.

Must not run beside: it changes records in `run/nodes.py` and `run/runner.py`, so not beside `i300`, `i303`, `i211a`, `i255b`, `i189c-previews.md`, `r3-suite-reuse.md`; nor beside `o1b`, `o2`, `o2b`, `o3`, `i295b`, `i296`, `i277c-cost-signal.md`, `i256`, `i228a`, `i282` (`cli/main.py`, `observe/`, `engine-cli.spec.md`, `durability/status.py`). Expected lane: standard.

Order: after `o1b` and `o2` have merged; `after.sh` keeps its two facts (reason words, check durations) until this lands.
