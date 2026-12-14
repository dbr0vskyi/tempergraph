# Hand-off: n6b

## Problem

A proving test file counted as failing without the change on any non-zero base run, so a run that ran no test, a missing module or a test that only imports a module the change adds all counted as proof, and a plan's proof-table command could carry arguments such as `-k` that switch the proof off. The code gate also started base runs after its own verification commands had failed, and its evidence did not say what ran or how it ended. The specs now say that only a run that ran tests and showed a test fail counts, how a repository declares how its runner ends, which proof-table commands run, the counted `Base proof:` line and what the two judges are handed and told, and that a failed verification command starts no base run.

## Gaps closed

- G1: `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md` (PTB-B13, PTB-B14, PTB-B19, PTB-B20; the Purpose terms *showed a test fail*, *ran no test*, *fails without the change*, *passes without the change* and *tests ran*; the second scenario of PTB-B4 and the third of PTB-B9 changed; PTB-B7 and PTB-B8 stand as written)
- G2: `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md` (RCM-B15, RCM-AC15)
- G3: `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md` (PTB-B15; PTB-B3 stands as written and PTB-B15 refuses what it selects)
- G4: `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md` (PTB-B16, PTB-B17, PTB-B21) and `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md` (JRD-B16, JRD-B17), where the briefs and the evidence a judge is handed already live
- G5: `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md` (PTB-B18). `code.spec.md` is not edited: its `ts-code-spend` row already leaves the base runs of proving files to the proving-tests spec, and its `ts-code-without` row stays true (a file counted `not verified` fails nothing, PTB-B8)
- G6: `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md` (PTB-B14 and the changed second scenario of PTB-B4), on the owner's answer c

## Uncertainties closed

- U1: Assumed: the declaration is a key beside `test_file_commands`, named `test_file_failures`, an object keyed by the text of a `test_file_commands` entry, each value giving `exit_codes` (integers other than 0), a `pattern` (a regular expression) or both, and both must hold when both are given (RCM-B15). No file declares such a key: the package reads `commands`, `collect_commands`, `test_file_commands`, `test_helpers` and `python_path` (`plugins/temperspec-tgraph/workflow/temperspec/traceability.py`, lines 34-109), and the engine's `no_reuse_exit_codes` and `summary_pattern` are declared by a workflow's allow-list and serve reuse and pause details (`plugins/tempergraph/engine/src/tempergraph/contracts.py` line 594, `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 131-132 and 357). If wrong: the key is named or shaped another way and RCM-B15, the second scenario of PTB-B19 and RCM-AC15 are rewritten; no code exists for it yet
- U2: Owner: c. Every failure whose cause is an import error is `not verified`, never `fails without the change`; an undeclared helper and a module the change adds read the same (PTB-B14, and the changed second scenario of PTB-B4)
- U3: Assumed: (a) with no declared reading an errored test with no failed test is not shown to have run: the undeclared reading counts failed tests only, the shape of `RAN_SOME` (`plugins/temperspec-tgraph/workflow/temperspec/checks.py`, lines 2930 and 2937-2939), so `1 error` alone reads `not verified: nothing shows a test ran` (PTB-B20) and a repository whose runner reports errored tests declares a reading (RCM-B15); a collection error is a run that ran no test (PTB-B13) or that ended at an import error (PTB-B14), never a failed test. (b) A run that exits 0 passes without the change unless it ran no test, with no count of passed tests required, as built (`checks.py` lines 3183-3188; `tests/test_proving_base_unfinished.py` scripts such runs with an empty tail). If wrong: (a) a repository whose only base failure is an errored test reads `not verified` until it declares a reading; (b) a runner that prints no count of passed tests would read `not verified` on a pass too, and PTB-B4 and the tests that script an exit-0 run with an empty tail change
- U4: Assumed: "a verification command failed in the same check" is any failing finding of `ts-code-verify` in that call of the check: a command that exits non-zero, one that did not start or did not finish at the gate, one the allow-list refuses and one judged environmental (`checks.py` lines 3043-3079 and 2988-3026). A command a person already answered `proceed` for (status pass, lines 3019-3022) and a preview's `maybe` findings (lines 3058-3067) do not count, and a later visit whose commands pass makes or reuses its base runs as PTB-B10 says (PTB-B18). If wrong: a command that did not start would still allow base runs, which costs spend only, or a preview would skip base runs; PTB-B18 and its test are narrowed
- U5: Answered: PTB-B9 applies only to a run that passes without the change, and the Purpose now defines that as exit 0 with PTB-B13 not applying (`proving-tests-at-the-base.spec.md`, Purpose and PTB-B9), so a run that ran no test is `not verified` for that reason whatever `python_path` holds; the sentence of PTB-B16 is evidence beside the verdict and replaces no per-file reason. Code read: one pass branch, `checks.py` lines 3181-3191

## Changed documents

- `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md`: edited (Purpose, Depends on, Does not own, PTB-B4 and PTB-B9 scenarios, PTB-B13 to PTB-B21, PTB-AC4, PTB-AC7, PTB-AC10 to PTB-AC15)
- `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md`: edited (Purpose, Does not own, RCM-B15, RCM-AC15)
- `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md`: edited (Purpose, Depends on, JRD-B16, JRD-B17, JRD-AC18, JRD-AC19)

## Decisions

- G6: answered c. Every failure whose cause is an import error is `not verified`
- U2: answered c. The same decision as G6, as it bears on the verdict reader

## Architectural behaviours

- PNT-B1: met. The key, the evidence words and the judge statements name no spec, record, behaviour id or folder of a repository; the specs name only the package's own ids
- EWB-B6: met. Nothing is asked of the engine: the package reads the declaration from `tempergraph.commands.json` itself and reads what a check already gets of a run (`CommandRun.exit_code`, `tail`, `prefix`, `overlay`, `plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 133-166) and the engine's `ctx.resolve`
- EWB-B7: met. The need is this workflow's alone, so the specs and the code stay in the package

