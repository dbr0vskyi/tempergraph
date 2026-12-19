# Verification command whose runner did not start

## Purpose

What the code gate does with a verification command that fails because its runner did not start: the machine holds no program for the command, or the command's interpreter names a module it cannot find. The code step cannot repair either, so the gate pauses the run for a person at once, with no retry and no judge, and the evidence names what is missing. A command whose runner started and ran no test is retried as [code.spec.md](code.spec.md) says. The outcome gate judges a failing command as the code gate does ([OGT-B16](outcome-gate.spec.md)), so each rule here holds at both gates. The person who answers a pause and the code step that would otherwise spend its retries on a failure it cannot repair depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `code.spec.md`: the comparison of a failing verification command with the run's base commit and the judgements beside it (`ts-code-passes`, `ts-code-nobase`), the retry of a command that ran no test (`ts-code-empty`) and the answer that stands at a later gate (`ts-code-answered`)
- `failing-test-comparison.spec.md`: the judgement of a command whose failing test names the repository declares how to read (FTC-B4)
- `outcome-gate.spec.md`: the outcome gate judges a failing verification command as the code gate does and pauses on an environmental one (OGT-B16, OGT-B13)
- `../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: an environmental result escalates with no judge and no retry (CHK-B14)
- `../../../tempergraph/docs/specs/command-run-reuse.spec.md`: a command whose process cannot be created did not start (CRR-B9)

## Does not own

- What the gates do with a verification command whose runner started and ran no test, and how every other failing command is compared with the run's base commit: `code.spec.md`
- How a failing command is judged where the repository declares how to read the names of failing tests: `failing-test-comparison.spec.md`
- How the engine reports a command whose process cannot be created: `../../../tempergraph/docs/specs/command-run-reuse.spec.md`

## Behaviours

### RNS-B1 A program that is not on the machine at the gate and at the base is environmental

WHEN a verification command's program is not on the machine, so that no process can be created for it at the gate and at the run's base commit ([CRR-B9](../../../tempergraph/docs/specs/command-run-reuse.spec.md)), THE code check SHALL return an environmental result for it, so that the gate pauses the run with no retry and no judge ([CHK-B14](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)).

- GIVEN a verification command whose program the machine does not hold, at the gate and at the run's base commit WHEN the code check compares THEN the result is environmental and the gate pauses the run on its first attempt with no retry
- GIVEN the same command at the gate and a program that runs and exits 0 at the run's base commit WHEN the code check compares THEN the check fails and the code step retries ([ts-code-passes](code.spec.md))
- GIVEN the same command and a run with no base commit WHEN the code check compares THEN the check fails, the evidence says that the command was not compared and the code step retries ([ts-code-nobase](code.spec.md))

### RNS-B2 An interpreter that cannot find a module at the gate and at the base is environmental

WHEN a verification command fails at the gate with the same non-zero exit code as at the run's base commit, and its last lines at the gate and at the base show its interpreter naming the same module it cannot find, with no count of passed or failed tests, THE code check SHALL return an environmental result for it, so that the gate pauses the run with no retry and no judge ([CHK-B14](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)).

- GIVEN a verification command whose interpreter names a module it cannot find, with the same non-zero exit code at the gate and at the run's base commit WHEN the code check compares THEN the result is environmental and the gate pauses the run on its first attempt with no retry
- GIVEN a repository that declares how failing test names are read and the same command WHEN the code check compares THEN the result is environmental and the evidence does not say that no failing test was read ([FTC-B4](failing-test-comparison.spec.md))
- GIVEN a command whose interpreter names a module it cannot find at the gate, and at the run's base commit the command's runner starts and fails with the same exit code WHEN the code check compares THEN the result is not environmental, because the change removed the module, and the gate does not pause on it as a missing runner
- GIVEN a verification command whose runner starts, ends at collection with the same non-zero exit code at the gate and at the base commit and shows no count of tests WHEN the code check compares THEN the check fails and the code step retries with evidence saying that the command verified nothing ([ts-code-empty](code.spec.md))

### RNS-B3 The evidence says that the runner did not start and what is missing

WHEN the code check returns an environmental result for a verification command whose runner did not start (RNS-B1, RNS-B2) THE code check SHALL give evidence that names the command, says that its runner did not start and names what could not be found, the program or the module.

- GIVEN a command whose program the machine does not hold WHEN the code check returns its result THEN the evidence names the command and the program, says that the runner did not start and does not say that only exit codes were compared
- GIVEN a command whose interpreter names a module it cannot find WHEN the code check returns its result THEN the evidence names the command and the module and says that the runner did not start
- GIVEN either command WHEN the outcome check runs THEN its evidence says the same and the run pauses as [OGT-B13](outcome-gate.spec.md) says

### RNS-B4 No answer stands for a runner that did not start at a later gate

WHEN a later gate of a run runs a verification command whose runner did not start at the gate and at the run's base commit THE gate SHALL return an environmental result for it, whatever answer the pause of an earlier gate for it had and whichever value the setting `base_failures` holds.

- GIVEN a code gate that paused for a command whose program the machine does not hold and was answered `proceed` WHEN the outcome gate runs the same command THEN the outcome gate pauses for it, and neither pause says that its answer stands for the later gates
- GIVEN a code gate that paused for that command and for a test that fails the same at the run's base commit, answered `proceed`, WHEN the outcome gate runs both THEN it passes the test by that answer ([ts-code-answered](code.spec.md)) and pauses for the command

## Acceptance criteria

- RNS-AC1 (RNS-B1): In a stand-in run whose verification command names a program the machine does not hold, the code gate pauses the run on its first attempt with kind `escalation`, the code step is entered once and no judge session starts; with a program that runs and exits 0 at the run's base commit the run goes back to the code step
- RNS-AC2 (RNS-B2): In a stand-in run whose verification command's interpreter names a module it cannot find, with the same non-zero exit code at the gate and at the run's base commit and no count of tests, the code gate pauses the run on its first attempt with no retry, in a repository that declares how failing test names are read as in one that does not; a command whose runner starts and collects no test goes back to the code step with evidence saying that it verified nothing
- RNS-AC3 (RNS-B3): The evidence of the pause of RNS-AC1 names the command and the program and says that the runner did not start, that of RNS-AC2 names the command and the module, and neither says that only exit codes were compared
- RNS-AC4 (RNS-B1, RNS-B2, RNS-B3): In a stand-in run whose outcome gate runs a verification command of either kind, the outcome gate pauses the run with kind `escalation`, starts no outcome judge and gives the evidence of RNS-AC3 ([OGT-B13](outcome-gate.spec.md), [OGT-B16](outcome-gate.spec.md))
- RNS-AC5 (RNS-B4): In a stand-in run whose code gate paused for such a command and for a test that fails the same at the run's base commit and was answered `proceed`, the outcome gate passes the test by that answer and pauses for the command, with the setting `base_failures` at either of its values
