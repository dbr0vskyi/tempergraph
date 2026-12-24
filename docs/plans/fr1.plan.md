---
task: fr1
complexity: complex
status: planned
specs: [plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md, plugins/temperspec-tgraph/docs/specs/failing-test-declarations.spec.md, plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md, plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md, plugins/temperspec-tgraph/docs/specs/code.spec.md, plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md, plugins/temperspec-tgraph/docs/specs/overview.spec.md]
---

# Plan: settle a failed test suite by its failing tests

## 0. Hand-off

- Triage note: `docs/tasks/fr1.triage.md`; hand-off: `docs/tasks/fr1.handoff.md`
- Specs read: the specs of the front matter, `.claude/rules/temperspec/` and `plugins/temperspec-tgraph/docs/adr/a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base.adr.md`
- Why this design: the package reads the repository's declaration and asks the engine only for runs it already makes (`ctx.run`, `ctx.resolve`), so no engine source changes. `checks._compared` keeps its four arguments and returns one verdict finding, because tests call it with stand-in contexts; what else a command yields travels in fields of that finding.
- Extra files opened: `workflow/temperspec/verification.py` (where state is kept between gates), the engine's `run/checks.py` and `run/commands.py` (what `ctx.run` does with reuse, sources and time), `.github/ci-suite-source.py` (what it answers to a command that is no whole suite), the package's and engine's tests that pin the changed wording, counts and declaration.

**Declarations** (`workflow/temperspec/traceability.py`)

- One lookup of a command's entry: the first command of `test_file_commands`, in that list's order, that is the command or its prefix followed by a space. `names_pattern` uses it (RCM-B16).
- The declared end of a failed test is factored out of `test_file_failures` so that an entry can be read by command (RCM-B15).
- `run_named` text: `{command}` is replaced by the entry's command without its `cd <folder> &&`, then `{names}` by the names joined by spaces, and `cd <folder> && ` is put first when the entry has it (RCM-B19, RCM-B20).
- `run_first`: each command with its folder (RCM-B21). A command is long when an entry of `long_commands` is its first whole words after the `cd` (TRN-B27).

**Judging a command that finished non-zero at a gate** (`workflow/temperspec/checks.py`)

1. With a declared reading, read the gate's names before anything else.
2. Run by name only when: a `run_named` is declared, `_ran_nothing` is false, the exit code and last lines show the declared end, there are 1 to 10 names, each is one word not starting with `-`, and `ctx.resolve` accepts the built command. The second run is `ctx.run(text, min_start_s=0, leave_out=…)` with no reuse, so no outside source and no stored result answers it.
3. A second run that did not start or finish ends here: fail, no base run (FTC-B17, which is read before FTC-B12).
4. It counts only when it ran a test and exits 0 or names a given test. A failing name it was not given is ignored. If it counts nothing, compare the whole command (FTC-B12).
5. No test stays failing: the finding is a pass, with no base run and no `proceed` record.
6. Otherwise each name that stays failing is run alone with `ctx.run(text, at_base=True, reuse=True, min_start_s=0)`, with no `python_path`, as the whole comparison run has none. Any name not failing there: retry. Else any run not made or not finished: retry as not compared. Else environmental.
7. The whole comparison keeps `min_start_s=run.duration_s` and its order of verdicts (runner missing, verified nothing, names, exit codes).
8. The `proceed` record, its signature and `_base_answered` use the names that stay failing (FTC-B6).

**Evidence wording**

