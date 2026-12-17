# Gate and human nodes

## Purpose

The gate only routes. The human node is the single place a run pauses, and only a person answers it. Escalations, spent budgets that ask, approval pauses after a pass, event waits and asks for a person's input all pause in that node, so a resume replays only it under the graph runtime's replay-from-top rule ([ADR `four-nodes-per-unit`](../adr/four-nodes-per-unit.adr.md)); the one other pause is an operator's breakpoint before a step node ([FLX-B10](flow-extensions.spec.md)). People answering pauses, skills and CI depend on the pause kinds, the payload, the decision words and exit 3, which means "a person is needed", never failure ([ADR `exit-codes-as-caller-contract`](../adr/exit-codes-as-caller-contract.adr.md)). Callers are classified from host and CI markers, and a relayed decision counts as a person's only with a person turn in the host ([ADR `classify-callers-by-the-strongest-signal`](../adr/classify-callers-by-the-strongest-signal.adr.md), [ADR `a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence`](../adr/a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence.adr.md)). Why a pause leaves out `proceed` where a map has no list to read is in [ADR `a-pause-leaves-out-proceed-where-a-map-has-no-list-to-read`](../adr/a-pause-leaves-out-proceed-where-a-map-has-no-list-to-read.adr.md).

## Depends on

- `ask-unit.spec.md`: answering (ASK-B8)
- `budgets-and-failures.spec.md`: a usage limit spends no counter (BUD-B17)
- `caller-provenance.spec.md`: the caller block (PRV-B16); where the block is written (PRV-B17)
- `check-chosen-back-target.spec.md`: the back target a check names (CBT-B1)
- `check-contract-and-command-runs.spec.md`: the check record's failing criteria (CHK-B26); the session's call record (CHK-B24)
- `council-unit.spec.md`: no decision (CNL-B13)
- `criterion-cannot-be-met.spec.md`: a check's statement that a criterion cannot be met (CNM-B9)
- `decision-reasons.spec.md`: the operator reason of a decision (CLI-B24)
- `durability-and-resume.spec.md`: durability and resume
- `effort-ladder-and-model-escalation.spec.md`: escalation conditions (LAD-B12)
- `flow-extensions.spec.md`: deadlines (FLX-B8); operator breakpoints (FLX-B10)
- `independence-guard.spec.md`: what the guard discards (GRD-B2, GRD-B3, GRD-B4)
- `judge-and-verdict.spec.md`: an upstream claim is judged on its own (JDG-B9); an unresolved gap (JDG-B13)
- `judge-block-place.spec.md`: a block that names no place in the step's artifact (JBP-B5)
- `judge-unopened-places.spec.md`: a block that rests only on places the judge did not open (JUO-B5)
- `map-unit.spec.md`: what is refused (MAP-B11); the unit a map reads its list from (MAP-B7)
- `not-decided-check-results.spec.md`: a check result that is not decided (NDC-B2)
- `repeated-block-pause.spec.md`: a block that repeats pauses the run (RBP-B1)
- `reruns-and-feedback.spec.md`: feedback (RRN-B14); rulings (RRN-B15); rewind (RRN-B16); rerun (RRN-B17); rerun workspace (RRN-B18)
- `run-outcome.spec.md`: verifier classes (OUT-B10); one class per criterion (OUT-B12)
- `run-settings-and-overrides.spec.md`: snapshot and resume (RST-B26); tool grants (RST-B28); escalation for tool access (RST-B29); grants are tracked (RST-B30)
- `security.spec.md`: scrubbing (SEC-B8)
- `supervision-metrics.spec.md`: touches (SUP-B9); supervision record of a run (SUP-B10)
- `tool-surface-audit.spec.md`: an undeclared tool (TSA-B7)

## Does not own

- The fields of the `pause` record in the run log: `run-events.spec.md`
- The facts of a pause for a command killed at its limit, and what `retry` does there: `killed-commands.spec.md`
- The pause for a command whose wait for the machine's turn was spent, and what `retry` does there: `command-turns.spec.md`

## Behaviours

### HUM-B1 Interrupt first

WHEN a paused run is resumed THE human node SHALL re-execute from its top, with nothing before the interrupt logging, spending or writing.

