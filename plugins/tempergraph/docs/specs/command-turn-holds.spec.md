# Command turn holds

## Purpose

A command that takes the machine's turn ([TRN-B1](command-turns.spec.md)) holds it for its run. This spec owns how long a hold lasts when the command does not give it up itself: for as long as a live command stands behind it. A command is live from the moment it takes the turn until the process that runs it has ended, and until that process starts, the process that took the turn stands for it. The run that has waited longest depends on it, so that it is served once the last live command has ended and no other run starts a long command while one is live.

## Depends on

- `command-turns.spec.md`: the machine's turn (TRN-B1), a freed turn (TRN-B3), a holder that is gone (TRN-B4), the record of a wait (TRN-B15), the preview's hold (TRN-B16), the sharing of a run's commands (TRN-B18)
- `command-turn-queue.spec.md`: the run that has waited longest takes a free turn (TRQ-B1)
- `check-contract-and-command-runs.spec.md`: a worker ended at its limit (CHK-B15), the check preview (CHK-B17)

## Does not own

- When the turn is freed at the end of a command, a holder whose run is gone and what a wait costs: `command-turns.spec.md`
- The order in which runs that wait take the turn, and their places: `command-turn-queue.spec.md`
- What happens to a check worker at its limit: `check-contract-and-command-runs.spec.md`
- What `status` and `wait` print of a wait, and so of a holder with no live command: `durability-and-resume.spec.md`
- What `why` prints of a wait: `stop-document.spec.md`

## Behaviours

### TRH-B1 A hold ends with its last live command

WHEN the last live command that took the turn for a run has ended and its hold was not given up, THE engine SHALL free the turn as [TRN-B3](command-turns.spec.md) says.

- GIVEN a long command whose check worker ended before the command did, a holder's run with no other live command, and a run that waits at place 1 WHEN the command's process ends THEN the waiting run's command starts within 5 seconds of that end
- GIVEN a long command that a step session asked for through the check preview ([CHK-B17](check-contract-and-command-runs.spec.md)) and that ended after the session had ended, and a run that waits WHEN the command's process ends THEN the waiting run's command starts within 5 seconds of that end
- GIVEN two live long commands of one run ([TRN-B18](command-turns.spec.md)), one of which ended with its hold not given up, and a run that waits WHEN that command ends THEN the waiting run's command starts only after the other has ended

### TRH-B2 A hold lasts while its command's process runs

WHEN the check worker that started a long command, or the step session that asked for it, has ended while the command's process still runs and its run is not gone ([TRN-B4](command-turns.spec.md)), THE engine SHALL keep the turn held for that run until that process has ended, so that no long command of another run starts before then.

- GIVEN a long command whose check worker ended while it runs, and a run that waits WHEN the command's process still runs 30 seconds after the worker ended THEN the waiting run's command has not started
- GIVEN a long command that the check preview started for a step session ([TRN-B16](command-turns.spec.md)) and that still runs after the session ended WHEN the gate's check of the same attempt asks for a long command THEN it starts without a wait ([TRN-B18](command-turns.spec.md))
- GIVEN a check worker that the engine ended at its limit ([CHK-B15](check-contract-and-command-runs.spec.md)) while its long command ran, and a run that waits WHEN the worker is ended THEN the waiting run's command starts within 5 seconds of that end ([TRN-B3](command-turns.spec.md))

### TRH-B3 A hold that could not be given up ends when the turn's file can be locked

WHEN a command that took the turn ends while another process holds the lock on the turn's file, THE engine SHALL free the turn as [TRN-B3](command-turns.spec.md) says, counted from the end of that lock and not from the end of the command.

- GIVEN a command that ended while another process held the lock on the turn's file until 60 seconds after the end, and a run that waits WHEN that process lets go of the lock THEN the waiting run's command starts within 5 seconds of that moment
- GIVEN the same command and no run that waits WHEN a run asks for a long command after that moment THEN it starts without a wait and the run log holds no `turn_wait` record ([TRN-B15](command-turns.spec.md))

## Acceptance criteria

- TRH-AC1 (TRH-B1): With a fixture long command whose check worker ended before it finished, no other live command of the holding fixture run and a second fixture run whose long command waits at place 1, the second command starts within 5 seconds after the first command's process ends, and a long command that the first run asks for after that end starts only after the second has ended ([TRQ-B1](command-turn-queue.spec.md)); with a fixture command that a step session asked for through the check preview ([CHK-B17](check-contract-and-command-runs.spec.md)) and that ended after the session, the command of a waiting fixture run starts within 5 seconds of its end ([TRN-B3](command-turns.spec.md)); and with two live long commands of one fixture run, one of which ended with its hold not given up, the command of a waiting fixture run starts only after the other has ended
- TRH-AC2 (TRH-B2): With a fixture long command whose check worker ended while it runs, and with one that the check preview started for a step session and that still runs after the session ended, the command of a waiting fixture run does not start before the process has ended, and the long command of the gate's check of the same attempt starts without a wait while it runs ([TRN-B18](command-turns.spec.md)); and with a fixture check worker that the engine ended at its limit ([CHK-B15](check-contract-and-command-runs.spec.md)) while its long command ran, the command of a waiting fixture run starts within 5 seconds of that end ([TRN-B3](command-turns.spec.md))
- TRH-AC3 (TRH-B3): A fixture that holds the lock on the turn's file past the end of a command, for longer than the engine waits for that lock, starts the command of a waiting fixture run within 5 seconds after it lets go of the lock ([TRN-B3](command-turns.spec.md)), and a fixture run that asks for a long command after that moment while no run waits starts it without a wait and writes no `turn_wait` record ([TRN-B15](command-turns.spec.md))
