# Hand-off: ag3

## Problem

The engine has no statement of what it would hand `agy` 1.6.0 for a step or a read-only session, and three specs say things the probes contradict: a launch with `--add-dir`, `--mode` and `--disable-slash-commands`, allow rules in the tool map and the isolated home, and `step_allow_rules` true. This run writes the rules of a pure builder (arguments, working directory, per-session deny settings, `unenforced`, `unmapped`, the refusal `confinement_unavailable`), names the capability of a soft denial, adds the class `rule_denied` and sets `step_allow_rules` false on the owner's answer.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (AGC-B1 to AGC-B18, AGC-AC1 to AGC-AC8), new
- G2: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B12 rewritten to point at AGC-B3, AGC-B4 and AGC-B5; the allow-rule parts of EAG-B9 and EAG-B10 removed; the copied sign-in of EAG-B10 removed by AGC-B17; Purpose; EAG-B5's second scenario; EAG-AC2, EAG-AC8) and `plugins/tempergraph/docs/specs/worktree-mode.spec.md` (WTR-B25 no longer names `--add-dir`)
- G3: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B3 gains `rule_denied`, AGO-B7 excepts AGO-B20, new AGO-B20, AGO-AC17; the Purpose carries the DONE-state sentence)
- G4: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B26 refers to the new EAG-B32, EAG-B32, EAG-AC18)
- G5: no spec change. The rule is stated by HUM-B7 and RST-B29 (`plugins/tempergraph/docs/specs/gate-and-human.spec.md`, `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md`): a failed or blocked attempt with a refused name escalates with cause `tool_access` and spends no retry. The ok-and-unblocked side is the complement of that WHEN clause, read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 839-851 (`reach and (not res.ok or parsed.blocked)`). AGO-AC18 proves both sides for `rule_denied` on stand-ins.
- G6: the Purpose of `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (the one sentence on the unmet promise and the condition for the field), EAG-B33 and EAG-AC17 in `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`; `plugins/tempergraph/docs/specs/executor-interface.spec.md` is unchanged because it states no promise for `restricts_judge_tools` (EXI-B26 only requires the field; the promise is the ADR's `judge-isolation-per-executor`)
- G7: answered b; EAG-B33 declares `step_allow_rules` false until P-AG-8 is confirmed, EAG-AC17 pins the five fields (see Decisions)

## Uncertainties closed

- U1: Owner: b. `step_allow_rules` becomes false and the other four stay false; criterion 12's "fields unchanged" holds for every other field (the operator's ruling that criterion 7 was edited by hand and kept a sentence of its older wording)
- U2: Assumed: "requires confinement" is one boolean fact that the caller of the builder passes; AGC-B16 states what the executor does with it and the Purpose lists it among the facts. Read: `SessionRequest` (`plugins/tempergraph/engine/src/tempergraph/contracts.py` lines 723-740) and every declaration field have no such fact, and criterion 12 adds none. If wrong: an owner who wants it declared in a workflow adds a declaration in a later change; AGC-B16 is unchanged and only its source moves
- U3: Answered: `classify_outcome(reading, exit_code, first_error_line, stop_reason)` takes no capabilities (`plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` lines 412-424); `_classify` builds `denied` from `denied` events (line 430) and `failed` from tool events (lines 433-438); the gate reads only `res.denied` and `res.ok` (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 839-851); the class words are the closed dict `CLASSES` (`antigravity.py` lines 304-321) and `SHAPE_ROWS` (lines 337-356); `ErrorKind` already holds `denied` (`contracts.py` lines 646-647), so `rule_denied` needs no `contracts.py` edit. AGO-B20 gives the optional capabilities as its own input and carries `ok` true with the names in `denied`

## Changed documents

- `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md`: new (prefix AGC)
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: Purpose, Depends on, Does not own, EAG-B5 (second scenario), EAG-B8 (split: EAG-B33 new), EAG-B9, EAG-B10, EAG-B12, EAG-B26, EAG-B32 (new), EAG-AC2, EAG-AC8, EAG-AC17 (new), EAG-AC18 (new)
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`: Purpose (the DONE-state sentence added, and a reference to a criterion id of the executor spec that no spec defines removed from the list of kept ids so that the links check passes), Depends on, AGO-B3, AGO-B7, AGO-B20 (new), AGO-AC17 (new), AGO-AC18 (new)
- `plugins/tempergraph/docs/specs/worktree-mode.spec.md`: WTR-B25 loses `--add-dir <workdir>` for `antigravity` (the argument is never given, AGC-B4)
- `plugins/tempergraph/docs/specs/README.md`: one line for the new spec

## Decisions

