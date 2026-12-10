`wait` at its time limit exits with a code of its own, and can wait with no limit (issue: #320, slice 2)

Ready (2026-12-02), to start once `o2-wait-for-agents.md` is merged. Slice 2 of #320. Engine only (`plugins/tempergraph`); the engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Note of 2026-12-10 (start of the run): `o2-wait-for-agents.md` is merged (trunk `f81a6bc70`, engine 0.12.0 unreleased), so the order condition holds; `wait` now prints the stop documents of the threads that stopped (`stops`, `threads`, `--text`). Facts measured for this request before that merge are measured again at discovery on the base, and line numbers have moved. The engine on trunk is 0.12.0 and unreleased, so the change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` with a human `line` of at most 25 words (the engine suite fails a longer one) and a `group`; this change breaks a caller that tests for exit code 5 at a timeout, so the note says so in the form the change-note rules ask of a breaking entry. Its id is assigned at merge. Existing assertions that pin exit code 5 for a wait's timeout change with the owner's decision above and are listed in the report; a change to any other existing assertion is a finding.

## Owner decision of 2026-12-02

`wait` at its time limit gets its own exit code, 124; `reason: timeout` is kept; `--timeout 0` means no limit. The exit-code contract (CON-B12, CON-B13) is changed in this slice, and the callers that test for 5 are named in the change note. Recorded on #320.

## Measured

Engine 0.6.1, to measure again on the trunk after `o2` merges (`engine/src/tempergraph/cli/main.py`, `durability/status.py`; DUR-B5, DUR-B16):

- At the time limit `wait` exits 5 with `{"state": "running", "reason": "timeout"}`. 5 is also the exit code of a spent budget and of an infrastructure failure of the run itself; a caller tells them apart only by parsing `reason`.
- `--timeout` of 0 or less is refused as a usage error (exit 2). The default is 3,600 s.
- A thread that is already not running ends `wait --any` at the first poll: a wait that names one finished thread never waits for the others.
- One orchestrating session, 2026-11-25 to 12-01: 62 `wait` calls, 52 with `--timeout 7000`, 8 returned on a timeout, 23 were wrapped in a shell loop.
- The exit-code table is generated from the constants with a drift test (CON-B12, CON-B13; `constants.py`, `ExitCode`; `tests/test_contract_tables.py`).

## Acceptance criteria

1. A `wait` that ends because its time limit passed exits 124, a code no run outcome uses, and its output keeps `reason: timeout` and names the threads that still run. A run that failed with exit 5 and a wait that timed out can be told apart by the exit code alone.
2. `wait --timeout 0` waits with no time limit; a negative value is refused as a usage error; `wait --help` states both, the default and the meaning of 124.
3. The exit-code contract says so wherever it is stated: CON-B12 and CON-B13 with the generated table, DUR-B5 and DUR-B16, the running guide and each skill that holds an exit table. The change note is marked `breaking`, names every caller in the repository that tests a `wait` result for 5 (skills, guides, hooks, tests, scripts) and says what each does now; none of them is left testing for 5 at a timeout.
4. A caller can ask `wait --any` to ignore threads that were already not running when the wait began, so the wait ends on the first of the others; without the option the behaviour is as `o2` left it.
5. `wait` still writes nothing to the state root (DUR-AC3, by the test with file hashes). The specs state the behaviour within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_durability.py tests/test_wait_lock_release.py tests/test_wait_runner_frees_lock.py tests/test_operator_surface.py tests/test_contract_tables.py tests/test_cli.py` (add each test file the run creates), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked (at the drafting of `o2-wait-for-agents.md`): `contracts.spec.md` (CON-B12, CON-B13), `durability-and-resume.spec.md` (DUR-B5, DUR-B16, DUR-B18, DUR-AC3), `engine-cli.spec.md` (CLI-B12, CLI-B27), `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6); decision records `the-engine-names-no-workflow` (accepted), `exit-codes-as-caller-contract` and `attention-batched-waking-of-the-orchestrating-session` (both proposed). Discovery may choose otherwise and says why.

- One new member of `ExitCode` (124, the convention of `timeout(1)`), so the generated table and the drift test cover it; the minor version rises.
- Decision record `exit-codes-as-caller-contract` is proposed, so it may be changed to hold the new code. If discovery finds an accepted record in the way, it adds a pointer or a superseding record, or asks the owner: an accepted record is never rewritten.
- The option of criterion 4 as a flag of `wait --any`; the `stopped_before_wait` mark of `o2` already tells the two kinds of thread apart.

## Out of scope

- `wait --until <state>`; a wait over every running thread of the state root without naming them.
- A queue that starts the next run when one ends (#38). Ending `wait <thread>` on a gate verdict (kept as it is).
- The text of the `operate` skill beyond its exit table (`o4-operate-skill.md`).

Likely files: `engine/src/tempergraph/constants.py`, `cli/main.py` (`cmd_wait`, the parser), `durability/status.py`, `docs/specs/contracts.spec.md`, `durability-and-resume.spec.md`, `engine-cli.spec.md`, the generated exit-code tables, the running guide, `skills/operate/SKILL.md` and `skills/run/SKILL.md` (exit tables only), tests beside them, the version files and one change note.

Must not run beside: `o2-wait-for-agents.md` (it needs its merge), `o1b`, `o3`, `o1c`, `o4-operate-skill.md` (`cli/main.py`, `engine-cli.spec.md`, the skill files); `i295b`, `i296` (`cli/main.py`, `durability/status.py`), `i277c-cost-signal.md`, `i256` (`cli/main.py`), `i282` (`engine-cli.spec.md`). May run beside `i134`, `i307b` (package only), `i303`, `r3-suite-reuse.md`. Expected lane: standard.

Order: after `o2` and `o4-operate-skill` have merged (the skill's exit table is written once by `o4`, then changed here).
