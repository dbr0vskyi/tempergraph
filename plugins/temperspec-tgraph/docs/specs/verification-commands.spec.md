# Verification commands at the gates

## Purpose

What the code gate and the outcome gate do with the verification commands of a run beyond starting them: which files of the run do not count when a gate asks whether the tree has changed since a command last ran, when the outcome gate starts no process for a command the code gate ran, how the outcome gate's evidence names each command, which list of commands the outcome gate accepts, when a gate starts none because a criterion that needs none has failed and what it then says and records, which command a gate runs before a long one and what a failure of it holds back, and how many processes the run starts for verification commands and for the base runs of proving test files, and for how many seconds. A *verification command* is a command that the plan lists, or in the quick lane the `Verify` line of the triage note; the check preview that the code step's session runs asks for the same commands as the code gate. A *run-first command* is one the repository declares to run before the long commands of its folder ([RCM-B21](repository-commands.spec.md)). A criterion *needs no verification command* when VCG-B6 or VCG-B7 lists it for its gate. The stored result of a command, its key and the paths a call leaves out are the engine's ([command run reuse](../../../tempergraph/docs/specs/command-run-reuse.spec.md)). The owner who reads a run's pull request and the maintainers of the workflow depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `code.spec.md`: the criteria of the code gate that VCG-B6 lists, and how the code gate names each verification command in its evidence (the package fact `ts-code-ran`)
- `outcome-gate.spec.md`: what the run does when the outcome check fails for a fact no step can change (OGT-B13)
- `regeneration.spec.md`: the regenerations commit their files before the code gate reads the tree (RGN-B1)
- `review-findings.spec.md`: where the findings document is written and how it is named (RVF-B1)
- `proving-tests-at-the-base.spec.md`: the base run of a proving test file, which the starts and the seconds count (PTB-B1), and the `Base proof:` line (PTB-B21)
- `../../../tempergraph/docs/specs/command-run-reuse.spec.md`: the key of a call and the commits it holds (CRR-B1), the paths a call leaves out (CRR-B3), the state of a command and the check record that lists it (CRR-B5, CRR-B6)
- `../../../tempergraph/docs/specs/commands-left-to-the-gate.spec.md`: a command the check preview does not start is marked as left to the gate (LTG-B1)
- `repository-commands.spec.md`: how a repository declares a run-first command (RCM-B21)
- `../../../tempergraph/docs/specs/command-turns.spec.md`: which commands a repository declares long (TRN-B27)
- `failing-test-comparison.spec.md`: a command whose failing tests all pass the second run counts as passed (FTC-B10)

## Does not own

- Where the verification commands of a run come from and which commands a plan may list: `repository-commands.spec.md`
- How a verification command that fails is compared with the run's base commit and judged environmental or caused by the change: `code.spec.md`
- The line of the pull request description that states the starts and the seconds: `pull-request-description.spec.md`

## Behaviours

### VCG-B1 The run's notes are left out of the question whether the tree changed

WHEN a gate asks for a verification command THE gate SHALL leave the run's notes out of the question whether the tree has changed since the command last ran, the run's notes being the files in the folder that holds the run's triage note that are named by the task id and end `.triage.md`, `.setup.md`, `.handoff.md`, `.report.md` or `.review.md` ([RVF-B1](review-findings.spec.md)), and no other path, whatever a plan, a note, a setting or another file of the workspace says.

- GIVEN a command tied to no commit that ran at the code gate and a change since to the hand-off alone WHEN the outcome gate asks for it THEN the earlier run answers it ([CRR-B3](../../../tempergraph/docs/specs/command-run-reuse.spec.md))
- GIVEN the same command and a change since to a spec, a test, a source file or a generated file WHEN a gate asks for it THEN the command starts
- GIVEN the same command and a change to a file named by the task id that ends `.report.md` in another folder, or to one in the notes' folder that ends `.report.md` and is named by another task id WHEN a gate asks for it THEN the command starts

### VCG-B2 A command the code gate ran is answered from that run at the outcome gate

WHEN the outcome gate asks for a verification command tied to no commit (CRR-B1) that the code gate, or the preview of the code gate, ran to an end on a tree that differs from the outcome gate's tree in no file but the run's notes THE outcome gate SHALL start no process for it.

- GIVEN a command the code gate ran and a run whose only change since is the findings document WHEN the outcome check runs THEN no process starts for the command
- GIVEN the same command and a run that changed a source file, a test file or a spec since the code gate WHEN the outcome check runs THEN one process starts for the command
- GIVEN a repository whose declaration makes a regeneration due for the run's change and a command that the code gate ran after the regeneration committed its files ([RGN-B1](regeneration.spec.md)) WHEN the outcome check runs THEN no process starts for the command

