At the code gate, a test the change offers as proof of an acceptance criterion is run at the base commit with only the change's test files laid over it, and a proving test that passes there sends the run back (issue: #592; hand-over #617)

Ready (2026-12-14), standard. PACKAGE (temperspec), `plugins/temperspec-tgraph`: it changes one workflow's own checks and specs and asks nothing of the engine. Where this request needs something the engine does not do, it stops and states the need in workflow-neutral terms. Built on trunk `1c77c9aa9` as it is, with `ctx.run(cmd, at_base=True, overlay=[...], reuse=True)` of `n5`; `n5b` makes its not-run states safer to read and is not awaited.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-14, operator): where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run (a step of this workflow can run only read-only git and the declared test commands). Inside the run it is enough that the report says, by reading the base code, why each new test would fail there. The missing base run is not a blocker for any gate.

Known to bear on it, read before the plan:

- Package: `code.spec.md` (`ts-code-proof`, `ts-code-named`, `ts-code-base`, `ts-code-spend`, `ts-code-reuse`), `criterion-tests.spec.md`, `traceability-matrix.spec.md` (TRM-B6), `repository-commands.spec.md` (RCM-B1 to RCM-B11), `outcome-gate.spec.md`, `plan.spec.md` (the proof table).
- Engine, as landed: `command-run-overlay.spec.md` (CRO-B1 to CRO-B5): a run at the base with named workspace files laid over it, a refusal reads `not_started` with `extra["refused"]`, the result is reused when base, command and the files' bytes are the same. Its stated limit: the command has the engine's environment, so an inherited path variable or an editable install can lead it to the live source.
- The accepted record `a-failing-command-the-change-did-not-cause-is-environmental` is NOT changed by this request: a verification command that fails at the gate keeps its comparison with the base as today. This request adds a second, separate base run.
- The package names no spec, record, folder, test framework or command of a particular repository (`tests/test_package_neutrality.py`).

## Measured

Base: trunk `1c77c9aa9`, temperspec 0.9.0 (unreleased). Paths under `plugins/temperspec-tgraph/`.

- Proving tests: the plan's rows of kind `test` (`specfmt.py`, near line 802) carry `file` and `proves`; `_proof` (`workflow/temperspec/checks.py`, near line 2629) reads the test that carries the id, by id or, where a collection command is declared, by the collected tests (`traceability.read_collection`, `workflow/temperspec/traceability.py`, near line 75; `collect_commands` of `tempergraph.commands.json`, RCM-B10). Nothing runs that test without the change.
- The plan's proof table names, for each criterion, the test file and one of the plan's verification commands "that runs that test" (`plan.rule.md`; `Plan.proof`, `specfmt.py`, near line 823). The commands come from the repository's declaration (`@repository`, `__init__.py`, near line 116).
- No field of `tempergraph.commands.json` says how one test file is run. The package cannot know it for a repository in any language.
- The base comparison exists for a failing verification command (`_compared`, `checks.py`, near line 2880; it reads `not_started`, `timed_out`, `finished` before the exit code) and is asked with `reuse=True` (`ts-code-spend`). No call passes `overlay`.
- The test-side predicate exists (`TEST_DIRS`, `checks.py`, near lines 27 and 2408).
- The package declares no criterion with `applies` today (searched `workflow/` and `blueprint.json`); the engine offers it (CON-B18, CSL-B3).

## Acceptance criteria

1. At the code gate, for each criterion a test row proves where the repository's way of running one test file is known, the check runs that command at the base with only the test files and test-side files the change adds or changes (the files under the test folders it already knows, and the helpers the repository declares) laid over the base. A proving test file whose command exits 0 at the base fails the gate with the test and criterion named, "passes without the change"; the code step is sent back as for `ts-code-passes`. Must-fail: a change whose new test asserts nothing about it is sent back; must-pass: a new test that fails at the base (a missing module included) and passes at the gate goes on.
2. A test the plan marks as a guard of behaviour the change must not alter (a mark in the plan row) is not required to fail at the base, and the evidence lists each such exemption with its criterion, and an unmarked test is never exempt.
3. A base run that did not run to its end (refused, not started, killed, no turn, runner missing) is never read as "fails at the base": it is reported as `not verified`, with the reason, in the gate's evidence, and never counted as proof; the check reads `not_started`, `finished`, `timed_out` and `turn_spent` before any exit code. The package passes the source folders it knows (`python_path`) so the base run does not import the live workspace; where it cannot know them, a test that passes at the base is reported `not verified` with the evidence that the base run may have used the changed source, and does not fail the gate. Fixtures: a refused call, a killed run and an unknown source folder.
4. The base runs are reused: a second visit of the code gate with the test files unchanged starts no new base run (the reuse key holds their content), and a changed test file starts one. The starts are counted in the gate's spend record (`ts-code-spend`, VCG-B5) and the evidence names each as run or reused.
5. As on the base: on a repository that declares no way to run one test file, and no proof-table command that names the file, the criterion is `not_selected` (an `applies` condition on a fact the check records, or an `n_a` finding with its reason, whichever the engine allows for a check-decided criterion) and the gate is graded as today, proven by the existing tests; so is a run on the quick lane and a plan with no test row.

Existing tests change by one rule: a test that pins the code gate's list of base runs or the evidence lines of `ts-code-proof` may change; each is listed in the report with its reason. Each new test drives a real fixture run of the package (the gate's check through `run`, never a function on a hand-built context), carries the id of the behaviour it proves, and must FAIL on the base commit.

The specs stay within 30,720 bytes (`wc -c`): `code.spec.md` 11,474, `criterion-tests.spec.md` 20,753, `outcome-gate.spec.md` 23,540; new behaviour goes to a spec of its own if it does not fit. Generated files stay as the generators write them (a change to `rules/plan.rule.md` leaves its installed copy to the operator at merge). One change note, with a human `line` of at most 25 words and the `group` `Plans`, goes in `plugins/temperspec-tgraph/changes/0.9.0.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_code_base.py tests/test_base_failures_run.py tests/test_runner_not_started_run.py tests/test_gate_criteria.py tests/test_traceability_checks.py tests/test_repository_commands.py tests/test_package_neutrality.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- The command for a file: a declaration in `tempergraph.commands.json` beside `collect_commands` that says how one test file is run; or the proof table's command when it names the file. Nothing else; the package invents no runner.
- A new check beside `ts-code-base`, called after the gate's own commands pass, with overlay = the plan's test files and test-side files from `ctx.git.changed_paths`.
- `n5b` later makes a not-run unreadable as a failure; the check then drops its reading of the four flags.

## Out of scope

- Any change to the engine (`n5`, `n5b`); the traceability matrix; a per-test run inside a file; whether a failing test fails for the right reason.

Likely files: `workflow/temperspec/checks.py` (a check beside `_compared`), `workflow/temperspec/traceability.py` or `verification.py` (the declaration), `specfmt.py` (the guard mark), `docs/specs/code.spec.md` or a new spec, `rules/plan.rule.md`, tests, one change note.

Must not run beside a request that edits `workflow/temperspec/checks.py`, `specfmt.py`, `__init__.py` or `outcome.json` of the package (`h2p1`, `h2p`, `q5b`, `q6b` follow-ups, #591, #614), nor beside `n5b`'s landing review. May run beside an engine-only request.
