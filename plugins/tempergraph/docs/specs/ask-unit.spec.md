# Ask unit

## Purpose

An ask unit pauses a run to take input from a person and stores the answers as an artifact later steps read ([ADR `ask-unit-takes-a-persons-input-as-an-artifact`](../adr/ask-unit-takes-a-persons-input-as-an-artifact.adr.md), [ADR `new-node-kinds-keep-the-gated-unit`](../adr/new-node-kinds-keep-the-gated-unit.adr.md)). It is LangGraph's `interrupt` for human input, in this engine's form: the pause is in the unit's human node, the answers are validated by rule, and there is no model and no judge, since the person's input is the bar ([research `node-types-against-langgraph`](../research/node-types-against-langgraph.rsrch.md) L11). Questions are declared, or taken from a list an earlier step wrote, such as a discovery step's open questions. An ask differs from an approval (a decision on work) and from a wait (a value from an outside system, checked): its answers are data for later steps. No executor is involved, so it behaves the same on every executor. Workflow authors and people answering runs depend on it; design and build notes are in [research `rationale-carried-from-the-engine-specs`](../research/rationale-carried-from-the-engine-specs.rsrch.md).

## Depends on

- `contracts.spec.md`: workflow fields (CON-B4); a judge's `references` (CON-B7); thread states and decisions (CON-B12)
- `flow-extensions.spec.md`: deadlines (FLX-B8)
- `gate-and-human.spec.md`: intervention row (HUM-B6); what pauses as an escalation (HUM-B7); the blockers of a pause (HUM-B22)
- `independence-guard.spec.md`: a judge's request names no folder of engine state (GRD-B13)
- `overview.spec.md`: paths inside the workspace (OVR-B12)
- `run-detail-document.spec.md`: the pause block of the run detail (RDD-B22)
- `self-improvement.spec.md`: class and side of a cause (SIL-B11)
- `step-values-and-template-keys.spec.md`: template keys (VAL-B8)
- `stop-document.spec.md`: the blockers of a pause in the stop document (STD-B10)
- `worktree-mode.spec.md`: the two workspace modes (WTR-B17)

## Does not own

- How a template renders any key other than `answers`: `step-values-and-template-keys.spec.md`
- What a judge may read besides its prompt: `independence-guard.spec.md`
- How a finding of the loop is judged and filed: `friction-filing-decisions.spec.md`

## Behaviours

### ASK-B5 Declaration

WHEN a unit of kind `ask` is declared THE engine SHALL read its `ask` field ([CON-B4](contracts.spec.md)) as `AskSpec` with exactly one of `questions` (1 to 20 `Question`) and `from` (`questions_from` in Python: an artifact key of a list in the `Question` shape, JSON or a Markdown list with one `name: question` per item); `context` (artifact keys shown with the questions, by pointer); `check` (a pure callable `check(answers)` returning nothing, `True`, `False` or a list of problems); and `deadline_s` and `on_deadline` ([FLX-B8](flow-extensions.spec.md)); each `Question` having a slug `name` (its key in the answers), `text` (a template of at most 500 characters), `kind` (`text`, `choice`, `choices` allowing several, `number`, `bool`, `file` or `url`), `choices` (slugs, for `choice` and `choices`), `required` (default true) and an optional `default` used when the person leaves it out.

- GIVEN an ask with both `questions` and `from` WHEN validated THEN it is refused

### ASK-B6 The answers artifact

WHEN an ask's answer set is complete THE engine SHALL write it to `runs/<workflow>/<thread>/answers/<unit>.json`, which becomes the unit's one artifact `answers` (kind `file`) for checks, and keep each answer as a step value under its question's name, a later step and its judge being given the answers as ASK-B3 says, the gate holding only the built-in answer check and the author's `check`.

- GIVEN a complete set WHEN the unit ends THEN `answers` points at the answers file

### ASK-B7 Placement

WHEN a workflow places an ask THE engine SHALL allow it on the main chain or inside a sub-workflow child (the child's pause is the parent's) and refuse it as a parallel branch, a map item, a contest slot or a council member.

- GIVEN an ask as a map item WHEN validated THEN it is refused

### ASK-B8 Answering