- G7: answered b
- U1: answered b
- The criterion-7 wording (operator's ruling): one field of `ANTIGRAVITY` changes, `step_allow_rules` to false; `restricts_judge_tools`, `enforces_step_tools`, `isolates_user_config` and `judge_mcp` stay false; the plan changes `capabilities.py` by that one field and a test pins all five (EAG-AC17)

## Architectural behaviours

- EWB-B2: met. The new and changed behaviours name no workflow and no package-declared identifier
- EWB-B6: met. The change is a mechanism stated in engine specs with engine fixtures; nothing is stated for a workflow

## Inferred behaviours

- AGC-B8: criterion 4 gives "denied when neither is declared, or outside an engine worktree"; the behaviour states it for a declared `edit` or `write` outside a worktree too, the way the first executor sends no write rule in place (`plugins/tempergraph/engine/src/tempergraph/executors/claude.py` lines 83-89)
- AGC-B12: the closed list `read`, `search`, `list`, `web_fetch`, `web_search`, `subagent` is the capabilities of EAG-B9 that have no observed deny spelling (criterion 4 says "web, subagent, others"); `edit`, `write` and `shell` are denied by observed spellings and a skill or an MCP tool has no tool name (AGC-B15)
- AGC-B14: "a step that may write" is stated as one whose settings leave file writes or commands open, so a step that declares only `shell` is included; criterion 5 says "a step that may write" and proves it for `write` in a worktree only
- AGC-B16: the refusal applies to a session that may write (same definition) and to a read-only session; a step whose settings deny both file writes and commands gets no refusal, since the deny set was observed to stop writes (criterion 5 names a step declaring `write` and a read-only session)
- AGC-B17: the terms rule is written as the criterion words it ("never passes, reads, copies or sets") and EAG-B10 loses "a copy of the cached sign-in" because the two cannot both hold; the terms research the task cites is not in this repository, so its wording is taken from criterion 8
- EAG-B33: split from EAG-B8, whose sentence was over 500 characters before this change; the probe that turns `step_allow_rules` true is P-AG-8, the row of `plugins/tempergraph/docs/research/rationale-carried-from-the-engine-specs.rsrch.md` line 127 that names that field
- EAG-B32: the one row (`Bash` with `command` to `run_command`) is the observed pair pinned in `plugins/tempergraph/engine/tests/test_antigravity_stream.py` lines 272-280 and `plugins/tempergraph/engine/tests/fixtures/agy/observed/s05-soft-denial.jsonl` line 5; the name of an unknown pair stays the display name as `antigravity.py` lines 262-264 do
- AGO-B20: a failed call of any capability outside the declared set is `rule_denied`, as criterion 10 words it, including capabilities that no setting denies (see Open questions); the denied names hold only the undeclared calls while `failed_calls` keeps every failed call (`antigravity.py` lines 380 and 433-438)
- The EAG-B5 scenario edit, the EAG-B10 credentials edit, the Purpose edits and WTR-B25 are consequences of removing allow rules, the copied sign-in and `--add-dir`, not new rules

## Open questions

- A denied name that maps to `shell` when the step does not declare `shell`. Criterion 9 says the class is `undeclared_tool` with the grant when undeclared. HUM-B24 and TSA-B7 except a shell call, and `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` line 86 sends every `shell` name to the command class, whose fix is `--allow-command` (RST-B29 scenario). Options: a) the exception stands, the entry has capability `shell` and the class HUM-B24 gives (`command` with a call record, `unclassified` without); b) change HUM-B24, TSA-B7, RST-B29 and `tool_access.py` so that an undeclared shell is `undeclared_tool` with the grant of `shell` for every executor, which changes the first executor's pauses and its tests. Until answered: a. No behaviour of this run states the class of a shell denial, so the plan can proceed on a
- `rule_denied` for a capability that no setting denies (a read, a search, a web tool, a subagent). AGO-B20 follows criterion 10 and names any failed call of an undeclared capability, so a read of a missing file by a step that does not declare `read` is `rule_denied` with `ok` true, which pauses nothing unless the attempt is blocked. Options: a) as written; b) limit the class to the capabilities the settings can deny (`write`, `edit`, `shell`). Until answered: a

## Left to the plan