### VCG-B3 The outcome gate's evidence names each command as reused, run or not run

WHEN the outcome check asks for the verification commands THE outcome check SHALL name each command in its evidence with the word `reused` for one answered from an earlier run, `run` for one it started and `not run` for one it did not start, as the code gate's evidence does ([code.spec.md](code.spec.md)).

- GIVEN a command answered from the code gate's run WHEN the outcome check runs THEN its evidence names the command with `reused` and the check's record holds the state `reused` for it, with the run's notes as the paths left out ([CRR-B5](../../../tempergraph/docs/specs/command-run-reuse.spec.md), [CRR-B6](../../../tempergraph/docs/specs/command-run-reuse.spec.md))
- GIVEN a command started because a source file changed since the code gate WHEN the outcome check runs THEN its evidence names the command with `run`
- GIVEN a list that holds a command the gate refuses WHEN the outcome check runs THEN its evidence names every command of the list with `not run`

### VCG-B4 A list of commands that is not the code gate's last passing list fails the check

WHEN the list of verification commands the outcome check is given differs, as a set of whole command texts, from the list the code gate passed the last time the run passed it THE outcome check SHALL fail `ts-verify`, naming each command that is in one list and not in the other and saying whether it was added or removed ([OGT-B13](outcome-gate.spec.md) says what the run does).

- GIVEN a code gate that passed the commands `a` and `b` and a plan edited after it to list `a` alone WHEN the outcome check runs THEN `ts-verify` fails and names `b` as removed
- GIVEN a code gate that passed `pytest tests` and a plan edited after it to list `pytest tests/test_one.py` WHEN the outcome check runs THEN `ts-verify` fails, names `pytest tests/test_one.py` as added and `pytest tests` as removed
- GIVEN a code gate that passed `a` and `b`, and after a trip back passed `a` alone, and a plan that lists `a` twice WHEN the outcome check runs THEN `ts-verify` does not fail for the list

### VCG-B5 The starts and the seconds of the run's verification commands are recorded

WHEN the outcome check runs THE outcome check SHALL record, as its facts `verification-starts` and `verification-seconds`, the number of processes the run has started for verification commands and for the base runs of proving test files ([PTB-B1](proving-tests-at-the-base.spec.md)) and the seconds those processes ran, a command or base run answered from an earlier run counting none.

- GIVEN a command that the session's preview started and ran for 120 seconds and that the code gate and the outcome gate answered from that run WHEN the outcome check runs THEN `verification-starts` is 1 and `verification-seconds` is 120
- GIVEN the same command and a source file changed after the code gate, so that the outcome gate started it a second time for 100 seconds WHEN the outcome check runs THEN `verification-starts` is 2 and `verification-seconds` is 220
- GIVEN a command that failed at the code gate after 100 seconds and was started at the run's base commit for 50 seconds, and a base run of a proving test file that started and ran for 30 seconds WHEN the outcome check runs THEN the three starts and the 180 seconds are counted

### VCG-B6 A failing criterion that needs no command keeps the code gate from starting one

WHEN the code gate's check, or the preview of it, finds any of the criteria that need no verification command (`ts-code-rows`, `ts-code-changed`, `ts-code-named`, `ts-code-order`, `ts-code-lane`, `ts-code-ruleread`, `ts-code-commit` and `ts-code-leads`) failing THE code gate SHALL start no verification command of the plan and no base run of a proving test file ([PTB-B1](proving-tests-at-the-base.spec.md)) in that check.

- GIVEN a code report that names no test for an acceptance criterion, so that `ts-code-named` fails, and a plan with one verification command WHEN the code gate's check runs THEN no process starts for that command, no base run starts and the check fails with the finding of `ts-code-named`
- GIVEN the session's preview of the check and a task row marked completed whose file the run did not change, so that `ts-code-changed` fails WHEN the preview runs THEN it starts no verification command
- GIVEN a lead of `ts-code-leads`, which fails nothing, and every other listed criterion passing WHEN the code gate's check runs THEN the verification commands start as for any plan

### VCG-B7 A failing criterion that needs no command keeps the outcome gate from starting one

