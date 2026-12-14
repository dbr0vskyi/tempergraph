# Step values and template keys

## Purpose

Steps hand work on as files ([PRM-B14](prompt-rendering.spec.md)), but a workflow also needs short values: a route, a gap list, a release-track mark, a story line, a tests-passed claim, handed on from a first step and routed on. This spec adds the `value` artifact kind and lists the template keys a prompt may name: the engine keys, the declared inputs, and the pointers of earlier artifacts. A template never receives an earlier artifact's content, the answers of an ask unit apart ([ASK-B3](ask-unit.spec.md)); it receives where it is or, for a value, the value itself, and the step reads what the pointer names with its own tools. A value is a claim like any other step output: the engine only parses and bounds it, and a check ties it to the evidence. Workflow authors, the prompt renderer and the prompt audit ([PRA](prompt-audit.spec.md)) depend on it; design notes are in [research `rationale-carried-from-the-engine-specs`](../research/rationale-carried-from-the-engine-specs.rsrch.md).

## Depends on

- `ask-unit.spec.md`: the answers of an ask unit render as text (ASK-B3)
- `budgets-and-failures.spec.md`: trip back clears (BUD-B4)
- `check-contract-and-command-runs.spec.md`: check contract and command runs
- `compiler-and-flow.spec.md`: order and routes (CMP-B10)
- `contracts.spec.md`: template grammar (CON-B8)
- `finalizer-contract.spec.md`: finalizer contract
- `map-unit.spec.md`: map unit
- `overview.spec.md`: state merged under a stable thread (OVR-B9)
- `prompt-rendering.spec.md`: output contract (PRM-B11); what a retry is given (PRM-B5)
- `run-events.spec.md`: the envelope of a run-log record (EVT-B8)
- `run-settings-and-overrides.spec.md`: run settings and overrides
- `script-units-and-hybrid-steps.spec.md`: script units and hybrid steps
- `subworkflow-unit.spec.md`: a child's key in a template (SWF-B12)
- `thread-continuation.spec.md`: the adjustment that a template and a judge read (CTN-B14)

## Does not own

- What a judge's prompt holds besides a value: `judge-and-verdict.spec.md`
- What the adjustment holds and how a check and the finalizer read it: `thread-continuation.spec.md`
- How many retries a visit has: `budgets-and-failures.spec.md`
- The rung an attempt that fails its output contract runs at: `effort-ladder-and-model-escalation.spec.md`

## Behaviours

### VAL-B5 The value artifact kind

WHEN a `produces` entry declares kind `value` THE engine SHALL take one line of text, set by the step's `ARTIFACT <key>: <text>` line ([PRM-B11](prompt-rendering.spec.md)) or by a script's result ([SCR](script-units-and-hybrid-steps.spec.md)), scrubbed before it is stored, with optional `choices` (allowed values compared after trimming and lower-casing), optional `pattern` (a full-match rule for the trimmed value), `max_chars` (default 500; VAL-B10), `overflow` (`fail`, the default, or `keep`; VAL-B11) and `optional` (default false; a missing optional value is not a failure of the built-in output contract), a `produces` entry being either an `ArtifactKind` name or this entry, and `choices` with `pattern`, an invalid pattern, or an `overflow` of any other word, a validation error.

- GIVEN `choices` and `pattern` both set WHEN validated THEN it is refused
- GIVEN an `overflow` of `clip` WHEN validated THEN it is refused

### VAL-B6 Storing a value

WHEN a step's output is read for a value THE engine SHALL store the trimmed, lower-cased match of `choices` (`ARTIFACT route: plan` and `ARTIFACT route: Plan ` both give `values.route = "plan"` for `choices: [plan, discovery]`), record `value_invalid: <key>` and store nothing for a value outside the rule, record `value_missing: <key>` for a required value with no line, and never default an absent value, which every reader reads as absent, a switch whose predicate finds it absent free to take its default arm ([CMP-B10](compiler-and-flow.spec.md)) and a check deciding whether absence fails the step.

- GIVEN `ARTIFACT route: maybe` with `choices: [plan, discovery]` WHEN read THEN no value is stored and the step records `value_invalid: route`
- GIVEN no line for a required value WHEN read THEN the step records `value_missing: route`

### VAL-B10 A value over its size is refused

WHEN a step ends with a value of more than `max_chars` characters, counted once the value is trimmed and scrubbed, and its entry does not declare `overflow` `keep` THE engine SHALL refuse the value, storing nothing under its key and failing the attempt's built-in output contract with a finding that names the key, the size written and the size allowed, which a retry is given ([PRM-B5](prompt-rendering.spec.md)).