## Inferred behaviours

- PTB-B14: the owner's answer c asks for it; the three words (`ImportError`, `ModuleNotFoundError`, `Cannot find module`) are inferred from the gate's own built-in reading of a run that ran no test (`checks.py` lines 2927-2929), the scope to non-zero exits keeps a passing run's verdict as built (`checks.py` lines 3183-3188), and a failed test beside an import error reading `not verified` follows from per-test decisions being out of scope
- PTB-B13: the gate's reading of a run that ran no test applied to a base run whatever the exit code and whatever is declared, read in `checks.py` lines 2927-2939 and 3005-3007; the task asks for the outcome and names that reading
- PTB-B15: a lone `--` before the file's path is allowed, inferred from the second scenario of PTB-B3 (`cd web && npm test -- src/a.test.js`), which must keep running; the runner is the longest command the repository declares that the command starts with (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 227-253)
- PTB-B17: the values `yes`, `no` and `not shown` of whether tests ran, and the exit code `none` for a run that did not start (`CommandRun.exit_code` is `None` there, `commands.py` line 136); the task asks for "whether tests ran" without giving values
- PTB-B21: the counting unit (each file that a row with an empty `Guard` cell proves, once, by its verdict, a reused run counted by the verdict it holds, a file with no command counted as not verified, a file only guard rows prove in no count) is inferred from PTB-B6, PTB-B8 and PTB-B10; the task leaves it to the plan (U6)
- RCM-B15: the conjunction of `exit_codes` and `pattern` when both are given, exit code 0 never showing a test fail, and an unreadable entry declaring nothing are inferred; the task says "exit codes, an output pattern, or both"; the precedent is the dropping of unreadable entries in RCM-B13 and RCM-B14 (`traceability.py` lines 82-109)
- JRD-B16: the review gate's check evidence holds the line of the code check, inferred because that evidence holds nothing of the code check today (`checks.py` lines 3678-3719) and the task asks that the independent review be told

## Open questions

- Does "the independent review is told it is a fact of the check" (acceptance criterion 2) include the reader of the review? Options: a) the judge of the review gate only: it is handed the line in its check evidence and told in its brief (JRD-B16, JRD-B17), and the reader's inputs stay as IRV-B3 to IRV-B5 give them; b) the reader too, through a new input of the review unit, which changes IRV-B3 to IRV-B5 and needs a record that replaces `review-independence-is-held-by-inputs-and-the-session-record.adr.md` whole. Until answered: a

## Left to the plan

