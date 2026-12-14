# Verification commands at the gates

## Purpose

What the code gate and the outcome gate do with the verification commands of a run beyond starting them: which files of the run do not count when a gate asks whether the tree has changed since a command last ran, when the outcome gate starts no process for a command the code gate ran, how the outcome gate's evidence names each command, which list of commands the outcome gate accepts, and how many processes the run starts for verification commands and for the base runs of proving test files, and for how many seconds. A *verification command* is a command that the plan lists, or in the quick lane the `Verify` line of the triage note; the check preview that the code step's session runs asks for the same commands as the code gate. The stored result of a command, its key and the paths a call leaves out are the engine's ([command run reuse](../../../tempergraph/docs/specs/command-run-reuse.spec.md)). The owner who reads a run's pull request and the maintainers of the workflow depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `code.spec.md`: how the code gate names each verification command in its evidence (the package fact `ts-code-ran`)
- `outcome-gate.spec.md`: what the run does when the outcome check fails for a fact no step can change (OGT-B13)
- `regeneration.spec.md`: the regenerations commit their files before the code gate reads the tree (RGN-B1)
- `review-findings.spec.md`: where the findings document is written and how it is named (RVF-B1)
- `proving-tests-at-the-base.spec.md`: the base run of a proving test file, which the starts and the seconds count (PTB-B1)
- `../../../tempergraph/docs/specs/command-run-reuse.spec.md`: the paths a call leaves out (CRR-B3), the state of a command and the check record that lists it (CRR-B5, CRR-B6)

## Does not own

- Where the verification commands of a run come from and which commands a plan may list: `repository-commands.spec.md`
- How a verification command that fails is compared with the run's base commit and judged environmental or caused by the change: `code.spec.md`
- The line of the pull request description that states the starts and the seconds: `pull-request-description.spec.md`

## Behaviours

### VCG-B1 The run's notes are left out of the question whether the tree changed

WHEN a gate asks for a verification command THE gate SHALL leave the run's notes out of the question whether the tree has changed since the command last ran, the run's notes being the files in the folder that holds the run's triage note that are named by the task id and end `.triage.md`, `.setup.md`, `.handoff.md`, `.report.md` or `.review.md` ([RVF-B1](review-findings.spec.md)), and no other path, whatever a plan, a note, a setting or another file of the workspace says.

- GIVEN a command that ran at the code gate and a change since to the hand-off alone WHEN the outcome gate asks for it THEN the earlier run answers it ([CRR-B3](../../../tempergraph/docs/specs/command-run-reuse.spec.md))
- GIVEN the same command and a change since to a spec, a test, a source file or a generated file WHEN a gate asks for it THEN the command starts
- GIVEN the same command and a change to a file named by the task id that ends `.report.md` in another folder, or to one in the notes' folder that ends `.report.md` and is named by another task id WHEN a gate asks for it THEN the command starts

### VCG-B2 A command the code gate ran is answered from that run at the outcome gate

WHEN the outcome gate asks for a verification command that the code gate, or the preview of the code gate, ran to an end on a tree that differs from the outcome gate's tree in no file but the run's notes THE outcome gate SHALL start no process for it.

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

## Acceptance criteria

- VCG-AC1 (VCG-B1): In a fixture run a verification command asked for a second time after a change to only one of the five notes of the run starts no process, one asked for after a change to a spec, a test, a source file, a generated file, a file named like a note in another folder or one named like a note by another task id starts one process, also when a plan, a note or a setting of the run names that path as one to leave out, and the package's suite fails for a fixed list that holds a path other than the five or that can match a file outside them
- VCG-AC2 (VCG-B2): A fixture run, on the arm that builds the plan at once and in the quick lane, with a declared script that counts its starts shows 0 starts at the outcome gate when only the findings document changed since the code gate, 1 start when a source, test or spec file changed, and 0 starts when the code step's change made a declared regeneration due and the code gate ran the script after the regeneration committed its files
- VCG-AC3 (VCG-B3): The evidence of the outcome check of a fixture run names a command with `reused` when it was answered from an earlier run, with `run` when it started and with `not run` for every command of a list that holds a refused command, and the check's record holds the states `reused` and `run` with the run's notes as the paths left out
- VCG-AC4 (VCG-B4): A fixture run whose plan lists one command fewer after the code gate fails `ts-verify` naming the removed command, one that lists a narrower command names it as added and the original as removed, and one whose list differs from the code gate's first pass and not from its last, or only in order or by a repeated command, does not fail for the list
- VCG-AC5 (VCG-B5): The outcome check's facts of a fixture run with a declared script that counts its starts hold the number of processes started and the seconds they ran, counting a start at the run's base commit and a base run of a proving test file as one start each, and none for a command or base run answered from an earlier run
