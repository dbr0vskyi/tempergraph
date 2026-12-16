# The remedy line of a loop report

## Purpose

An issue the loop opens ends with a suggested remedy. This spec states what that line is: the id of a rule of a closed table whose condition the facts of the report meet, the rule's fixed words and the names of the report's fields that the rule rests on, or, when no rule holds, the words `not determined from the recorded facts`. A cause's code gives a finding its class and its side ([SIL-B11](self-improvement.spec.md)) and never alone decides the line, so two findings of one cause whose facts differ get different lines. The table holds a rule for each of three parts of a run that a fact of the report decides, the loop budget, the retry accounting and the environment of a command, and a rule for each cost cause and for the rare arm of a route, which rests on a figure and asks for a measurement before any change. Every part of the line is a field of a declared type, so that no text of a run, of a model or of a person is in it. A maintainer who triages the loop's issues depends on it to be pointed at what is at fault, or to be told that the facts do not decide it.

## Depends on

- `friction-causes.spec.md`: a spent loop budget is a finding of the gate's unit (FRC-B20)
- `friction-filing-decisions.spec.md`: the criterion ids a finding holds as failed (FFD-B20)
- `killed-commands.spec.md`: the pause for a killed command, the commands it names and the last finished run of each (KIL-B4, KIL-B7)
- `loop-issues.spec.md`: the section `## Suggested remedy` of a body (ISS-B2) and the segment of a finding (ISS-B14)
- `loop-report-conditions.spec.md`: the seconds that a report states for each command ended at its limit (LRC-B4)
- `loop-report-fields.spec.md`: the closed list of types (LRF-B2); an enum is a word of a closed list (LRF-B4); engine text is fixed words (LRF-B7); a part the records lack reads not recorded (LRF-B17)

## Does not own

- The sections of a body and their order: `loop-issues.spec.md`
- The types of the closed list and what each admits: `loop-report-fields.spec.md`
- Which records make which cause: `friction-causes.spec.md`
- How the seconds of a command ended at its limit are written under `## Run`: `loop-report-conditions.spec.md`
- What the pause for a killed command holds: `killed-commands.spec.md`
- Whether a finding that a rule names a remedy for files at its first sighting: `loop-held-findings.spec.md`

## Behaviours

### LRR-B1 The remedy line names a rule or says it is not determined

WHEN the loop opens an issue THE loop SHALL write under `## Suggested remedy` one line made of the id of the first rule of LRR-B5 to LRR-B8 whose condition holds (an `enum`), that rule's fixed words (`engine text`, at most 12 words) and the names of the report's fields that its condition reads (each an `enum`), or, when no rule's condition holds, the words `not determined from the recorded facts` (`engine text`) and nothing else ([LRF-B2](loop-report-fields.spec.md)).

- GIVEN a finding whose facts meet the condition of a rule WHEN its issue opens THEN the section holds one line with that rule's id, its fixed words and the names of the fields it reads
- GIVEN a finding of cause `step_timeout` whose segment ended in an exit WHEN its issue opens THEN the section holds `not determined from the recorded facts`
- GIVEN a run whose request, judge answers and recorded cause analysis hold a canary word WHEN its issue opens THEN the canary is in no word of the line

### LRR-B2 No line rests on a cause alone

WHEN the loop chooses the rule of a line THE loop SHALL name a rule only when a fact of the report other than the finding's cause code also meets the rule's condition, so that two findings of one cause whose facts differ can get different lines.

- GIVEN two findings of cause `retries_spent`, the facts of one meeting the condition of LRR-B6 and those of the other not WHEN their issues open THEN the line of the first names the rule of LRR-B6 and the line of the second says `not determined from the recorded facts`

### LRR-B3 A fact the report lacks keeps a rule from holding

WHEN a fact that the condition of a rule reads is `not recorded` in the report THE loop SHALL not name that rule, and SHALL write `not determined from the recorded facts` when no other rule holds ([LRF-B17](loop-report-fields.spec.md)).

- GIVEN a pause for a command killed at its limit, of which no run finished WHEN the issue opens THEN the seconds of its last finished run read `not recorded` and the line says `not determined from the recorded facts`
- GIVEN a unit whose failing checks name no criterion id and whose retries were spent WHEN the issue of its `retries_spent` finding opens THEN the line says `not determined from the recorded facts`

### LRR-B4 A rule rests only on facts the report shows

WHEN the loop names a rule THE loop SHALL list only fields that the same report holds, each with the value that the rule's condition read.

- GIVEN a line that names `command_limit_environment` WHEN the report is read THEN every field the line lists is in the report, with the value the rule read

### LRR-B5 A spent loop budget over different blockers points at the budget

WHEN a finding of cause `loop_budget_spent` is of a unit whose judgements in the finding's segment blocked on two or more different criteria THE loop SHALL name the rule `loop_budget_blockers_differ`, whose fixed words point at the loop budget and name no criterion, resting on the budget's used count and limit and on the ids of those criteria ([FRC-B20](friction-causes.spec.md), [ISS-B14](loop-issues.spec.md)).

- GIVEN a unit whose loop budget of 1 was spent after a judgement that blocked on `c1` and a later one that blocked on `c2` WHEN its issue opens THEN the line names `loop_budget_blockers_differ` and the report shows the used count 1, the limit 1, `c1` and `c2`
- GIVEN a unit whose loop budget was spent after two judgements that each blocked on `c1` WHEN its issue opens THEN the line says `not determined from the recorded facts`