- A named-run message is `` `<cmd>` exit N at the gate: <why> `` (no base code). `<why>` is one of: `passed on the second run`; `environmental: every test that stays failing fails alone at the base commit`; `caused by the change: a failing test does not fail at the base commit`; `not compared: …` naming the second run or the run alone and whether it did not start or did not finish.
- One names line per command in the evidence, because a message is clipped at 200 characters. Names are the first 5, each cut at 120 characters; `and N others` is the count of the tests of that line's set not shown.
  - Fail: the stay-failing tests not found failing at the base are named; `others` counts every other stay-failing test, those that fail at the base included. It says `failing at the gate`, and `no failing test was read at the base commit` when a whole base run names none.
  - Environmental: the whole path keeps `N failing at the gate, M at the base; every one at the gate also fails at the base` and `K fail at the base only`, with the names added; the named path says each fails at the base commit.
  - Passed again: the command, its exit code and `failed once and passed once: <names>`.
  - No name read on a failing command with a reading: `no failing test was read at the gate` (FTC-B4), also when the base exits 0 or nothing was compared.
- Where names were read, the message carries no tail of the output, on every path, the run that did not finish at the gate included. With no declared reading, messages stay as today, save the no-time wording below, which is the same for every command.
- No time left means `turn_spent`, `timed_out`, or not started with the reason `no time left`. A comparison not made for it says `the cause is not known because no time was left` and keeps the existing `not compared … at the base commit` / `at the gate` words; a command not started for it says `not started because no time was left`. Both take a new fix text that says not to change code, unless a test is found not failing at the base.
- In a preview, a second run or comparison run that is left to the gate or killed gives a `maybe` finding and no failure, unless a test is already found not failing at the base (ts-code-previewed).

**Records**

- Counts: each verdict finding of a command whose gate names were read carries failed, passed again and failing at the base (`none` when no base run judged). Every such command's counts are kept, in one of two places. No counts in a preview.
  - A command that gets a record: one token `counts=<failed>/<passed again>/<base>` at the end of its `base-names-<n>` fact, which is then written also when the names do not fit and holds the token alone. The token is no name digest, so `_base_answered` reads as today, and 25 digests with it stay within 200 characters. `_base_facts` keeps its three arguments, and a finding with no counts adds no token.
  - Every other command: facts `failing-tests-<n>`, each holding as many entries `failed=3 passed_again=1 base=1 <cmd[:60]>`, joined by `; `, as fit in 200 characters, with no limit on the commands.
- Order under the engine's 20 facts: at the code gate the record pairs first, so no record is displaced (`RECORDS_KEPT` stays 10), then `failing-tests-`, then `verified-`; at the outcome gate `failing-tests-` follow `collateral-edits`, with the gap facts cut to `17` less their number.
- Passed-again names for the outcome evidence: `.tempergraph/verification/flaky.json` (`verification.py`), a union in first-seen order under the task id, written by both gates and not by a preview. The outcome check adds one line to its plain evidence lines that names them as FTC-B3 does: the first 5 of that union, each cut at 120 characters, then how many others there are, and says that each failed once and passed once (FTC-B14).
- Second runs and runs alone at the base are tallied under the verification command's own text, so `tally.json` gets no test name (VCG-B5).

**Run-first**

- `_run_commands` runs the run-first commands first (those the plan lists, and every one of a folder that has a long command in the plan), each once, then the other commands in plan order. A run-first command with a `fail` finding, `_Environmental` included, holds the long commands of its folder that are no run-first command (an `_Answered` one passes the gate's verification criterion, ts-code-answered, so it is neither of VCG-B14's two cases and holds nothing): each is named `not run`, with one line per folder that names the failed command (VCG-B15).
- `_run_commands` keeps its two return values and fills an optional `held` list. When it is not empty, `code_check` runs no `_proof` and no `_covered_lead` and lists `ts-code-proof`, `ts-code-without` and `ts-code-covered` as not decided; the failed finding already keeps the base runs, the passed list and the `Base proof:` line out.

**This repository** (`tempergraph.commands.json`)

