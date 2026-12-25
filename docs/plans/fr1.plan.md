---
task: fr1
complexity: complex
status: completed
specs: [plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md, plugins/temperspec-tgraph/docs/specs/failing-test-declarations.spec.md, plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md, plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md, plugins/temperspec-tgraph/docs/specs/code.spec.md, plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md, plugins/temperspec-tgraph/docs/specs/overview.spec.md]
---

# Plan: settle a failed test suite by its failing tests

## 0. Hand-off

- Triage note: `docs/tasks/fr1.triage.md`; hand-off: `docs/tasks/fr1.handoff.md`
- Specs read: the specs of the front matter, `.claude/rules/temperspec/` and `plugins/temperspec-tgraph/docs/adr/a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base.adr.md`
- Why this design: the package reads the repository's declaration and asks the engine only for runs it already makes (`ctx.run`, `ctx.resolve`), so no engine source changes. `checks._compared` keeps its four arguments and returns one verdict finding, because tests call it with stand-in contexts; what else a command yields travels in fields of that finding.
- Extra files opened: `workflow/temperspec/verification.py` (where state is kept between gates), the engine's `run/checks.py` and `run/commands.py` (what `ctx.run` does with reuse, sources and time), `.github/ci-suite-source.py` (what it answers to a command that is no whole suite), the package's and engine's tests that pin the changed wording, counts and declaration.

**This trip back**

- The branch holds the code of the rows that are marked or were marked. What is missing is RCM-B22 (rows 1.2, 1.3, 1.8, 1.10, 1.11, 2.28), the choice of names of FTC-B3 (rows 2.9, 2.20, 2.27), the FTC-AC18 case (row 2.29) and the texts that follow (rows 5.7, 5.8). Rows 2.21 and 3.8 now also state the kept second run (R18), which the branch already holds.
- An empty Completed cell on a row whose text did not change means a later code visit changed its file after the mark was written (`docs/tasks/fr1.report.md`): the code step checks the row's change is in the file and marks it again.
- Extra files opened for this visit: `docs/tasks/fr1.report.md` and `docs/tasks/fr1.review.md` (why the run came back), `tests/test_run_first.py` (its stand-in command holds a word that is no file), the engine's `run/commands.py` (which words `resolve` refuses, FTC-B7).

**Declarations** (`workflow/temperspec/traceability.py`)

- One lookup of a command's entry: the first command of `test_file_commands`, in that list's order, that is the command or its prefix followed by a space. `names_pattern` uses it (RCM-B16).
- The declared end of a failed test is factored out of `test_file_failures` so that an entry can be read by command (RCM-B15).
- `run_named` text: `{command}` is replaced by the entry's command without its `cd <folder> &&`, then `{names}` by the names joined by spaces, and `cd <folder> && ` is put first when the entry has it (RCM-B19, RCM-B20).
- No named run for a command with further words (RCM-B22): each whitespace-split word after the entry's command, cut before its first `::`, is a non-empty relative path that exists under the entry's folder; else `run_named` gives `None`. Names, the declared end and the whole comparison are read as for any command.
- `run_first`: each command with its folder (RCM-B21). A command is long when an entry of `long_commands` is its first whole words after the `cd` (TRN-B27).

**Judging a command that finished non-zero at a gate** (`workflow/temperspec/checks.py`)

1. With a declared reading, read the gate's names before anything else.
2. Run by name only when: a `run_named` is declared, `_ran_nothing` is false, the exit code and last lines show the declared end, there are 1 to 10 names, each is one word not starting with `-`, and `ctx.resolve` accepts the built command (`trace.run_named` itself refuses further words, RCM-B22). The second run is `ctx.run(text, min_start_s=0, leave_out=…)` with no reuse, so no outside source and no stored result answers it. At a later gate whose failed gate run is reused, the names, the second run's reading and the verdicts of the runs alone are taken from `.tempergraph/verification/second.json`, keyed by the gate run's identity, and none of them is started again (FTC-B18, VCG-B2).
3. A second run that did not start or finish ends here: fail, no base run (FTC-B17, which is read before FTC-B12).
4. It counts only when it ran a test and exits 0 or names a given test. A failing name it was not given is ignored. If it counts nothing, compare the whole command (FTC-B12).
5. No test stays failing: the finding is a pass, with no base run and no `proceed` record.
6. Otherwise each name that stays failing is run alone with `ctx.run(text, at_base=True, reuse=True, min_start_s=0)`, with no `python_path`, as the whole comparison run has none. Any name not failing there: retry. Else any run not made or not finished: retry as not compared. Else environmental.
7. The whole comparison keeps `min_start_s=run.duration_s` and its order of verdicts (runner missing, verified nothing, names, exit codes).
8. The `proceed` record, its signature and `_base_answered` use the names that stay failing (FTC-B6).

