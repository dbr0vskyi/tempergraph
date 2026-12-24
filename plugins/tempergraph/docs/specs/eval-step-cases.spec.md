# Step cases and step trials

## Purpose

A step case evaluates one step of a workflow on its own: a model step or a script unit. It holds what the earlier units would have given the step and, where the right result is not that the step goes on, how the step is to end. A step trial runs the step on it in a repository made for that trial. This spec owns the case's fields, how a trial runs and which of its ends are graded. People who write step cases and read their results depend on it.

## Depends on

- `ask-unit.spec.md`: the answers of an ask unit reach a step as text (ASK-B3)
- `budgets-and-failures.spec.md`: an infrastructure failure (BUD-B8) and the causes that escalate at once (BUD-B11)
- `eval-suites.spec.md`: assertion forms (EVS-B11), stale results (EVS-B14), grader order (EVS-B16) and figures (EVS-B17)
- `map-unit.spec.md`: the item of a mapped step and the keys of its artifacts (MAP-B9)
- `script-units-and-hybrid-steps.spec.md`: the side effects a script declares (SCR-B5)
- `step-values-and-template-keys.spec.md`: how a map's keys render in a later prompt (VAL-B9)
- `trial-case-intake-and-review.spec.md`: the review of a case (TCR-B1)
- `version-metadata.spec.md`: the workflow version id (VER-B15)

## Does not own

- Suite kinds and roles, the assertion forms of `path` and `changed_within`, the grader order and the judge's state, the figures, the cap, result rows and the verbs that run and report suites: `eval-suites.spec.md`
- Trials of a proposal on step cases and what they count: `step-level-trials.spec.md`
- How a case is reviewed, drafted from a thread and added to a package: `trial-case-intake-and-review.spec.md`

## Behaviours

### STC-B1 An earlier unit's file is its artifact in the trial

WHEN a step case's `artifacts` gives, for an earlier unit and a `file` key that unit produces, the path of a file in its `workspace/` THE engine SHALL give the trial's step, check and judge that file as that unit's artifact under that key, read as they read it in a run.

- GIVEN `artifacts` `{"a": {"notes": "docs/notes.md"}}` with that file in `workspace/` WHEN a later unit's trial runs THEN its check reads the file as the artifact `notes` of `a`, a prompt that names `{notes}` renders `docs/notes.md` and a judge whose `references` name `notes` is given it
- GIVEN a case that names the `answers` of an earlier ask unit WHEN the step's prompt names `{answers}` THEN it holds the answers as text, as [ASK-B3](ask-unit.spec.md) says, and not the path
- GIVEN a mapped step's case that names, beside its list, an artifact of an earlier unit WHEN its trial runs THEN the item's session and check read that artifact as in a run

### EVS-B10 Step cases and trials