WHEN the outcome check finds any of the criteria that need no verification command (`ts-committed`, `ts-spec-form`, `ts-spec-cap`, `ts-spec-links`, `ts-spec-fresh` and `ts-traced`) failing THE outcome gate SHALL start no verification command of the plan, whether or not the tree differs from the code gate's in a file other than the run's notes.

- GIVEN a source file changed since the code gate, so that VCG-B2 does not answer the command from the code gate's run, and a failing `ts-traced` WHEN the outcome check runs THEN no process starts for the command and the check fails with the finding of `ts-traced`
- GIVEN a spec that the base branch has changed since the run started, so that `ts-spec-fresh` fails WHEN the outcome check runs THEN no process starts for the command and the run pauses as [OGT-B13](outcome-gate.spec.md) says
- GIVEN every one of those criteria passing and a source file changed since the code gate WHEN the outcome check runs THEN one process starts for the command, whatever `ts-collateral` says

### VCG-B8 The evidence says that no command was started and why

WHEN a gate's check starts no verification command because of VCG-B6 or VCG-B7 THE check SHALL name each verification command of the plan `not run` in its evidence, with one line that says the commands were not started because a criterion that needs no verification command failed and names each such criterion.

- GIVEN a code gate whose check fails `ts-code-named` and `ts-code-commit`, and a plan of two commands WHEN the check runs THEN its evidence names each command `not run`, as [code.spec.md](code.spec.md) words it, and holds one line that names `ts-code-named` and `ts-code-commit`
- GIVEN an outcome check that fails `ts-traced` WHEN it runs THEN its evidence names each command `not run`, as VCG-B3 words it, and holds one line that names `ts-traced`
- GIVEN a preview in which every criterion that needs no verification command passes and the engine leaves a command to the gate ([LTG-B1](../../../tempergraph/docs/specs/commands-left-to-the-gate.spec.md)) WHEN the preview runs THEN its evidence names the command `not run` and holds no such line

### VCG-B9 The verification criterion neither passes nor fails on an attempt that started no command

WHEN a gate's check starts no verification command because of VCG-B6 or VCG-B7 THE check SHALL give the verification criterion (`ts-code-verify` at the code gate, `ts-verify` at the outcome gate) a finding that is neither a pass nor a failure and says that the commands were not run on this attempt.

- GIVEN a code gate whose check fails `ts-code-named` WHEN the check runs THEN its result holds for `ts-code-verify` a finding that is neither a pass nor a failure and says that the commands were not run on this attempt
- GIVEN the next attempt, with every criterion that needs no verification command passing, and a command that the change makes fail WHEN the check runs THEN the command starts once and `ts-code-verify` fails on it
- GIVEN that next attempt and a command that exits 0 WHEN the check runs THEN `ts-code-verify` passes

### VCG-B10 A criterion decided after the commands is never passed on an attempt that started none

WHEN the code gate's check, or the preview of it, starts no verification command because of VCG-B6, or no long command of a folder because of VCG-B14, THE code gate SHALL list `ts-code-proof`, `ts-code-without` and `ts-code-covered`, the criteria it decides after the verification commands, as not decided on this attempt and give none of them a pass, save that [PTB-B18](proving-tests-at-the-base.spec.md) may grade `ts-code-without` not applicable.

- GIVEN a code gate whose check fails `ts-code-lane` WHEN the check runs THEN its result holds for each of the three criteria a finding that is no pass and says it was not decided on this attempt
- GIVEN a run-first command that fails and keeps a long command of its folder from starting WHEN the code check returns THEN `ts-code-proof` and `ts-code-covered` are listed as not decided and `ts-code-without` gets no pass
- GIVEN every criterion that needs no verification command passing and every run-first command passing WHEN the check runs THEN each of the three criteria is decided as for any plan

### VCG-B11 The code gate records nothing of a verification outcome on an attempt that started no command

WHEN the code gate's check starts no verification command because of VCG-B6, or no long command of a folder because of VCG-B14, THE code gate SHALL record no list of passed verification commands (VCG-B4) and no `Base proof:` line ([PTB-B21](proving-tests-at-the-base.spec.md)).

- GIVEN a code gate whose check fails `ts-code-named`, or whose run-first command fails and holds back a long command WHEN the check runs THEN its facts hold no list of passed commands and its evidence holds no `Base proof:` line
- GIVEN the next attempt, which passes every criterion and whose commands pass WHEN the check runs THEN its facts hold the list of the plan's commands that VCG-B4 compares

### VCG-B12 A statement that a command need not run does not keep it from starting

