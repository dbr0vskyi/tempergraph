# Hand-off: ag3b

## Problem

This thread continues ag3, whose work is on the branch: the builder rules (AGC-B1 to AGC-B18), the class `rule_denied` (AGO-B20, AGO-B21) and the five capability fields pinned false (EAG-B33, EAG-AC17). The caller changed criterion 9: the class of a mapped soft denial is the one the existing tool-access rules give a shell name with no call record, and HUM-B24 and `tool_access.py` stay. This run states that class where the specs left it open (EAG-AC18), states the gate's decision on refused names as a whole (BUD-B18), makes the command spec say that the owner narrows the `restricts_judge_tools` promise, and ends each open fact of the triage note.

## Gaps closed

- G1: no edit. `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (AGC-B1 and AGC-AC1, with AGC-B2 to AGC-B18 and AGC-AC2 to AGC-AC8) states the builder as criteria 1 to 6, 8 and 11 ask. Read against `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_command.py` (lines 59-118) and carried by `plugins/tempergraph/engine/tests/test_antigravity_command.py` (lines 76-244) and `plugins/tempergraph/engine/tests/test_antigravity_shapes.py` (lines 556-604). One wording change in AGC-B16 (see U2)
- G2: no edit. `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: EAG-B12 (line 68) links AGC-B5, AGC-B3 and AGC-B4; EAG-B9 (line 39) gives no allow rule (AGC-B6); EAG-B10 (line 46) holds no allow rule and no copy of the operator's cached sign-in (AGC-B17). What remains of EAG-B10 (the hook entry, `toolPermission`, the deny list of secret paths and `.git`) is the isolated home and the gatekeeper, which the triage note lists out of scope and the accepted record `isolated-config-home-for-antigravity` states (A1)
- G3: no edit to a behaviour. `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` holds the class word (AGO-B3), the class `rule_denied` (AGO-B20), the look-alike limit and the DONE-state caution (AGO-B21 and the Purpose) and their criteria (AGO-AC17, AGO-AC19). AGO-AC18 now also names BUD-B18
- G4: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B32, EAG-AC18). EAG-AC18 states that the mapped denial, given to the gate with no failed call of its name in the call record, lists `run_command` with capability `shell`, class `unclassified` and a fix that names feedback and offers no grant, and the unmapped denial lists its display name with no capability and the same class and fix (HUM-B24, RST-B29). EAG-B32 is unchanged: the class is HUM-B24's rule, not the executor's
- G5: `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md` (BUD-B18, BUD-AC16): the gate's decision on a refused name, with or without a `denied` event, in one behaviour with the three cases of the stand-in tests. It is not in `plugins/tempergraph/docs/specs/gate-and-human.spec.md`, which the triage row names, because that spec holds 30,094 of its 30,720 bytes and BUD-B11, the rule it completes, is in the budgets spec
- G6: `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (Purpose: one sentence names the unmet promise and says that the owner narrows it first, and cites EXI-B26 only for the declaration the field is), with EAG-B33 and EAG-AC17 of `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` holding the declarations false as they stand. `plugins/tempergraph/docs/specs/executor-interface.spec.md` is unchanged: EXI-B10, EXI-B24 and EXI-B26 require and select by the field and state no promise for it (see Open questions)

## Uncertainties closed

- U1: Owner: b. `step_allow_rules` is false (`plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` line 72), EAG-B33 declares it false until P-AG-8 is recorded and EAG-AC17 pins the five fields false. Criterion 7 is read as the operator ruled on 2026-12-22: one field changes
- U2: Assumed: "requires confinement" is one boolean that the caller of the builder gives with the other facts (`antigravity_command.py` lines 65 and 103-104). Nothing sets it: `SessionRequest` (`plugins/tempergraph/engine/src/tempergraph/contracts.py` lines 723-740) has no such field and criterion 12 adds none. AGC-B16 now reads "the facts say the declaration requires confinement", so that its result depends on the facts alone (AGC-B2). If wrong: an owner who wants the requirement declared in a workflow adds a declaration field in a later change; AGC-B16 stays as it is and only the source of the fact moves
- U3: Answered: `classify_outcome` takes the declared capabilities as an optional last argument (`plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` lines 420-435; none is not given, an empty set is given). `_undeclared` (lines 438-446) maps each failed call's tool name with `capability_of(ANTIGRAVITY, name)` and keeps the names whose capability is mapped and not declared. `_classify` (lines 500-508) gives, in order, `soft_denial`, `rule_denied` (ok true, the names in `denied`), `tool_failed`, `success`. The class is in the closed list `CLASSES` (lines 309-328) and `SHAPE_ROWS` (line 349). `ErrorKind` (`contracts.py` lines 646-647) holds no `rule_denied` and needs none: the word is found only in `antigravity.py` and the changelog. The gate takes the declared set from the step (`plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` lines 78-90), not from `classify_outcome`
- U4: Answered: yes. The mapped denial is `run_command` (`antigravity.py` lines 240 and 268-269); `tool_access.py` (lines 84-87) sends a name whose capability is `shell` to `_classed`, never to `undeclared_tool`, and `_classed` (lines 56-60) gives class `unclassified` with the feedback fix when the call record holds no non-ok call of that name, which `nodes.py` (lines 835-838) reads only when names were refused. `plugins/tempergraph/engine/tests/test_antigravity_gate.py` (lines 90-104) asserts capability `shell`, class `unclassified`, a `--feedback` fix and no `--grant` or `--allow-command`; lines 107-118 assert the unmapped name has no capability and class `unclassified`. HUM-B24 and `tool_access.py` need no change; EAG-AC18 stated no class for the mapped name and now does

## Changed documents

- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: EAG-AC18 (the class and the fix of both denials, given to the gate with no failed call of either name), Depends on (one row: `run-settings-and-overrides.spec.md`, RST-B29)
- `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md`: Purpose (the sentence on `restricts_judge_tools`: EXI-B26 cited for the declaration, not for the promise, and the owner narrows the promise first), AGC-B16 (its WHEN clause starts "the facts say")
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`: AGO-AC18 (brackets name BUD-B18), Depends on (the budgets row names BUD-B18)
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md`: BUD-B18 (new), BUD-AC16 (new), Depends on (one row: `gate-and-human.spec.md`, HUM-B24)

## Decisions

- U1: answered b
- Criterion 9 as the caller adjusted it: the class of a mapped soft denial is the one HUM-B24 gives; no change to HUM-B24 or `tool_access.py` (stated by the caller, confirmed in U4)
- G5 is closed in the budgets spec and not in the gate spec because of the gate spec's size

## Architectural behaviours

- EWB-B2: met. The edits name no workflow and no package-declared identifier
- EWB-B6: met. Each rule is stated in an engine spec and proved on engine stand-ins; nothing is stated for a workflow

## Inferred behaviours

- BUD-B18: read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 839-851: a refused name escalates with `tool_access` only when `res.ok` is false or the output is blocked) and tested in `plugins/tempergraph/engine/tests/test_antigravity_gate.py` (lines 131-137, 140-155, 158-165). Criterion 10 asks for the decision on stand-ins; the behaviour states it for every refused name, including a name an executor reports with no `denied` event (`antigravity.py` lines 503-505), where RST-B29 and BUD-B11 word the case by the event

## Open questions

- The promise of `restricts_judge_tools` is stated as a behaviour in no spec: EXI-B10, EXI-B24 and EXI-B26 require and select by the field, and the promise (a judge holds its views only) is in the accepted record `judge-isolation-per-executor` and the capability-matrix research note. The Purpose of the command spec says the owner narrows it first, but no behaviour exists for the owner to narrow. Options: a) the owner writes the promise as a behaviour of `executor-interface.spec.md` when narrowing it; b) a later task extracts it, which needs each executor's judge session read (GRD-B10 states the reads confined to the working folder for `claude` only). Until answered: a. It blocks nothing in this task
- The check preview lists four pairs of accepted decision records that name each other with no pointer line each way: `cross-executor-judging` with `judge-isolation-per-executor`, `cross-executor-judging` with `two-first-class-executors`, `isolated-config-home-for-antigravity` with `two-first-class-executors`, and `ladders-climb-only-on-trusted-substantive-evidence` with `release-two-adds-upgrade-ladders-judge-risk-and-complexity-routing`. This run wrote and changed no record; the specs it edited already named some of them. Options: a) leave the records as they are; b) add a pointer line under the title of each record of a pair. Until answered: a

## Left to the plan

- U5 (Detail): the listed efforts are `ANTIGRAVITY.efforts`, low, medium and high (`capabilities.py` line 74); the builder raises `ValueError` for a model name that is not a plain name and for a print timeout that is not a positive integer (`antigravity_command.py` lines 71-74); no behaviour states what the executor does with a fact that fails its check
- U6 (Detail): "a step in an engine worktree" is the request's existing mark (`contracts.py` line 737, the builder's `in_worktree`); the deny spellings are the three observed ones, `edit` being checked as `write` (AGC-B8, AGC-B10)
- The tests that carry the changed criteria: EAG-AC18's class and fix are asserted by `test_antigravity_gate.py` (lines 90-118) with the id already in their comments; BUD-AC16 is proved by the three gate tests at lines 131-165, which carry AGO-AC18 and need BUD-AC16 added to their comments; the plan checks that the ok-and-unblocked test (line 131) is kept, since it asserts only that the pause is not `tool_access`, which is what BUD-B18 states
- The real executor that later builds a session result from an outcome must carry the outcome's denied names: `session.py` (lines 62-63) takes `denied` from `denied` events only, and a `rule_denied` outcome has none; only the stand-in of `test_antigravity_gate.py` (lines 33-48) does it today
- RST-B29 and BUD-B11 word the tool case by "a `denied` event"; BUD-B18 covers the names with no event and contradicts neither, so their sentences (both over 500 characters, RST-B29's spec within 39 bytes of its limit) stay unedited
- The remaining text of EAG-B10 (hook entry, `toolPermission`, deny list of secret paths and `.git`) uses spellings that the table of shapes lists as not determined; a later slice that builds the isolated home restates it with observed shapes
- The not-blocking findings 3, 4 and 7 of `docs/tasks/ag3.review.md` concern tests and code that no document of this run changes
- A request that holds command prefixes and declares no `shell` (AGC-B9 denies `command(*)`; no behaviour says what the result reports of the prefix), a read-only request that also declares `edit`, `write` or `shell` (AGC-B7 ignores the declaration), empty facts and a capability or prefix declared twice (the result depends on the facts alone, AGC-B2): no behaviour written, as in the first thread
- The sandbox opt-in of EAG-B16 has no request fact: AGC-B4 pins `--sandbox` absent from the given arguments and EAG-B12 lets only EAG-B16 add it

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 833-851): the gate's decision on refused names that BUD-B18 states
- `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` (lines 50-101): classes a refused name; line 86 is the shell exception that criterion 9 keeps
- `plugins/tempergraph/engine/src/tempergraph/executors/session.py` (lines 62-63, 87-103): builds the session result's denied names from `denied` events only
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 65-85): the `ANTIGRAVITY` fields and `efforts`
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 646-647, 723-740): `ErrorKind` holds no `rule_denied`; `SessionRequest` holds no confinement fact
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md` (HUM-B7, HUM-B24, lines 54-60 and 218-224): the pause kinds and the class that BUD-B18 and EAG-AC18 rest on; not changed