WHEN step cases are read from `evals/steps/<unit>/<case_id>/case.json` THE engine SHALL read, for every model step and script unit, judged or not, `role`, `inputs` (earlier units' values by key), `artifacts` (STC-B1), `item` (of a mapped step), `expect` (EVS-B11), `expect_end` (STC-B5), `covered`, `trials` (`k` 3 by default, unused by `improve trial`), the review of [TCR-B1](trial-case-intake-and-review.spec.md) and an optional `workspace/`.

- GIVEN a case of a script unit whose gate has no judge WHEN the cases are read THEN it is read and not listed invalid
- GIVEN a case of a mapped step with no `item`, with an `item` that is neither a string nor an object with an `id` and a `text`, or whose `id` is no slug, or a case of a step that is not mapped that holds an `item`, WHEN the cases are read THEN it is listed invalid with a reason and the rest run
- GIVEN a case whose `inputs` give the path of a file an earlier unit wrote and whose `workspace/` holds that file WHEN a step trial runs THEN the file is in the step's repository at that path

### STC-B2 A mapped unit's artifact is given by item

WHEN a step case's `artifacts` gives, for a `file` key of an earlier mapped unit, an object of item ids and paths THE engine SHALL give the trial one artifact for each item, in the order written, read as a run reads a map's items.

- GIVEN `{"b": {"report": {"x": "r/x.md", "y": "r/y.md"}}}` for a mapped unit `b` WHEN a later step's prompt names `{report}` THEN it renders a line `x: r/x.md` and then a line `y: r/y.md` ([VAL-B9](step-values-and-template-keys.spec.md))
- GIVEN the same case WHEN a check reads the artifact of `b` THEN the key `report[x]` gives `r/x.md` and the key `report` gives `r/y.md`, the last item's, as after a map whose items all passed ([MAP-B9](map-unit.spec.md))

### STC-B3 An artifact no run could hold makes the case invalid

WHEN a step case's `artifacts` names a unit that does not come before the case's unit, a key that unit does not produce as a `file`, a path that is no file of the case's `workspace/`, or items for a unit that is not mapped or one path for a mapped one THE engine SHALL list the case invalid with a reason before the suite run starts any session.

- GIVEN a case naming the artifact of a unit the workflow does not hold, or a `value` key of an earlier unit, WHEN the cases are read THEN it is listed invalid with a reason and the rest run
- GIVEN a case of unit `b` that names an artifact of `b` or of a later unit WHEN the cases are read THEN it is listed invalid
- GIVEN a case naming `docs/notes.md` while its `workspace/` holds no such file WHEN the cases are read THEN it is listed invalid and no session has started

### EVS-B30 A step trial runs the one step alone

WHEN a step trial runs THE engine SHALL run the step as its own workflow in a fresh repository committed from the case's `workspace/` (empty without one), with the case's `inputs` as earlier units' values, the step's prompt, executor, tools or script, check and budgets (and judge in a suite run), its gate's back targets, save as STC-B7 gives, and fallback removed, and pass it, save as STC-B10 gives, when the gate's verdict is PROCEED within the retry budget and every `expect` assertion holds.

- GIVEN a step trial whose gate proceeds on attempt 2 within budget, of a case with no `expect_end`, WHEN graded THEN it passes
- GIVEN a step whose gate declares a back target and a case with no `expect_end` WHEN its check fails in a step trial THEN the step retries within its budget, no other unit runs and a spent budget stops the trial

### EVS-B33 A step trial of a mapped step runs its one item

WHEN a step trial of a mapped step runs THE engine SHALL run the step once on the case's one `item`, as a map of one item runs it, reading the list from the artifact the map's source unit would have published (the case's input of that key when it names a file of the workspace) and handing the item to the unit's check, judge and gate.

- GIVEN a case of a mapped step that holds an `item` WHEN a step trial runs THEN the step is rendered with that item as a map renders one ([MAP-B9](map-unit.spec.md))
- GIVEN a mapped step's case with an item and a stand-in executor WHEN a trial runs THEN one step session starts, its brief holds the item and the unit's check is handed the item's id
- GIVEN a step that is not mapped WHEN its trial runs THEN it runs with no source unit

### STC-B5 The end a case expects

WHEN a step case holds `expect_end` THE engine SHALL take it as the end the step is to have, `blocked` being met when the step's reply is read as blocked and `back:<unit>` when the gate decides to send the work back to `<unit>`.

- GIVEN `expect_end` `blocked` WHEN the step ends with a `BLOCKED:` line THEN the end is met, and a step that does its work and passes its check has not met it
- GIVEN `expect_end` `back:a` WHEN the gate sends the work back to `a`, on a confirmed upstream claim or on a check's send-back, THEN the end is met, and a send-back to another unit, or a claim the gate does not act on, does not meet it

### STC-B6 An end the step cannot reach makes the case invalid

WHEN a step case's `expect_end` is neither `blocked` nor `back:<unit>`, is `blocked` for a script unit, or is `back:<unit>` while the gate of its unit lists no back target `<unit>` or has neither a judge nor `on_fail: back`, THE engine SHALL list the case invalid with a reason before the suite run starts any session.

- GIVEN `expect_end` `back:a` on a unit whose gate has a judge and no back target `a` WHEN the cases are read THEN it is listed invalid with a reason and the rest run
- GIVEN `expect_end` `back:a` on a unit whose gate has no judge, the back target `a` and no `on_fail: back` WHEN the cases are read THEN it is listed invalid
- GIVEN `expect_end` `stop`, or `blocked` on a script unit, WHEN the cases are read THEN it is listed invalid

### STC-B15 A script that acts outside the workspace gets no trial

WHEN a step case is of a script unit whose script declares `side_effects: external` ([SCR-B5](script-units-and-hybrid-steps.spec.md)) THE engine SHALL list the case invalid with a reason and run no trial of it.

- GIVEN a case of a script unit whose script declares `side_effects: external` WHEN `evals run --kind step` runs THEN it is listed invalid, its script does not run and the other cases run
- GIVEN a case of a script unit whose script declares `side_effects: workspace` WHEN `evals run --kind step` runs THEN its trial runs

### STC-B7 A case with an expected end offers the ways back

WHEN a step trial of a case with an `expect_end` runs THE engine SHALL give the step, its check and its judge the gate's back targets as a run gives them.

- GIVEN a case with `expect_end` `blocked` of a step whose gate has the back target `a` WHEN its session starts THEN its prompt offers an upstream claim on `a`, as a run's prompt does
- GIVEN a case with no `expect_end` of that step WHEN its session starts THEN its prompt offers no upstream claim

### STC-B8 The step is told nothing of what is expected

WHEN a step trial runs THE engine SHALL put nothing of the case's `expect` or `expect_end` in a prompt of the step or of its judge.

- GIVEN a case whose assertion pattern is a marker text and whose `expect_end` is `back:a` WHEN its trial runs THEN no prompt of the step or of its judge holds the marker

### STC-B9 A send-back ends the trial

WHEN the gate of a step trial decides to send the work back THE engine SHALL end the trial at that decision, starting no further session of any unit.

- GIVEN a case with `expect_end` `back:a` WHEN the gate sends the work back to `a` THEN the trial ends, no session of `a` starts and the step gets no further attempt

### STC-B12 Which pauses end a step

WHEN a step trial stops at a pause THE engine SHALL take it as an end of the step when a budget is spent, or when the case has an `expect_end` and the reason is none of `usage_limit`, `auth`, `refused`, `tool_access`, `environmental`, `machine_busy`, `command_killed`, `answers_undelivered` and `workflow_fault`, and in no other case.

- GIVEN a case with no `expect_end` WHEN its trial stops to ask a person, with no budget spent, THEN that pause is no end of the step
- GIVEN a case with `expect_end` `blocked` WHEN its trial stops for a refused tool ([BUD-B11](budgets-and-failures.spec.md)) THEN it is no end of the step, though the step's reply says it is blocked
- GIVEN a case with `expect_end` `back:a` WHEN its trial asks a person over the step's unconfirmed upstream claim THEN it is an end of the step, and not the one expected

### STC-B10 An expected end is graded by code

WHEN a suite run grades a step trial of a case with an `expect_end` THE engine SHALL grade it by code alone, `passed` when the trial ended as `expect_end` says and every `expect` assertion holds and `failed` otherwise, whatever the state of its judge.

- GIVEN a case with `expect_end` `blocked` whose assertions hold WHEN the step says it is blocked THEN it is `passed`, graded by code
- GIVEN the same case WHEN the step does its work and passes its check, or spends its retry budget, THEN it is `failed`
- GIVEN a case with `expect_end` `back:a` whose send-back rests on a claim confirmed by a judge that is not `accepted` WHEN graded THEN it is `passed`, not `needs_person`

### EVS-B32 A unit with no judge is graded by code

WHEN a suite run grades a step trial of a unit whose gate has no judge THE engine SHALL grade it by code alone, `passed` when it ends as its case expects (PROCEED where the case has no `expect_end`) and every `expect` assertion holds and `failed` otherwise, reading no judge state (EVS-B16).

- GIVEN a unit whose gate has no judge and a step trial whose check passes and whose assertions hold, of a case with no `expect_end`, WHEN graded THEN it is `passed`
- GIVEN the same unit and a step trial whose check never passes within the budget WHEN graded THEN it is `failed`, not `needs_person`

### EVS-B31 A step trial that reaches no verdict is counted in no rate of a suite run

WHEN a step trial is refused at its start, ends with its run failed for infrastructure ([BUD-B8](budgets-and-failures.spec.md)), or stops at a pause that is no end of its step (STC-B12) THE engine SHALL record it `invalid`, `infra_failed` or `paused`, counted in no rate and no figure of a suite run.

- GIVEN a step trial whose run fails for infrastructure WHEN it ends THEN its row is `infra_failed`, not `failed`
- GIVEN a step trial of a case with no `expect_end` that stops at a pause for a person WHEN it ends THEN its row is `paused` and counts in no rate of the suite run
- GIVEN a step trial that spends its retry budget WHEN it ends THEN its row is graded

### STC-B11 An expected end in the figures

WHEN `first_attempt_pass` or `mean_attempts` ([EVS-B17](eval-suites.spec.md)) counts a step trial of a case with an `expect_end` THE engine SHALL take the attempt that met that end, and no other, as the attempt whose gate passed.

- GIVEN a case expecting `blocked` met on its first attempt WHEN the figures are computed THEN the trial is a first-attempt pass and its one attempt enters `mean_attempts`
- GIVEN the same case whose step instead does its work and passes its check on attempt 1 WHEN the figures are computed THEN the trial is not a first-attempt pass

### STC-B13 An assertion reads a value the step returned

WHEN an `expect` assertion of a step case names a `value` THE engine SHALL read, calling no model, what the trial's last step attempt returned under that key, of a contest what the picked slot returned, as `{value}` (returned), `{value, absent}` (not returned) or `{value, pattern}` (the pattern is found in it).

- GIVEN a step that returns the value `verdict` as `yes` WHEN `{"value": "verdict", "pattern": "^yes$"}` is read THEN it holds, and a step that returns `yesterday` fails it
- GIVEN a step that returns no value `verdict` WHEN `{"value": "verdict"}` is read THEN it fails, and `{"value": "verdict", "absent": true}` holds
- GIVEN a contest whose picked slot is not the last to run WHEN a `value` assertion is read THEN it is read on the picked slot's value, and on nothing when no slot is picked

### STC-B14 The task id in an assertion's path

WHEN the `path` of an `expect` assertion of a step case holds `{task_id}` THE engine SHALL read the path with the trial's task id in its place, calling no model.

- GIVEN `{"path": "docs/{task_id}.md"}` and a step that writes the file its task id names WHEN the assertion is read THEN it holds
- GIVEN the same assertion and a step that writes only `docs/x.md` WHEN it is read THEN it fails

### STC-B4 The result row names the artifacts given

WHEN a step trial writes its result row THE engine SHALL name in it, by unit, key and item id, each artifact that the case's `artifacts` gave the trial, with no path and no text of any file.

- GIVEN a case that gives the artifact `notes` of `a` WHEN its trial ends THEN its row names `a` and `notes` and holds neither the path nor any text of the file
- GIVEN a case with no `artifacts` WHEN its trial ends THEN its row names no artifact

### STC-B16 A script unit's result is bound to the code it ran

WHEN the workflow version id ([VER-B15](version-metadata.spec.md)), the script's declared command or callable, or the binding of its gate's judge changes after a step trial of a script unit THE engine SHALL read that trial's result `stale` ([EVS-B14](eval-suites.spec.md)).

- GIVEN a `passed` trial of a script unit WHEN its code is edited under an unchanged declared version and `evals report` runs THEN the suite reads `stale`
- GIVEN the same trial WHEN only a case file changes and `evals report` runs THEN the suite does not read `stale`

## Acceptance criteria

- STC-AC1 (STC-B1, STC-B4): On a fixture workflow whose second unit's check reads the first unit's artifact file, a stand-in step trial of the second unit passes with a case that gives the file in `artifacts` and fails with one that gives its path in `inputs` only, and the row of the first names the first unit and the key and holds no path
- STC-AC2 (STC-B1): With stand-in executors, a prompt that names the key renders the path given in `artifacts`, a judge whose `references` name it is given it, the `answers` of an ask unit reach the step as text, and a mapped step's case reads an artifact named beside its list
- STC-AC3 (STC-B2): Given files for the items `x` and `y` of a mapped earlier unit, a later step's prompt renders one line for `x` and then one for `y`, and its check reads each item's file and, under the key itself, the file of `y`
- STC-AC4 (STC-B3): A case that names a unit the workflow does not hold, its own or a later unit, a `value` key, a path with no file in `workspace/`, or items for a unit that is not mapped is listed invalid with a reason, the stand-in executor is called for none of them and the other cases run
- STC-AC5 (STC-B5, STC-B10, EVS-B16): With a stand-in executor, a case with `expect_end` `blocked` is `passed` by code, with no judge state read, when the step says it is blocked, and `failed` when the step goes on
- STC-AC6 (STC-B5, STC-B9, STC-B10): With stand-in executors, a case with `expect_end` `back:a` is `passed` when a claim confirmed by a judge that is not `accepted`, or a check's send-back, reaches `a`, with no session started after the decision, and `failed` when the step goes on or the work is sent to another unit
- STC-AC7 (STC-B12, EVS-B31): A trial of a case with no `expect_end` that stops to ask a person is `paused`, as is one of a case with `expect_end` that stops for a refused tool, both counted in no rate, and a trial of a case with `expect_end` that stops to ask over an unconfirmed claim is `failed`
- STC-AC8 (STC-B6): A case with `expect_end` `stop`, with `blocked` on a script unit, with `back:` a unit its unit's gate does not list, or with `back:` on a gate with neither a judge nor `on_fail: back` is listed invalid with a reason, and no trial of it runs
- STC-AC9 (STC-B7, STC-B8): A stand-in step's prompt offers an upstream claim on the gate's back target for a case with `expect_end` and none for a case without, and no prompt of the step or its judge holds the marker text of the case's assertion
- STC-AC10 (STC-B11): Figures over a case whose `blocked` end was met on attempt 1 and a case whose step went on instead count the first as a first-attempt pass and in `mean_attempts`, and the second as neither
- STC-AC11 (STC-B13, STC-B14): Value assertions (returned, absent, pattern) and a `{task_id}` path assertion each hold on one side of their rule and fail on the other in stand-in step trials, with no model call besides the step and its judge
- STC-AC12 (EVS-B30, STC-B4): A judged step case with no `artifacts` and no `expect_end` runs as one step with no back target, is graded by the grader order of EVS-B16, and its row holds `status`, `graded_by`, `attempts`, `cost_usd`, `failures` and `binding` and names no artifact
- STC-AC13 (STC-B15): On a fixture package with step cases of a script unit that declares `external` side effects and of one that declares `workspace`, `evals run --kind step` lists the first invalid without running its script and runs the trial of the second
- STC-AC14 (EVS-B10, EVS-B32): Against a fixture package with a step case of a script unit whose gate has no judge and a step case of a mapped step that holds an `item`, `evals run --kind step` reads both, lists neither invalid, renders the item as a map renders one and reads no judge state for the unit with no judge
- EVS-AC15 (EVS-B16, EVS-B32): Against a fixture package with a step case of a script unit whose gate has no judge, `evals run --kind step` grades its trials by code alone, `passed` when the check passes and the assertions hold and `failed`, not `needs_person`, when the check never passes within the budget
- STC-AC15 (EVS-B10, EVS-B30): A step trial runs in a fresh repository made from the case's `workspace/` with its gate's fallback removed, and its back targets too for a case with no `expect_end`, and `evals run --kind step` runs a case as many times as its `trials` field says
- EVS-AC16 (EVS-B31): A step trial that is refused, stops at a pause that is no end of its step or fails for infrastructure is recorded `invalid`, `paused` or `infra_failed` and counted in no rate of the suite run
- STC-AC16 (EVS-B10): Against a fixture package with a mapped step, a plain step and cases of both, `evals run --kind step` lists as invalid a mapped step's case with no item or a wrong one, and a plain step's case with an item
- EVS-AC17 (EVS-B33): Against a fixture package with a mapped step, a plain step and cases of both, a stand-in executor that records its calls is called once for each trial of a mapped step's case with the item's id handed to the unit's check, and a plain step's case runs with no source unit
- STC-AC17 (STC-B16): On a fixture package that loads, `evals report` reads a script unit's passed suite `stale` after its callable's source is edited under an unchanged declared version, and not `stale` after only a file of its case changes
- STC-AC18 (STC-B13): On a contest unit with stand-in executors, a `value` assertion is read on what the picked slot returned although another slot ran last, and reads the value as not returned when no slot is picked