**Evidence wording**

- A named-run message is `` `<cmd>` exit N at the gate: <why> `` (no base code). `<why>` is one of: `passed on the second run`; `environmental: every test that stays failing fails alone at the base commit`; `caused by the change: a failing test does not fail at the base commit`; `not compared: …` naming the second run or the run alone and whether it did not start or did not finish.
- One names line per command in the evidence, because a message is clipped at 200 characters. At most 5 names, each cut at 120 characters; `and N others` is the count of the tests of that line's set not shown.
  - Fail (FTC-B3): the 5 are chosen from the stay-failing tests, those not found failing at the base first, then those found failing there while room is left; the chosen are written in output order, each one found failing at the base followed by ` (fails at the base commit)`. `others` counts the stay-failing tests not chosen. It says `failing at the gate`, and `no failing test was read at the base commit` when a whole base run names none. The message of a whole comparison still names only the tests new at the gate (OGT-AC31).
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
- `tests/test_repository_commands.py`: the RCM-AC19 cases run by name commands with `-q tests` and `--watch=false`, and the RCM-AC20 case asks with `-q`, which RCM-B22 now refuses whatever the entry says (rows 1.2, 1.3).
- `tests/test_failing_test_base_by_name.py`: the case with 2 of 3 tests failing at the base asserts they are not named (row 2.9).
- `tests/test_run_first.py`: its `run_first` command `python runner.py quick` is listed as `python runner.py`, so `quick` must be a file for it to be run by name (row 1.11).

**Left to the plan, settled**

- U6: 5 names and 10 run by name (R1, R3). U7: the counts facts (R13). U8: `run_named`, `run_first`; a name that cannot be passed on goes to the whole comparison (R2, R7).
- Names for the outcome check (R15); seconds before a run alone (R6); no reuse for the second run (R3); names in evidence lines (R4); previews (R8).
- A named run with option words takes the machine's turn: the engine's rule, no requirement. A runner that stops at the first failure: the declaration's duty (the record's risks).
- A pull request list of passed-again tests: no criterion asks, none added. The code prompt's `tests_passed` (ts-code-left) is left as it is: the gate runs the commands itself.
- Reach: the engine's `run/commands.py` is not changed. It refuses a command word with a leading `/` or a part `..`, so such a failing name gets no named run (FTC-B7, R3).
- Words after the entry's command (R2) and the kept cases that ran such a command by name (rows 1.2, 1.3). Names where the base fails some (R1, rows 2.9, 2.20). `{command}` in the README and the change note (rows 5.7, 5.8). Where passed-again names are kept (R15, row 3.8). No minimum seconds for a run alone (R6).
- A listed command that itself holds a test selection runs it too in a named run: the record's risk, the declaration's duty, no requirement. A second run naming a test it was not given: ignored (section 0 step 4).
- A gate run killed at its limit keeps the no-time wording: no comparison was made because no time was left to finish a run (ts-code-notime, AC 5), and the engine pauses on a killed command, so a person sees it (R8).
- A whole base run reused with `observe.check_output = off` has no output to read: FTC-B18 is about runs judged by a second run only, so no requirement. VCG-B5 counts second runs and runs alone, as they are started processes (R13, the tally).

**For the owner to confirm**