- GIVEN `max_chars` 100 and no `overflow` WHEN a step ends with a value of 101 characters THEN nothing is stored under its key and the next attempt is told the key, 101 and 100
- GIVEN the same entry WHEN a step ends with a value of exactly 100 characters THEN the whole value is stored and no finding is made
- GIVEN an `optional` value declared the same way WHEN a step ends with 101 characters of it THEN it is refused as a required value is
- GIVEN the same entry, with no `choices` WHEN the step's first prompt is rendered THEN the line that asks for the value states the 100 characters allowed, and the line for a value kept whole (VAL-B11) or one with `choices` states no size

### VAL-B11 A value kept whole

WHEN a step ends with a value of more than `max_chars` characters and its entry declares `overflow` `keep` THE engine SHALL store the whole value, trimmed and scrubbed as every value is, and fail no attempt for its size.

- GIVEN `max_chars` 100 and `overflow` `keep` WHEN a step ends with a value of 250 characters THEN all 250 characters are stored under its key and the attempt does not fail for its size
- GIVEN `overflow` `keep` and a `pattern` that those 250 characters do not match WHEN the step ends THEN nothing is stored and `value_invalid` is recorded for the key (VAL-B6)

### VAL-B12 An over-size value is in the run log

WHEN a step ends with a value of more than `max_chars` characters THE engine SHALL write a `value_overflow` record, on the envelope of [EVT-B8](run-events.spec.md), that holds the key, `chars` (the size written), `max_chars` (the size allowed) and `outcome` (`failed` when VAL-B10 refused the value, `kept` when VAL-B11 kept it whole), and holds no text of the value.

- GIVEN `max_chars` 100 and no `overflow` WHEN a step ends with a value of 101 characters THEN one `value_overflow` record holds its key, 101, 100 and `failed`, and none of its text
- GIVEN `max_chars` 100 and `overflow` `keep` WHEN a step ends with a value of 250 characters THEN one record holds its key, 250, 100 and `kept`
- GIVEN a value of exactly 100 characters under `max_chars` 100 WHEN the step ends THEN no `value_overflow` record is written

### VAL-B7 Where values are read

WHEN a value is read THE engine SHALL give it to route and switch predicates as `state.values[unit][key]`, to checks as `ctx.values` ([CHK](check-contract-and-command-runs.spec.md)), to templates as `{key}`, to judges as one quoted line for a `references` or `subject` entry naming it, to the finalizer as `FinalizerContext.values` ([FIN](finalizer-contract.spec.md)), and to people and tools through `facts` and the status and detail documents; keep values in a per-unit state channel (OVR-B9) cleared with the unit's other artifacts by a trip back to or past it ([BUD-B4](budgets-and-failures.spec.md)); and key a map item's values by item ([MAP](map-unit.spec.md)).

- GIVEN a trip back past a unit WHEN its values are read THEN they are absent

### VAL-B13 A judge reads a value whole

WHEN a judge's `references` or `subject` entry names a value THE engine SHALL give the judge the whole stored value, with no part of it cut.

- GIVEN a value of 250 characters kept whole under `max_chars` 100 and a judge whose `subject` names it WHEN the judge's prompt is rendered THEN the prompt holds all 250 characters of the value
- GIVEN a value of exactly 100 characters under `max_chars` 100 and a judge whose `references` names it WHEN the judge's prompt is rendered THEN the prompt holds all 100 characters of the value

### VAL-B14 The size of each value a prompt holds is in the run log

WHEN a step's or a judge's session starts THE engine SHALL write on its `attempt_start` record ([EVT-B16](run-events.spec.md)) `input_chars`, the number of characters that its prompt holds for each key of a value it names, empty when it names none, and no text of any value.

- GIVEN a step whose template names the values `a` of 120 characters and `b` of 40 WHEN its session starts THEN its `attempt_start` holds `input_chars` with `a` 120 and `b` 40
- GIVEN a judge whose `references` name the value `a` and whose `subject` names the value `c` of 250 characters kept whole over its `max_chars` of 100 (VAL-B11) WHEN its session starts THEN its `attempt_start` holds `a` and `c` 250
- GIVEN a session whose prompt names no value WHEN it starts THEN its `attempt_start` holds an empty `input_chars`

### VAL-B8 Template keys