WHEN a person resumes a paused ask THE engine SHALL take `answer:<name>=<value>` decisions (repeatable, [CON-B12](contracts.spec.md)) and `--answers <file>` (a JSON or YAML map), each validated by kind; accept `proceed` only when every required answer has a value or a default; end the run with exit 4 on `stop`; keep the answers each accepted resume set and stay paused until the set is complete and the check passes, a complete set that passes continuing without `proceed`; show in the pause payload ([HUM](gate-and-human.spec.md), kind `input`) each question with its kind, choices, default and whether it is answered, and the exact resume command; and record who answered in the intervention row (`person` or `agent`, [HUM-B6](gate-and-human.spec.md)).

- GIVEN a partial answer, a crash and a resume WHEN the ask is read THEN the answers already accepted are kept

### ASK-B1 Typed answers

WHEN a resume sends an answer its kind refuses THE engine SHALL exit 2 naming what is allowed, write nothing and stay paused.

- GIVEN `env` of kind `choice` (`staging`, `prod`) and `ticket` of kind `text` WHEN a resume sends `answer:env=dev` THEN it exits 2 naming the choices and the run stays paused
- GIVEN `answer:env=staging` WHEN resumed THEN it is stored and the run stays paused for `ticket`
- GIVEN `answer:ticket=PRJ-12` then `proceed` WHEN resumed THEN it is stored, the check runs and the run continues
- GIVEN `proceed` with `ticket` missing and no default WHEN resumed THEN it exits 2 and stays paused
- GIVEN `stop` WHEN resumed THEN it exits 4

### ASK-B2 Questions from a step

WHEN an ask with `from` is entered THE engine SHALL validate the list against the `Question` shape and stop the unit before the pause with a finding naming the item on a malformed list or more than 20 questions, as for a bad map list, and stop it with run exit 4 naming the key when the artifact is missing.

- GIVEN a discovery step that produced `open_questions` and `from: open_questions` WHEN entered THEN the list is validated before the pause

### ASK-B9 A file answer outside the workspace

WHEN a `file` answer names a path outside the workspace THE engine SHALL exit 2 (OVR-B12) and write nothing.

- GIVEN `answer:spec=/etc/passwd` for a `file` question WHEN resumed THEN it exits 2

### ASK-B3 Answers reach a step and its judge as text

WHEN a later step's prompt names `{answers}` ([VAL-B8](step-values-and-template-keys.spec.md)), or the `references` of its gate's judge name `answers` ([CON-B7](contracts.spec.md)), THE engine SHALL put the answers in that session's prompt as text and not as a path, whether the run works in place or in its own worktree: each answer with its question's name and, after an applied deadline, the names that took their default (ASK-B12).

- GIVEN an ask whose question `env` was answered `prod` and a later step naming `{answers}` in a run in its own worktree WHEN the step's session starts THEN its prompt holds `env` and `prod` and no path of the answers file
- GIVEN the same workflow in a run in place WHEN the step's session starts THEN its prompt holds `env` and `prod`
- GIVEN a gate whose judge's `references` name `answers`, in a run in its own worktree WHEN the judge's session starts THEN its prompt holds `env` and `prod`, and its request names no read root that is the state root or a run's folder ([GRD-B13](independence-guard.spec.md))

### ASK-B4 Listed for attention

WHEN `attention` runs with a paused ask THE engine SHALL show the item with kind `input`, the count of unanswered required questions and the resume command.

- GIVEN a paused ask WHEN `attention` runs THEN it shows kind `input`, the unanswered count and the resume command

### ASK-B10 Defaults at a deadline

WHEN `resume <thread> --apply-deadline` is applied after the deadline of a paused ask that declares `on_deadline: defaults` ([FLX-B8](flow-extensions.spec.md)) and its `check` passes on the answers given plus the `default` of each unanswered question that has one THE engine SHALL continue the run past the ask with an `answers` artifact (ASK-B6) holding those answers.

- GIVEN `env` (choice `staging` or `prod`, default `staging`) answered `prod`, `ticket` (text, default `PRJ-0`) and `notify` (bool, optional, default `false`) unanswered, and a `check` that accepts a `ticket` starting with `PRJ-` WHEN the deadline has passed and `resume --apply-deadline` runs THEN the run continues to the next unit and `answers` holds `env` `prod`, `ticket` `PRJ-0` and `notify` `false`
- GIVEN an optional question with no `default` left unanswered and an ask with no `check` WHEN the deadline is applied THEN the run continues and `answers` holds no entry for that question

