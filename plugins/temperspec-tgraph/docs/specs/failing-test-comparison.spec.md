# Failing tests compared with the base commit

## Purpose

What the code gate does with a verification command that fails when the repository declares how the names of failing tests are read ([RCM-B16](repository-commands.spec.md), a declared reading): it reads the names of the tests that fail at the gate and at the run's base commit from the whole output of each run, and judges the failure a fact no step can change only when every test failing at the gate also fails at the base. The outcome gate judges a failing command as the code gate does ([OGT-B16](outcome-gate.spec.md)), so each rule here holds at both gates. A command whose failing tests the repository declares no way to read, a base run that exits 0 or does not finish, and a command that ran no test are judged as [code.spec.md](code.spec.md) says, and a command whose runner did not start as [runner-not-started.spec.md](runner-not-started.spec.md) says. The person who answers a pause for an environmental result and the code step that retries on a failure depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `repository-commands.spec.md`: how a repository declares the reading of failing test names (RCM-B16, RCM-B17)
- `code.spec.md`: the judgements beside the names, a base run that exits 0 or does not finish and a command that ran no test (the package facts `ts-code-passes`, `ts-code-nobase` and `ts-code-empty`), the judgement where no reading is declared (`ts-code-base`) and the record of an answer (`ts-code-signature`, `ts-code-answered`)
- `runner-not-started.spec.md`: a command whose runner did not start is judged by it and not by the names (RNS-B2)

## Does not own

- What a gate does with a command whose runner did not start: `runner-not-started.spec.md`
- How a repository declares the reading of failing test names: `repository-commands.spec.md`
- What a gate judges for a command whose failing tests the repository declares no way to read, and the evidence that says that only exit codes were compared: `code.spec.md`
- What the outcome gate does with a result that no step can change: `outcome-gate.spec.md`

## Behaviours

### FTC-B1 A failure whose every failing test also fails at the base is environmental

WHEN a verification command with a declared reading ([RCM-B16](repository-commands.spec.md)) fails at the gate with at least one failing test read from its output and exits non-zero at the run's base commit, with every test failing at the gate also failing at the base, THE code check SHALL return an environmental result for it, whatever the two exit codes are, unless the command verified nothing ([ts-code-empty](code.spec.md)).

- GIVEN a declared reading and a command that fails tests `a` and `b` at the gate and `a`, `b` and `c` at the base, with exit code 1 at both WHEN the code check compares THEN the result is environmental
- GIVEN a declared reading and a command that fails `a` at the gate with exit code 1 and `a` at the base with exit code 2 WHEN the code check compares THEN the result is environmental
- GIVEN a declared reading and a command that fails `a` and `d` at the gate and `a` at the base WHEN the code check compares THEN the result is not environmental (FTC-B2)

### FTC-B2 A failing test that the base does not fail fails the check

WHEN a verification command with a declared reading fails at the gate, exits non-zero at the run's base commit and has a test failing at the gate that does not fail at the base THE code check SHALL fail the check, so that the code step retries, unless the command verified nothing ([ts-code-empty](code.spec.md)).

- GIVEN a declared reading and a command that fails `a` and `b` at the gate and `a` at the base WHEN the code check compares THEN the check fails and the code step retries
- GIVEN a declared reading and a command that fails `a` at the gate and ends at the base with a different non-zero exit code before any test ran, so that no failing test is read there WHEN the code check compares THEN the check fails

### FTC-B3 The evidence names the tests that fail only at the gate

WHEN the code check fails a verification command because tests fail at the gate that do not fail at the run's base commit THE code check SHALL give evidence that names those tests, at most 5 of them and then how many others there are, and holds no other text of the command's output.

- GIVEN 5 tests failing only at the gate WHEN the code check fails the command THEN the evidence names the 5 tests and gives no count of others
- GIVEN 7 tests failing only at the gate WHEN the code check fails the command THEN the evidence names 5 of them and says that 2 others fail only at the gate
- GIVEN a failing test whose output prints an assertion message WHEN the code check fails the command THEN the evidence holds no line of that message