- GIVEN a paused run WHEN it is resumed THEN no record is written and no session starts before the decision is applied

### HUM-B2 Exit 3 with payload

WHEN the human node interrupts THE engine SHALL print the payload (`kind`, `unit`, `item`, `reason`, the produced and missing artifacts, the `rubric`, the allowed `decisions` and the exact `resume_command`) and exit 3.

- GIVEN an escalation WHEN the human node interrupts THEN the process prints the payload with a resume command that `resume` accepts and exits 3

### HUM-B7 What pauses as an escalation

WHEN a gate meets an unresolved gap ([JDG-B13](judge-and-verdict.spec.md)), a workflow escalation rule, a check FAIL marked environmental, a check result `MAYBE` that takes the environmental or the person route (NDC-B2), a block that names no place in the step's artifact (JBP-B5), a block that rests only on places the judge did not open (JUO-B5), a failed or blocked attempt with cause `tool_access`, an upstream claim the judge could neither confirm nor refute ([JDG-B9](judge-and-verdict.spec.md)) or one on a gate with no judge, a defect attributed outside the allowed targets, a council with no decision and `on_no_decision: escalate` ([CNL-B13](council-unit.spec.md)), or a wait or ask past its deadline applied with `escalate` ([FLX-B8](flow-extensions.spec.md)) THE gate SHALL pause with kind `escalation`.

- GIVEN an attempt that was refused the `shell` tool WHEN its gate decides THEN the run pauses with kind `escalation` and the payload lists the refused names and the `--grant` or `--allow-command` that fixes each ([RST-B28, RST-B29, RST-B30](run-settings-and-overrides.spec.md))
- GIVEN a check FAIL marked environmental WHEN the gate decides THEN no retry runs and the run pauses with kind `escalation`
- GIVEN a gate with no judge whose check returns `MAYBE` WHEN the gate decides THEN no retry runs and the run pauses with kind `escalation`

### HUM-B8 What pauses as budget

WHEN a gate set to `ask` has its retry or loop budget spent, or a model escalation's conditions hold at a stage that offers it ([LAD-B12](effort-ladder-and-model-escalation.spec.md)) THE gate SHALL pause with kind `budget`.

- GIVEN `on_budget_spent: ask` and retries spent WHEN the gate decides THEN the run pauses with kind `budget`
- GIVEN an escalation offer WHEN the run pauses THEN the payload carries the evidence and `resume --escalate`

### HUM-B9 What pauses for approval

WHEN a gate with `approval`, or a step the operator named with the approval option, passes, or a gate with criteria verified by `person` passes THE gate SHALL pause with kind `approval`; for a sign-off the payload's `rubric` lists those criteria with each `role` and `question`, and `resume --criterion <id>=signed|declined` records a status per criterion ([OUT-B10, OUT-B12](run-outcome.spec.md)).

- GIVEN a sign-off criterion `c7` WHEN its gate passes THEN the run pauses and `resume --criterion c7=signed` records `c7` signed

### HUM-B10 Waits, asks and breakpoints

WHEN a `wait` unit, an `ask` unit ([ASK](ask-unit.spec.md)) or an operator's `--pause-before` ([FLX-B10](flow-extensions.spec.md)) is reached THE engine SHALL pause with kind `event_wait`, `input` or `breakpoint`.

- GIVEN an `ask` unit WHEN it is reached THEN the run pauses with kind `input`

### HUM-B14 What pauses for a usage limit

WHEN a session of an attempt ends not ok with `usage_limit` true ([BUD-B17](budgets-and-failures.spec.md)) THE gate SHALL pause with kind `escalation` and reason `usage_limit`, giving the payload `usage_limit_resets_at` as the session returned it (null when it reported none) and a resume command that carries no `--decision`.

- GIVEN a step session that ends not ok with `usage_limit` true and a reset instant WHEN its gate decides THEN the process exits 3 and the payload has kind `escalation`, reason `usage_limit` and that instant as `usage_limit_resets_at`
- GIVEN a session ended by the usage limit whose executor reported no reset instant WHEN its gate decides THEN the payload's `usage_limit_resets_at` is null
- GIVEN a thread paused for a usage limit WHEN its payload is printed THEN its resume command names the thread and carries no `--decision`

