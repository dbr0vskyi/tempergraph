A failed test suite is settled by running only its failing tests again, here and at the base, instead of the whole suite at the base, the step is told the name of every failing test, and tests that need seconds run before the suite that needs hours, so that a failure made by load or by a forgotten generated file costs minutes and not half a day (found by the operator from the store on 2026-12-24; issues: #690, #591 in part)

Ready (2026-12-24), medium, one run, target 30 USD. PACKAGE, `plugins/temperspec-tgraph`, plus this repository's own declaration (`tempergraph.commands.json`): no engine source changes. If a criterion cannot be met without one, the run stops and asks, naming the missing engine capability.

Start note (operator, 2026-12-24; written by an agent, no decision of the owner is quoted). When a verification command of the code gate fails, the check runs the SAME WHOLE command at the run's base commit to decide whether the change caused it. With a suite of 30 minutes to 2.5 hours, that comparison costs as much again or finds no time left, and then a failure whose cause nobody knows is reported as "fix the code or the test until the command exits 0". Spec first (`failing-test-comparison`, `verification-commands`, `repository-commands`), then code. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record.

Known to bear on it, read before the plan: `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B1 to FTC-B6), `verification-commands.spec.md` (VCG-B6 to VCG-B9: what keeps a command from starting), `repository-commands.spec.md` (RCM-B16 and what a repository declares: `commands`, `long_commands`, `test_file_commands`, `test_file_failures`), `code.spec.md`, `verification-list.spec.md` (VFL-B2: the tests of an edited spec's form are in the list), `workflow/temperspec/checks.py` (`_compared`, `_by_names`, `_new_names`, the order in which the code check starts its commands), `traceability.py` (`names_pattern`, `failing_names`), the engine's `outside-command-results.spec.md`, `command-turn-short.spec.md`, `command-run-reuse.spec.md`, `commands-left-to-the-gate.spec.md` (read only).

## Measured (the operator's machine, all stored runs of this workflow, 2026-12-24; counted from the records with no model call)

- Whole test suites at the code and outcome gates: 412 runs, 274 hours. 125 of them failed (87 hours), and 45 whole suites ran at a base commit (27 hours) to settle a failure.
- Of the 125 failed suites, 68 had one to three failing tests and 25 had four to ten.
- In 23 of the 99 failed suites whose failing tests could be read from the kept output, every failing test was a test of the repository's own form (a package's stamp, a copied rule file, the change notes, the form of a spec): together 16 hours for tests that need seconds.
- What the step was told: in 86 of 106 reported failures the base exited 0 or could not be compared, and then the report holds only the last 120 characters of the output, so of seven failing tests it names one.
- One case in full (2026-12-24): seven timing tests failed in a suite of 2 h 36 min on a loaded machine; the base comparison found no time; the step was told one name of seven, spent its session running 190 test files to find the others, and changed nothing; the next check queued the whole suite at the base commit again. All seven are unrelated to the change.

## Acceptance criteria

1. Every name. When a verification command with a declared reading fails, the evidence the step gets names the failing tests, up to a stated number and size and then the count of the others, whatever the base did: exited 0, failed, was not compared. The order and the clip are those of FTC-B3; no other text of the output is added. A command with no declared reading is reported as today.
2. The failing tests again, alone. When a command that the repository declares as able to run named tests fails with at most a stated number of failing tests, the check runs those tests again, and nothing else, at the gate's commit. The declaration says how a command takes test names; without it nothing changes.
3. What the second run decides. A test that passes when it runs again is reported as not settled by the change: named, counted and recorded as a test that failed once and passed once, and the command neither passes silently nor sends the step back to look for a defect: the spec chooses the result (for example passed with a named finding that the outcome gate and a person see) and says why a real defect that shows only sometimes is not hidden by it. A test that fails again fails the check with its name.
4. The base, by name too. Whether a test that failed twice is the change's own fault is decided by running that test alone at the base commit, not the whole suite; a test that does not exist at the base is the change's own. The whole command runs at the base only where names cannot be read or passed on, or there are more of them than the stated number.
5. No time left is said as such. When a comparison could not be made because no time was left, the evidence says that the cause is not known and why, and the fix does not tell the step to change code for it.
6. Seconds before hours. A repository can declare a short command that a gate runs before a declared long command of the same folder; when the short one fails, the long one is not started on that attempt, by the rule and with the evidence words that VCG-B6 to VCG-B10 already give for a criterion that failed without a command. This repository declares one for the engine's folder that holds the form tests (stamps, copied rules, change notes, spec form, generated check fixtures) and runs in under two minutes on an unloaded machine; a test fails when a named file is gone.
7. An outside source stays first. Where a source outside the machine answers a command, its failing names are read and settled in the same way; the second run of the named tests is made on the machine.
8. The records can be counted. The fact the check keeps says for a failed command how many tests failed, how many passed on the second run and how many at the base, so that tests that fail by chance can be counted over runs by a reader with no model call; names go only where evidence text goes today.
9. Tests in the package's suite, each failing at the base, with stand-in commands: seven failures of which the evidence names the stated number and counts the rest, for a base that exits 0 and for one with no time left; a failure that passes when run alone; a failure that stays; one that fails at the base too; a test that is not at the base; more failures than the stated number (whole command at the base, as today); a repository with no declaration (unchanged); the short command failing (the long one not started, the evidence says so) and passing; an outside answer with two failing names. No test starts a live model session, waits on real time or pins a fixed change note id.
10. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with the spec's own prefix and defined once; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base, and none asks for a repeated or whole-suite measurement beyond the repository's declared commands.

Version and notes: one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id at the run's base, for a user: when a test suite fails, the run now checks the failing tests again by themselves, names all of them, and no longer repeats the whole suite at the base commit. Generated files are renewed by the declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Proposed design (not binding)

- One declared form per test file command, for example `"run_named": "{command} {names}"`, beside the declared reading of failing names.
- The stated number at about ten; the second run with one worker.

## Out of scope

Repeating a test many times to measure how often it fails; quarantining or skipping a test; the engine's turns, reuse and outside sources; the outcome judge.

Likely files: `workflow/temperspec/checks.py`, `workflow/temperspec/traceability.py`, the three specs, `tempergraph.commands.json`, tests, one change note, the stamp.

Must not run beside: a run that edits the package's `checks.py` (`wa1`, `rs1`, `sp1`).