WHEN a step's report, the plan, a note or a setting states that a verification command need not run THE gate's check SHALL start the command, or answer it from a stored run of the same tree, unless a criterion that needs no verification command failed on the tree the check judges (VCG-B6, VCG-B7), the plan's list holds a command the gate refuses (VCG-B3) or a run-first command of its folder failed (VCG-B14).

- GIVEN a code report and a plan that both say a command need not run, and every criterion that needs no verification command passing WHEN the code gate's check runs THEN the command starts once
- GIVEN the same report and plan and a failing `ts-code-named` WHEN the check runs THEN no command starts and the check fails with the finding of `ts-code-named`
- GIVEN a report that says a command need not run and a plan whose list holds a command the repository does not allow WHEN a gate's check runs THEN its verification criterion (`ts-code-verify` or `ts-verify`) fails and each listed command is named `not run`, as VCG-B3 says

### VCG-B13 A run-first command runs before a long command of its folder

WHEN a gate's check runs the verification commands of a run and one of them is one the repository declares long ([TRN-B27](../../../tempergraph/docs/specs/command-turns.spec.md)) THE gate SHALL run each run-first command ([RCM-B21](repository-commands.spec.md)) of that command's folder before it, whether or not the plan lists the run-first command.

- GIVEN a plan that lists one long command of the folder `a` and a run-first command of `a` that the plan does not list WHEN the code check runs THEN the run-first command runs and then the long command
- GIVEN a plan that lists no long command of `a` WHEN the code check runs THEN no run-first command of `a` runs beyond those the plan lists
- GIVEN a plan that lists the run-first command and the long command WHEN the code check runs THEN the run-first command runs once, before the long one

### VCG-B14 A failed run-first command keeps the long commands of its folder from starting

WHEN a gate's check fails a run-first command, or judges it a fact no step can change, THE gate SHALL start on that attempt no other command of that folder that the repository declares long, save a run-first command, and no base run of a proving test file.

- GIVEN a run-first command that fails and a long command of the same folder WHEN the code check runs THEN no process starts for the long command and no base run of a proving test file starts
- GIVEN a run-first command of `a` that fails and a long command of the folder `b` WHEN the check runs THEN the long command of `b` starts
- GIVEN a run-first command whose only failing test passes the second run ([FTC-B10](failing-test-comparison.spec.md)) WHEN the check runs THEN the long command of its folder starts

### VCG-B15 The evidence says that a long command was held back and why

WHEN a gate's check starts no long command of a folder because of VCG-B14 THE check SHALL name each such command `not run` in its evidence, with one line that says these commands were not started because a run-first command of their folder failed and names that command.

- GIVEN a run-first command that fails and two long commands of its folder WHEN the check returns THEN the evidence names both `not run` and one line names the run-first command
- GIVEN every run-first command passing WHEN the check returns THEN the evidence holds no such line

### VCG-B16 A run-first command is judged and counted as a verification command

WHEN a gate's check runs a run-first command that the plan does not list THE gate SHALL treat it as a verification command of the plan in running it, judging it, naming it in the evidence and counting its starts and seconds, but not in the list of passed commands that VCG-B4 compares.

- GIVEN a run-first command that the plan does not list and that fails at the code gate and exits 0 at the run's base commit WHEN the check runs THEN `ts-code-verify` fails and names the command
- GIVEN a run-first command the code gate ran and a change since to none but the run's notes WHEN the outcome gate asks for it THEN no process starts for it
- GIVEN a run-first command that the plan does not list and that passes WHEN the outcome check runs after the code gate passed THEN `ts-verify` does not fail for the list

## Acceptance criteria