### HUM-B11 What never pauses

WHEN an infra failure ends an attempt, or the self-improvement workflow runs THE engine SHALL not pause ([BUD](budgets-and-failures.spec.md)).

- GIVEN infra tries spent WHEN the run ends THEN it exits 5 and no pause is recorded

### HUM-B12 Decisions

WHEN a resume carries a decision THE human node SHALL apply `proceed` (accept and go on without rerunning step, judge or gate; feedback reaches the next unit once as notes), `retry` (the step runs again with a fresh retry budget; feedback reaches the step and its judge once), `back:<unit>` (to a listed earlier unit; feedback becomes that visit's reason; the pair's loop budget resets), `rewind:<unit>` (to any unit completed on the path, cleared as a trip back, no loop budget charged, counted against the human cap, [RRN-B16](reruns-and-feedback.spec.md)), `stop` (exit 4, feedback recorded locally as the cause), `event:<name>=<value>` (only at a wait) or `answer:<name>=<value>` (only at an ask or a council's no-decision pause, validated by the question's kind, [ASK-B8](ask-unit.spec.md)).

- GIVEN `resume --decision back:plan --feedback "wrong api"` WHEN applied THEN `plan` runs with "wrong api" as its visit reason
- GIVEN `--feedback x --ruling` WHEN applied THEN the ruling is shown to every later attempt of the units it applies to and to their judges until revoked ([RRN-B14, RRN-B15](reruns-and-feedback.spec.md))
- GIVEN a resume with `--set` WHEN applied THEN the run settings change for the rest of the run ([RST-B26](run-settings-and-overrides.spec.md))

### HUM-B27 A pause leaves out the decision that goes on to a map with no list

WHEN a gate pauses with kind `escalation`, `budget` or `approval` at a unit that a map names as the source of its list ([MAP-B7](map-unit.spec.md)) and the unit has published no value of the name that map reads THE engine SHALL leave `proceed` out of the decisions the pause offers, in its payload, in its resume command and in the stop document's `pause`.

- GIVEN a unit `a` that a map names as the source of its list, with its retries spent and no value published WHEN its gate pauses with kind `budget` THEN the decisions are `retry`, the gate's back targets and `stop`, and the resume command and the stop document's `pause` hold no `proceed`
- GIVEN the same unit with the value published WHEN its gate pauses at an approval THEN the decisions hold `proceed`
- GIVEN a unit that no map names as a source, with its retries spent and nothing published WHEN its gate pauses with kind `budget` THEN the decisions hold `proceed`

### HUM-B3 Several pending gates

WHEN a resume names no unit while two gates of a parallel block are pending THE engine CLI SHALL refuse it with exit 2, listing each gate and its exact command; a resume with `--unit <name>` answers that gate and the other stays pending.

- GIVEN two pending gates WHEN `resume --decision proceed` runs THEN it exits 2 listing both
- GIVEN `--unit a` WHEN it runs THEN `a` is answered and `b` is still pending
- GIVEN two `--decision` options that are not both `answer:` words WHEN they are given THEN the resume is refused

### HUM-B4 Wait is not passable by word

WHEN a run paused at a wait is resumed THE engine SHALL accept only an `event:<name>=<value>` that the wait's pure `check(value)` accepts, storing the value as an artifact, or `stop`; anything else exits 2, writes nothing and leaves the run waiting.

- GIVEN a wait on `approved` WHEN `proceed` is sent THEN it exits 2 and the run still waits
- GIVEN that wait WHEN `event:approved=yes` passes the check THEN the value is stored and the run continues
- GIVEN that wait WHEN `event:approved=maybe` fails the check THEN it exits 2 and the run still waits
- GIVEN that wait WHEN `stop` is sent THEN the run exits 4

### HUM-B5 Approval is not friction

WHEN a passing gate pauses for approval THE engine SHALL keep the recorded verdict PROCEED, not count the pause as an escalation, and not count a rework there as a retry burst for self-improvement.

- GIVEN a passing gate with `approval` WHEN the run pauses THEN the verdict is PROCEED and the escalation count is unchanged

