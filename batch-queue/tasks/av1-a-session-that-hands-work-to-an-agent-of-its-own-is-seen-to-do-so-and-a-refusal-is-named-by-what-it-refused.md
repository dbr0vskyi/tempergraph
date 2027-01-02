# A session that hands work to an agent of its own is seen to do so, and a refused call is named by what it refused

Owner decision: none needed for this request. It records what the tool's stream already reports, as the specs already ask, and it changes no attempt's outcome, verdict or pause (criterion 6). Making reading on this executor trustworthy needs decisions this request does not take, and it takes none of them. They are in #788:
1. Is a read-only attempt whose session started an agent the engine cannot see accepted, refused with a retry, flagged to the gate, or stopped at the start?
2. May the started agent's own transcript, which the tool keeps under its home, be read?
3. Should the attended probes look for a way to deny the start, and run P-AG-3?

Ready (2027-01-02), issue #788 (checked by meaning against #89, #91 and #87: denial, tool names, probes; none covers the recording).

Stream B (agy), ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names none. Small to medium size, one run, target 20 USD.

Start note (operator, written by an agent; no decision of the owner is quoted). The evidence is in #788.

On the installed version of the `antigravity` tool (1.6.7, outside the recorded range 1.6.0), a session's model can hand a task to a built-in agent of the tool. In two recent threads, 18 of 26 read-only reading sessions did this. The stream reports the start as a step of its own kind, holding:
- the tool name `invoke_subagent`;
- the agent's kind;
- the task it was given;
- a reference to the agent's own transcript.

It reports none of the agent's own calls. A later step of another kind, with no text, marks a message from the tool to the model. By the usage figures, this message was report-sized in about half of the sessions and short in the rest.

The engine reads both steps as unknown lines:
- no event is pushed;
- the session's record and the status count no call for the start;
- the per-reason counts of unknown lines reach no record.

So the loop's review saw no agent, and some of its kept observations state that none was started or existed, in sessions that had started one. It cannot tell a search by an unseen agent from no search.

In one of these sessions the tool reported a refused call with the action `read_file` and the display name `ReadFile`. The engine kept the display name. The gate paused the run for a tool it could not place, and the answer told the model to use another tool name. No step of the session's stream showed the refused call.