- With `names` declared here, a failing CI answer, which names no test, is a retry even where the base fails too (FTC-B12, FTC-B15, FTC-AC16).
- A gate run killed at its limit is told "do not change code for it" also when the change itself made the command hang (review finding 4, kept as built).
- A run-first command whose failure a `proceed` answer already covers passes, so it holds no long command back at the later gate (VCG-B14, ts-code-answered).
- The engine stores 20 facts for a check. Ten recorded commands fill them all, so an eleventh failed command of the same check would have neither a record, as today, nor counts.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A failing command with a declared reading names up to 5 failing tests of 120 characters and counts the rest, whatever the base did, also when nothing was compared or the gate run did not finish, with no other output text; those found failing at the base are left out first and the named ones that fail there are said to; with no reading it is reported as before, save the no-time wording of R8 | FTC-B3, FTC-B5, FTC-AC3, FTC-AC5, FTC-AC20, ts-code-evidence |
| R2 | AC 2 | An entry is read for its names pattern and its `run_named` form; a form that cannot be used, no declaration, and a command with a further word that is no existing file or folder give no named run | RCM-B16, RCM-B17, RCM-B19, RCM-B20, RCM-B22, RCM-AC16, RCM-AC17, RCM-AC19, RCM-AC20, RCM-AC22 |
| R3 | AC 2 | A command that failed tests as declared, has a named run and 1 to 10 plain names, has those tests and no others run once more on the machine and the gate's tree; one with an option is compared whole | FTC-B7, FTC-B12, FTC-AC7, FTC-AC19, RCM-B22 |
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
| R16 | AC 9 | The package's suite proves each case of criterion 9 with stand-in commands: no live session, no wait on real time, no fixed change note id | FTC-AC1 to FTC-AC20, VCG-AC15 to VCG-AC18, RCM-AC19 to RCM-AC22 |
| R17 | AC 10 | Each changed behaviour's criterion is carried by a test, the gate criteria texts and a change note follow the specs, and every spec stays within budget | ts-verify, ts-code-verify, ts-code-basetime, ts-code-notime, ts-code-late |
| R18 | AC 3, AC 4 | The outcome check, answered with a failed run an earlier check judged by a second run, judges it by what that check's second run and runs alone read, and starts neither again | FTC-B18, FTC-AC18, VCG-B2 |

## 2. Phases

### Phase 1: Declarations

Goal: the package reads `names`, `run_named`, `run_first` and `long_commands` as R2 and R9 need them.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R2, R16 | `plugins/temperspec-tgraph/tests/test_repository_commands.py` | RCM-AC16 | With two `test_file_commands` that are both prefixes of a command, listed in another order than the `test_file_failures` keys, `names_pattern` reads the entry of the first listed one | ✓ 2026-12-25 | |
| 1.2 | test | R2, R16 | `plugins/temperspec-tgraph/tests/test_repository_commands.py` | RCM-AC19 | `trace.run_named` turns `{command} -n 0 {names}` of `python -m pytest` into `python -m pytest -n 0 <name>`, without the verification command's own folders and files, and `{command} {names}` of `cd web && npm test --` into `cd web && npm test -- a`. The words that are not files go: `python -m pytest -q tests` becomes `python -m pytest tests` with the folder `tests` created, also in the parametrized code-check case (its `root` variant), and `cd web && npm test -- --watch=false` becomes `cd web && npm test -- a.test.js` with `web/a.test.js` created | ✓ 2026-12-25 | |
| 1.3 | test | R2, R16 | `plugins/temperspec-tgraph/tests/test_repository_commands.py` | RCM-AC20 | `trace.run_named` returns `None` for each unusable value of the criterion (not text, no `{names}`, twice, inside a word, an undeclared command, no `names`, no declared end), and `names_pattern` and `declared_end` still read the entry's other values; the command asked about is `python -m pytest`, not `python -m pytest -q`, so that the entry alone decides | ✓ 2026-12-25 | |
| 1.4 | test | R9, R16 | `plugins/temperspec-tgraph/tests/test_repository_commands.py` | RCM-AC21 | `trace.run_first` gives each declared command with the folder of its `cd`, or the root, and nothing for an undeclared command or a `run_first` that is no list | ✓ 2026-12-25 | |
| 1.5 | test | R9, R16 | `plugins/temperspec-tgraph/tests/test_repository_commands.py` | VCG-AC15 | `trace.is_long` is true for a command whose first whole words after the `cd` are a `long_commands` entry, and false for a longer word, another command and a file with no such list | ✓ 2026-12-25 | |
| 1.10 | test | R2, R16 | `plugins/temperspec-tgraph/tests/test_repository_commands.py` | RCM-AC22 | With a folder `tests` and a file `tests/test_a.py`, `trace.run_named` gives `None` for `python -m pytest -W error tests` and `python -m pytest a` for `python -m pytest tests tests/test_a.py::test_x`; a word is looked for in the command's `cd` folder (a folder that exists only at the root gives `None`); with `python -m pytest -W error` listed first and its own `{command} {names}` entry, `python -m pytest -W error tests` gives `python -m pytest -W error a` | ✓ 2026-12-25 | |
| 1.11 | test | R9 | `plugins/temperspec-tgraph/tests/test_run_first.py` | VCG-AC16 | The scratch repository commits an empty file `quick`, so that the word of `python runner.py quick` after the listed `python runner.py` is a file and the command is still run by name; no assertion changes | ✓ 2026-12-25 | VCG-B14: a run-first command whose only failing test passes the second run lets the long command start |
| 1.6 | code | R2 | `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` | | Add one lookup of a command's `test_file_failures` entry: the first `test_file_commands` command, in that list's order, that is the command or its prefix followed by a space. `names_pattern` uses it, with its refusals of an unreadable `names` unchanged | ✓ 2026-12-24 | |
| 1.7 | code | R2 | `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` | | Factor the reading of `exit_codes` and `pattern` out of `test_file_failures` into one function, and add `declared_end(workdir, command)` that reads it for the entry of row 1.6; `test_file_failures` keeps its signature and results | ✓ 2026-12-24 | |
| 1.8 | code | R2 | `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` | | Add `run_named(workdir, command, names) -> str \| None`: `None` unless the entry has a usable `names`, a declared end and a `run_named` text holding `{names}` as a word of its own exactly once; `{command}` becomes the entry's command without its `cd <folder> &&`, `{names}` the names joined by spaces, `cd <folder> && ` is put first when the entry has it, and `None` when the built command starts with no `commands` entry. Also `None` when a whitespace-split word of `command` after the listed command, cut before its first `::`, is empty, is an absolute path or is no existing file or folder under `workdir / folder_of(listed command)` (RCM-B22) | ✓ 2026-12-25 | |
| 1.9 | code | R9 | `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` | | Add `run_first(workdir)`, the `(command, folder)` pairs of the `run_first` commands that start with a declared command after their `cd` (folder empty at the root), a `folder_of(command)` for any command, and `is_long(workdir, command)`: an entry of `long_commands` is its first whole words after the `cd` | ✓ 2026-12-24 | |