- U6 (Detail): PTB-B21 settles the counting unit; left is the case of a file proven by both a guard row and an unguarded row (counted once, as asked by the unguarded row), the order of the names after the counts and the punctuation of the line
- U7 (Detail): the three specs grew; `proving-tests-at-the-base.spec.md` was 16,770 bytes and `repository-commands.spec.md` 22,077 before this step. The plan edits no spec; the preview of the discovery check reports the caps
- The exact form of the per-file evidence line beyond the fields PTB-B17 names. Keep the existing start `` `file` at the base: run `` (also `reused` and `not run`) so `tests/test_verification_commands_run.py` lines 395 and 402 hold. The verdict reasons are fixed phrases (`it ran no test`, `it ended at an import error`, `nothing shows a test ran`, `the plan's command carries an argument that is not the file`) and quote no output
- Existing tests that pin what changes, each to be listed in the report with its reason (acceptance criterion 4 lets a test change only when it pins the evidence line's form or the count of base runs of a trip back; two assertions below change because criterion 1 and the owner's answer change what a non-zero base run means): `tests/test_proving_base_verdicts.py` lines 41-46 (the import scenario of PTB-AC4: the owner's answer c; it now has a `maybe` finding saying `not verified` and no failing one) and `tests/test_proving_base_unfinished.py` lines 65-67 (PTB-AC7: a non-zero run with no `python_path` is `fails without the change` only when it showed a test fail); the `scripted` helper in `tests/test_proving_base_files.py` lines 128-130 builds runs with an empty tail, so a fixture that needs a failed test gives a `tail`; `tests/test_proving_base_reuse.py`, `tests/test_code_base.py`, `tests/test_repository_commands.py` line 325 and `tests/test_verification_commands_run.py` lines 395-402 pin the evidence form or the base-run counts and are read before any edit
- `ts-code-empty` stays as built (acceptance criterion 4): `tests/test_base_failures.py` lines 142-152 pin `_ran_nothing` as false for a tail that holds `1 failed` and an `ERROR ... ImportError` line, while PTB-B14 reads the same tail as `not verified` for a base run. The import-error reading is therefore a reading of its own for base runs, and `RAN_NOTHING` and `RAN_SOME` are left as they are
- The review gate's evidence takes the line from the facts the code check records for later gates (`checks.py` lines 3298-3300 and 3573-3579 are the precedent); the engine keeps 20 facts of 200 characters each (comment at `checks.py` lines 3562-3563), and a failing code check records no list today (line 3299). The line must also reach the review after a trip back in which the code check ran again
- A change of `test_file_failures` between two visits: the reuse key of PTB-B10 holds the command, the base commit, the Python path and the laid files and not the declared reading, so a reused run is read again with the declaration of the later visit and its verdict can change with no new process
- The window a pattern can match is the run's recorded last lines (40 lines, 8,000 characters, scrubbed of credentials and local paths: `plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 25-26 and 318-319); the dialect of `pattern` is Python's regular expressions
- In a preview, base runs are asked for while a verification command's finding is `maybe` (killed at its limit or left to the gate); PTB-B18 counts failing findings only, so the plan checks what a preview does
- Out of the specs and for the plan's documents: the change note in `changes/0.9.0.json`, the description of the commands file in the package's README if it names the keys, and the generated files the regeneration renews; this repository's own declaration is `n6c`
- Briefs (`judges/code.md`, `judges/independent_review.md`) carry the JRD-B17 statement with no spec id of a repository (PNT-B1); `tests/test_package_neutrality.py` holds that

## Reach

- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 2988-3026): `_compared` applies `_ran_nothing` to a gate command's tail and to the base tail; it shares the reading PTB-B13 uses, so a change of `RAN_NOTHING` changes `ts-code-empty` too
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3043-3079, 3275-3279): `_run_commands` makes the `verified` findings, `_Environmental` and `_Answered` included, that PTB-B18 reads before `_base_runs` is called
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3293-3301): `code_check` keeps the facts of its result (`_base_facts`, `verification.list_facts`), where a fact for the line would go
- `plugins/temperspec-tgraph/workflow/temperspec/verification.py` (lines 58-127) and `plugins/temperspec-tgraph/workflow/temperspec/summary.py` (line 169): the facts and the spend record that `_tally` feeds
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 25-26, 133-166, 227-253, 318-319): the run record's fields, the longest-prefix rule and the recorded tail
- `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md` (IRV-B3 to IRV-B5) and `plugins/temperspec-tgraph/docs/adr/review-independence-is-held-by-inputs-and-the-session-record.adr.md`: the reader's inputs; not edited, and the open question above names them

## Reading list

- `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md` (Purpose, PTB-B3, PTB-B4, PTB-B9, PTB-B13 to PTB-B21): the behaviours the plan implements
- `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md` (RCM-B12, RCM-B15): the declaration key and its reading
- `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md` (JRD-B16, JRD-B17): what the two judges are handed and told
- `plugins/temperspec-tgraph/docs/specs/code.spec.md` (lines 15, 41, 48): the rows `ts-code-without`, `ts-code-empty` and `ts-code-spend` that the base proof sits beside; not edited
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 2926-2939, 2988-3026, 3043-3079, 3097-3192, 3275-3301, 3573-3579, 3678-3719): the readings, the verification commands, the base runs, the facts and the review check
- `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` (lines 46-109): where `test_file_commands`, `test_helpers` and `python_path` are read; the reader of `test_file_failures` goes beside them
- `plugins/temperspec-tgraph/workflow/temperspec/verification.py` (lines 58-127): the facts the checks record
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 25-26, 133-166, 227-253, 318-319): the run record, the prefix rule for the argument check and the tail window
- `plugins/temperspec-tgraph/judges/code.md` and `plugins/temperspec-tgraph/judges/independent_review.md`: the briefs that gain the JRD-B17 statement
- `plugins/temperspec-tgraph/tests/test_proving_base_files.py` (lines 58-130): the fixtures `build`, `gate` and `scripted` that the new tests drive a real gate run through
- `plugins/temperspec-tgraph/tests/test_proving_base_verdicts.py` (lines 41-46) and `plugins/temperspec-tgraph/tests/test_proving_base_unfinished.py` (lines 60-75): the assertions that change
- `plugins/temperspec-tgraph/tests/test_base_failures.py` (lines 142-152), `plugins/temperspec-tgraph/tests/test_code_base.py`, `plugins/temperspec-tgraph/tests/test_proving_base_reuse.py`, `plugins/temperspec-tgraph/tests/test_verification_commands_run.py` (lines 395-402) and `plugins/temperspec-tgraph/tests/test_repository_commands.py` (lines 254-261, 325): the pins of the reading, the evidence form and the base-run counts
- `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md` (PNT-B1): the neutrality rule for the key, the evidence and the briefs
