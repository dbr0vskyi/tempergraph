# Failing tests compared with the base commit

## Purpose

What the code gate does with a verification command that fails when the repository declares how the names of failing tests are read ([RCM-B16](failing-test-declarations.spec.md), a declared reading): it reads the failing names from the whole output of a run, runs the failing tests a second time by name, and judges a failure that stays a fact no step can change only when those tests also fail at the run's base commit. The outcome gate judges a failing command as the code gate does ([OGT-B16](outcome-gate.spec.md)), so each rule here holds at both gates, save that FTC-B18 says what the outcome check takes from an earlier check. A command whose failing tests the repository declares no way to read, a base run that exits 0 or does not finish, and a command that ran no test are judged as [code.spec.md](code.spec.md) says, and a command whose runner did not start as [runner-not-started.spec.md](runner-not-started.spec.md) says.

The second run is the run of failing tests alone on the gate's tree (FTC-B7). A failing test stays failing unless that run counts it as one that failed once and passed once (FTC-B8). A run at the base commit that judges a test is one of the whole command (FTC-B12) or of that test alone (FTC-B11): the test fails at the base when that run exits non-zero and names it as failing, and does not fail there when the run finishes and it does not. A test that fails only sometimes is not hidden: it is named, counted and shown to a person ([the decision](../adr/a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base.adr.md)).

