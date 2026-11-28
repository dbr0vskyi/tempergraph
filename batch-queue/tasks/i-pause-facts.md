A pause carries the facts needed to answer it: the failing findings of an environmental escalation, the class of a refused call, the guard's refused tool, an uncut lead finding in the check record, and the same block in `status --detail` (issue: to be filed; the owner files it and its number replaces this note. It covers #256 item 4 and the engine part of the review follow-ups on #197)

Stage S2 of `batch-queue/loop-automation-gap.md`, the pause-facts half. In the night of 2026-11-26 to 27 three of seven operator touches needed digging in the run folder before they could be answered (touches 4, 6 and 7), and on 2026-11-27 `status --detail --json` gave empty `pause` fields for two real pauses. The area is the engine only (`plugins/tempergraph`): specs `gate-and-human` (19.0 KB), `check-contract-and-command-runs` (at its budget: it changes only where it would be false), `run-detail-document` and `run-settings-and-overrides` (RST-B28 to RST-B30). The engine names no workflow.

What the code does today, on the trunk at `a1474dea` (paths under `plugins/tempergraph/engine/src/tempergraph`):

- A check FAIL marked environmental writes the judgement `{verdict: ESCALATE, reason: environmental}` with no blockers (`run/nodes.py:1540-1542`), so `pause_payload` gives `blockers: []` (`run/gate.py:270-271`). The findings (criterion, place, message, fix) exist only in the check result. A plain check FAIL does carry them (`run/nodes.py:1549-1557`).
- The `check` record holds `evidence=clip(cres.evidence, 200)` (`run/nodes.py:1159-1160`, `:1537-1538`): a lead finding longer than 200 characters is cut, and a second finding is not there at all.
- `tool_access.refused` gives a denied call of a declared tool, of the shell or of an unknown name the class `unclassified` (`run/tool_access.py:39-41`), because a `denied` event carries the tool's name only (`executors/claude.py:298-299`, `:330`). The session's call records hold each call's target summary and whether it was outside the workspace.
- A judgement the guard discards pauses with reason `guard:outside_call:<tool>` (`run/guard.py:76`, `run/nodes.py:1948`); the payload names nothing more.
- The `pause` block of the detail document is built from the first interrupt of the checkpoint and is `None` when the snapshot holds none (`observe/detail.py:610-624`); it holds unit, kind, the reason as `question`, artifacts, decisions and the resume line, and neither item, blockers, `tool_access` nor `repeated`.

Acceptance criteria:

1. A check FAIL marked environmental, at a step's gate and at a script unit's gate, puts each finding with status `fail` in the judgement's `blockers` as a plain check FAIL does (criterion, place, problem, fix), in the check's order; the verdict, the reason `environmental` and the fact that no retry is spent do not change.
2. The pause payload's `blockers` holds at most 20 entries, each text field scrubbed and at most 1000 characters, and `blockers_left_out` with the number not shown. A fixture check that returns 25 failing findings proves both numbers.
3. The `check` record holds the first line of the check's evidence whole up to 1000 characters, and after it the text it holds today up to 200 characters; `failed` is unchanged. A fixture check whose first evidence line is 600 characters is read back whole from the run log.
4. A denied call is classed from the session's own call record: `outside_workspace` when the denied tool's call that did not succeed names a target outside the workspace, `inside_workspace` when inside it, `command` for a shell call, with the declared command prefix it matched or `undeclared`; `unclassified` only when the session holds no failed call of that name. `undeclared_tool` and `missing_at_start` stay as they are.
5. Each `tool_access` entry of the payload and of the `pause` record holds `class` and, where it applies, `path_class` (`inside` or `outside`) and `prefix`; no path and no command text beyond the prefix is written. The cause code the loop derives from the class follows it (`tool_access:outside_workspace`), and a fixture session with one read refused outside the workspace proves the pause, the record and the cause.
6. A pause whose reason starts `guard:` carries `guard`: the reason word (`outside_call`, `same_session`, `workspace_changed`), the tool's name, whether it was a subagent call, and for a shell call the declared prefix or `undeclared`. A fixture judge that calls a tool outside its view set proves it, and the `pause` record holds the same ids.
7. The `pause` block of the detail document holds, beside what it holds today, `item`, `reason`, `blockers`, `blockers_left_out`, and the reason's own field when the payload has one (`tool_access`, `guard`, `repeated`, `escalation`, `winner`, `questions`).
8. `status <thread> --detail --json` gives a non-null `pause` block with unit, kind, reason and decisions for every paused thread: from the checkpoint's interrupt, and when the snapshot holds no interrupt payload, from the pause entry of the checkpoint's values or the last `pause` record of the run log. A fixture for each of these pauses proves it: a gate escalation, an approval, an input pause, one item of a concurrent map, a pause inside a sub-workflow's child run, an operator's breakpoint.
9. The text form of `status --detail` prints each blocker on one line as HUM-B16 gives it (criterion, place, message, fix), and the guard or refusal facts on one line.
10. No text of a finding is added to a record the loop reads beyond what the `check` record's evidence already holds; the loop's canary test for free text still passes.
11. The behaviours go in `gate-and-human.spec.md`, `run-detail-document.spec.md` and `run-settings-and-overrides.spec.md`, each with criteria; `check-contract-and-command-runs.spec.md` changes only the sentence on the evidence length. Each stays within the spec budget and names no workflow. Each new test carries the id of the spec criterion it proves, and the tests of `tests/test_checks.py`, `tests/test_check_repeat.py` and `tests/test_detail.py` still pass, changed only where a criterion above changes the fact they assert.

Out of scope, each named in the report:

- A record of a command ended at its limit, its pause reason and the warning before such a run (`i189b`).
- The cause `pause_without_facts` and any other new cause code.
- What a workflow's check puts in its findings: the name, exit code and rung of a failed regeneration (#256 item 2, #259 item 3) are in request `i259`.
- What `retry` does after an environmental pause (request `i197b`), and any change to a verdict or a route.
- The executor passing the refused call's input on its `denied` event.

To settle before the run starts: the two thread ids and pause reasons of 2026-11-27 whose `pause` block was empty, so criterion 8 has a fixture of the same shape.

Order and collisions: `run/nodes.py` and `run/gate.py` are also edited by `i197b`, `i204b` and `i189b`; this request runs before `i197b`, whose pause test reads the blockers of criterion 1.

Likely files: `run/nodes.py`, `run/gate.py` (`pause_payload`), `run/tool_access.py`, `run/guard.py`, `observe/detail.py` and the status text, `improve/causes.py` (the class in the cause code only), tests beside `tests/test_checks.py` and `tests/test_detail.py`, the specs above. No file of a workflow package.
