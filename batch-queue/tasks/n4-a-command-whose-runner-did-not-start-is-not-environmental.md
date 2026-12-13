temperspec's code and outcome gates do not class a verification command as environmental when the same exit code at the base came from a runner that never started, such as an interpreter with no test module, and they say it verified nothing (issue: #591, the part no decision record owns; hand-over #617)

Ready (2026-12-13), light. PACKAGE (temperspec), `plugins/temperspec-tgraph`: it changes one workflow's own checks and specs and asks nothing of the engine. Where this request needs something the engine does not do, it stops and states the need in workflow-neutral terms.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Scope, and what this request does not do. Issue #591 asks for more: compare the failing test ids at the gate with those at the base, and make "the same exit code" not enough when the ids cannot be read. That changes a decided rule: the accepted decision record `a-failing-command-the-change-did-not-cause-is-environmental` chose the same exit code (its option A), rejected the comparison of failing lines (its option D: a parser per tool, and the run record keeps only 40 lines), and states as a consequence that a new failure behind an old one with the same exit code escalates. `ts-code-base` repeats it. That part waits for the owner (question in the report); a superseding record, never an edit of the accepted one, comes with it. This request holds only what `ts-code-empty` already states and the code does not do. #592 (a proving test fails at the base) needs the engine to run a command at the base with named workspace files laid over it; CHK-B18 runs a clean checkout of the base only. It is not a package-only change and has no request here.

Known to bear on it, read before the plan:

- Package: `code.spec.md` (`ts-code-empty`, `ts-code-base`, `ts-code-answered`, `ts-code-signature`, `ts-code-spend`), `outcome-gate.spec.md` (the outcome gate compares a failing command with the base the same way). Trunk has the once-per-run answer and the rule that a command that ran no test is not environmental (`ts-code-empty`, `ts-code-answered`).
- Engine: `check-contract-and-command-runs.spec.md` CHK-B14, CHK-B18, CHK-B20.
- The package is used on other repositories: no prompt, brief, rule file, check or fixture names a spec, record, behaviour id or folder of a particular repository (`tests/test_package_neutrality.py`).

## Measured

Base: trunk `e6c459ba5`, temperspec 0.9.0 (unreleased). Paths under `plugins/temperspec-tgraph/workflow/temperspec/checks.py`.

- Observation of 2026-12-13, run `temperspec/h2p1`: a verification command `python -m pytest` exited 1 in 0.02 s at the gate and at the base. No test ran: the interpreter had no pytest. The check classed it environmental by the base comparison, and #582's rule about a command that ran no test did not stop it.
- Why: `_compared` (near line 2880) reaches the same-exit branch (near line 2900) unless `_ran_nothing(run.tail)` is true (near line 2897). `_ran_nothing` (near line 2833) reads `RAN_NOTHING` (near line 2820): `no tests? (ran|found|collected)`, `collected 0 items`, `errors? during collection`, `^usage:`, `unrecognized arguments`, `file or directory not found`, `no test files`. The interpreter's own message for a module it cannot find, `<python>: No module named <module>`, matches none, and no count of passed or failed tests is printed. The cause is a gap in `ts-code-empty`, which lists three forms of "ran no test" and not a runner that never started. It ends in the same branch as #591 but is not its defect (failing test ids not compared).
- Tests that claim it and miss it: `tests/test_base_failures.py` `test_ts_code_empty_the_last_lines_tell_a_run_that_tested_nothing` feeds five hand-written tails to `_ran_nothing`, none of the missing-module form, and `test_ts_code_empty_a_command_that_ends_at_collection_...` runs a collection error; `tests/test_code_base.py` scripts command runs on a hand-built context. Nothing drives a real command whose interpreter has no runner.

## Acceptance criteria

1. A verification command that fails at the code gate and at the base with the same exit code, and whose last lines show that its interpreter or runner could not start (the interpreter names a module it cannot find), is not environmental: the code check fails, the code step retries, and the evidence says the command verified nothing, as `ts-code-empty` says for a command that ran no test. A fixture run, started and driven through the gates with a declared command that runs a module the interpreter lacks, proves it; it fails without the change and passes with it and carries `ts-code-empty`.
2. The outcome gate does the same for that command: it is not environmental there, and a `proceed` answer to an environmental failure of another command does not make it pass (`ts-code-answered` keys on the command, exit code and failure signature). The fixture continues the run of criterion 1 to the outcome gate with the retry spent by a later change of the command.
3. Everything else is as on the base. A test that fails the same at the gate and at the base is environmental and recorded as today, a command that exits 0 at the base fails the check, a different exit code is judged as today, and the once-per-run answer is as `ts-code-answered` says, proven by the existing tests unchanged, with a must-pass fixture that keeps the first case. Existing tests that change: none; a row of the parametrized tails may be added in a new test. A change to any existing assertion is a finding.

`code.spec.md` states the added form of "ran no test" within its 30,720-byte budget (`wc -c`; it holds 11,421 bytes). Generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the change adds one note, with a human `line` of at most 25 words and a `group` already in use in that file, to `plugins/temperspec-tgraph/changes/0.9.0.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_base_failures.py tests/test_base_failures_run.py tests/test_code_base.py tests/test_outcome_gate.py tests/test_package_neutrality.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- Add the missing-module form to the lines `_ran_nothing` reads, still unless a count of passed or failed tests is printed.
- Open question for the owner, not decided here: a retry cannot install the module. Whether such a command should pause as an environment fault instead (it is not the change's) is a route choice that `ts-code-empty` does not make today.

## Out of scope

- Comparing failing test ids with the base, and the once-per-run answer covering only base failures: owner decision first.
- #592 (needs an engine piece), #614 (the plan, expand and code steps' own edit rules, same `checks.py`), #612, #613, #615, #616.

Likely files: `workflow/temperspec/checks.py` (`RAN_NOTHING`), `docs/specs/code.spec.md`, tests, one change note.

Must not run beside a request that edits `workflow/temperspec/checks.py` of the package (`h2p1`, `h2p`, #614, the request for #592 once written).