The person who answers a pause for an environmental result, the person who reads the outcome and the code step that retries on a failure depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `failing-test-declarations.spec.md`: how a repository declares the reading of failing test names, how failing tests are run by name and which commands have no run of named tests (RCM-B16, RCM-B17, RCM-B19, RCM-B22)
- `verification-commands.spec.md`: a command the code gate ran is answered from that run at the outcome gate (VCG-B2)
- `repository-commands.spec.md`: how a repository declares the way a test runner ends when a test failed (RCM-B15)
- `code.spec.md`: the judgements beside the names, a base run that exits 0 or does not finish and a command that ran no test (the package facts `ts-code-passes`, `ts-code-nobase` and `ts-code-empty`), the wording for a run that found no time left (`ts-code-notime`), the judgement where no reading is declared (`ts-code-base`) and the record of an answer (`ts-code-signature`, `ts-code-answered`)
- `runner-not-started.spec.md`: a command whose runner did not start is judged by it and not by the names (RNS-B2)
- `../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: which words a command can be given (CHK-B11)
- `../../../tempergraph/docs/specs/outside-command-results.spec.md`: an outside source's answer is the command's run (OCR-B11)

## Does not own

- What a gate does with a command whose runner did not start: `runner-not-started.spec.md`
- How a repository declares the reading of failing test names: `failing-test-declarations.spec.md`
- What a gate judges for a command whose failing tests the repository declares no way to read, and the evidence that says that only exit codes were compared: `code.spec.md`
- What the outcome gate does with a result that no step can change: `outcome-gate.spec.md`

## Behaviours

### FTC-B1 A failure whose every failing test also fails at the base is environmental

WHEN a verification command with a declared reading ([RCM-B16](failing-test-declarations.spec.md)) fails at the gate with a test that stays failing and every test that stays failing fails at the run's base commit THE code check SHALL return an environmental result for it, whatever the exit codes are, unless the command verified nothing ([ts-code-empty](code.spec.md)).

- GIVEN a command compared whole that fails `a` and `b` at the gate and `a`, `b` and `c` at the base WHEN the code check compares THEN the result is environmental
- GIVEN a test `a` that fails in the gate run and in the second run, and whose run alone at the base exits non-zero and names it WHEN the code check compares THEN the result is environmental
- GIVEN a command compared whole that fails `a` and `d` at the gate and `a` at the base WHEN the code check compares THEN the result is not environmental (FTC-B2)

### FTC-B2 A failing test that the base does not fail fails the check

WHEN a verification command with a declared reading fails at the gate and a test that stays failing does not fail at the run's base commit THE code check SHALL fail the check, so that the code step retries.

- GIVEN a command compared whole that fails `a` and `b` at the gate and `a` at the base WHEN the code check compares THEN the check fails and the code step retries
- GIVEN a test `a` that fails twice at the gate and that the base commit does not hold, so that its run alone there runs no test WHEN the code check compares THEN the check fails
- GIVEN a command compared whole that fails `a` at the gate and ends at the base with a non-zero exit code before any test ran, so that no failing test is read there WHEN the code check compares THEN the check fails

### FTC-B3 The evidence names the failing tests and counts the rest

WHEN the code check fails a verification command with a declared reading at the gate and has read a failing test of it, THE code check SHALL give evidence that names at most 5 of the tests that stay failing, in the order the output first gives them and each cut after 120 characters, leaving out first those found failing at the run's base commit, says which of the named tests fail there, counts the others and holds no other text of the command's output beside the names that FTC-B9 gives.

- GIVEN 7 failing tests of which 2 also fail at the base WHEN the code check fails the command THEN the evidence names the other 5 and says that there are 2 others
- GIVEN 3 failing tests of which the first also fails at the base WHEN the code check fails the command THEN the evidence names the 3 and says that the first fails at the base
- GIVEN 7 failing tests and a base run that exits 0, or no time left for that run, WHEN the code check fails the command THEN the evidence names the first 5, says that there are 2 others and holds no line of an assertion message the output printed

### FTC-B4 A reading that names no failing test at the gate decides nothing

WHEN a verification command with a declared reading fails at the gate with an output that names no failing test, and it neither verified nothing ([ts-code-empty](code.spec.md)) nor is one whose runner did not start ([RNS-B2](runner-not-started.spec.md)), THE code check SHALL fail the check, so that the code step retries, with evidence that says that no failing test was read.

- GIVEN a declared reading and a command that exits 1 at the gate and at the base with an output that has no line the reading matches WHEN the code check compares THEN the check fails and the evidence says that no failing test was read
- GIVEN a declared reading and a command that ends at a collection error at the gate with the exit code it has at the base WHEN the code check compares THEN the evidence says that it verified nothing and not that no failing test was read
- GIVEN no declared reading and the output of the first scenario WHEN the code check compares THEN the result is environmental as [ts-code-base](code.spec.md) says

### FTC-B5 The evidence of an environmental result counts the failing tests

WHEN the code check returns an environmental result for a verification command by its failing tests THE code check SHALL give evidence that names the tests that stay failing as FTC-B3 names tests, says that each of them fails at the run's base commit and, where the whole command ran there, gives how many tests fail at the base and how many of those not at the gate, naming none of these.

- GIVEN a command compared whole with 2 tests failing at the gate and 5 at the base, the 2 among the 5 WHEN the code check returns the environmental result THEN the evidence names the 2, says that 5 fail at the base and 3 of them at the base only, and names none of the 3
- GIVEN two tests that each fail twice at the gate and alone at the base WHEN the code check returns the environmental result THEN the evidence names the 2 and says that each fails at the base
- GIVEN two commands judged environmental by their failing tests WHEN the code check returns its result THEN the evidence names the tests that stay failing of each command

### FTC-B6 A `proceed` answer stands for the failing tests it was given for

WHEN a later gate of the run judges environmental, by its failing tests, a verification command that the code gate judged environmental and the person answered with `proceed`, with the same command and exit code, THE later gate SHALL pass it with evidence that names the code gate's record only when every test that stays failing at the later gate is among those that stayed failing at the code gate, and SHALL otherwise return an environmental result for it.

- GIVEN a code gate that judged a command environmental with failing tests `a` and `b` and a `proceed` answer WHEN a later gate's run of it fails `a` only, which also fails at the base, THEN the later gate passes the command with evidence that names the code gate's record
- GIVEN the same answer WHEN a later gate finds that `a` and `c` stay failing, `c` also failing at the base, THEN the later gate returns an environmental result and the run pauses for it
- GIVEN the same answer WHEN a later gate finds that `a` and `e` stay failing, `e` not failing at the base, THEN the later gate does not return an environmental result (FTC-B2)

### FTC-B7 The failing tests are run a second time by name

WHEN a command with a declared run of named tests ([RCM-B19](failing-test-declarations.spec.md)) fails at the gate after running tests, ending as declared for a failed test ([RCM-B15](repository-commands.spec.md)), with 1 to 10 failing tests read, each a plain word ([CHK-B11](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)) not starting with `-`, THE code check SHALL run those tests and no others a second time, on the machine and the gate's tree.

- GIVEN a command that fails tests `a` and `b` WHEN the code check judges it THEN it runs `a` and `b` by name once, on the machine, and runs no other test of the command a second time
- GIVEN 11 failing tests, or a failing name with a space, a shell character or a leading `-` or `/`, or with a part `..` WHEN the code check judges the command THEN it runs no test by name and compares the whole command (FTC-B12)
- GIVEN a run whose last lines match the entry's `pattern` with a whole number larger than the number of failing tests read (the pattern matches `2 failed` and one name is read) WHEN the code check judges the command THEN it runs no test by name and compares the whole command (FTC-B12), so that a failing test whose line the reading did not match is not passed on the others
- GIVEN an output in which the pattern matches in more than one place (`assert 1 failed` in a failure's message and `3 failed` in the last line) WHEN the code check compares the number with the names read THEN it takes the largest whole number of all the matches, and a number in a message that is no count (`8080 failed`) only leads to the comparison of the whole command
- GIVEN the same run whose match is `1 failed` and 2 names are read (a test that both failed and erred), or whose pattern matches no number WHEN the code check judges the command THEN it runs the tests by name; a pattern with no number cannot be checked this way
- GIVEN a command that ran no test, one whose exit code or last lines do not show a test fail as its entry declares ([RCM-B15](repository-commands.spec.md)), or one with no run of named tests because its entry declares neither `exit_codes` nor `pattern` ([RCM-B20](failing-test-declarations.spec.md)) or because it holds an option after its entry's command ([RCM-B22](failing-test-declarations.spec.md)), WHEN the code check judges it THEN it runs no test by name and compares the whole command (FTC-B12)

### FTC-B8 A test that passes on the second run failed once and passed once

WHEN the second run finishes, having run a test, and it exits 0 or names a given test as failing, THE code check SHALL count each given test that it does not name as failing as one that failed once and passed once.

- GIVEN a second run of `a` and `b` that names `b` and not `a` WHEN the code check reads it THEN `a` failed once and passed once and `b` stays failing
- GIVEN a second run of `a` that exits 0 WHEN the code check reads it THEN `a` failed once and passed once
- GIVEN a second run that runs no test, or exits non-zero and names no given test WHEN the code check reads it THEN no test is counted as passed, and the command is compared whole (FTC-B12)
- GIVEN a second run of 2 tests whose output says that tests were skipped, deselected or expected to fail and counts fewer than 2 passed and failed tests (`1 passed, 1 skipped`), whatever its exit code WHEN the code check reads it THEN no test is counted as passed, and the command is compared whole (FTC-B12); an output with no such word is read as before, so that a runner that skips without saying so cannot be told apart

### FTC-B9 A test that failed once and passed once is named apart

WHEN a verification command has a test that failed once and passed once THE code check SHALL give, on the criterion of the command, a finding that names those tests in the order, number and length of FTC-B3 and says that each failed once and passed once.

- GIVEN tests `a`, which failed once and passed once, and `b`, which stays failing and does not fail at the base WHEN the code check judges the command THEN a finding names `a` as failed once and passed once, the evidence names `b` as failing, and the fix does not ask the step to change code for `a`
- GIVEN 7 tests that failed once and passed once WHEN the code check gives the finding THEN it names 5 of them and says that there are 2 others

### FTC-B10 A command whose failing tests all pass the second run is passed

WHEN a verification command's gate run has failing tests read and every one of them is one that failed once and passed once THE code check SHALL count the command as passed, so that it is not run at the base commit and does not fail the check.

- GIVEN a command that fails `a` at the gate and whose second run of `a` exits 0 WHEN the code check judges it THEN the command's criterion passes with the finding of FTC-B9, no run at the base is made for it and the code step does not retry
- GIVEN a command that fails `a` and `b` and whose second run names `b` WHEN the code check judges it THEN the command does not pass

### FTC-B11 A test that failed twice is run alone at the base commit

WHEN a test has failed in the gate run and in the second run and its command is not compared whole (FTC-B12) THE code check SHALL run that test alone at the run's base commit to find whether it fails there.

- GIVEN tests `a` and `b` that fail twice WHEN the code check compares THEN it runs `a` alone and `b` alone at the base commit and no whole command there
- GIVEN a test that the change adds and that fails twice WHEN the code check runs it alone at the base THEN it does not fail there and the check fails
- GIVEN a test that fails twice and whose run alone at the base exits non-zero and names it WHEN the code check compares THEN the test fails at the base

### FTC-B12 The whole command runs at the base where tests cannot be settled by name

WHEN a verification command with a declared reading finishes at the gate with a non-zero exit and its failing tests are not run by name (FTC-B7), or their second run finishes having run no test, or exits non-zero naming none of them, THE code check SHALL compare it by one run of the whole command at the run's base commit.

- GIVEN a repository that declares no run of named tests WHEN a command fails with 2 failing tests THEN the command runs once at the base commit and no test is run by name
- GIVEN 11 failing tests, or no failing test read, WHEN the code check judges the command THEN it runs the whole command at the base commit
- GIVEN a second run whose runner finds none of the named tests, so that it runs none, WHEN the code check reads it THEN it runs the whole command at the base commit

### FTC-B13 The check keeps the counts of a failed command

WHEN the code check judges a verification command whose gate run failed and from whose output it read failing tests THE code check SHALL keep among the facts of the check, for that command, how many tests failed, how many of them failed once and passed once and how many of them it found failing at the run's base commit, or that it compared none, with no test name.

- GIVEN a command with 3 failing tests of which 1 passes the second run and 1 of the other 2 fails at the base WHEN the check returns THEN its fact says 3 failed, 1 passed on the second run and 1 failed at the base
- GIVEN a command whose failing tests all pass the second run WHEN the check returns THEN its fact says that no test was compared with the base
- GIVEN a command with no declared reading WHEN the check returns THEN no count of tests is kept for it

### FTC-B14 The outcome check names the tests that failed once and passed once

WHEN the outcome check runs in a run in which a gate counted a test as one that failed once and passed once THE outcome check SHALL give evidence that names those tests in the order, number and length of FTC-B3 and says that each failed once and passed once.

- GIVEN a code gate that counted `a` as failed once and passed once and an outcome check whose own runs pass WHEN the outcome check returns THEN its evidence names `a` as failed once and passed once
- GIVEN a run in which every command passed on its first run WHEN the outcome check returns THEN its evidence names no such test

### FTC-B15 The failing tests of an outside answer are settled like those of the machine

WHEN an outside source's answer is used as the run of a verification command with a declared reading ([OCR-B11](../../../tempergraph/docs/specs/outside-command-results.spec.md)) THE code check SHALL read its failing tests and settle them as those of a run on the machine.

- GIVEN an answer that fails with 2 failing names and a repository with a declared run of named tests WHEN the code check judges it THEN it runs the 2 tests by name on the machine
- GIVEN an answer whose failing test fails on the second run on the machine and does not fail alone at the base WHEN the code check judges it THEN the check fails and names the test
- GIVEN an answer that fails with no line the reading matches WHEN the code check judges it THEN it compares the whole command at the run's base commit, as for such a run on the machine (FTC-B12)

### FTC-B17 A second run that gives no result fails the check with no run at the base

WHEN a gate's second run does not start or does not finish THE code check SHALL fail the check, so that the code step retries, and start nothing for the command at the run's base commit.

- GIVEN tests `a` and `b` that fail and a second run that finds no time left WHEN the code check judges the command THEN the check fails, its evidence names `a` and `b` and says that no time was left ([ts-code-notime](code.spec.md)), and nothing runs at the base commit
- GIVEN a second run that the engine ends at its limit WHEN the code check judges the command THEN no test is counted as passed and nothing runs at the base commit

### FTC-B18 The outcome check takes what an earlier check read from a run it is answered with

WHEN the outcome check is answered with a failed run that an earlier check of the run judged by a second run ([VCG-B2](verification-commands.spec.md)) THE outcome check SHALL judge its failing tests by what that check's second run and runs alone at the base read.

- GIVEN a command that the code gate passed because its failing test passed the second run, and a tree unchanged since WHEN the outcome check runs THEN it passes the command and starts no process for it
- GIVEN such a command whose run has no output file left WHEN the outcome check runs THEN it judges it by the names the code gate read
- GIVEN a source file changed since the code gate WHEN the outcome check runs THEN it runs the command and judges its own runs

## Acceptance criteria

- FTC-AC1 (FTC-B1): In a stand-in run of a repository that declares a reading, the code check returns an environmental result for a command whose tests that stay failing also fail at the run's base commit, both when the whole command is compared, with the same and with a different exit code, and when each test is run alone there, and does not for a command with one more test failing at the gate
- FTC-AC2 (FTC-B2): In a stand-in run of such a repository, the code check fails a command that has a test failing at the gate and not at the run's base commit and the code step retries, also when the base run names no failing test or the test is not at the base commit
- FTC-AC3 (FTC-B3): With 7 failing tests at the gate, the evidence of the failure names 5 and says that there are 2 others, for a base run that exits 0, for one for which no time is left and for one that also fails 2 of the 7, where the 5 named are those the base does not fail, and it holds no other line of the command's output
- FTC-AC4 (FTC-B4): In a stand-in run of such a repository, a command that fails at the gate with an output that names no failing test fails the check with evidence that says that no failing test was read, a collection error with the same exit code at the base is reported as verifying nothing, and the same output with no declared reading gives an environmental result
- FTC-AC5 (FTC-B5): The evidence of the environmental result of FTC-AC1 names the tests that stay failing and says that each fails at the run's base commit, and, where the whole command ran there, gives the number of tests failing at the base and counts those not at the gate without naming one
- FTC-AC6 (FTC-B6): In a stand-in run whose code gate recorded a `proceed` answer for a command with a declared reading, a later gate passes the command when the tests that stay failing are inside those the answer was given for and returns an environmental result when one is outside them
- FTC-AC7 (FTC-B7): In a stand-in run of a repository that declares a run of named tests, a command with 1 failing test is followed by one run of that test by name on the machine and no other run of the command at the gate; a command with 11 failing tests, a failing name with a space, one with a leading `-`, a run that ran no test, one that did not end as declared for a failed test and a command whose entry declares neither `exit_codes` nor `pattern` get no run by name
- FTC-AC8 (FTC-B8, FTC-B10): In a stand-in run, a command whose only failing test passes the second run passes its criterion, is not run at the base commit and sends the code step no retry; a command with one test that passes it and one that fails twice does not pass
- FTC-AC9 (FTC-B9): The finding of the first command of FTC-AC8 names the test and says that it failed once and passed once, and in the second command that test is named apart from the failing one and no fix asks to change code for it
- FTC-AC10 (FTC-B11): In a stand-in run, each test that fails twice is run alone at the run's base commit and the whole command is not; a test the base commit does not hold fails the check, and one that fails alone there gives an environmental result
- FTC-AC11 (FTC-B12): In a stand-in run, the whole command runs once at the run's base commit where no run of named tests is declared, where there are 11 failing tests, where the second run runs none of the named tests and where it exits non-zero naming none of them
- FTC-AC12 (FTC-B13): The facts of the check of a stand-in run with 3 failing tests, 1 passing the second run and 1 of the others failing at the base, give the counts 3, 1 and 1 for the command and hold no test name
- FTC-AC13 (FTC-B14): The outcome check of a stand-in run whose code gate counted a test as failed once and passed once, and whose own runs pass, names it so in its evidence
- FTC-AC14 (FTC-B15): In a stand-in run whose outside source answers a command with two failing names, the check runs those two tests by name on the machine and judges each by that run and, if it fails twice, by its run alone at the base commit
- FTC-AC16 (FTC-B15, FTC-B12): In a stand-in run whose outside source answers a command of a repository that declares a reading with a failing answer that names no test, the whole command runs once at the run's base commit and the code check fails the check
- FTC-AC17 (FTC-B17): In a stand-in run whose second run finds no time left, the code check fails the check, its evidence names the failing tests and says that no time was left, and nothing runs at the run's base commit
- FTC-AC18 (FTC-B18): In a stand-in run, the outcome check of a tree unchanged since the code gate starts no process for a command that the code gate settled by its second run or by runs alone at the base, and judges it by what the code gate read, also when the run's output file is gone, and for a changed tree it runs the command and judges its own runs
- FTC-AC19 (FTC-B7, FTC-B12): In a stand-in run of such a repository, a command that holds an option under which a test fails every time gets no run by name and fails the check when the same command exits 0 at the run's base commit
- FTC-AC20 (FTC-B3): With 3 failing tests at the gate of which the run's base commit fails 1, the evidence of the failure names the 3 in the order the output gives them and says that the 1 fails at the base commit