- All five `test_file_failures` entries get `names` `^(?:FAILED|ERROR) ([^\s:]+\.py(?:::.+?)?)(?: - |$)` and `run_named` `{command} {names}` (no option word, so a named run of files stays short for the machine's turn, TRS-B2).
- `run_first` gets one command: `cd plugins/tempergraph/engine && python -m pytest tests/test_repository_forms.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_version_places.py tests/test_release_content.py tests/test_workflow_packages.py::test_package_loads_and_passes_its_generated_tests tests/test_workflow_packages.py::test_package_is_in_the_marketplace`. The CI source answers it "not a suite", so it runs on the machine. The code step reports its seconds; over 120 is a deviation.
- `tests/test_repository_forms.py` is new, in the engine's tests, and names no workflow: for every package found by `workflow_packages()` an installed `.claude/rules/<declared name>/` equals the package's `rules/`; every test file and `::test` named by a `run_first` command exists, with a scratch-tree case in which one is gone.

**Tests that pin what changes**

- `tests/test_failing_test_comparison_run.py`: the two FTC-AC3 cases expect `and 1 others` and `and 3 others`.
- `tests/test_failing_test_comparison_answer.py`: with 26 names `base-names-1` exists and holds no digest (today: no such fact); with 25 names it holds the 25 digests and then the counts token.
- `tests/test_gate_criteria.py`: 38 package facts, not 35; `ts-code-basetime`, `ts-code-notime` and `ts-code-late` each need a test that carries the id.
- `tests/test_code_base.py` and `tests/test_outcome_pause.py` compare `outcome.json` with the reworded spec rows.

**Left to the plan, settled**

- U6: 5 names and 10 run by name (R1, R3). U7: the counts facts (R13). U8: `run_named`, `run_first`; a name that cannot be passed on goes to the whole comparison (R2, R7).
- Names for the outcome check (R15); seconds before a run alone (R6); no reuse for the second run (R3); names in evidence lines (R4); previews (R8).
- A named run with option words takes the machine's turn: the engine's rule, no requirement. A runner that stops at the first failure: the declaration's duty (the record's risks).
- A pull request list of passed-again tests: no criterion asks, none added. The code prompt's `tests_passed` (ts-code-left) is left as it is: the gate runs the commands itself.
- Reach: the engine's `run/commands.py` is not changed.

**For the owner to confirm**