### Phase 2: Names, second run and base by name

Goal: both gates judge a failing command by its failing tests and word the evidence as section 0 says (R1, R3 to R8, R12).
Weight: heavy (many-tests)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R1, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_comparison_run.py` | FTC-AC3 | The two AC3 cases expect `and 1 others` and `and 3 others`; add 7 failing tests with a base that exits 0 (5 named, 2 others) and with 2 of the 7 failing at the base (the other 5 named, 2 others), no other output line in the evidence; the tests carry `AC 1` | ✓ 2026-12-24 | |
| 2.2 | test | R1 | `plugins/temperspec-tgraph/tests/test_failing_test_comparison_run.py` | FTC-AC5 | An environmental result by a whole base run names the stay-failing tests, says they fail at the base and counts the base-only ones without naming them, for each of two commands; a command that names no test at the gate says so also when the base exits 0 (FTC-AC4) | ✓ 2026-12-24 | |
| 2.3 | test | R3, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py` | FTC-AC7 | New file with a stand-in runner that takes test names, records each start and reads the gate's and the base's own name files, declared with `exit_codes`, `names` and `run_named`: 1 failing test gives one run by name and no other second run; 11 names, a name with a space, a leading `-`, a run of no test, another exit code and an entry with no declared end give none; tests carry `AC 2` and `AC 9` | ✓ 2026-12-25 | |
| 2.4 | test | R4, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py` | FTC-AC8 | A command whose only failing test passes the second run passes `ts-code-verify` with no base run and no retry; one with a test that fails twice does not pass; tests carry `AC 3` and `AC 9` | ✓ 2026-12-25 | |
| 2.5 | test | R4 | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py` | FTC-AC9 | The evidence names a passed-again test as failed once and passed once, apart from a failing one, with no fix that asks to change code for it, and names 5 of 7 and says there are 2 others | ✓ 2026-12-25 | |
| 2.6 | test | R4 | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py` | AC 3 | The test carries `AC 3` and `ts-verify`: the outcome check passes `ts-verify` for a command whose failing tests all pass the second run, and names them | ✓ 2026-12-25 | |
| 2.7 | test | R5, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py` | FTC-AC17 | New file with scripted check-context runs: a second run that finds no time fails the check, names the tests, says no time was left and starts nothing at the base; one ended at its limit counts no test as passed and starts nothing at the base | ✓ 2026-12-25 | |
| 2.8 | test | R6, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_base_by_name.py` | FTC-AC10 | New file on the stand-in runner of row 2.3: each test that failed twice is run alone at the base and the whole command is not; a test the base does not hold fails the check, one that fails there gives an environmental result; tests carry `AC 4` and `AC 9` | ✓ 2026-12-25 | |
| 2.9 | test | R6, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_base_by_name.py` | FTC-AC1 | Every stay-failing test failing alone at the base is environmental and one more that does not fail there is a retry (FTC-AC2), also when another run alone was not made. In the case with `alpha`, `bravo`, `charlie` of which the base fails the first two, the names line now names all three in that order, says of `alpha` and `bravo` that they fail at the base commit and holds no `others` | ✓ 2026-12-25 | |
| 2.10 | test | R7, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_base_by_name.py` | FTC-AC11 | The whole command runs once at the base with no `run_named`, with 11 names (more failures than the stated number), when the second run runs none of the named tests and when it exits non-zero naming none; a repository with no declaration is judged as before | ✓ 2026-12-25 | |
| 2.11 | test | R6 | `plugins/temperspec-tgraph/tests/test_failing_test_base_by_name.py` | AC 4 | The test carries `AC 4` and `ts-code-spend`: a run alone at the base is started once in a visit and reused by a retry, and no base run is made where all failing tests pass the second run | ✓ 2026-12-25 | |
| 2.12 | test | R8, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py` | AC 5 | The test carries `ts-code-notime`: a comparison or run alone not made for lack of time (spent turn, killed, not started for `no time left`) fails the check, says the cause is not known because no time was left and has a fix that does not ask to change code; with 7 names it names 5 and counts 2; a test found not failing at the base keeps the fix for code; the test carries `AC 5` and `AC 1` | ✓ 2026-12-25 | |
| 2.13 | test | R8 | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py` | AC 5 | The test carries `AC 5` and `ts-code-late`: a command not started for lack of time says so in the evidence, with a fix that does not ask to change code, with and without a declared reading | ✓ 2026-12-25 | |
| 2.14 | test | R8 | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py` | AC 5 | The test carries `AC 5` and `ts-code-basetime`: a whole base run is asked with the gate run's seconds as its minimum and is not compared when less is left; a run alone at the base is asked with no minimum | ✓ 2026-12-25 | |
| 2.15 | test | R5, R8 | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py` | AC 4 | The test carries `AC 4` and `ts-code-nobase`: a run alone that does not start or finish, and a second run that does not, are reported as not compared and retry | ✓ 2026-12-25 | |
| 2.16 | test | R8 | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py` | AC 5 | The test carries `AC 5` and `ts-code-previewed`: in a preview a second run or comparison run left to the gate or killed gives a `maybe` finding and no failure, unless a test is already found not failing at the base | ✓ 2026-12-25 | |
| 2.17 | test | R1, R8 | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py` | AC 1 | The test carries `AC 1` and `ts-code-evidence`: a gate run that did not finish names the failing tests with no tail of the output; with no declared reading the messages are as before | ✓ 2026-12-25 | |
| 2.18 | test | R12, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_outside_answer.py` | FTC-AC14 | New file whose scratch repository declares a stand-in outside source that answers with two failing names: both are run by name on the machine and each that fails twice is run alone at the base; tests carry `AC 7` and `AC 9` | ✓ 2026-12-24 | |
| 2.19 | test | R12, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_outside_answer.py` | FTC-AC16 | A failing outside answer that names no test is compared by one whole run at the base and fails the check | ✓ 2026-12-24 | |
| 2.27 | test | R1, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_base_by_name.py` | FTC-AC20 | 3 failing tests of which the base fails the second, judged by runs alone (`sr.DECLARED`) and by a whole base run (no `run_named`): the names line holds the 3 in output order and says of the second alone that it fails at the base commit | ✓ 2026-12-25 | |
| 2.28 | test | R3, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py` | FTC-AC19 | `repository` gains `listed` (the `test_file_commands` command, default `command`); the stand-in runner drops the word `--strict` from the names and, given it, also fails the tests of `strict.txt`, a file the gate's tree holds and the base does not. For `python runner.py --strict` with `listed="python runner.py"`: no run by name, the whole command runs once at the base, exits 0 there and `ts-code-verify` fails | ✓ 2026-12-25 | |
| 2.29 | test | R18, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py` | FTC-AC18 | The unchanged-tree cases of the outcome gate also carry `FTC-AC18`; a new case changes and commits a source file after the code gate, and the outcome check starts the command and its own run by name | ✓ 2026-12-25 | FTC-B18: on a changed tree the outcome check judges its own runs |
| 2.20 | code | R1 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Word failures by names as section 0's Evidence wording says: read the gate's names before anything else; `exit N at the gate: <why>` for a named run; one names line per command with the first 5 names cut at 120 characters and `and N others`; environmental and failing lines name the stay-failing tests; `no failing test was read at the gate` on every path with a reading; no output tail where names were read, a gate run that did not finish included; no reading leaves messages as before. `_names_line(cmd, names, at_base=frozenset())` chooses and marks the names as section 0 says (FTC-B3): its callers in `_by_name` and `_by_names` pass every stay-failing test and those found failing at the base, not the filtered list and a total. Also bring the docstring of `_run_commands` up to date (a second run, runs alone, or the whole command at the base) and add the missing space in the `verification.notes` call of `_left_out` | ✓ 2026-12-25 | |
| 2.21 | code | R3, R4, R18 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Run by name only under the conditions of section 0 step 2, with `ctx.run(text, min_start_s=0, leave_out=…)`, no reuse, tallied under the command's own text; count passed-again tests as FTC-B8; when none stays failing return a pass finding (a subclass carrying the FTC-B9 line into the evidence), with no base run and no record; `_compared` keeps its four arguments and reads `preview` and `resolve` of the context only on the by-name path. At a later gate with a reused gate run, take the names, the second run's reading and the verdicts of the runs alone from the store of row 3.8 and start none of them again (FTC-B18) | ✓ 2026-12-25 | |
| 2.22 | code | R5 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | A second run that did not start or did not finish fails the check as not compared, naming which, with no base run, read before the whole-command fallback | ✓ 2026-12-25 | |
| 2.23 | code | R6 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Run each stay-failing test alone with `ctx.run(text, at_base=True, reuse=True, min_start_s=0)` and no `python_path`, tallied under the command's text: any not failing there is a retry, else any run not made or not finished is a retry as not compared, else environmental | ✓ 2026-12-25 | |
| 2.24 | code | R7, R12 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Compare by one whole run at the base (with `min_start_s=run.duration_s` and the order of verdicts unchanged) where no name is read, no named run applies or the second run counts nothing; an outside answer takes the same path, its second run on the machine | ✓ 2026-12-25 | |
| 2.25 | code | R8 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Treat `turn_spent`, `timed_out` and not started for `no time left` as no time left: a comparison not made says `the cause is not known because no time was left` beside the existing not-compared words, a command not started says `not started because no time was left`, both with a new fix text that says not to change code unless a test is found not failing at the base; read the run fields with `getattr` so stand-in runs still work | ✓ 2026-12-25 | |
| 2.26 | code | R8 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | In a preview, a second run or comparison run left to the gate or killed gives a `maybe` finding and no failure, unless a test is already found not failing at the base | ✓ 2026-12-25 | |

