# Hand-off: ag5

## Problem

The documents of the Antigravity executor say what `agy` was seen to do on one version and leave out what issue #86 saw on 1.5.15: `--settings` exists, a tool has two sets of names, a macOS sign-in comes from the keychain and copied sign-in files fail, and a result's `error` is a plain string with no typed field. The executor spec lists six tools it never grants, with no reason and without `run_workflow`. This run records the facts with version, date and source, names the two sets and their pairs, lists the never-granted tools with a reason each, states the credential route and the classification wording, decides what `--settings` serves, and states what the table of shapes and the fixtures say. The capability table, its tests and the README of the fixtures change in the plan.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md` (AGT-B1, AGT-B2, AGT-B3, AGT-AC1, AGT-AC2, AGT-AC3), and EAG-B9 with EAG-AC8 in `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B9 says its names are list names and links the pairs)
- G2: `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md` (AGT-B4 to AGT-B9, AGT-AC4), with the six names of EAG-B9 moved into the list and EAG-B9 and EAG-AC8 pointing at it
- G3: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B34, EAG-B10, EAG-AC19, EAG-AC20)
- G4: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (EAG-B14, AGO-B17, AGO-B19, AGO-AC7, AGO-AC13, AGO-AC15); the fixtures of each shape are named by the table of shapes (EAG-B35), and the signed-out wording that 1.5.15 gave is an open question below
- G5: `plugins/tempergraph/docs/research/antigravity-cli-headless.rsrch.md` (rows A15 and A18 rewritten, new rows A26 to A40 with version, date and source, conclusions 4 to 9, open questions) and `plugins/tempergraph/docs/research/rationale-carried-from-the-engine-specs.rsrch.md` (the EAG probe table: P-AG-1, P-AG-2 and P-AG-7 partial, P-AG-5 seen, the rest not run)
- G6: `plugins/tempergraph/docs/adr/a-deny-list-given-by-settings-serves-the-operators-own-home.adr.md` (new, stands beside the accepted record), with the pointer line in `plugins/tempergraph/docs/adr/isolated-config-home-for-antigravity.adr.md`; EAG-B11, EAG-AC23 and the Purpose of `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` state it
- G7: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B35, EAG-B36, EAG-AC21, EAG-AC22)

## Uncertainties closed

- U1: Answered: the facts of #86 were read on its public page on 2026-12-28 (https://github.com/dbr0vskyi/tempergraph/issues/86; no `gh` in this step) and agree with the reading findings. The tool-behaviour facts went to `antigravity-cli-headless.rsrch.md` (A26 to A40, each with version and date), the probe results to the EAG probe table of `rationale-carried-from-the-engine-specs.rsrch.md` (lines 116-129). The 1.6.0 facts come from `plugins/tempergraph/engine/tests/fixtures/agy/README.md` (lines 3, 5, 10, 13-58) and `observed/`; the differences found are in A38 (path deny) and A39 (step types). Nothing is stated as seen on 1.6.4
- U2: Answered: `TOOL_NAMES` (`plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py`, line 35) is the only mapping, with three pairs (`read_file` to `view_file`, `write_file` to `write_to_file`, `run_command` to `run_command`), and the table `tool_map` (`plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py`, lines 76-81) holds list names only, with the MCP entry a rule spelling. No name is mapped two ways today, and no test fails on one (`plugins/tempergraph/engine/tests/test_antigravity_shapes.py`, lines 324-329, pins the two key sets only). Written as AGT-B1 to AGT-B3
- U3: Assumed: the list is closed over the names that are known: the six of EAG-B9, `run_workflow`, the names issue #86 lists for review (except `manage_inbox`) and the names of the official hooks page that no capability maps (`list_resources`, `read_resource`); `init.tools` of the fixtures is shortened to `<more>` and cannot bound it, and every other tool is outside every allow-list by EAG-B5. If wrong: a tool that writes, runs code or reaches the network and is in neither the table nor the list is kept out only by that default deny, which exists once the isolated home is built; each missing name is added to one of AGT-B5 to AGT-B9 and its row of the research note. The reasons of `sed_file`, `notebook_edit`, `notebook_execution`, `execute_browser_javascript`, `browser_*`, `send_command_input` and `ask_custom_permission` are read from the tool's name alone (research row A32, inferred): a wrong reason keeps a harmless tool out of a step
- U4: Answered: the three specs would not all hold the new text, so the tool names and the never-granted list are a new spec of their own, `executor-antigravity-tools.spec.md` (AGT), split from the main spec by capability; the main spec gains EAG-B34 to EAG-B36 and five criteria and loses the credential clause of EAG-B10 and the six names of EAG-B9 (the check preview of this run measures the bytes of each spec; the plan keeps each at or under 30,720 bytes and 400 lines), the outcome spec changes in place

