# Command turn holds

## Purpose

A command that takes the machine's turn ([TRN-B1](command-turns.spec.md)) holds it for its run and gives the hold up when it ends. A command that took the turn is live from then until the process that runs it has ended; until that process starts, the process that took the turn stands for it. The check worker or the step session that started a command can end before the command does, and another process can hold the lock on the turn's file when the command ends, so a command can end without having given up its hold. This spec owns how long a hold lasts in those cases: for as long as a command that took it is live, so that the run that has waited longest is served once the last live command has ended and no other run starts a long command while one is live.

## Depends on

- `command-turns.spec.md`: a freed turn (TRN-B3), a holder that is gone (TRN-B4), the record of a wait (TRN-B15), the preview's hold (TRN-B16), the sharing of a run's commands (TRN-B18)
- `command-turn-queue.spec.md`: the run that has waited longest takes a free turn (TRQ-B1)
- `check-contract-and-command-runs.spec.md`: a worker ended at its limit (CHK-B15), the check worker (CHK-B16) and the check preview (CHK-B17)

## Does not own

- When the turn is freed at a command's end, a holder whose run is gone and what a wait costs: `command-turns.spec.md`
- The order in which runs that wait take the turn, and their places: `command-turn-queue.spec.md`
- What happens to a check worker at its limit: `check-contract-and-command-runs.spec.md`
- What `status` and `wait` print of a wait, and so of a holder with no live command: `durability-and-resume.spec.md`
- What `why` prints of a wait: `stop-document.spec.md`

## Behaviours

### TRH-B1 A hold that its command did not give up ends with the command

WHEN the last live command that took the turn ends without having given up its hold, because the check worker or the step session that started it ended before the command could give the hold up, THE engine SHALL free the turn, so that the command of a run that waits starts within 5 seconds of that end, as [TRN-B3](command-turns.spec.md) says.

- GIVEN a long command of a check preview ([CHK-B17](check-contract-and-command-runs.spec.md)) whose check worker ([CHK-B16](check-contract-and-command-runs.spec.md)) a signal ended before the command finished, a holder's run that is not gone and has no other live command that took the turn, and a run that waits at place 1 WHEN the command's process ends THEN the waiting run's command starts within 5 seconds of that end
- GIVEN the same holder WHEN its run asks for a long command after that end THEN the asked command starts only after the waiting run's command has ended ([TRQ-B1](command-turn-queue.spec.md))
- GIVEN a long command of a check preview that ended with the step session that asked for it and a run that waits WHEN the session ends THEN the waiting run's command starts within 5 seconds of that end

### TRH-B2 A command that outlives its worker or session keeps the turn

WHEN the check worker or the step session that started a command that took the turn ends while the command is live and its run is not gone ([TRN-B4](command-turns.spec.md)), THE engine SHALL keep the turn held for that run until the command's process ends, so that no command of another run starts in the turn before then, as [TRN-B16](command-turns.spec.md) says of a preview.

- GIVEN a long command of a check preview whose check worker a signal ended while the command runs, and a run that waits WHEN the command's process still runs after 20 seconds THEN the waiting run's command has not started
- GIVEN a preview command that still runs after the step session that asked for it ended WHEN the gate's check of the same attempt asks for a long command THEN it starts without a wait ([TRN-B18](command-turns.spec.md))
- GIVEN a check worker that the engine ended at its limit while its long command ran, and a run that waits WHEN the worker is ended THEN no process of the command remains ([CHK-B15](check-contract-and-command-runs.spec.md)) and the waiting run's command starts within 5 seconds of that end

### TRH-B3 A hold that could not be given up frees the turn when its file can be locked

WHEN a command that took the turn ends while another process holds the lock on the turn's file for more than the 10 seconds that the engine waits for it, THE engine SHALL free the turn within 5 seconds of the end of that lock, so that the command of a run that waits starts then.

- GIVEN a command that ended while another process held the lock on the turn's file until 12 seconds after the command's end, and a run that waits WHEN that process lets go of the lock THEN the waiting run's command starts within 5 seconds of that moment
- GIVEN the same command and no run that waits WHEN a run asks for a long command after that moment THEN it starts without a wait and the run log holds no `turn_wait` record for it ([TRN-B15](command-turns.spec.md))

## Acceptance criteria

- TRH-AC1 (TRH-B1): With a fixture run whose long command of a check preview ([CHK-B17](check-contract-and-command-runs.spec.md)) has its check worker ended with a signal before the command finishes, that run holding no other live command, and a second fixture run whose long command waits at place 1, the second command starts within 5 seconds after the end of the first command's process, and a long command that the first run asks for after that end starts only after the second command has ended ([TRQ-B1](command-turn-queue.spec.md)); and with a fixture preview command that ended with the step session that asked for it, the command of a waiting fixture run starts within 5 seconds of the session's end ([TRN-B3](command-turns.spec.md))
- TRH-AC2 (TRH-B2): With a fixture preview command whose check worker was ended with a signal while it runs, and with one that still runs after the step session that asked for it ended, the command of a waiting fixture run does not start before the process ends, and the long command of the gate's check of the same attempt starts without a wait while it runs ([TRN-B18](command-turns.spec.md)); with a fixture check worker that the engine ended at its limit while its long command ran, no process of the command remains and the command of a waiting fixture run starts within 5 seconds of that end ([CHK-B15](check-contract-and-command-runs.spec.md)); and a fixture holder whose run ended with its run lock released frees the turn within 5 seconds although the process runs ([TRN-B4](command-turns.spec.md))
- TRH-AC3 (TRH-B3): A fixture that holds the lock on the turn's file until 12 seconds after a command ended starts the command of a waiting fixture run within 5 seconds after it lets go of the lock, and a fixture run that asks for a long command after that moment while no run waits starts it without a wait and writes no `turn_wait` record ([TRN-B15](command-turns.spec.md))