### ASK-B11 A refused defaulted set keeps the ask open

WHEN `resume <thread> --apply-deadline` is applied after the deadline of a paused ask that declares `on_deadline: defaults` and its `check` refuses the answers given plus the `default` of each unanswered question that has one THE engine SHALL keep the run paused at the ask, as it does for a person's answers (ASK-B8), exiting 3 with the check's problems.

- GIVEN `env` answered `staging`, `ticket` with the default `NONE` and a `check` that accepts only a `ticket` starting with `PRJ-` WHEN the deadline is applied THEN it exits 3 listing the check's problem, the answers file holds only `env` and the intervention row records `deadline`

### ASK-B12 Defaulted answers are marked

WHEN an applied deadline lets the run continue past an ask THE engine SHALL list under `defaulted` in the `answers` artifact the name of each question that took its default.

- GIVEN `env` answered `prod` and `ticket` and `notify` left to their defaults WHEN the deadline lets the run continue THEN `defaulted` lists `ticket` and `notify` and not `env`

### ASK-B13 A list needs defaults for a defaults deadline

WHEN an ask with `from` and `on_deadline: defaults` is entered and its list holds a required question with no `default` THE engine SHALL stop the unit before the pause with run exit 4 and a finding naming that question.

- GIVEN `from: open_questions`, `on_deadline: defaults` and a JSON list whose required question `owner` has no `default` WHEN the ask is entered THEN the run stops with exit 4 naming `owner` and no pause is written
- GIVEN an ask with `from` and `on_deadline: defaults` WHEN it is validated THEN it is accepted, since the list is not known before the ask is entered

### ASK-B14 Answers that cannot be read pause the run

WHEN a step that takes the answers of an answered ask, or a judge that references them (ASK-B3), is about to start and the answers file of ASK-B6 is missing, cannot be read or is not in the form the engine wrote THE engine SHALL pause the run at that unit with kind `escalation` and reason `answers_undelivered` ([HUM-B7](gate-and-human.spec.md)).

- GIVEN an ask answered `prod` for `env`, a step naming `{answers}` and the answers file deleted WHEN the step is reached THEN the run pauses at the step with reason `answers_undelivered`
- GIVEN the same set and an answers file that is not valid JSON WHEN the step is reached THEN the run pauses at the step with the same reason
- GIVEN a step that passed, a judge whose `references` name `answers` and an answers file deleted before the judge is to start WHEN the gate runs THEN the run pauses at the step's unit with the same reason

### ASK-B15 A step or judge whose answers cannot be read starts no session

WHEN the answers of an answered ask cannot be read (ASK-B14) as a step that takes them, or a judge that references them, is about to start THE engine SHALL start no session for it.

- GIVEN a step naming `{answers}` and an answers file deleted WHEN the step is reached THEN no step session and no judge session starts
- GIVEN a step that passed, a judge whose `references` name `answers` and an answers file deleted before the judge is to start WHEN the gate runs THEN no judge session starts

### ASK-B16 The pause names the unit and the answers

WHEN the run pauses with reason `answers_undelivered` THE engine SHALL list in the pause's `blockers` ([HUM-B22](gate-and-human.spec.md)) one entry with criterion `answers`, the ask unit's name as place and a problem that says the answers cannot be read and gives the word `missing`, `unreadable` or `malformed`.

- GIVEN an answers file that was deleted WHEN the run pauses THEN `blockers` holds one entry with criterion `answers`, the ask unit as place and a problem that holds `missing`
- GIVEN an answers file that is not valid JSON WHEN the run pauses THEN the entry's problem holds `malformed`

### ASK-B17 Undelivered answers are a finding of the engine

WHEN a segment of a thread ends at a pause with reason `answers_undelivered` THE loop SHALL make a finding on the paused unit with cause `answers_undelivered`, class `fault`, side `engine` ([SIL-B11](self-improvement.spec.md)) and a fixed remedy that names the run's answers file, and no other cause from that pause.

- GIVEN a thread paused with reason `answers_undelivered` WHEN the invocation exits THEN the findings of the paused unit hold `answers_undelivered` of class `fault` and side `engine` with count 1
- GIVEN a thread whose ask paused for input, was answered and whose step then ran WHEN the invocation exits THEN no finding has cause `answers_undelivered`