## Changed documents

- `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md`: new (AGT-B1 to AGT-B9, AGT-AC1 to AGT-AC4)
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: Purpose (one clause and the link of the new record), Depends on (one row), EAG-B9 (list names, pointer to the list), EAG-B10 (the credential clause leaves for EAG-B34), EAG-B11 (user mode), EAG-B34, EAG-B35 and EAG-B36 (new), EAG-AC8 (changed), EAG-AC19 to EAG-AC23 (new)
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`: EAG-B14, AGO-B17 (a clause and a note), AGO-B19, AGO-AC7, AGO-AC13, AGO-AC15
- `plugins/tempergraph/docs/specs/README.md`: one line for the new spec
- `plugins/tempergraph/docs/adr/a-deny-list-given-by-settings-serves-the-operators-own-home.adr.md`: new, proposed (the base branch does not hold it)
- `plugins/tempergraph/docs/adr/isolated-config-home-for-antigravity.adr.md`: one pointer line under the title, nothing else
- `plugins/tempergraph/docs/research/antigravity-cli-headless.rsrch.md`: sources, A15, A18, A26 to A40, conclusions 4 to 9, open questions
- `plugins/tempergraph/docs/research/rationale-carried-from-the-engine-specs.rsrch.md`: the EAG probe table and its introduction; collateral, reported: two lines that named the removed eighth behaviours of the PKG and AUT specs by id now say "the old eighth behaviour of PKG" and "of AUT", because the link check reads the whole file once it changes and finds no spec that defines either id

## Decisions

- The triage note lists no owner decision, and none was asked
- G6 is closed on what issue #86 saw: a `--settings` deny list was seen only with the operator's own home, so the record decides that it serves the operator's own home and replaces no part of the isolated home; the new record stands beside the accepted one, with a pointer line each way, and replaces nothing
- EAG-B11 (user mode) is changed to say what the record decides: nothing is written into the operator's home and the deny rules of AGC-B6 are given by `--settings`, in place of "add no configuration, enforce nothing", which AGC-B3 already contradicted
- The tool names and the never-granted list are written as a spec of their own (AGT) and not in the main spec, whose room is about 4.7 KB; EAG-B9 and EAG-B19 keep their ids and their place
- `manage_inbox` is not in the list: no source says what it does (see Open questions)
- Whether `--settings` can carry hooks stays open, as the task says: its probe is P-AG-11 of issue #87, with no result recorded (the Decision and Revisit when of the new record; research row A38 and the open questions of `antigravity-cli-headless.rsrch.md`). That issue does not list whether `--settings` permissions add to the operator's own rules or work under a changed `HOME`; those two parts are recorded as open questions with no probe issue named

## Architectural behaviours

- EWB-B2: met. The new spec, the edits and the record name no workflow package and no identifier a package declares

## Inferred behaviours

- AGT-B5 to AGT-B9, members other than `run_workflow` and the six names of EAG-B9: read in issue #86 (drift point 2) and in the hooks page of 2026-12-28 (research rows A31 and A32); `list_resources` and `read_resource` come from the hooks page alone; the reason of seven names is inferred from the name (A32)
- EAG-B11: read in AGC-B3 and AGC-B6 of `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (the deny rules ride every command line) and decided by the new record; the task asks for the record and the pointer line only
- EAG-AC23: the criterion of the changed EAG-B11, decidable on the command builder alone (AGC-AC1, AGC-AC3)
- AGT-B3, second clause (no name under two capabilities): read in `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 76-81), where it holds today; criterion 2 asks that a name is not mapped two ways

## Open questions

- Should AGO-B17 also list the wording a signed-out run gave on 1.5.15, `authentication failed or timed out` (research row A37), in place of or beside the assumed `authentication required: not signed in`? A signed-out result of that wording is classified `unlisted_error` today, with `error_kind` `model`, so it spends the model-error counters and does not escalate at once as `sign_in_expired` does (BUD-B11). Options: a) leave AGO-B17 as it is, with the note under it, and file an issue; b) list both wordings, which changes the engine's classification (`SHAPE_ROWS`, a fixture, the tests, AGO-B17 and AGO-AC13) and is a task of its own. Until answered: a
- Should `manage_inbox`, which issue #86 lists for review and no source describes, join the never-granted list? Options: a) leave it out until a probe reads its description (issue #87 does not list one); it is outside every allow-list by EAG-B5; b) add it to AGT-B9 now with the reason that it acts on an inbox no capability names. Until answered: a

## Left to the plan

- U5 (Detail): what the tests of the three slices assert about the names. `test_antigravity_shapes.py` pins the two key sets (lines 70-71, 324-329); `test_antigravity_stream.py` (lines 70-105) asserts that a list name and a step name give one name and that an unseen name stays; `test_antigravity_command.py` (lines 267-279) pins the table's five false capabilities and the entries for `shell`, `write` and MCP; `test_audit.py` (lines 242-248), `test_audit_surface.py` (lines 30-42), `test_audit_tools_verb.py` (lines 69-77) and `test_conformance.py` (line 110) read `tool_map`. Only a test that asserts a fact AGT-B1 to AGT-B4 change may change (criterion 8)
- How the table says which set each entry uses, carries the pairs and the never-granted list with its reasons (a field of the capabilities, or a constant beside the `ANTIGRAVITY` entry); whether `executors` prints it (SSN-B4 names the fields it states and a new field changes none of them); and how the test of AGT-AC4 reads the spec's list (the names in code spans of AGT-B5 to AGT-B9)
- The fixtures' README (`plugins/tempergraph/engine/tests/fixtures/agy/README.md`): each Status cell gains the version and date of EAG-B35 (the file states them once, in lines 3 and 5) and the tests that parse "observed (scenarios" (`test_antigravity_shapes.py`, lines 260, 493, 505) change with it; rows `result_cancelled_interrupted`, `step_subagent` and `step_system_message` cite issue #86, whose body names the two step types and no status; rows `result_timeout`, `error_object`, `error_auth`, `error_quota`, `event_hook` and `event_retry` cite sections of the research note that it does not hold ("error classes", "error shape", "hooks", "retries"): the sources are A4, A17 and A37; line 10 says permission rules use the stream set, and the shell rule is `command(*)`, not `run_command` (A29)
- EAG-AC22: the privacy test (`test_antigravity_shapes.py`, lines 344-394) matches `/home/`, `/Users/`, `C:\Users`, `~/`, e-mail, hex, base64 and `.gemini`; a path under `/tmp/` or `/private/` or another drive letter is not matched, and observed text may hold `/work` and `/scratch` paths only; whether to widen it is the plan's
- EAG-B5 gives its scenarios in list names (`view_file`, `write_to_file`) for what the hook is called with, and a hook carries step names (A28, A29); the gatekeeper is out of scope here, and the next slice needs the pairs of AGT-B2 to compare names
- The `prompt-rendering` tools block takes its names from the tool map (`plugins/tempergraph/docs/specs/prompt-rendering.spec.md`, line 23): list names; issue #86 asks it to say so, and no behaviour of it changes here
- The hooks page of 2026-12-28 calls `view_file`, `write_to_file` and `replace_file_content` retired legacy names (A18) while `init` of 1.6.0 still lists them; if a release renames them in `init`, EAG-B7 warns of the version and no behaviour re-reads the names
- The sentences of EAG-B9 (770 characters) and EAG-B10 (871 characters) were over 500 before this run; the edits of this run shortened both, and the check preview lists them as leads. They are not split here: a split restructures behaviours that no gap concerns, moves clauses that EAG-AC2 and EAG-AC8 name, and adds headings, scenarios and criteria to a spec that gained three behaviours and five criteria in this run (the budget check passes; the margin under 30,720 bytes is not reported, and the plan measures it). The plan may split each, for example by leaving the allow-rule clause of EAG-B9 to AGC-B6 and the file contents of EAG-B10 to a behaviour of their own
- The change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` and the version check of the task are the code step's; the fails-on-the-base proof is made at the landing review
- A never-granted name that a later capability maps, and a tool renamed by a release: AGT-AC4 fails the first; no behaviour is written for the second

