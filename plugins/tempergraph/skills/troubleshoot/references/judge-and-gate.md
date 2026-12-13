# Judge, gate, retries, trips back and pauses

Each gated unit runs in order: the step, then the check (no model), then the judge (a fresh read-only session), then the gate, which derives the verdict.

| Record | Holds |
|---|---|
| `check` | The check's result (`PASS`, `FAIL`, `MAYBE`) and its findings, each naming a criterion. A failing check skips the judge. A `MAYBE` result is not decided: it is never a pass and spends no retry. It takes the environmental route (marked environmental, or a command that did not start or did not finish: reason `environmental`), else the judge route (a judge that grades the criterion of each `maybe` finding), else a person is asked with reason `not_decided`. The record holds `not_decided` with each reason |
| `judgement` | One status per criterion the judge was shown (`MET`, `PARTIAL`, `UNMET`, `N/A`, `UNVERIFIABLE`) with evidence; a criterion the check decided keeps `MET` or `N/A` with no number; `not_selected` lists the criteria left out with the condition that left them out, `unevaluated` those selected because a condition's fact was not recorded; the confidence, whether there was a gap, the judge's `cannot_be_met` statements (one scrubbed line per criterion, no key when there is none), and the judge's `remarks`: observations kept as notes for the next attempt or unit, which decide nothing |
| `gate` | The verdict and why: proceed, retry, back to an earlier unit, or ask a person |
| `pause`, `human` | What the run asks the person, and the decision given on resume, with its caller |

## Reading a verdict

- A blocker `PARTIAL` or `UNMET` fails the gate. `MET` without evidence counts as `PARTIAL`.
- An unmet warning passes, with a note the next step sees.
- A blocker the judge marked `owner_unknown` (it could not tell whose artifact holds the defect) names no place in the step's artifact, so a retry could not act on it. When every failing blocker is so marked, the gate is not retried: a person is asked with reason `no_place`, and no retry is spent. An unmarked blocker beside a marked one is still retried; a back target and `no_change` keep their precedence. The engine's count of opened cited files can start the one re-read as well as the judge's `unread` mark; a verdict whose failing blockers all rest on unopened places pauses with reason `unread_place` and spends no retry.
- A blocker `UNVERIFIABLE` goes to a person.
- The judge's `gap` flag decides no verdict: the grades do. A judgement with nothing unmet goes on, one whose only open point is a `PARTIAL` blocker is retried, and the flag is kept in the `judgement` record (`gap`, `gap_statement`) and counted by `report`. An unreadable or discarded judgement also goes to a person.
- The judge's `cannot_be_met` statement on a criterion's row (the fact that prevents the criterion from being met as written) is kept beside `gap` in the `judgement` record as `cannot_be_met`. It is derived to an escalation with reason `cannot_be_met` whatever the grades, spends no retry and changes no loop count and no criterion; the grades stay as given.
- A failed step never proceeds. A proceed straight after a failed step record is a defect to report, not a fact to explain.

## Retries and trips back

A retry starts the step again with the gate's findings; at a pause with reason `command_killed` or `machine_busy` it starts no step; at the first it runs the killed commands alone and then the check, at the second it runs the commands that did not start (each in its turn) and then the check. A pause with reason `command_killed` was ended by the check's time limit, a setting in seconds from 1 to 14,400 (default 1,800) that every gate with a check has, the outcome gate included: `--set <unit>.check_timeout_s=<seconds>` (for example `--set outcome.check_timeout_s=3600`), or `check_timeout_s` in the gate or in `outcome.json`. Each killed command shows the limit it was given, how long it ran, when the last run of that command finished (none recorded when there is none), how long it waited for the machine, whether another run overlapped it, and whether its output reported a failure; compare the run time with the limit before raising it, since a command that hangs ends at any limit. A pause with reason `answers_undelivered` means the answers file of an ask unit was missing, unreadable or malformed when a step or judge that takes the answers was to start: no session started and nothing was judged; restore the file or answer the ask again, then `retry`. A second BACK on a criterion that an earlier visit of the same unit ended blocked on pauses with reason `block_repeat` instead of going back, and charges no loop count; its payload names each repeating criterion with its visits and cost. A criterion graded `MET` is forgotten; a person's answer, a resume, a trip back and a rewind keep the memory. A trip back replays every unit from the target, so a wrong attribution costs a whole replay. A revisited step starts with no earlier verdict; its files stay. The retry budget is per unit; when it is spent the unit's `on_budget_spent` policy decides (stop, or ask a person).

## A judge that seems wrong

Compare the judge's evidence with the artifact it names. A judge is `uncalibrated` until calibration accepts it, so its grade is a strong hint, not proof. `tempergraph outcome show <workflow> --runs` shows how often each criterion was met and where people disagreed. Suggest the person record the disagreement; never change the criteria yourself.