- With `names` declared here, a failing CI answer, which names no test, is a retry even where the base fails too (FTC-B12, FTC-B15, FTC-AC16).
- A test that also fails at the base is counted, not named, in a failing command's evidence (FTC-B3).
- A run-first command whose failure a `proceed` answer already covers passes, so it holds no long command back at the later gate (VCG-B14, ts-code-answered).
- The engine stores 20 facts for a check. Ten recorded commands fill them all, so an eleventh failed command of the same check would have neither a record, as today, nor counts.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A failing command with a declared reading names up to 5 failing tests of 120 characters and counts the rest, whatever the base did, also when nothing was compared or the gate run did not finish, with no other output text; with no reading it is reported as before, save the no-time wording of R8 | FTC-B3, FTC-B5, FTC-AC3, FTC-AC5, ts-code-evidence |
| R2 | AC 2 | An entry is read for its names pattern and its `run_named` form; a form that cannot be used, and no declaration, change nothing | RCM-B16, RCM-B17, RCM-B19, RCM-B20, RCM-AC16, RCM-AC17, RCM-AC19, RCM-AC20 |
| R3 | AC 2 | A command that failed tests as declared, with 1 to 10 plain names, has those tests and no others run once more on the machine and the gate's tree | FTC-B7, FTC-AC7 |
| R4 | AC 3 | A test that passes then is counted and named as failed once and passed once; a command whose tests all do passes with that finding and no base run; one that fails again keeps the check failing under its name | FTC-B8, FTC-B9, FTC-B10, FTC-AC8, FTC-AC9, ts-code-verify, ts-verify |
| R5 | AC 3 | A second run that does not start or finish fails the check with the names and starts nothing at the base | FTC-B17, FTC-AC17, ts-code-nobase |
| R6 | AC 4 | A test that failed twice is judged by running it alone at the base commit: failing there, environmental when all do; not failing or not there, the change's own | FTC-B1, FTC-B2, FTC-B11, FTC-AC1, FTC-AC2, FTC-AC10, ts-code-spend |
| R7 | AC 4 | The whole command runs at the base only where no name is read, no named run applies (more than 10 names included) or the second run counts nothing | FTC-B4, FTC-B12, FTC-AC4, FTC-AC11 |
| R8 | AC 5 | A comparison or command not made for lack of time says the cause is not known and why and does not ask for a code change; a preview fails nothing for a run it leaves to the gate | ts-code-notime, ts-code-late, ts-code-basetime, ts-code-nobase, ts-code-previewed |
| R9 | AC 6 | A declared run-first command runs before the long commands of its folder, listed or not, once, and is judged and counted as a verification command; one the plan does not list stays out of the passed list | RCM-B21, VCG-B13, VCG-B16, RCM-AC21, VCG-AC15, VCG-AC18 |
| R10 | AC 6 | A failed run-first command holds back the long commands of its folder and the base proofs, the evidence says so, and nothing undecided passes or is recorded | VCG-B10, VCG-B11, VCG-B12, VCG-B14, VCG-B15, VCG-AC16, VCG-AC17, ts-code-rerun, ts-code-leftrun |
| R11 | AC 6 | This repository declares the engine folder's short command of form tests and the reading and named run of its suites, and a test fails when a file the short command names is gone | RCM-B19, RCM-B21 |
| R12 | AC 7 | A failing outside answer's names are read and settled as a machine run's, the second run on the machine; one with no name is compared by the whole command and fails | FTC-B15, FTC-B12, FTC-AC14, FTC-AC16 |
| R13 | AC 8 | The check's facts hold per failed command the failed, passed-again and failing-at-base counts, with no test name | FTC-B13, FTC-AC12, VCG-B5 |
| R14 | AC 3, AC 4 | A `proceed` record covers only tests that stayed failing | FTC-B6, FTC-AC6, ts-code-signature, ts-code-answered |
| R15 | AC 3 | The outcome check names the tests the gates counted as failed once and passed once, at most the first 5, each cut at 120 characters, then says how many others there are | FTC-B14, FTC-AC13 |
| R16 | AC 9 | The package's suite proves each case of criterion 9 with stand-in commands: no live session, no wait on real time, no fixed change note id | FTC-AC1 to FTC-AC17, VCG-AC15 to VCG-AC18, RCM-AC19 to RCM-AC21 |
| R17 | AC 10 | Each changed behaviour's criterion is carried by a test, the gate criteria texts and a change note follow the specs, and every spec stays within budget | ts-verify, ts-code-verify, ts-code-basetime, ts-code-notime, ts-code-late |

## 2. Phases

### Phase 1: Declarations

Goal: the package reads `names`, `run_named`, `run_first` and `long_commands` as R2 and R9 need them.
Weight: light

### Phase 2: Names, second run and base by name

Goal: both gates judge a failing command by its failing tests and word the evidence as section 0 says (R1, R3 to R8, R12).
Weight: heavy (many-tests)

### Phase 3: Records across attempts and gates

Goal: the counts facts, the `proceed` record of the stay-failing tests and the outcome check's passed-again line (R13 to R15).
Weight: light

### Phase 4: Run-first commands

Goal: a short command runs first and its failure keeps the long ones of its folder from starting (R9, R10).
Weight: light

### Phase 5: Repository declaration and package texts

Goal: this repository's declaration and its form test, `outcome.json` (the texts of `ts-verify` and `ts-code-verify` as the specs' rows, their check methods, a new authored revision), the package facts' count and carriers, a new entry and release text in `plugins/temperspec-tgraph/changes/0.11.0.json`, and the README (R11, R16, R17).
Weight: heavy (long-running)

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/tempergraph/engine && python -m pytest`
- `ruff check plugins/temperspec-tgraph plugins/tempergraph/engine/tests`

The engine's suite is run whole: it runs the new form test and every test that reads `tempergraph.commands.json`.

## 4. Docs to update

- `plugins/temperspec-tgraph/README.md`: the section on a command that fails at the base states one whole run at the base and up to 5 new names, and says nothing of the second run, `run_named` or `run_first`