### Phase 3: Records across attempts and gates

Goal: the counts facts, the `proceed` record of the stay-failing tests and the outcome check's passed-again line (R13 to R15).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R13, R14 | `plugins/temperspec-tgraph/tests/test_failing_test_comparison_answer.py` | FTC-AC6 | With 26 names `base-names-1` exists and holds no name digest (the counts token alone) and the later gate pauses; with 25 names it holds the 25 digests and then one `counts=` token, within 200 characters | ✓ 2026-12-24 | |
| 3.2 | test | R14 | `plugins/temperspec-tgraph/tests/test_failing_test_comparison_answer.py` | FTC-AC6 | The record holds only the tests that stayed failing: a test that passed again at the code gate and stays failing at the later gate is outside the answer and pauses | ✓ 2026-12-24 | |
| 3.3 | test | R13, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_counts.py` | FTC-AC12 | New file: 3 failing, 1 passing again, 1 of the others failing at the base give the counts 3, 1 and 1 in a fact with no test name; `tally.json` holds no test name (VCG-B5); tests carry `AC 8` | ✓ 2026-12-24 | |
| 3.4 | test | R13 | `plugins/temperspec-tgraph/tests/test_failing_test_counts.py` | FTC-AC12 | A command with a record holds its counts token, every other one an entry in a `failing-tests-<n>` fact within 200 characters; `none` when no base run judged; no counts with no reading or in a preview; ten records are kept within 20 facts at the code gate | ✓ 2026-12-24 | |
| 3.5 | test | R15, R16 | `plugins/temperspec-tgraph/tests/test_failing_test_counts.py` | FTC-AC13 | An outcome check whose own runs pass names the code gate's passed-again test as failed once and passed once; with 7 it names 5 and says there are 2 others; a run where every command passed first names none | ✓ 2026-12-24 | |
| 3.6 | code | R14 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Build the `proceed` record, its signature, its answered digests and the `_base_answered` question from the names that stay failing | ✓ 2026-12-25 | |
| 3.7 | code | R13 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Give each verdict finding of a command with read gate names its failed, passed-again and base counts; `_base_facts` (same three arguments) ends a record's `base-names-<n>` with `counts=<failed>/<passed again>/<base>`, written also when the names do not fit; other commands go into `failing-tests-<n>` entries `failed=3 passed_again=1 base=1 <cmd[:60]>` joined by `; `; keep them in the order of section 0 at both gates (the outcome gate cuts the gap facts to 17 less their number); none in a preview | ✓ 2026-12-25 | |
| 3.8 | code | R15, R18 | `plugins/temperspec-tgraph/workflow/temperspec/verification.py` | | Add the store of passed-again names `.tempergraph/verification/flaky.json`: a union in first-seen order under the task id, with its `.gitignore`, a write and a read that gives nothing for a missing or unreadable file. Add beside it the store of second-run readings `second.json`: under `run_identity` of the gate run, the gate's names, the names the second run gave, whether it counted and the verdicts of the runs alone at the base, with the same ignore rule and the same empty read | ✓ 2026-12-25 | |
| 3.9 | code | R15 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Both gates add their passed-again names to the store, not in a preview; the outcome check adds one plain evidence line naming the first 5 of the union, each cut at 120 characters, then how many others there are, and that each failed once and passed once | ✓ 2026-12-25 | |

### Phase 4: Run-first commands

Goal: a short command runs first and its failure keeps the long ones of its folder from starting (R9, R10).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 4.1 | test | R9, R16 | `plugins/temperspec-tgraph/tests/test_run_first.py` | VCG-AC15 | New file with stand-in commands that record each start: a plan listing the long command alone starts the run-first one and then the long one, once each also when both are listed; with no long command of the folder an unlisted run-first command does not start; tests carry `AC 6` and `AC 9` | ✓ 2026-12-24 | |
| 4.2 | test | R10, R16 | `plugins/temperspec-tgraph/tests/test_run_first.py` | VCG-AC16 | A failing run-first command leaves the long command and the base proofs at 0 starts, another folder's long command starts, the three later criteria get no pass and no passed list or `Base proof:` line is recorded; a passing one, or one whose only failing test passes again, lets the long command start | ✓ 2026-12-24 | |
| 4.3 | test | R10 | `plugins/temperspec-tgraph/tests/test_run_first.py` | VCG-AC17 | The evidence names the held command `not run` with one line naming the failed run-first command, also when plan and report say it need not run, and holds no such line when it passes | ✓ 2026-12-24 | |
| 4.4 | test | R9 | `plugins/temperspec-tgraph/tests/test_run_first.py` | VCG-AC18 | An unlisted failing run-first command fails `ts-code-verify`; a passing one starts no process at the outcome gate on an unchanged tree and the outcome check does not fail `ts-verify` for the list | ✓ 2026-12-24 | |
| 4.5 | test | R10 | `plugins/temperspec-tgraph/tests/test_run_first.py` | AC 6 | The test carries `AC 6` and `ts-code-leftrun`: a long command held back by a failed run-first command is not started by the code gate on a changed tree or after a preview left it to the gate (ts-code-rerun) | ✓ 2026-12-24 | |
| 4.6 | code | R9 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | `_run_commands` starts the run-first commands first (those listed, and every one of a folder with a long command in the plan), each once, then the others in plan order, judged, named and tallied alike; the passed list stays the plan's | ✓ 2026-12-25 | |
| 4.7 | code | R10 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | A run-first command with a `fail` finding (environmental included, answered not) holds the long non-run-first commands of its folder: each `not run`, one line per folder naming the failed command; `_run_commands` keeps two return values and fills an optional `held` list, and when it is not empty `code_check` runs no `_proof` and no `_covered_lead` and lists `ts-code-proof`, `ts-code-without` and `ts-code-covered` as not decided | ✓ 2026-12-25 | |

### Phase 5: Repository declaration and package texts

Goal: this repository's declaration and its form test, `outcome.json` (the texts of `ts-verify` and `ts-code-verify` as the specs' rows, their check methods, a new authored revision), the package facts' count and carriers, a new entry and release text in `plugins/temperspec-tgraph/changes/0.11.0.json`, and the README (R11, R16, R17).
Weight: heavy (long-running)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 5.1 | test | R11 | `plugins/tempergraph/engine/tests/test_repository_forms.py` | AC 6 | New file naming no workflow: the repository declares a `run_first` command and every test file and `::test` it names exists, with a scratch-tree case in which one is gone and is reported; for every package of `workflow_packages()` an installed `.claude/rules/<declared name>/` equals the package's `rules/` | ✓ 2026-12-24 | |
| 5.2 | test | R11 | `plugins/temperspec-tgraph/tests/test_repository_own_declaration.py` | AC 6 | Each test file of the tree has a `names` pattern that reads `FAILED path::test - message` and `ERROR path.py`, and a `run_named` form; `run_first` reads one command of the engine's folder | ✓ 2026-12-24 | |
| 5.3 | test | R17 | `plugins/temperspec-tgraph/tests/test_gate_criteria.py` | AC 10 | The count of package facts is 38, not 35, with the comment naming `ts-code-basetime`, `ts-code-notime` and `ts-code-late` | ✓ 2026-12-25 | |
| 5.4 | test | R17 | `plugins/temperspec-tgraph/tests/test_code_base.py` | AC 10 | `outcome.json` holds the texts of `ts-code-verify` and `ts-verify` as the specs' rows, check methods that name the second run, the run alone at the base and the run-first commands, and a new authored revision for this change; the test carries `AC 10` and `ts-code-verify` | ✓ 2026-12-24 | |
| 5.5 | chore | R11 | `tempergraph.commands.json` | | Give all five `test_file_failures` entries `names` `^(?:FAILED\|ERROR) ([^\s:]+\.py(?:::.+?)?)(?: - \|$)` (JSON-escaped) and `run_named` `{command} {names}`; add `run_first` with `cd plugins/tempergraph/engine && python -m pytest tests/test_repository_forms.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_version_places.py tests/test_release_content.py tests/test_workflow_packages.py::test_package_loads_and_passes_its_generated_tests tests/test_workflow_packages.py::test_package_is_in_the_marketplace` | ✓ 2026-12-24 | |
| 5.6 | code | R17 | `plugins/temperspec-tgraph/outcome.json` | | Set the texts of `ts-verify` and `ts-code-verify` to the specs' rows, reword their check methods for the second run, the run alone at the base and the run-first commands, raise `revision` and add an authored revision entry; no digest or stamp is edited by hand | ✓ 2026-12-24 | |
| 5.7 | chore | R17 | `plugins/temperspec-tgraph/changes/0.11.0.json` | | Add a change entry for the second run by name, the base run by name, the names in evidence, the no-time wording, the counts facts and run-first commands with the `names`, `run_named` and `run_first` declarations, and state them in the release summary and highlights. The note of entry `E0.11.0-2` also says that `{command}` in `run_named` is the entry's command, that a command with a further word that is no existing file or folder (such as `-W error`) is compared whole, and that the named failing tests leave out first those that fail at the base and say which fail there; add `RCM-AC22` to its `proof`; its `line` stays | ✓ 2026-12-25 | |
| 5.8 | docs | R17 | `plugins/temperspec-tgraph/README.md` | | Rewrite the section on a command that fails at the base (and the plan paragraph on the code gate, keeping its words on the base commit, comparing, escalation and retry): second run by name, run alone at the base, whole run where names cannot be used, evidence of names, no-time wording, `names`, `run_named` and `run_first`, and the counts facts. `{command}` stands for the command listed under `test_file_commands`, not the whole verification command; a command with a further word that is no existing file or folder is compared whole, and listing it with the option, ahead of the command without it, keeps the option in named runs. The evidence names leave out first the tests that fail at the base and say which named ones fail there | ✓ 2026-12-25 | |

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/tempergraph/engine && python -m pytest`
- `ruff check plugins/temperspec-tgraph plugins/tempergraph/engine/tests`

The engine's suite is run whole: it runs the new form test and every test that reads `tempergraph.commands.json`.

No `mypy` command is listed: the repository's `mypy` configuration covers the engine's source only, which this plan does not change.

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/temperspec-tgraph/tests/test_failing_test_comparison_run.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 2 | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 3 | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 4 | `plugins/temperspec-tgraph/tests/test_failing_test_base_by_name.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 5 | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 6 | `plugins/temperspec-tgraph/tests/test_run_first.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 7 | `plugins/temperspec-tgraph/tests/test_failing_test_outside_answer.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 8 | `plugins/temperspec-tgraph/tests/test_failing_test_counts.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 9 | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 10 | `plugins/temperspec-tgraph/tests/test_gate_criteria.py` | `cd plugins/temperspec-tgraph && python -m pytest` |

## 4. Docs to update

- `plugins/temperspec-tgraph/README.md`: the section on a command that fails at the gate says that `{command}` stands for the command, that any command with `names` and `run_named` is run by name, and that up to 5 failing tests are named with no word on those the base fails