### ASK-B18 A key that does not give one ask's answers is refused

WHEN a step's prompt names `{answers}`, or the `references` of its gate's judge name `answers`, and more than one unit before the step outputs `answers`, or `answers` is also the name of a declared input or of a question that an ask unit before the step declares, THE engine SHALL refuse the workflow at validation, naming the step.

- GIVEN an ask that declares a question named `answers` and a later step naming `{answers}` WHEN the workflow is validated THEN it is refused, naming the step
- GIVEN two ask units before a step that names `{answers}` WHEN the workflow is validated THEN it is refused, naming the step
- GIVEN one ask that declares no question named `answers` and a step naming `{answers}` WHEN the workflow is validated THEN it is accepted

## Acceptance criteria

- ASK-AC1 (ASK-B1, ASK-B8, ASK-B9): Every scenario of ASK-B1 holds offline
- ASK-AC2 (ASK-B8, ASK-B6): A partial answer, a crash and a resume keep the answers already accepted
- ASK-AC3 (ASK-B7, ASK-B5, ASK-B2): Validation refuses an ask in every placement ASK-B7 forbids
- ASK-AC4 (ASK-B4, ASK-B3): The monitor's documents show kind `input` with question counts ([RDD](run-detail-document.spec.md))
- ASK-AC5 (ASK-B10): At a passed deadline, `resume --apply-deadline` on an ask with `on_deadline: defaults` continues the run with an `answers` artifact that holds the answers already given and the `default` of each unanswered question that has one
- ASK-AC6 (ASK-B11): When the ask's `check` refuses the answers a deadline would complete, the run stays paused at the ask with exit 3 and the check's problems, and the answers file holds only the answers already given
- ASK-AC7 (ASK-B12): The `answers` artifact of an ask that continued on an applied deadline lists under `defaulted` exactly the questions that took their default
- ASK-AC8 (ASK-B13): An ask with `from` and `on_deadline: defaults` stops before its pause with exit 4, naming the question, when its list holds a required question with no `default`
- ASK-AC9 (ASK-B3): In a fixture run in its own worktree and one in place ([WTR-B17](worktree-mode.spec.md)), each an ask answered with a value that is not its question's default and followed by a step that names `{answers}`, the prompt the stand-in executor receives for the step holds the question's name and that value and no path of the answers file, and a step that copies the value into its artifact writes it; a gate's judge whose `references` name `answers` receives the same text, and its request names no read root that is the state root or a run's folder ([GRD-B13](independence-guard.spec.md))
- ASK-AC10 (ASK-B3): After `resume --apply-deadline` has given an unanswered question its default, the text a following step and its judge receive lists that question among the names that took their default and lists no question that was answered
- ASK-AC11 (ASK-B6): In the runs of ASK-AC9 the unit's artifact `answers` is still the path of the answers file, which holds the value the person gave, and the thread's step values hold that value under the question's name
- ASK-AC12 (ASK-B14, ASK-B15): In a fixture run in its own worktree whose answers file is deleted after the ask ends, in one whose file is not valid JSON and in one whose file is deleted after the step passed, under a judge whose `references` name `answers`, the run pauses at the step's unit with kind `escalation` and reason `answers_undelivered`, no step session starts in the first two and no judge session starts in the third, and no artifact holds a default of a question
- ASK-AC13 (ASK-B16): The stop document of a thread paused as in ASK-AC12 gives `pause.reason` `answers_undelivered` and one `pause.blockers` line with criterion `answers` and the ask unit as place ([STD-B10](stop-document.spec.md)), `status <thread> --detail` gives the same reason and entry ([RDD-B22](run-detail-document.spec.md)), and the problem holds `missing` for the deleted file and `malformed` for the invalid one
- ASK-AC14 (ASK-B17): The findings of a thread paused as in ASK-AC12 hold on its paused unit `answers_undelivered` of class `fault` and side `engine`, with count 1 and a remedy that names the answers file, and no other cause from that pause; those of a run whose answers reached its step hold none
- ASK-AC15 (ASK-B18): Validation refuses the first two workflows of ASK-B18, naming the step, and accepts the third

## Open questions

- Not met yet: ASK-AC3 holds for the placements built so far (a parallel branch and a map item). Owner: engine owner.