WHEN a template field `{name}` ([CON-B8](contracts.spec.md)) is rendered THE renderer SHALL look it up in this order: an engine key (`task_id`, `thread_id`, `workflow`, `unit`, `attempt`, `visit`, `branch`, `base`, `workdir` as the absolute workspace path, `run_label`, `adjustment` as VAL-B15 says); an item key in map items only (`item_id`, `item_index` 1-based, `item_count`, and `item`, the item's text up to 4,000 characters); a declared input (a workflow with no parameters has the one input `request`, the whole start request); a setting `settings.<name>` ([RST](run-settings-and-overrides.spec.md)); an earlier artifact a unit before this one produces (a `file` key renders its path relative to `workdir`, the `answers` of an ask unit excepted ([ASK-B3](ask-unit.spec.md)); `url`, `wiki_page`, `tracker_issue` and `pull_request` their URL or id; `value` the value; a key the step of a map before this one produces, as VAL-B9 says); and `<unit>.<key>`, a key a sub-workflow unit before this one exposes, rendered the same way ([SWF-B12](subworkflow-unit.spec.md)); render nothing else, no file content, judge text or fact; and SHALL refuse at validation a field naming none of these, an input or artifact named like an engine or item key (`reserved-key`), and an item key outside a map.

- GIVEN an input named `workdir` WHEN validated THEN it is refused `reserved-key`
- GIVEN an artifact named `adjustment` WHEN validated THEN it is refused `reserved-key`
- GIVEN `{item_id}` in a template outside a map WHEN validated THEN it is refused

### VAL-B1 Route on a value

WHEN a switch's predicate reads a value THE engine SHALL take the arm the value names and record it on the `route` record, and take the default arm when the value is absent.

- GIVEN a triage step producing `route` (`choices: [plan, discovery]`) WHEN it writes `ARTIFACT route: plan` THEN the switch takes `plan` and its `route` record names the value
- GIVEN `ARTIFACT route: unclear` WHEN the switch runs THEN `route` is absent, the predicate faults and the switch takes its default arm `discovery`

### VAL-B2 The code step finds the plan

WHEN a template names an earlier `file` artifact, the `answers` of an ask unit apart ([ASK-B3](ask-unit.spec.md)), THE renderer SHALL render its path, never its content.

- GIVEN a plan step producing `plan` (kind `file`) and a template `Implement {plan} for {task_id}` WHEN rendered THEN it reads `Implement docs/plans/billing.plan.md for PROJ-12` and the plan's content is not in the prompt

### VAL-B3 A value from a skipped unit

WHEN a template names an artifact not produced on every path into the step THE engine SHALL warn `template-key-not-on-every-path` at validation and, when the run skipped its producer, render the missing marker and record it ([CON-B8](contracts.spec.md)).

- GIVEN `{discovery_note}` produced only by a unit a route can skip WHEN validated THEN it warns, and WHEN the run skipped it THEN the marker renders and is recorded

### VAL-B4 Item keys

WHEN a map item's template is rendered THE renderer SHALL render the item keys of that item.

- GIVEN a sequential map over three phases naming `{item_id}` and `{item}` WHEN item 2 is rendered THEN they render the second phase's id and text and `{item_count}` renders 3

### VAL-B9 A map's values in a later template

WHEN a template of a unit after a map names `{<key>}`, a key the map's step produces, THE renderer SHALL render one line `<item id>: <value>` for each item of the map's list that has a value for the key, in the order of the list whichever item ended first (a `file` key gives its path, as VAL-B8 does), or the word `none` when the map ran no item or no item has one.

- GIVEN a map over items a, b and c whose step produced the value `note` for a and c only WHEN a later unit's template names `{note}` THEN it renders one line for a and one for c, in that order, each as `<item id>: <value>`
- GIVEN a concurrent map over the list a, b whose item b ended before item a WHEN a later unit's template names `{note}` THEN the line of a comes before the line of b
- GIVEN a map that ran no item under `on_empty: skip` WHEN a later unit's template names `{note}` THEN it renders `none` and the unit runs

### VAL-B15 The adjustment key

WHEN a template field `{adjustment}` is rendered THE renderer SHALL replace it with one line `<kind> <label>: <reason>` for each entry of the thread's adjustment ([CTN-B14](thread-continuation.spec.md)), `<kind>` being `changed` or `left_out` and the `changed` entries coming first, each kind in the order the start gave its entries, and with the empty text, never the missing marker ([CON-B8](contracts.spec.md)), for a thread that continues none.

- GIVEN a start with `--changed c1="the build also runs on Windows"` and `--left-out c3="needs a service that is down"` WHEN a step's template `{adjustment}` is rendered THEN it renders the lines `changed c1: the build also runs on Windows` and `left_out c3: needs a service that is down`, in that order, and no other text
- GIVEN a thread that continues none and a step whose template names `{adjustment}` WHEN the template is rendered THEN the field renders as nothing and the step's record lists no missing field

### VAL-B16 A judge may name the adjustment

WHEN a judge's `references` name `adjustment` THE engine SHALL accept the name at validation although no unit produces it, whether its need is `required` or `optional`.

- GIVEN a judge whose `references` name `adjustment` and a workflow whose units produce no such key WHEN validated THEN no `reference-unknown` finding is made
- GIVEN the same name with the need `required` WHEN validated THEN no `reference-not-on-every-path` finding is made

### VAL-B17 A judge reads the adjustment as lines

WHEN a judge whose `references` name `adjustment` is prompted THE engine SHALL put in its prompt, under that name, the lines of VAL-B15 and no other text of the adjustment, and add nothing for a thread that continues none.

- GIVEN a start that left out `c3` for a stated reason and a judge whose `references` name `adjustment` WHEN its session starts THEN its prompt holds under `adjustment` the line `left_out c3: needs a service that is down` and no other text of the adjustment
- GIVEN a thread that continues none and a judge whose `references` name `adjustment` WHEN its session starts THEN its prompt is the one the same judge gets when its `references` do not name `adjustment`

### VAL-B18 A prompt that names no adjustment holds nothing of it

WHEN the template of a step, or the `references` of a judge, do not name `adjustment` THE engine SHALL render that session's prompt, and record its digest ([EVT-B16](run-events.spec.md)), as it does for the same values in a thread that continues none.

- GIVEN a thread that left out `c3` and a step whose template names no `{adjustment}` WHEN its session starts THEN its prompt and the digest on its `attempt_start` are those of the same template and values in a thread that continues none
- GIVEN a thread that left out `c3` and a judge whose `references` do not name `adjustment` WHEN its session starts THEN its prompt is the one it gets in a thread that continues none
- GIVEN a step whose template names `{adjustment}` and a second step of the same thread whose template does not WHEN both start THEN only the first prompt holds the lines

## Acceptance criteria

- VAL-AC1 (VAL-B5, VAL-B6, VAL-B8): Every scenario of VAL-B5, VAL-B6 and VAL-B8 has a fixture test
- VAL-AC2 (VAL-B2, VAL-B7): A rendered prompt never contains the content of an earlier `file` artifact, the `answers` of an ask unit apart (canary test)
- VAL-AC3 (VAL-B1): VAL-B1 holds offline with scripted steps, for both the valid and the invalid value
- VAL-AC4 (VAL-B8, VAL-B3, VAL-B4): The list of engine and item keys in VAL-B8 equals the engine's constants (generated-table drift test)
- VAL-AC5 (VAL-B9): Every scenario of VAL-B9 has a fixture test: the prompt of the unit after a sequential map and after a concurrent map lists the items' values in the order of the list, and a map that ran no item renders `none`
- VAL-AC6 (VAL-B10): In a stand-in run, a step whose value entry has `max_chars` 100 and that writes 101 characters has nothing stored under the key, fails its output contract with a finding that names the key, 101 and 100, and gets the finding in its next attempt's prompt; one that writes exactly 100 characters has the whole value stored and no finding; an optional value of 101 characters is refused alike
- VAL-AC7 (VAL-B11): In a stand-in run, a step whose entry declares `overflow` `keep` and that writes 250 characters under `max_chars` 100 has all 250 stored and its attempt does not fail for the size, while a kept value that does not match the entry's `pattern` is refused as `value_invalid`
- VAL-AC8 (VAL-B12): The run log of the VAL-AC6 and VAL-AC7 runs holds one `value_overflow` record for each value over its size, with its key, `chars`, `max_chars` and `outcome` `failed` or `kept` and none of the value's text, and none for the value of exactly 100 characters
- VAL-AC9 (VAL-B13): The prompt of a stand-in judge whose `subject` names the kept value of VAL-AC7 holds all 250 characters of it, and the prompt of one whose `references` names a value of exactly `max_chars` characters holds all of them
- VAL-AC10 (VAL-B14): In a stand-in run, the `attempt_start` records of a step session and of a judge session whose prompts name values of 120, 40 and 250 characters hold `input_chars` with those numbers under the keys of the values and no text of a value, a value kept whole counts its whole size, and the record of a session whose prompt names no value holds an empty `input_chars`
- VAL-AC11 (VAL-B8, VAL-B15): In a stand-in run started with `--continues` and one changed and one left-out entry, a step whose template names `{adjustment}` renders the two lines, `changed` first, and no other text of the adjustment; the same template on a thread that continues none renders nothing and leaves no missing field on the step's record; and a workflow with an input or an artifact named `adjustment` fails validation with `reserved-key`
- VAL-AC12 (VAL-B16, VAL-B17): A workflow whose judge's `references` name `adjustment`, as `required` and as `optional`, validates although no unit produces it; in a stand-in run on a continued thread that judge's prompt holds the lines of VAL-B15 under `adjustment` and no other text of the adjustment, and on a thread that continues none it is the prompt of the same judge whose `references` do not name it
- VAL-AC13 (VAL-B18): In a stand-in run on a continued thread, a step whose template and a judge whose `references` do not name `adjustment` get the prompts and the prompt digests they get on a thread that continues none, while a step of the same thread whose template names it holds the lines