Known to bear on it, read before the plan:
- issue #788;
- `executor-antigravity.spec.md`: EAG-B19, EAG-B20, EAG-B26, EAG-B28, EAG-B30, EAG-B32, EAG-B35 and EAG-B36. This spec is 15 bytes under the size limit, so any behaviour added or changed there needs a split by capability; a moved behaviour keeps its id;
- `executor-antigravity-tools.spec.md` (AGT-B4, AGT-B8);
- `executor-antigravity-command.spec.md` (AGC-B17, AGC-B19, AGC-B20);
- `executor-antigravity-admission.spec.md` (EAD-B6 to EAD-B9, EAD-B14);
- `session-contract.spec.md` (SSN-B7);
- `self-improvement.spec.md` (SIL-B4, the unmapped tool name);
- `gate-and-human.spec.md` (HUM-B24, the class of a refused name);
- research `antigravity-cli-headless` (A14, A29, A33, A34, A39);
- the table of shapes in `tests/fixtures/agy/README.md` (the `step_subagent` row, assumed today);
- `tests/test_antigravity_stream.py`, which pins the step as unknown;
- `improve/digest.py` (how the loop's digest builds a session from the activity journal);
- `run/tool_access.py` (the list of refused names a pause offers);
- issues #89, #91, #87 and #90;
- probe P-AG-3 (`research/rationale-carried-from-the-engine-specs.rsrch.md`).

## Lines seen

These were seen in live runs of `agy` 1.6.7 on 2027-01-01 and 2027-01-02, with `permission_mode` `request-review`. They come from a run's stream, not from a probe. They are written here with placeholders for every path of a machine, every conversation id and the text the model wrote; long lists are cut to `<more>`. A run cannot read those threads' streams, so these are its source for criterion 7.

```
{"event":"init","conversation_id":"<conversation-id>","init":{"model":"<model>","cwd":"/work/toy","tools":["find_by_name","grep_search","invoke_subagent","list_dir","manage_subagents","read_file","<more>"],"permission_mode":"request-review"}}
{"event":"step_update","step_update":{"conversation_id":"<conversation-id>","step_index":14,"state":"ACTIVE","step_type":"subagent","tool_name":"invoke_subagent","subagent_info":{"subagents":[{"type_name":"research","role":"<text>","initial_prompt":"<text>"}]}}}
{"event":"step_update","step_update":{"conversation_id":"<conversation-id>","step_index":14,"state":"DONE","step_type":"subagent","tool_name":"invoke_subagent","duration_seconds":0.45,"subagent_info":{"subagents":[{"type_name":"research","role":"<text>","initial_prompt":"<text>","conversation_id":"<conversation-id>","log_uri":"file://<home>/<transcript>","workspace_uris":["file:///work/toy"]}]}}}
{"event":"step_update","step_update":{"conversation_id":"<conversation-id>","step_index":16,"state":"DONE","step_type":"system_message","duration_seconds":0.0003}}
{"event":"step_update","step_update":{"conversation_id":"<conversation-id>","step_index":2,"state":"DONE","step_type":"tool","tool_name":"manage_subagents","duration_seconds":1.5,"tool_info":{"name":"manage_subagents","parameters":{"Action":"list"},"output":"<text>"}}}
{"event":"result","result":{"conversation_id":"<conversation-id>","status":"SUCCESS","response":"<text>","duration_seconds":33.2,"num_turns":1,"usage":{"input_tokens":70695,"output_tokens":2736,"thinking_tokens":1614,"cache_read_tokens":201378,"total_tokens":73431},"denied_actions":[{"action":"read_file","display_name":"ReadFile"}]}}
```

The `init` tool list on this version holds `read_file` and no `view_file`. That bears on AGT-B1 and AGT-B2, but it is out of scope here.

## Acceptance criteria

1. **A reported start is always recorded.** When an executor's stream reports that the session started an agent of its own, the start is recorded:
   - in the session's activity journal, as a call of the tool that starts agents;
   - in the session's record, among its tool calls;
   - in the status, in the count of its tool calls.

   The record marks it as a start of an agent and keeps the agent's kind as the stream names it. No start the stream reports is left as an unknown line alone.
2. **A never-granted call is named as such.** A call of a tool the executor declares never granted (AGT-B4), the start of an agent among them, is named as never granted in the session's record. It stays counted wherever a tool name outside the tool map is counted today (SIL-B4), so no count the loop had before is lost.
3. **The blind spot is stated beside the start.** A session that started an agent says, in its record and in its unit's entry of the status, that the agent's own calls are not seen by the engine. The loop's digest of the session, which its review reads, lists each start with the agent's kind.
4. **Skipped lines are counted in the record.** What the engine could not map of a session's stream is in the session's record, as the number of lines for each reason of the closed list. A reason no line had counts zero. A step the tool reports with no content the engine can read, such as a message from the tool to the model, is counted there by its kind. A shape the tool adds is then visible without reading the raw stream.
5. **A refusal is named by what it refused.** A refusal the tool reports is recorded, and offered in a pause, by the permission it refused, in the engine's words for it. It is never presented as a tool the session does not have when its action is one the executor knows. Which tools a refused permission stands for is stated in the spec. A refusal for a call that no tool step of the session shows is recorded as a refusal of a call the engine did not see.
6. **Outcomes stay as they are.** Recording a start, naming a never-granted call and counting skipped lines change neither an attempt's outcome, nor its gate's verdict, nor whether the run pauses. What a start means for an attempt is left to the owner.
7. **The shapes are recorded as observed.** The table of shapes marks the start-of-agent step, the step of a message to the model and the refusal of the lines above as observed: on that version and those dates, seen in a run's stream, with those lines as fixtures. The fixtures hold the placeholders above and no path of a machine, conversation id or text a model wrote. Research `antigravity-cli-headless` gains one row for what was seen, with the version, the dates and that it was seen in runs.
8. **Tests.** Tests are model-free, use stand-in streams built from the lines above, and each fails at the base:
   - a stream with a start of an agent and a message step: the start is a recorded call with its mark and kind, it is named as never granted, the record and the status say the agent's calls are not seen, the digest lists the start, the message step is counted by kind, and the attempt's outcome is the same as without the start;
   - a stream with lines of an unknown kind: the record holds the counts per reason;
   - the refusal above: it is named by its permission, and the pause does not present it as an unknown tool;
   - a refusal with no tool step for its call: it is recorded as a refusal of a call the engine did not see;
   - the existing shell refusal (display `Bash`, action `command`) is unchanged.
9. **Spec hygiene.** No number appears in code without a spec behaviour that names it. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide. Ids are numbered on with each spec's own prefix. Each spec stays within the spec rule's size limit, and a split keeps the moved ids.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user. It says a reading step on the Antigravity CLI now shows when the model handed work to an agent of its own whose steps the engine cannot see, and names a refused read as the permission it was. The line stays within the limit the release-content rule sets.

Verify: the repository's declared commands for the engine, each whole-suite command written exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; `ruff check src tests`; `mypy` on the changed source files.

## Out of scope

- What an attempt or a session that started an agent gets: accept, refuse, flag or stop. That is owner question 1.
- Reading the agent's own transcript (owner question 2; AGC-B17).
- Denying the start at launch (owner question 3; AGC-B6 has no spelling for it; isolated mode is #89).
- The names the prompt's tools block gives, and the tool-name sets of the installed version (AGT-B1, AGT-B2, #91).
- The tools of the installed version that neither the tool map nor the never-granted list names.
- The recorded version range in `data/executor_compat.json`.
- The package's reading prompt and procedure (`vo1`).
- The loop's categories and the wording of its observations.

## Must not run beside

- **op2 (live).** It edits `run/runner.py`, `run/nodes.py`, `cli/main.py`, `durability/*`, `observe/stop_document.py`, `workspace.py`, `settings.py` and `improve/record.py`. This request should need none of them: the session record's fields come from the executor's marks and tool calls. If the plan finds it must change `run/nodes.py` (the `agent_run` record) or `observe/stop_document.py` (the pause text), it says so in the plan and waits for op2 to land.
- **vo1.** It edits the temperspec package's prompts and specs; this request touches neither.
- **us1.** It edits `run/outside.py`, `run/recorded.py` and `run/checks.py`; this request touches none.
- **sg3** and any other run that edits `improve/*.py`: this request edits `improve/digest.py`.
- **Any run** that edits `executors/antigravity*.py`, `executors/capabilities.py`, `executors/summary.py`, `run/tool_access.py`, `improve/digest.py`, the `executor-antigravity*` specs or `tests/fixtures/agy/`.

Likely files (under `plugins/tempergraph/engine/` unless noted):
- `src/tempergraph/executors/antigravity.py` (the step reading, the refusal's name);
- `src/tempergraph/executors/antigravity_executor.py` (the marks: never-granted calls, the blind-spot line, the skipped-line counts);
- possibly `src/tempergraph/executors/summary.py` (the capability and summary of the start) and `src/tempergraph/run/tool_access.py` (how a refused permission is offered);
- `src/tempergraph/improve/digest.py` (the start in the digest);
- possibly `src/tempergraph/observe/detail.py` (the unit's status entry);
- `tests/test_antigravity_stream.py` and the other `tests/test_antigravity_*.py` the change reaches;
- `tests/fixtures/agy/observed/` and `tests/fixtures/agy/README.md`;
- `../docs/specs/executor-antigravity.spec.md` (split), `../docs/specs/executor-antigravity-admission.spec.md` if the status entry is its behaviour, and `../docs/research/antigravity-cli-headless.rsrch.md`;
- the changelog file.
