# Judge, gate, retries, trips back and pauses

Each gated unit runs in order: the step, then the check (no model), then the judge (a fresh read-only session), then the gate, which derives the verdict.

| Record | Holds |
|---|---|
| `check` | The check's result (`PASS`, `FAIL`, `MAYBE`) and its findings, each naming a criterion. A failing check skips the judge; `MAYBE` means not decided |
| `judgement` | One status per criterion (`MET`, `PARTIAL`, `UNMET`, `N/A`, `UNVERIFIABLE`) with evidence, the confidence, whether there was a gap, the owner each blocker names (`marks`) and the judge's `remarks` |
| `gate` | The verdict and why: proceed, retry, back to an earlier unit, or ask a person; `not_decided` with the check's reason when its result was not decided |
| `pause`, `human` | What the run asks the person, and the decision given on resume, with its caller |

## Reading a verdict

- A blocker `PARTIAL` or `UNMET` fails the gate. `MET` without evidence counts as `PARTIAL`.
- An unmet warning passes, with a note the next step sees.
- A blocker `UNVERIFIABLE` goes to a person.
- The judge's `gap` flag decides no verdict: the grades do. A judgement with nothing unmet goes on, one whose only open point is a `PARTIAL` blocker is retried, and the flag is kept in the `judgement` record (`gap`, `gap_statement`) and counted by `report`. An unreadable or discarded judgement also goes to a person.
- A check result `MAYBE` is not decided: never a pass, never a retry, never a trip back. A command that did not start or ended with no result, or a `MAYBE` the check marks `environmental`, pauses with reason `environmental`; on a judged gate the judge grades what the check could not decide; on a gate with no judge the run pauses with reason `not_decided`.
- A blocker retries the step only when its defect is in the step's own artifact. One the judge did not open (marked `unread`, after its one re-read) or whose owner it could not tell pauses with reason `defect_not_placed`; one whose owner is the criterion itself pauses with reason `criterion_defect`.
- A judge's `remarks` never block: they are kept in the `judgement` record and reach the next attempt or the next unit as notes.
- A failed step never proceeds. A proceed straight after a failed step record is a defect to report, not a fact to explain.

## Retries and trips back

A retry starts the step again with the gate's findings; at a pause with reason `command_killed` or `machine_busy` it starts no step; at the first it runs the killed commands alone and then the check, at the second it runs the commands that did not start (each in its turn) and then the check. A pause with reason `command_killed` was ended by the check's time limit, a setting in seconds from 1 to 14,400 (default 1,800) that every gate with a check has, the outcome gate included: `--set <unit>.check_timeout_s=<seconds>` (for example `--set outcome.check_timeout_s=3600`), or `check_timeout_s` in the gate or in `outcome.json`. Each killed command shows the limit it was given, how long it ran, when the last run of that command finished (none recorded when there is none), how long it waited for the machine, whether another run overlapped it, and whether its output reported a failure; compare the run time with the limit before raising it, since a command that hangs ends at any limit. A pause with reason `answers_undelivered` means the answers file of an ask unit was missing, unreadable or malformed when a step or judge that takes the answers was to start: no session started and nothing was judged; restore the file or answer the ask again, then `retry`. A trip back replays every unit from the target, so a wrong attribution costs a whole replay. A revisited step starts with no earlier verdict; its files stay. The retry budget is per unit; when it is spent the unit's `on_budget_spent` policy decides (stop, or ask a person).

## A judge that seems wrong

Compare the judge's evidence with the artifact it names. A judge is `uncalibrated` until calibration accepts it, so its grade is a strong hint, not proof. `tempergraph outcome show <workflow> --runs` shows how often each criterion was met and where people disagreed. Suggest the person record the disagreement; never change the criteria yourself.