## Criteria changed

- `9` (criterion 9): mapped soft denial: capability shell, class as existing tool-access rules give a shell name with no call record (unclassified, feedback fix, no grant); HUM-B24 and tool_access.py stay

## Reading list

- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B32, EAG-AC18, EAG-B33, EAG-AC17): the soft-denial naming and the class EAG-AC18 now states; the five false fields
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md` (BUD-B11, BUD-B18, BUD-AC16): the gate's decision on refused names
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B20, AGO-B21, AGO-AC17, AGO-AC18, AGO-AC19): the class `rule_denied` and its stand-in proof
- `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (Purpose, AGC-B16, AGC-AC5): the unmet-promise sentence and the confinement fact
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md` (HUM-B7, HUM-B24): the pause kinds and the class of a refused name, unchanged
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md` (RST-B29): the fix offered for each class, unchanged
- `plugins/tempergraph/engine/tests/test_antigravity_gate.py` (lines 33-48, 90-165): the stand-in gate tests that prove EAG-AC18, AGO-AC18 and BUD-AC16
- `plugins/tempergraph/engine/tests/test_antigravity_command.py` (lines 228-244): the test that pins the five fields false
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 833-851): the gate's `tool_access` decision
- `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` (lines 50-101): the class and fix of a refused name
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 239-270, 309-328, 420-509): the denied-name table, the class words and the outcome
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_command.py` (lines 59-118): the builder the criteria describe
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 65-85): the `ANTIGRAVITY` declaration
- `plugins/tempergraph/engine/tests/fixtures/agy/README.md` (the three tables): the observed shapes the criteria cite
- `docs/tasks/ag3.review.md` (lines 5-9 and 30-36): the findings of the review of the first thread