- VCG-AC1 (VCG-B1): In a fixture run a verification command that is tied to no commit, asked for a second time after a change to only one of the five notes of the run starts no process, one asked for after a change to a spec, a test, a source file, a generated file, a file named like a note in another folder or one named like a note by another task id starts one process, also when a plan, a note or a setting of the run names that path as one to leave out, and the package's suite fails for a fixed list that holds a path other than the five or that can match a file outside them
- VCG-AC2 (VCG-B2): A fixture run, on the arm that builds the plan at once and in the quick lane, with a declared script that is tied to no commit and counts its starts shows 0 starts at the outcome gate when only the findings document changed since the code gate, 1 start when a source, test or spec file changed, and 0 starts when the code step's change made a declared regeneration due and the code gate ran the script after the regeneration committed its files
- VCG-AC3 (VCG-B3): The evidence of the outcome check of a fixture run names a command with `reused` when it was answered from an earlier run, with `run` when it started and with `not run` for every command of a list that holds a refused command, and the check's record holds the states `reused` and `run` with the run's notes as the paths left out
- VCG-AC4 (VCG-B4): A fixture run whose plan lists one command fewer after the code gate fails `ts-verify` naming the removed command, one that lists a narrower command names it as added and the original as removed, and one whose list differs from the code gate's first pass and not from its last, or only in order or by a repeated command, does not fail for the list
- VCG-AC5 (VCG-B5): The outcome check's facts of a fixture run with a declared script that counts its starts hold the number of processes started and the seconds they ran, counting a start at the run's base commit and a base run of a proving test file as one start each, and none for a command or base run answered from an earlier run
- VCG-AC6 (VCG-B6): In a fixture run of the code gate whose plan lists a declared script that counts its starts, a failing `ts-code-named`, a failing `ts-code-ruleread`, a failing `ts-code-order` and a failing `ts-code-commit`, each in a fixture of its own, and two of them failing together leave the script with 0 starts and start no base run of a proving test file, and the check fails with the finding of each failing criterion
- VCG-AC7 (VCG-B6): The check preview of a fixture code step whose `ts-code-changed` fails starts the script 0 times, and with every listed criterion passing and the script left to the gate by the engine it names the script `not run` with the finding that the engine left it to the gate
- VCG-AC8 (VCG-B6, VCG-B7): With every criterion that needs no verification command passing, and with a lead of `ts-code-leads` or a warning of `ts-collateral` alone, a fixture run of either gate starts the script once for each command it starts and none for a command answered from a stored run of the same tree, and fails the verification criterion for a script that the change makes fail and not for one that exits 0
- VCG-AC9 (VCG-B7): A fixture run whose tree changed since the code gate and whose `ts-committed`, `ts-spec-form`, `ts-spec-cap`, `ts-spec-links`, `ts-spec-fresh` or `ts-traced` fails, each in a fixture of its own, leaves the script with 0 starts at the outcome gate
- VCG-AC10 (VCG-B8): In the fixtures of VCG-AC6 and VCG-AC9 the evidence names each command of the plan `not run` and holds one line that says the commands were not started because a criterion that needs no verification command failed and names each failing criterion, and the evidence of the preview of VCG-AC7 whose script the engine leaves to the gate holds no such line
- VCG-AC11 (VCG-B9, VCG-B10): In the fixtures of VCG-AC6 and VCG-AC9 the result holds for `ts-code-verify` and `ts-verify` a finding that is neither a pass nor a failure and says that the commands were not run on this attempt, and for `ts-code-proof`, `ts-code-without` and `ts-code-covered` a finding that is no pass
- VCG-AC12 (VCG-B9): In a fixture whose first attempt fails `ts-code-named` and whose second attempt passes every criterion that needs no verification command, the script starts once on the second attempt and `ts-code-verify` fails when the change makes the script fail and passes when the script exits 0
- VCG-AC13 (VCG-B11): The facts of the fixture code check of VCG-AC6 hold no list of passed commands and its evidence holds no `Base proof:` line, and the facts of a later attempt that starts and passes the commands hold the list
- VCG-AC14 (VCG-B12): A fixture whose code report and plan say that a command need not run and whose criteria pass starts the script once, the same fixture with a failing `ts-code-named` starts it 0 times, and a plan that lists no verification command, or lists one the repository does not allow, fails `ts-code-verify`
- VCG-AC15 (VCG-B13): In a fixture run of a repository that declares a run-first command and a long command of one folder, the code check of a plan that lists the long command alone starts the run-first command and then the long one, also when the plan lists both, once each, and a plan that lists no long command of the folder starts no run-first command it does not list
- VCG-AC16 (VCG-B14, VCG-B10, VCG-B11): In such a fixture whose run-first command fails, the long command and the base runs of proving test files get 0 starts, a long command of another folder starts, the three criteria of VCG-B10 get no pass and the facts hold no list of passed commands; with a run-first command that passes, or whose only failing test passes the second run, the long command starts
- VCG-AC17 (VCG-B15, VCG-B12): The evidence of the check of VCG-AC16 names the long command `not run` and holds one line that says it was not started because a run-first command of its folder failed and names it, also when the plan and the report say the command need not run, and the evidence of a run whose run-first command passes holds no such line
- VCG-AC18 (VCG-B16): In such a fixture, a failing run-first command that the plan does not list fails `ts-code-verify`, the outcome check of an unchanged tree starts no process for a passing one, and the outcome check after a passing code gate does not fail `ts-verify` for the list