- U4: the listed efforts (`ANTIGRAVITY.efforts` is low, medium and high, `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` line 72), the valid range of the print timeout, the check on a model name, and what the executor gives for a fact that fails its check (no behaviour is written for it)
- U5: "a step in an engine worktree" is the request's existing mark (`contracts.py` line 737); the deny spellings are only the three observed ones, `edit` being checked as `write`, so no spelling is chosen for `edit` or `write` beyond them
- The exact wording of an `unenforced` entry and of an `unmapped` entry, the shape of the refusal and of the standard-input line template, and the two golden files under `tests/fixtures/agy/command/`
- A request that holds command prefixes and declares no `shell` (the check preview command is granted that way to a step of the first executor, `claude.py` line 103): AGC-B9 denies `command(*)`; what `unenforced` or the result says of the prefix is not written
- A read-only request that also declares `edit`, `write` or `shell`: AGC-B7 ignores the declaration for the deny set; whether the result reports it is open
- Empty facts, the same capability declared twice, the same prefix twice, and two results asked for at once (the result depends on the facts alone, AGC-B2)
- A session with two failed calls, one of a declared tool and one of an undeclared tool: AGO-B20 gives `rule_denied` with the undeclared one in the denied names
- RST-B29 says "a `denied` event"; a `rule_denied` session has none, so its names reach the gate through the session result's `denied` names as the soft denial's do (`session.py` lines 62-63 and 87-103); the plan checks that the stand-in of AGO-AC18 builds the result that way
- A denied action with no display name keeps the empty name (`antigravity.py` lines 262-264); EAG-B32 states no scenario for it
- The sandbox opt-in of EAG-B16 has no request fact: AGC-B4 pins `--sandbox` absent from the given arguments and EAG-B12 lets only EAG-B16 add it; a later change that adds the opt-in changes the facts, AGC-B3 and EAG-B16 together
- The sentences of EAG-B9, EAG-B10 and WTR-B25 were over 500 characters before this run and stay over it: the edits only took text out, and splitting them would restructure behaviours the gaps do not concern (the check preview lists them as leads)
- The README rows (criterion 6) and their table test, the row for `rule_denied` (AGO-AC15), the privacy scan (criterion 13), the changelog note in `0.12.1.json`, and the two test lists of criterion 12 (`tests/test_source_rules.py`, `tests/test_antigravity_containment.py`): none was read here
- The accepted record `plugins/tempergraph/docs/adr/isolated-config-home-for-antigravity.adr.md` is not edited: its "Revisit when per-invocation settings exist" is met, and a new record for the isolated home belongs to the later slice; `plugins/tempergraph/docs/research/native-worktrees-and-executor-worktree-features.rsrch.md` F3.8 and the P-AG-8 row of the rationale note still describe what was believed or not run; they are records and stay

## Reach

- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 35, 64-66, 239-274, 304-356, 368-395, 412-483): the table of tool names, the `denied` event's `name`, the class words and the outcome that EAG-B32 and AGO-B20 change
- `plugins/tempergraph/engine/src/tempergraph/executors/session.py` (lines 62-63, 87-103): turns `denied` events into the session result's `denied` names that the gate reads
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 839-851): the gate's `tool_access` decision for a refused name
- `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` (lines 21-33, 78-101): maps a denied name to a capability and classes it; line 86 is the shell exception of the open question
- `plugins/tempergraph/engine/src/tempergraph/executors/summary.py` (lines 30-41): the other capability lookup, used for `tool_started`
- `plugins/tempergraph/engine/src/tempergraph/schedule/credentials.py` (lines 29, 85-91): looks for the presence of the tool's sign-in file and never reads it, next to AGC-B17
- `plugins/tempergraph/engine/src/tempergraph/executors/claude.py` (lines 83-104): the first executor's allow rules by capability, for contrast
- `plugins/tempergraph/engine/tests/test_antigravity_classify.py` (lines 32-36, 106, 167-189) and `plugins/tempergraph/engine/tests/test_antigravity_stream.py` (lines 272-280): hold the class-word set and the denied name `Bash` that the changes alter

## Reading list

- `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (AGC-B1 to AGC-B18, AGC-AC1 to AGC-AC8): the behaviours the builder implements
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B8, EAG-B9, EAG-B10, EAG-B12, EAG-B26, EAG-B32, EAG-B33, EAG-AC17, EAG-AC18): launch, declared capabilities and soft-denial naming
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B3, AGO-B7, AGO-B20, AGO-AC15, AGO-AC17, AGO-AC18): the class `rule_denied` and its gate proof
- `plugins/tempergraph/docs/specs/worktree-mode.spec.md` (WTR-B25): the clause that lost `--add-dir`
- `batch-queue/tasks/ag3-the-engine-pins-the-command-line-and-per-session-settings-it-would-give-agy-for-a-step-and-a-read-only-session.md` (lines 21-34 and 38-50): the observed facts and capture names for the README rows, and the criteria
- `plugins/tempergraph/engine/tests/fixtures/agy/README.md` (both tables): where the observed rows and the `rule_denied` row go
- `plugins/tempergraph/engine/tests/fixtures/agy/observed/s05-soft-denial.jsonl` (line 5) and `plugins/tempergraph/engine/tests/fixtures/agy/observed/s06-deny-rule.jsonl` (lines 5-10): the soft denial and the deny-rule failure the criteria prove on
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 239-274, 304-356, 412-483): where the denied name, the class words and the outcome change
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 65-95): `ANTIGRAVITY`, whose `step_allow_rules` becomes false, and `tool_names`
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 646-647, 683-740): `ErrorKind`, `Capabilities` and the request's existing marks
- `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` (lines 21-101) and `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 835-851): the gate side of the stand-in tests
- `plugins/tempergraph/engine/src/tempergraph/executors/session.py` (lines 44-103): how denied names reach the session result
- `plugins/tempergraph/engine/tests/test_spec_form.py` (lines 15-96): the form, index and id rules every spec here must keep
- `plugins/tempergraph/docs/adr/isolated-config-home-for-antigravity.adr.md` and `plugins/tempergraph/docs/adr/judge-isolation-per-executor.adr.md`: the accepted records the new rules stand beside and do not edit