### HUM-B6 Intervention row

WHEN a resume is accepted THE engine SHALL append one ledger row before the graph runs, with a random id, the `Caller` of the resume with its kind, decider and relay evidence ([PRV-B16, PRV-B17](caller-provenance.spec.md)), the touch classes it counts as ([SUP-B9](supervision-metrics.spec.md)), the pause kind, the decision, the seconds the pause waited, whether feedback was given and whether as a ruling, the setting keys changed, the grants given (unit and capability names) and a cause word from metadata only.

- GIVEN an infra re-open WHEN its row is written THEN its caller kind is `engine`
- GIVEN an event value delivered by a pipeline WHEN its row is written THEN it carries the pipeline's caller
- GIVEN an agent's resume WHEN reports count interventions THEN it is counted apart from a person's

### HUM-B13 Refused decisions

WHEN a decision is not valid for the thread state ([DUR](durability-and-resume.spec.md)), names `back` to a unit the gate does not list, would take a person's retries and rewinds above the human cap (default 100), or rewinds to a unit not completed on the path ([RRN-B16, RRN-B17, RRN-B18, RRN-B14, RRN-B15](reruns-and-feedback.spec.md)) THE engine CLI SHALL exit 2 and write nothing.

- GIVEN `back:deploy` where the gate lists only `plan` WHEN resumed THEN it exits 2
- GIVEN 100 retries by a person WHEN the 101st is sent THEN it exits 2

### HUM-B15 A failed check goes back when the gate declares it

WHEN a gate that has no judge and declares `on_fail: back` meets a check FAIL that carries findings and is not marked environmental THE gate SHALL send the run back with no retry to the back target that [CBT-B1](check-chosen-back-target.spec.md) gives, giving the target the findings as the reason of its visit, unless a statement of the check (CNM-B9) or a block that repeats ([RBP-B1](repeated-block-pause.spec.md)) pauses the run.

- GIVEN a script unit whose gate has no judge, `on_fail: back` and the back target `a` WHEN its check fails with two findings THEN the run goes back to `a`, the visit of `a` has the two findings as its reason and the script unit is not retried
- GIVEN the same gate WHEN its check fails with a result marked environmental ([BUD-B11](budgets-and-failures.spec.md)), or with a finding and a statement that a criterion cannot be met (CNM-B9), THEN the run is not sent back and pauses with kind `escalation`
- GIVEN the same gate WHEN its check fails with no finding THEN the unit retries as a gate with `on_fail: retry` does

### HUM-B16 The reason of the visit holds the findings, numbered

WHEN a gate sends the run back with the findings of its check THE engine SHALL give the target one line for each failing finding as the reason of its visit, numbered from 1 in the order the check returned them, holding the finding's criterion, place, message and fix and nothing else.

- GIVEN a first finding with a criterion, a place, a message and a fix, and a second with a criterion and a message only WHEN the gate sends the run back THEN the reason holds two numbered lines, the first with all four parts and the second with its two
- GIVEN a check that returned one passing finding and one failing finding WHEN the gate sends the run back THEN the reason holds the failing finding alone, numbered 1

### HUM-B17 The loop budget bounds the trips back

WHEN a gate that declares `on_fail: back` meets a failing check after the run has gone back to the target it would go to as many times as the gate's loop budget allows THE gate SHALL apply its `on_budget_spent` instead of sending the run back, the pause of an `ask` showing the findings left ([BUD-B8](budgets-and-failures.spec.md)), except where a statement of the check (CNM-B9) or a block that repeats has paused the run first ([RBP-B1](repeated-block-pause.spec.md)).

- GIVEN `loop_budget: 1`, `on_budget_spent: ask` and a check that fails on the first pass with a finding of the criterion `c1` and on the second with a finding of `c2` WHEN the second failure is decided THEN the run pauses with kind `budget` and the pause lists the findings of the second failure
- GIVEN `on_budget_spent: stop` and the same failures WHEN the second failure is decided THEN the run stops with exit 5
- GIVEN `loop_budget: 1` and a check that fails on the first pass and passes after the trip back WHEN the second pass is decided THEN the run goes on and nothing pauses