### LRR-B6 Retries spent by one id while the judge blocked another point at the retry accounting

WHEN a finding of cause `retries_spent` is of a unit whose failing checks in the finding's segment named at least one criterion id as failed, whose last judgement there blocked on at least one criterion and no id is in both sets, THE loop SHALL name the rule `retry_accounting_ids_differ`, whose fixed words point at the retry accounting, resting on the ids the checks failed and the ids the judgement blocked ([FFD-B20](friction-filing-decisions.spec.md)).

- GIVEN a unit whose retries were spent by a check that failed `a` and whose last judgement blocked on `b` WHEN its issue opens THEN the line names `retry_accounting_ids_differ` and the report shows `a` as failed by a check and `b` as blocked by the judge
- GIVEN a unit whose check failed `a` and whose last judgement blocked on `a` and `b` WHEN its issue opens THEN the line says `not determined from the recorded facts`

### LRR-B7 A command killed at its limit after an earlier run of it finished inside that limit points at the environment

WHEN the segment of a finding ended in a pause with reason `command_killed` ([KIL-B4](killed-commands.spec.md)) and each command that the pause names has a last finished run (KIL-B7) that took fewer seconds than the command was given THE loop SHALL name the rule `command_limit_environment`, whose fixed words point at the environment, resting on the seconds each command was given and those of its last finished run ([LRC-B4](loop-report-conditions.spec.md)).

- GIVEN a pause that names one command given 100 s whose last finished run took 40 s WHEN the issue of a finding of its segment opens THEN the line names `command_limit_environment` and the report shows 100 and 40
- GIVEN that command with a last finished run of 130 s WHEN the issue opens THEN the line says `not determined from the recorded facts`
- GIVEN a pause that names two commands, one whose last finished run took 40 s of 100 s and one of which no run finished WHEN the issue opens THEN the line says `not determined from the recorded facts`

### LRR-B8 A cost finding with its figures recorded points at a rule of its own

WHEN a finding of cause `cost_repeat_share`, `cost_retry_after_check`, `cost_judge_over_step`, `cost_expensive_unblocked`, `cost_recurring_blocker`, `cost_first_attempt_share`, `cost_quiet_judge`, `cost_first_try_check_fail` or `route_rare_arm` shows, as numbers, the figures that the rule of its cause reads THE loop SHALL name that rule, an id of its own, resting on those figures.

- GIVEN a finding of cause `cost_quiet_judge` whose report shows its pass rate and its judge's share of the step's cost WHEN its issue opens THEN the line names the rule of that cause and lists those figures, each with the value the report shows
- GIVEN a finding of cause `route_rare_arm:c` whose report shows the arm's share and the runs counted WHEN its issue opens THEN the line names the rule of `route_rare_arm`
- GIVEN a finding of cause `cost_first_attempt_share` whose share is not recorded WHEN its issue opens THEN the line says `not determined from the recorded facts`

### LRR-B9 The words of a cost rule keep the caution

WHEN the loop names the rule of a cost cause or of `route_rare_arm` (LRR-B8) THE loop SHALL write fixed words that say the figure may be right, ask for a measurement before any change and say not to remove anything on this count alone.

- GIVEN a finding of cause `cost_first_try_check_fail` whose share and visits are recorded WHEN its issue opens THEN the words of the line say that the figure may be right, ask for a measurement before any change and say not to remove anything on this count alone
- GIVEN the issues of two cost causes WHEN they open THEN their rule ids differ and the words of each line keep the three cautions

## Acceptance criteria

- LRR-AC1 (LRR-B1): Against a fake code host, the issue of a fixture finding whose facts meet a rule holds under `## Suggested remedy` one line with that rule's id, its fixed words and the names of the fields it reads, the issue of a fixture finding whose facts meet no rule holds `not determined from the recorded facts`, the fixed words of a rule are at most 12, and a canary planted in the run's request, a judge's answer and a recorded cause analysis is in no word of either line
- LRR-AC2 (LRR-B2, LRR-B3): Against a fake code host, two fixture findings of cause `retries_spent` whose facts differ leave different lines, and a finding whose rule would read a fact that reads `not recorded` leaves `not determined from the recorded facts`
- LRR-AC3 (LRR-B4): Against a fake code host, every field that the line of a fixture finding lists is held by the same issue with the value the rule read
- LRR-AC4 (LRR-B5, LRR-B6, LRR-B7): Against a fake code host, a fixture spent loop budget over judgements that blocked on two criteria, a fixture unit whose retries were spent by a check that failed one id while its judgement blocked another, and a fixture command killed at its limit after a last finished run that took fewer seconds than the command was given leave three issues whose lines name `loop_budget_blockers_differ`, `retry_accounting_ids_differ` and `command_limit_environment`, no two alike, and the same fixtures with one blocker repeated, an id in both sets and a last finished run that took longer than the command was given leave `not determined from the recorded facts`
- LRR-AC5 (LRR-B8, LRR-B9): Against a fake code host, a fixture issue of each cause of LRR-B8 whose figures are recorded names a rule of its own, no two alike, lists the figures it rests on with the values the report shows and holds words of at most 12 that say the figure may be right, ask for a measurement before any change and say not to remove anything on this count alone, and the same fixture issue with its figures not recorded says `not determined from the recorded facts`
