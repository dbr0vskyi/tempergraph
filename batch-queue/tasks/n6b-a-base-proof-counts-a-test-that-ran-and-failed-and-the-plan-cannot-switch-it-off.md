At the code gate, a proving test file counts as failing without the change only when its runner ran tests at the base and one failed, the proof's evidence says what ran and how it ended, a plan cannot switch the proof off, and no base run is started when the gate's own commands failed (issue: #592; follow-up of n6; hand-over #617)

Ready (2026-12-14), standard. PACKAGE (temperspec), `plugins/temperspec-tgraph`: it changes one workflow's own checks and specs and asks nothing of the engine. Where this request needs something the engine does not do, it stops and states the need in workflow-neutral terms.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-14, operator): where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run. Inside the run it is enough that the report says, by reading the base code, why each new test would fail there. The missing base run is not a blocker for any gate. The plan gate's check of this package can take 15 to 30 minutes on this repository until request `n7` lands; that is known and is not a fault of this run.

Known to bear on it, read before the plan:

- Package: `proving-tests-at-the-base.spec.md` (PTB-B1 to B12, from `n6`), `repository-commands.spec.md` (RCM-B12 to B14), `code.spec.md` (`ts-code-without`, `ts-code-empty`, `ts-code-spend`).
- Engine: `command-run-overlay.spec.md` (CRO-B1 to CRO-B5); its limit is that the command has the engine's environment, so an inherited path variable or an editable install can lead it to the live source.
- The accepted record `a-failing-command-the-change-did-not-cause-is-environmental` is NOT changed.
- Left as built, not settled here: Q70 (no changed environment for a base command) and Q71 (a pass at the base with unknown source folders is "not verified", not a failure). Request `n5b` (live) changes how the engine reports a not-run base run; this request does not wait for it.
- The package names nothing of a particular repository (`tests/test_package_neutrality.py`).

## Measured

Base: trunk `4d39112c1`. Lines are of `workflow/temperspec/checks.py`.

1. `tempergraph.commands.json` declares no `python_path`, `test_file_commands` or `test_helpers`: a pass at the base is only "not verified" (near line 3077), yet each proving file the proof table names costs a base run (near line 3071). `n6c` declares them.
2. `RAN_NOTHING` (near line 2820) is read only on the gate's own command (near line 2898). `_base_runs` (near line 3049) reads only `exit_code == 0`; any other finished run counts as failing. The evidence line (near line 3084) says `run`, `reused` or `not run`. `RAN_NOTHING` is part generic (`^usage:`, `no test files`, `unrecognized arguments`) and part pytest or Python (`collected 0 items`, `errors during collection`, `No module named`). `RAN_SOME` is a count `[1-9]\d* passed|failed`; `_ran_nothing` (near line 2830) is `RAN_NOTHING` and not `RAN_SOME` on the last lines.
3. `_test_side` (near line 2996) lays test folders, test-name patterns and declared helpers; an undeclared helper's import errors at the base and reads as failing.
4. `_file_command` (near line 3019) takes the declared command first, else the proof-table command that names the file; `_names_file` (near line 3010) tests that one word is the file, so an extra argument passes.
5. `code_check` calls `_base_runs` (near line 3170) whatever `ts-code-verify` found.
6. No evidence line states the source limit.
7. Per file, not per test: out of scope.

## Acceptance criteria

1. A proving test file's base run counts as "fails without the change" only when the runner ran tests there and at least one failed or errored in a test. A base run that ran no test (nothing collected, runner or module missing, selector matching nothing, usage or collection-only outcome) is "not verified: <reason>", never proof. How "ran tests and one failed" is known with no framework named in the package: where the repository declares, next to its command for one test file, how that runner ends when tests ran and one failed (exit codes, an output pattern, or both), the declaration decides; where it declares nothing, the base run uses the SAME reading as the gate's own commands (`_ran_nothing` and the count of failed tests), and a run neither reading shows to have run a test is "not verified: nothing shows a test ran". Per proving file the evidence says: the declared command prefix, that it ran at the base with how many files laid over, its exit code, whether tests ran, and one verdict: `fails without the change`, `passes without the change` or `not verified: <reason>`; when the repository declares no source folders it adds once "A base run sees whatever source its command's environment gives it." No argument or output text beyond today's gate evidence. Must-fail fixtures (real gate runs): a new test whose base run ran no test is "not verified", counted; one that passes at the base fails the gate. Must-pass: a test that imports a module the change adds (PTB-B4, second scenario) still goes on; the report says how that case is told from an undeclared helper's, or that the package cannot and the owner is asked.
2. A plan cannot switch the proof off or fake it. The command for a proving file is the repository's declared command when it declares one; where it declares none, the plan's proof-table command is used only when every word after the runner is the test file's own path, else the file is "not verified: the plan's command carries an argument that is not the file". A proving row whose base proof could not be made (no command, refused, not run, ran no test, argument refused) is listed with its reason in one counted evidence line (`Base proof: <n> fail without the change, <n> pass, <n> not verified`), and the code judge and the independent review are told it is a fact of the check, not a "maybe". Must-fail fixtures both ways: a plan command that adds `-k` or a path of a file the change adds is "not verified"; with a declared command the declared one runs.
3. When a verification command failed in the same check (environmental ones included), no base run of a proving file is started and `ts-code-without` is graded not applicable with that reason; a second visit with unchanged test files starts none (as built), a changed test file one, and the starts stay in the spend record (`ts-code-spend`). A fixture run with a failing verification command proves 0 starts.
4. Everything else as on the base: the gate's own comparison with the base, `ts-code-empty`, the guard rows, the not-applicable grades, `ts-code-without` as the one criterion that carries the findings, proven by existing tests. Existing tests change by one rule: only one that pins the evidence line's form `at the base: run|reused|not run` or the count of base runs of a trip back may change; each is listed with its reason.

Each new test drives a real fixture run of the code gate through `run`, never a function on a hand-built context, carries its behaviour id, and the report says why it fails on the base.

The specs stay within 30,720 bytes (`wc -c`): `proving-tests-at-the-base` has 16,770, `repository-commands` 22,077. Generated files (stamps, `authoring.json`, the diagram, the outcome revision) are renewed by the regeneration step or at merge. One change note (`line` at most 25 words, `group` `Plans`) goes in `changes/0.9.0.json`. GCR-B1 holds (package facts are rows of a step spec's section 7); `tests/test_gate_criteria.py` allows no new gate criterion unless one here needs it, and a changed constant is named. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_proving_base_verdicts.py tests/test_proving_base_unfinished.py tests/test_proving_base_reuse.py tests/test_code_base.py tests/test_repository_commands.py tests/test_gate_criteria.py tests/test_package_neutrality.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- A key beside `test_file_commands` for exit codes or a pattern of "ran and one failed"; a reader beside `_unfinished` returning the verdict.

## Out of scope

- Per-test decisions in a file (they need the runner's per-test report, which the package cannot read without naming a framework); Q70, Q71; engine changes (`n5b`); this repository's declaration (`n6c`).

Likely files: `workflow/temperspec/checks.py`, `traceability.py`, the two specs `proving-tests-at-the-base` and `repository-commands`, `judges/code.md`, `judges/independent_review.md`, tests, a change note.

Must not run beside a request that edits the package's `workflow/temperspec/checks.py`, `__init__.py` or `outcome.json`.