### FTC-B4 A reading that names no failing test at the gate decides nothing

WHEN a verification command with a declared reading fails at the gate with an output that names no failing test, and it neither verified nothing ([ts-code-empty](code.spec.md)) nor is one whose runner did not start ([RNS-B2](runner-not-started.spec.md)), THE code check SHALL fail the check, so that the code step retries, with evidence that says that no failing test was read.

- GIVEN a declared reading and a command that exits 1 at the gate and at the base with an output that has no line the reading matches WHEN the code check compares THEN the check fails and the evidence says that no failing test was read
- GIVEN a declared reading and a command that ends at a collection error at the gate with the exit code it has at the base WHEN the code check compares THEN the evidence says that it verified nothing and not that no failing test was read
- GIVEN no declared reading and the output of the first scenario WHEN the code check compares THEN the result is environmental as [ts-code-base](code.spec.md) says

### FTC-B5 The evidence of an environmental result counts the failing tests

WHEN the code check returns an environmental result for a verification command by its failing tests THE code check SHALL give evidence that states, for the command, how many tests fail at the gate and how many at the run's base commit, that every test failing at the gate also fails at the base, and how many tests fail at the base and not at the gate, naming none of them.

- GIVEN a declared reading and a command that fails 2 tests at the gate and 5 at the base, the 2 among the 5 WHEN the code check returns the environmental result THEN the evidence says that 2 tests fail at the gate and 5 at the base, that every one of the 2 fails at the base, and that 3 fail at the base only, and it names none of the 3
- GIVEN two commands judged environmental by their failing tests WHEN the code check returns its result THEN the evidence gives the counts of each command

### FTC-B6 A `proceed` answer stands for the failing tests it was given for

WHEN a later gate of the run judges environmental, by its failing tests, a verification command that the code gate judged environmental and the person answered with `proceed`, with the same command and exit code, THE later gate SHALL pass it with evidence that names the code gate's record only when every test failing at the later gate is among the tests failing at the code gate, and SHALL otherwise return an environmental result for it.

- GIVEN a code gate that judged a command environmental with failing tests `a` and `b` and a `proceed` answer WHEN a later gate's run of it fails `a` only, which also fails at the base, THEN the later gate passes the command with evidence that names the code gate's record
- GIVEN the same answer WHEN a later gate's run fails `a` and `c`, `c` also failing at the base, THEN the later gate returns an environmental result and the run pauses for it
- GIVEN the same answer WHEN a later gate's run fails `a` and `e`, `e` not failing at the base, THEN the later gate does not return an environmental result (FTC-B2)

## Acceptance criteria

- FTC-AC1 (FTC-B1): In a stand-in run of a repository that declares a reading, the code check returns an environmental result for a command whose failing tests at the gate are the same as, or a subset of, those at the run's base commit, with the same exit code at both and with a different one, and does not for a command with one more failing test at the gate
- FTC-AC2 (FTC-B2): In a stand-in run of such a repository, the code check fails a command that has a test failing at the gate and not at the run's base commit, the code step retries, and the check fails also when the base run names no failing test
- FTC-AC3 (FTC-B3): The evidence of that failure names the tests failing only at the gate, all 5 of 5 with no count and 5 of 7 with the count 2, and holds no line of the command's output
- FTC-AC4 (FTC-B4): In a stand-in run of such a repository, a command that fails at the gate with an output that names no failing test fails the check with evidence that says that no failing test was read, a collection error with the same exit code at the base is reported as verifying nothing, and the same output with no declared reading gives an environmental result
- FTC-AC5 (FTC-B5): The evidence of the environmental result of FTC-AC1 gives the number of tests failing at the gate and at the run's base commit, says that every test failing at the gate also fails at the base and counts the tests failing only at the base without naming one
- FTC-AC6 (FTC-B6): In a stand-in run whose code gate recorded a `proceed` answer for a command with a declared reading, a later gate passes the command when its failing tests are inside the tests the answer was given for and returns an environmental result when one is outside them
