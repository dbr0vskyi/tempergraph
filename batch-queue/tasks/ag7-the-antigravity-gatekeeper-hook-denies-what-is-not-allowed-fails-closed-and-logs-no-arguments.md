The Antigravity executor has a gatekeeper hook module that denies every tool call outside a session's allow-list, decides by the name the hook call carries, fails closed on any input it cannot read, and logs one line per decision with no argument text, so that the isolated mode can later be wired on a tested guard (issues: #340; parent #89, #35)

Ready (2026-12-28), small, one run, target 15 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-28; written by an agent, no decision of the owner is quoted except: `agy` may be used, with Gemini models only, and the Antigravity work is one of the three streams now). The hook's input and answer shapes are recorded on the integration branch: issue #86 (P-AG-2, on 1.5.15: stdin carries `toolCall.{name,args,id}`, `cwd`, `conversationId`, `modelName`, `stepIdx`, `lastUserInput` and `transcriptPath`; an answer `{"decision":"deny","reason":...}` blocked the call), the research note `antigravity-cli-headless.rsrch.md` and spec `executor-antigravity-tools.spec.md` (the two name sets, the pairs, the never-granted list). The hook call names a tool by its step name (`read_file`, `write_file`, `run_command`), while EAG-B5's example allow-list is written in list names (`view_file`, `write_to_file`): the module must decide by the name the call carries. Nothing launches `agy` in this change and no session home is made: wiring the hook into a session home is the rest of #89. Spec first (`executor-antigravity.spec.md` EAG-B5, EAG-AC6; `security.spec.md`). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: issue #340 and #86 whole; `executor-antigravity.spec.md` (EAG-B4, EAG-B5, EAG-B6, EAG-AC6, the open questions), `executor-antigravity-tools.spec.md` (AGT-B1 to B9), the decision records `isolated-config-home-for-antigravity` and `a-deny-list-given-by-settings-serves-the-operators-own-home`, `security.spec.md` (what may be logged), `executors/capabilities.py` (`ANTIGRAVITY` and the pairs and never-granted list beside it), the fixtures under `engine/tests/fixtures/agy/`.

## Acceptance criteria

1. Given a hook call on its standard input, the module answers deny with a fixed reason for a tool outside the session's allow-list, and answers nothing for an allowed one, by the name the call carries. An allow-list written in list names allows the paired step name; a tool with no pair is allowed only by the name the call carries.
2. A never-granted tool is denied whatever the allow-list says.
3. It fails closed: input that is not readable, not the recorded shape, has no tool name, or any internal error gives a deny, never an allow and never silence. What a crash or a timeout of the hook process does on `agy`'s side is not decided here (P-AG-2b in #87); the spec says so.
4. It appends one line per decision to a decision log the session names: the tool's name and the decision word, and no argument, path, prompt or other field of the call. A log it cannot write gives a deny.
5. It runs as a standalone `python -m` entry, reads its allow-list from a file the session gives it, imports nothing beyond the standard library and the engine's own small modules, and starts fast enough to be called on every tool call (the spec states the bound and a test measures it on a stand-in).
6. Tests, generic and model-free, each failing at the base: an allowed tool by its step name and by a paired list name; a tool outside the list; a never-granted tool on the list; each fail-closed case of criterion 3; the log of a call whose arguments hold a planted canary (no canary in the log); an unwritable log; the module run as a process on recorded hook input of #86's shape. No test starts `agy` or a model session or pins a fixed change note id.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased engine 0.14.0; one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id read at the run's base, written for a user: the Antigravity executor has a tested guard that denies tools a session may not use; the executor still cannot be chosen; its `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The session home and wiring the hook into it (#89); launching the tool (`ag4`); live probes; what `agy` does with a hook that crashes or times out (#87); any model choice.

Likely files: one new module under `executors/`, `executor-antigravity.spec.md` (or a spec of its own beside it), tests, one change note.

Must not run beside: a run that edits `executors/capabilities.py` or an `executor-antigravity` spec (`ag4`).