### HUM-B18 What is refused

WHEN a workflow is validated THE engine SHALL refuse `on_fail: back` on a gate that has a judge, on a map's gate ([MAP-B11](map-unit.spec.md)), and on a gate that lists no back target.

- GIVEN `on_fail: back` on a gate with a judge WHEN the workflow validates THEN it is refused with its own finding code
- GIVEN `on_fail: back` on a map's gate WHEN the workflow validates THEN it is refused with its own finding code
- GIVEN `on_fail: back` on a gate with no judge and no back target WHEN the workflow validates THEN it is refused with its own finding code, and with one or two back targets that are earlier units it validates

### HUM-B19 The intervention row holds what the decision answered

WHEN a resume that carries a decision at a pause is accepted THE engine SHALL put on its ledger row the pause's `item` (`none` for no item) and `answered`: `check`, `failed` ([CHK-B26](check-contract-and-command-runs.spec.md)) and `environmental` of the last check record, and `blockers`, `gap`, `guard` and `claim` of the last judgement record, of the unit and item in the visit that paused, each `not recorded` when the log holds none and `claim` `none` for no claim.

- GIVEN a map paused at its item `i2` whose last check result for that item was a FAIL naming the criteria `c1` and `c2`, answered `proceed`, WHEN the row is written THEN it holds `item` `i2`, `check` `FAIL`, `failed` `c1` and `c2` and `environmental` false
- GIVEN a unit with no items whose last judgement named the blocker `c3`, raised the gap flag and claimed the unit `a`, and whose visit holds no check record, answered `back:a`, WHEN the row is written THEN it holds `item` `none`, `blockers` `c3`, `gap` true, `claim` `a` and `check` `not recorded`
- GIVEN a check finding whose message holds a canary word WHEN the row of the decision is written THEN the row holds the canary in no field

### HUM-B20 The resume command of a pause names the reason option

WHEN the engine prints the resume command of a pause at which a decision is allowed THE engine SHALL name in it the option `--reason` and the six operator reasons of [CLI-B24](decision-reasons.spec.md).

- GIVEN an escalation WHEN the process exits 3 THEN the payload's resume command names `--reason`, `engine_defect`, `judge_error`, `environment`, `plan`, `request` and `other`
- GIVEN a pause for a usage limit, whose resume command carries no `--decision`, WHEN the process exits 3 THEN its resume command names no `--reason`

### HUM-B21 An environmental escalation lists the failing findings

WHEN a gate meets a check FAIL marked environmental THE gate SHALL list in the pause's `blockers` each finding of the check with status `fail`, in the order the check returned them, as an entry of `criterion` (`check` when the finding names none), `place`, `problem` (the finding's message) and `fix`, and one entry of criterion `check` and problem `check FAIL` when no finding has that status.

- GIVEN a check marked environmental that returns a failing finding of the criterion `a`, a passing finding and a failing finding that names no criterion WHEN the gate decides THEN the run pauses with kind `escalation` and reason `environmental`, no retry is spent, and `blockers` holds two entries, the first for `a` and the second for `check`, each with its place, problem and fix
- GIVEN the same check on the gate of a script unit WHEN the gate decides THEN the pause lists the same two entries

### HUM-B22 A pause shows at most 20 blockers, each bounded

WHEN a gate pauses a run THE gate SHALL put in the payload's `blockers` at most the first 20 blockers, each text field scrubbed ([SEC-B8](security.spec.md)), its lines kept, and cut to 1000 characters with a final `…` when longer, and in `blockers_left_out` the number of blockers it left out, 0 when none.

- GIVEN a check marked environmental that returns 25 failing findings WHEN the gate decides THEN `blockers` holds the first 20 in the check's order and `blockers_left_out` is 5
- GIVEN the same check with 20 failing findings WHEN the gate decides THEN `blockers` holds all 20 and `blockers_left_out` is 0
- GIVEN a judge that grades a blocker criterion UNVERIFIABLE with 1500 characters of evidence that hold a token matching an API key pattern WHEN the gate pauses THEN the blocker's `problem` is 1000 characters long, ends in `…` and holds no part of the token

### HUM-B23 A pause on a discarded judgement names what broke the guard

