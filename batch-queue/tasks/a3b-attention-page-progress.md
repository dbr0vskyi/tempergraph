The attention page shows how many items wait, how many were answered since the last page, and what is running now (issue: #354, part 2)

Ready (2026-12-02), to start once `a3-attention-page-file.md` has merged. Engine only (`plugins/tempergraph`); the engine names no workflow. This is the third criterion of #354, cut from `a3` so that each request stays within five criteria (hand-over rules 4 and 16).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Owner decision of 2026-12-02

- The read verbs write nothing; the lost-runner write is a verb named for it (recorded on #319, built by `o1c`). The running line relies on it.
- Order: directly after `a3`.

## Acceptance criteria

1. The page shows how many items wait and, when the command is given the document the previous page was written from, how many of those were answered since; without that document it shows the waiting count only and no invented number.
2. The page shows one line per running thread of the named state roots: thread, unit, time in the unit and cost so far; a fact that is not recorded is shown as not recorded.
3. Writing the page with these parts changes nothing under the state root or the home store and starts nothing (file hashes), also when a thread's runner was lost: that thread is shown as such with the verb that hands it over.
4. The template still holds no name a package declares; the spec of `a3` states the behaviour within its byte budget; the tests read the written file, at least one of them for state a real run wrote, and each carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_read_only_contract.py tests/test_operator_surface.py tests/test_engine_workflow_boundary.py tests/test_cli.py` with the test files `a3` created (add each test file the run creates; the full suite runs at the code gate), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Not checked at drafting beyond the list of `a3`; discovery reads `engine-cli.spec.md` (CLI-B12), `durability-and-resume.spec.md` and the spec `a3` wrote, and may choose otherwise, saying why.

- `attention --html <file> --since <previous json>`, or the page keeps the ids it showed in the file and the next write reads them; ids are those of `a1`.
- The running line reads the status rows as bare `status` does after `o1c`.
- No new spec. An accepted decision record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

A page that refreshes itself or is served (#355); cost reports; the monitor mod; any workflow package.

Likely files: the module and template `a3` added, `cli/observe_cli.py`, `docs/specs/attention-page.spec.md`, tests beside them, the version files and one change note. Not `run/`.

Must not run beside: `o1b`, `o1c`, `o2`, `o2b`, `o3`, `a1-attention-document.md`, `a2-question-shape.md`, `a3-attention-page-file.md` (`cli/`, `observe/`, the page's spec); `i295b`, `i296`, `i277c-cost-signal.md`, `i256`, `i282` (`cli/`, `engine-cli.spec.md`). May run beside `i307b` (package only), `i134`, `i303` and `r3-suite-reuse.md`. Expected lane: standard; quick if the lane check allows.

Order: after `a3` has merged; before `i307b` or beside it.