## Reach

- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 34-35, 64-65, 158-160, 203, 239-269): `TOOL_NAMES`, `tool_name` and `SOFT_DENIAL_TOOLS` are the only mapping between the sets; AGT-B2 and AGT-B3 are proved against them
- `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` (lines 21-33): `capability_of` reads `tool_map` and gives the capability of a list name
- `plugins/tempergraph/engine/src/tempergraph/audit/tools.py` (lines 60-61) and `plugins/tempergraph/engine/src/tempergraph/audit/surface.py` (lines 111-141): read the names of `tool_map` as the executor's current tool names
- `plugins/tempergraph/engine/src/tempergraph/schedule/credentials.py` (lines 29, 80, 88): `LOGIN_FILES` looks for `oauth_creds.json` as the Antigravity sign-in, while on macOS 1.5.15 the sign-in came from the keychain (A27); issue #86 names it (see #47), and it is outside this task
- `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (AGC-B3, AGC-B6, AGC-B7, AGC-B17, AGC-B18): not edited; the new record, EAG-B11 and EAG-B34 rest on them

## Reading list

- `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md` (AGT-B1 to AGT-B9, AGT-AC1 to AGT-AC4): the names, pairs and never-granted tools the table and its tests must state
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B9, EAG-B10, EAG-B11, EAG-B34, EAG-B35, EAG-B36, EAG-AC8, EAG-AC19 to EAG-AC23): the changed and new behaviours and their criteria
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (EAG-B14, AGO-B17, AGO-B19, AGO-AC7, AGO-AC13, AGO-AC15): the classification wording and the table criteria
- `plugins/tempergraph/docs/adr/a-deny-list-given-by-settings-serves-the-operators-own-home.adr.md` (Decision, Assumptions): what `--settings` serves, for EAG-B11 and the tests
- `plugins/tempergraph/docs/research/antigravity-cli-headless.rsrch.md` (A15, A18, A26 to A40): the facts with version, date and source
- `plugins/tempergraph/docs/research/rationale-carried-from-the-engine-specs.rsrch.md` (lines 116-130): the EAG probe table
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 65-98): the `ANTIGRAVITY` entry and `tool_names`
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 684-720): the fields of `Capabilities` and `knows_tool`
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 34-35, 64-65, 150-215, 239-269): the one mapping and where it is applied
- `plugins/tempergraph/engine/tests/test_antigravity_shapes.py` (lines 70-71, 324-329, 344-394): the pinned name sets and the privacy patterns
- `plugins/tempergraph/engine/tests/test_antigravity_command.py` (lines 267-279): the test that pins the table
- `plugins/tempergraph/engine/tests/test_antigravity_stream.py` (lines 70-105): the test that a list name and a step name give one name
- `plugins/tempergraph/engine/tests/fixtures/agy/README.md` (lines 3-11, 13-58, 60-81): the table of shapes whose rows state what was seen