WHEN a gate pauses with a reason that begins `guard:` because the guard discarded a judgement ([GRD-B2, GRD-B3, GRD-B4](independence-guard.spec.md)) THE gate SHALL give the payload `guard`: `reason` (`outside_call`, `same_session` or `workspace_changed`) and, for `outside_call`, `tool` (the tool's name, null for a call with no name), `subagent` (true when a subagent made the call) and, for a shell call, `prefix` as HUM-B25 gives it.

- GIVEN a judge that called a tool outside its view set WHEN the gate pauses THEN the reason begins `guard:` and `guard` holds `reason` `outside_call`, the tool's name and `subagent` false
- GIVEN a judge that ran a shell command that no declared command prefix starts WHEN the gate pauses THEN `guard` holds `prefix` `undeclared`
- GIVEN a judge session that reused the step's session id WHEN the gate pauses THEN `guard` holds `reason` `same_session` and no `tool`, `subagent` or `prefix`

### HUM-B24 A refused name is classed from the session's call record

WHEN the gate lists a refused name that is not an `undeclared_tool` (TSA-B7: a tool whose capability the step does not declare, a shell or skill call excepted) THE gate SHALL give its `tool_access` entry the `class` of the first call of that name in the session's call record (CHK-B24) that did not succeed: `outside_workspace` or `inside_workspace` for a path outside or inside the workspace, `command` for a shell call, `unclassified` for any other call or when the record holds none.

- GIVEN a read refused on a path outside the workspace, whose failed call the session's record holds WHEN the gate pauses THEN the entry's `class` is `outside_workspace`
- GIVEN a read refused on a path inside the workspace, whose failed call the record holds WHEN the gate pauses THEN the entry's `class` is `inside_workspace`
- GIVEN a refused name of which the record holds no failed call WHEN the gate pauses THEN the entry's `class` is `unclassified`

### HUM-B25 An entry holds the path class or the matched prefix

WHEN the gate classes a refused name from a call that has a path or is a shell call THE gate SHALL give its entry `path_class` (`outside` or `inside`) for the path, or `prefix` for the shell call: the longest declared command prefix that starts the call's command line as whole words, or `undeclared` when none does.

- GIVEN a read refused on a path outside the workspace WHEN the gate pauses THEN the entry's `path_class` is `outside`
- GIVEN a refused shell call whose command line starts with `make test` and a step that declares the prefixes `make` and `make test` WHEN the gate pauses THEN the entry's `prefix` is `make test`
- GIVEN a refused shell call whose command line starts with no declared prefix WHEN the gate pauses THEN the entry's `prefix` is `undeclared`

### HUM-B26 No path or command text of a refused call is written

WHEN the gate writes a `tool_access` entry or a `guard` THE gate SHALL put in it, in the payload and in the `pause` record, no path and no command text beyond a declared command prefix.

- GIVEN a refused read of a file outside the workspace and a refused shell call with arguments WHEN the payload and the `pause` record are written THEN neither holds the path, the arguments or any word of the command line that no declared prefix holds

## Acceptance criteria

- HUM-AC1 (HUM-B1): A source test asserts the interrupt is the first statement of the human node
- HUM-AC2 (HUM-B2, HUM-B7, HUM-B8, HUM-B9, HUM-B10): Each pause kind exits 3 with a payload holding a working resume command
- HUM-AC3 (HUM-B4): Every scenario of HUM-B4 holds
- HUM-AC4 (HUM-B6): Agent resumes, by caller kind and decider, are counted apart from a person's in every report ([SUP-B10](supervision-metrics.spec.md))
- HUM-AC5 (HUM-B11): No infra failure and no self-improvement run produces a pause
- HUM-AC6 (HUM-B12): Each decision word has the effect HUM-B12 states, tested on a fixture run
- HUM-AC7 (HUM-B3): A resume without `--unit` at two pending gates exits 2 listing both, and with `--unit` answers only that gate
- HUM-AC8 (HUM-B5): An approval pause leaves the verdict PROCEED and adds no escalation
- HUM-AC9 (HUM-B13): Each refused decision of HUM-B13 exits 2 and leaves the thread unchanged
- HUM-AC10 (HUM-B14): A fixture run whose stand-in executor ends a step session not ok with `usage_limit` true and a reset instant exits 3 with a payload of kind `escalation`, reason `usage_limit` and that instant as `usage_limit_resets_at`, whose resume command carries no `--decision`; a fixture whose judge session ends the same way pauses with the same kind and reason; and a fixture whose executor reported no reset instant has `usage_limit_resets_at` null
- HUM-AC11 (HUM-B15, HUM-B16): An engine fixture with a script unit whose check fails once with two findings sends the run back to the declared target with the two findings, numbered, as the reason of its visit, and does not retry the script unit; a check marked environmental pauses with kind `escalation` and sends nothing back; a check that fails with a finding and states a criterion that cannot be met pauses with the reason `cannot_be_met`, sends nothing back and spends no retry; a check that fails with no finding retries
- HUM-AC12 (HUM-B17): The same fixture with a check that fails on the first pass with a finding of one criterion and on the second with a finding of another pauses with kind `budget` showing the findings of the second failure under `ask` and stops with exit 5 under `stop`, a check that passes after the trip back leaves the run unpaused, and a check whose second failure also states a criterion that cannot be met pauses with the reason `cannot_be_met` and not with kind `budget`, under `ask` and under `stop`
- HUM-AC13 (HUM-B18): Each refusal of HUM-B18 has a fixture that fails validation with its own finding code, and a gate with no judge and one earlier back target, and one with two, validate
- HUM-AC14 (HUM-B19): A fixture run paused at a map's item whose last check result is a FAIL of two criteria and answered `proceed` leaves a ledger row with that `item`, `check` `FAIL`, the two `failed` ids and `environmental`; a fixture pause whose last judgement holds blockers, the gap flag and a claim leaves `blockers`, `gap`, `guard` and `claim`; a visit with no check record leaves `not recorded` for the check facts and a judgement with no claim leaves `claim` `none`; and a canary in a check finding's message is in no field of the row
- HUM-AC15 (HUM-B20): A fixture escalation prints a payload whose resume command names `--reason` and the six words, and a fixture pause for a usage limit prints one that names no `--reason`
- HUM-AC16 (HUM-B21): A fixture check marked environmental that returns a failing finding of a named criterion, a passing finding and a failing finding with no criterion pauses the gate of a step and the gate of a script unit with kind `escalation` and reason `environmental`, spends no retry and lists in `blockers` two entries in the check's order, the second with the criterion `check`, each with its place, problem and fix
- HUM-AC17 (HUM-B22): A fixture check that returns 25 failing findings leaves a payload whose `blockers` holds the first 20 and whose `blockers_left_out` is 5, one that returns 20 leaves `blockers_left_out` 0, and a fixture judge whose UNVERIFIABLE blocker has 1500 characters of evidence with a planted API key pattern leaves a `problem` of 1000 characters that ends in `…` and holds no part of the key
- HUM-AC18 (HUM-B23): A fixture judge that calls a tool outside its view set leaves a payload whose reason begins `guard:` and whose `guard` holds `outside_call`, the tool's name and `subagent` false; one that runs a shell command no declared prefix starts has `prefix` `undeclared`; and one whose session id equals the step's has `same_session` and no tool
- HUM-AC19 (HUM-B24, HUM-B25, HUM-B26): A fixture session with one read refused outside the workspace leaves a payload entry of class `outside_workspace` and `path_class` `outside`, one refused inside it `inside_workspace` and `inside`, a refused shell call `command` with the longest declared prefix its command line starts with or `undeclared`, and a refused name of which the session's record holds no failed call `unclassified`; neither the payload nor the `pause` record holds a path or a command text beyond the prefix
- HUM-AC20 (HUM-B27): A fixture whose map reads the value `v` of the unit `a` and whose `a` has its retry budget spent with `v` not published pauses with kind `budget` and a payload whose decisions are `retry`, the gate's back targets and `stop`, whose resume command names no `proceed` and whose stop document holds the same decisions in `pause`; the same fixture paused at the approval of `a` with `v` published, and a fixture whose unit no map names, paused at its spent budget with nothing published, offer `proceed`
