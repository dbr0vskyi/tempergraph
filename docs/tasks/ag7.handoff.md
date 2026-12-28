# Hand-off: ag7

## Problem

The spec of the Antigravity executor says that its gatekeeper denies a tool outside the session's allow-list, answers nothing for an allowed call and logs a line, with its examples in list names, although a hook call carries step names. It says nothing of the pairs, a never-granted tool, input the gatekeeper cannot read, a log it cannot write, the way it is started or how fast it starts. This run states those rules as a spec of its own, keeps EAG-B5 as the executor's side (the `denied` events made from the log), and names what `agy` does with a hook that crashes or times out as an open question.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/executor-antigravity-gatekeeper.spec.md` (AGK-B1, AGK-B2, AGK-B3, AGK-AC1, AGK-AC2); EAG-B5 in `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` is reworked to the executor's side, so the decision by the name a call carries, the pairs and the never-granted precedence are stated once, in AGK
- G2: `plugins/tempergraph/docs/specs/executor-antigravity-gatekeeper.spec.md` (AGK-B4, AGK-B5, AGK-AC3) and its open question on a hook process that crashes or runs past its timeout
- G3: `plugins/tempergraph/docs/specs/executor-antigravity-gatekeeper.spec.md` (AGK-B7, AGK-B8, AGK-AC5, AGK-AC6)
- G4: `plugins/tempergraph/docs/specs/executor-antigravity-gatekeeper.spec.md` (AGK-B6, AGK-B9, AGK-B10, AGK-AC4, AGK-AC7, AGK-AC8)

## Uncertainties closed

- U1: Assumed: the session gives both paths as arguments of the hook command, `--allow-list` and `--log` (AGK-B6, AGK-B8). No file says whether `agy` hands its environment to a hook or whether a hook command takes arguments (research `antigravity-cli-headless`, A28, lines 84 and 115, records the hook's standard input only), the engine writes the command string itself, and an argument leaves where the two files live to the wiring, so the three files EAG-B10 lists for the home and EAG-AC2 stay as they are. If wrong: when `agy` runs a hook with no arguments, AGK-B6 and AGK-B8, their scenarios and AGK-AC4 and AGK-AC6 change to fixed names in the home or to the environment, and EAG-B10's file list changes with them
- U2: Assumed: at most twenty times the time that the same interpreter takes to start and end with a program that does nothing, both timed on the same machine (AGK-B10, AGK-AC8). No file gives a number: the task, the triage note, the specs and the research hold none (searched start, startup, latency, hook bound). The form follows the one precedent for a timing criterion that must hold on any machine: a fixed multiple of a calibration, timed in one process (`plugins/tempergraph/docs/specs/supervision-cost.spec.md`, SCO-AC4, line 131; `plugins/tempergraph/engine/tests/conftest.py`, lines 196-224, `within_calibration`). The figure is an estimate from the import list, not a measurement (no shell in this step): the tables come from `executors/capabilities.py`, which imports `tempergraph.contracts` (72 classes, `contracts.py` lines 7-14), so a gatekeeper that reads them is expected at a few times a bare start, and one that loads a package outside the standard library at tens of times. If wrong: a figure too tight fails the timing test on a slow runner, one too loose lets a slow gatekeeper pass; the number is in AGK-B10, AGK-AC8 and one constant of the test
- U3: Assumed: the allow-list file is a UTF-8 JSON array of tool names (AGK-B6, AGK-B5). It tells an empty list (`[]`, every call denied) from a broken or half-written file (an error, every call denied), it needs only the standard library, and a name can never hold a line break. If wrong: AGK-B6, the allow-list scenarios of AGK-B2 and AGK-B5 and AGK-AC1 and AGK-AC3 change to the other format (one name on each line), and the wiring writes that format
- U4: Answered: in three parts. An allow-list file that is missing, cannot be read or is not a list of names is a failure of the gatekeeper's own, which criterion 3 of the task makes a deny (AGK-B5); an empty list holds no name, so every call is outside it and is denied (AGK-B2, second scenario). The never-granted key `browser_*` is the only key that ends in `*` (`plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py`, lines 102-122, `browser_*` at line 110); AGT-B7 (`plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md`, lines 59-63) says it stands for every tool that drives a browser, and the one code that matches the keys against names reads it as a pattern (`plugins/tempergraph/engine/tests/test_antigravity_tools.py`, lines 139-147, `fnmatchcase`), so AGK-B3 says that a never-granted name ending in `*` stands for every name that begins with the text before it. An entry of the allow-list is a name and never a pattern (assumption A5 of the triage note; AGK-B2, third scenario)

## Changed documents

- `plugins/tempergraph/docs/specs/executor-antigravity-gatekeeper.spec.md`: new (AGK-B1 to AGK-B10, AGK-AC1 to AGK-AC8, one open question); 107 lines, between 11,000 and 11,999 bytes
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: EAG-B5 and EAG-AC6 reworked; one row each under `Depends on` and `Does not own`; the file stays at 296 lines and under 30,600 bytes (it was between 30,300 and 30,399 before, so it had no room for the new behaviours)
- `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md`: collateral, reported: one clause of the Purpose cited EAG-B5 for "outside every allow-list"; it now cites AGK-B2, where that rule is stated
- `plugins/tempergraph/docs/specs/README.md`: one line for the new spec

## Decisions

- The triage note lists no owner decision, and none was asked
- The gatekeeper's behaviours are a spec of their own (AGK) and not new behaviours of `executor-antigravity.spec.md`: that spec had 321 to 420 bytes free (assumption A4 and U5 of the triage note)
- EAG-B5 is reworked and not moved: it keeps its id and its place and states the executor's side (one `denied` event for each `deny` line of the log, none for an `allow` line), because the outcome spec links it for those events (`plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`, EAG-B6, line 68); what the gatekeeper answers, matches and logs left it for AGK-B1 to AGK-B8, and EAG-AC6 now names the executor's side only
- No decision record is written: no gap is `decision needed`, and nothing contradicts the two accepted records (`isolated-config-home-for-antigravity` and `a-deny-list-given-by-settings-serves-the-operators-own-home`): the gatekeeper still answers `deny` or nothing and never `allow`, and EAG-B10's contents of the home are unchanged
- Assumptions A1 to A5 of the triage note hold as written: the tables of `executors/capabilities.py` are read and not edited (AGK-B1, AGK-B3), the shapes are those of research A28 and A29, "answers nothing" is an empty standard output and exit code 0 and a deny is the JSON object `{"decision":"deny","reason":...}` (AGK-B1, AGK-B2), and an entry of the allow-list matches a name exactly (AGK-B2)
- What `agy` does with a hook that crashes or times out is not decided: it is the open question of AGK, with the rest of probe P-AG-2 as its way to an answer (the task's P-AG-2b); no behaviour is written for it
- The three decision-record pair leads of the check preview (`cross-executor-judging` with `judge-isolation-per-executor` and with `two-first-class-executors`, and `isolated-config-home-for-antigravity` with `two-first-class-executors`) are left as they are: each pair is among accepted records that name each other by path, the main spec linked those records before this run, and this run changes no record

## Architectural behaviours

- EWB-B2: met. The new spec, the edits and the README line name no workflow package and no identifier that a package declares
- EWB-B6: met. The gatekeeper is a mechanism of the executor, stated without a workflow

## Inferred behaviours

- AGK-B3, a never-granted name that ends in `*` stands for every name that begins with the text before it: read in `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (line 110), AGT-B7 and tested in `plugins/tempergraph/engine/tests/test_antigravity_tools.py` (lines 139-147); criterion 2 of the task does not say how `browser_*` matches
- AGK-B4, the definition of a name the gatekeeper cannot use (missing, not a string, empty, or holding a space or a control character): the one-line-per-decision rule that EAG-B5 held and criterion 4 state would break on a name with a line break; criterion 3 asks only for "no tool name"
- AGK-B4, the third scenario and the Purpose (only `toolCall.name` is read, so a call without the other recorded fields is decided by its name): criterion 3 asks for a deny on input that is "not the recorded shape"; the research records the fields (A28) and the decision depends on the name alone
- AGK-B7, the decision word `allow` for a call the gatekeeper answers nothing for, the layout (name, one space, word) and the hyphen in place of an unusable name: the old EAG-B5 named "the decision word" and showed `write_to_file deny`, and no file names the word of an allowed call; the hyphen is a word no tool name can be
- AGK-B7, no part of the call in the answer or in the standard error: criterion 4 asks it of the log; the same intent (the log shows no content of a call) and the fixed reason of criterion 1 extend it to the other two outputs
- AGK-B6, the two arguments, the JSON array and nothing but the answer on standard output: assumed (U1, U3); the empty standard output of an allowed call is assumption A3 of the triage note
- AGK-B9, "beyond what a bare interpreter start loads": the measure that makes "the standard library and the engine's own modules" decidable in a virtual environment whose start loads a finder of the engine's own install; criterion 5 says "small modules", a word two readers measure differently, so AGK-B9 bounds what is loaded and AGK-B10 bounds the time
- AGK-B10, the multiple: assumed (U2)
- EAG-B5, `name` given as EAG-B19 gives a tool name: EAG-B19 and AGT-B2 (a hook call carries the step name, A29, and the event names the tool as every other event does)

## Open questions

- What does `agy` do with a tool call when its hook process crashes or runs past its timeout: a) it runs the call; b) it blocks the call? A probe settles it, not a person's choice (the rest of probe P-AG-2, the task's P-AG-2b; research `antigravity-cli-headless`, open questions). Until answered: the spec states what the gatekeeper answers and logs and says that the rest is not decided (the open question of `executor-antigravity-gatekeeper.spec.md`)

## Left to the plan

- U5 (Detail): answered by measuring: `executor-antigravity.spec.md` held 296 lines and between 30,300 and 30,399 bytes of 30,720, so the new rules are a spec of their own; the plan keeps each of the specs within 400 lines and 30,720 bytes, and adds the new spec to the two size guards that list the four executor specs by name (`plugins/tempergraph/engine/tests/test_antigravity_records.py`, lines 20-21 and 79-83; `plugins/tempergraph/engine/tests/test_antigravity_classify.py`, lines 468-473) if it wants it guarded
- U6 (Detail): the wording of the fixed reason: AGK-B2 says only that it is one text, the same for every denial and holding no part of the call; the layout of the log line is stated (AGK-B7)
- The name and place of the module under `executors/` (the spec names none; a test starts it by name) and the interpreter and quoting of the hook command, which the wiring writes
- The test of AGK-B10: the plan chooses how a stand-in call is timed with `within_calibration` (the helper times each side twice and keeps the shorter); if the engine's own import cost makes twenty too tight on a slow machine, the options are a looser multiple, which is a change of AGK-B10 and AGK-AC8, or a module that reads the two tables without loading `contracts.py`, which edits `capabilities.py` (assumption A1; a run on the Antigravity specs or on `capabilities.py` must not run beside)
- The test of AGK-B9: how the loaded modules are listed (the standard library names come from `sys.stdlib_module_names`, Python 3.10 and later; the engine needs 3.11), and a bare start as the baseline
- A hook whose standard input stays open: the research does not say that `agy` closes it; whether the gatekeeper reads to the end of the input or one JSON document is the plan's, because a gatekeeper that waits on an input that never ends runs into the 10 s timeout of EAG-B10, whose result on `agy`'s side is the open question
- Two hook processes that append to one log at once (parallel calls): each line must stay whole; a short single write in append mode is the usual way
- The log file's first use and its removal: opening in append mode creates the file when its folder exists, a session with no tool call leaves no file, and the executor's reading of a missing file or of a line it cannot read (EAG-B5; compare EAG-B27 for the stream) is the wiring's; the `denied` event of a `-` line has the name `-`
- The name a hook call carries for an MCP tool (probe P-AG-6 not run): until it is seen, an allow-list entry for an MCP tool matches only a call that carries exactly that text and any other MCP call is denied
- A name that is usable by AGK-B4 and very long: no length bound is stated
- Whether a name written to the log passes the engine's scrubber (SEC-B8, `plugins/tempergraph/docs/specs/security.spec.md`; `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` imports only `re`): the log holds only a name with no space or control character
- Where the allow-list file and the decision log live, who writes and removes them and when (the wiring, EAG-B10; a path outside the session home keeps the home to the three files of EAG-B10 and EAG-AC2 true)
- EAG-AC6 has no test until the executor reads the log: the criteria of EAG-AC2 and EAG-AC7 are in the same state, and the criteria of AGK carry every test of this task
- Every test carries its criterion's id in its name or a comment (AGK-AC1 to AGK-AC8); a test builds its hook input of the shape in research A28, since no recorded hook input exists (`plugins/tempergraph/engine/tests/fixtures/agy/README.md`, line 46, marks `event_hook` assumed)
- The change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (next free id after the last `E0.14.0-n`) and the version check of the task are the code step's
- A release of `agy` that renames a step name (research A18 lists retired legacy names): a call that carries a name no list holds is denied (AGK-B2) and shows as a `denied` event; no behaviour is written for it

## Reach

- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 17, 35, 65): `TOOL_NAMES` is built from `ANTIGRAVITY_TOOL_PAIRS` as step name to list name, the direction a hook comparison needs
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 7-14 and its 72 class definitions): imported by `capabilities.py`, so a gatekeeper that reads the tables loads it; it is the weight AGK-B10 measures
- `plugins/tempergraph/engine/src/tempergraph/__init__.py` (line 6) and `plugins/tempergraph/engine/src/tempergraph/constants.py` (lines 7-9): loaded with any engine module; they import only the standard library
- `plugins/tempergraph/engine/src/tempergraph/executors/mcpproxy.py` (lines 1-11, 215): the one standalone `python -m` module of `executors/`, its docstring names the way it is run
- `plugins/tempergraph/engine/tests/conftest.py` (lines 196-257): `within_calibration`, `scripted_timer` and the test that pins the form of SCO-AC4, the helper a timing test uses
- `plugins/tempergraph/engine/tests/test_antigravity_tools.py` (lines 99-147): pins the pairs and the never-granted list that the gatekeeper reads
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (EAG-B6, line 68): reads the `denied` events that EAG-B5 makes from the log

## Reading list

- `plugins/tempergraph/docs/specs/executor-antigravity-gatekeeper.spec.md` (AGK-B1 to AGK-B10, AGK-AC1 to AGK-AC8, the open question): the behaviours and criteria the plan implements and tests
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B5, EAG-AC6, EAG-B10, EAG-B19): the executor's side of the log, the hook entry with its 10 s timeout and the rule that gives a tool one name
- `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md` (AGT-B1, AGT-B2, AGT-B4, AGT-B7, AGT-AC2, AGT-AC4): the list names, the pairs and the never-granted tools the gatekeeper compares with
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 85-122): `ANTIGRAVITY_TOOL_PAIRS` (95-99) and `ANTIGRAVITY_NEVER_GRANTED` (102-122, `browser_*` at 110), read and not edited
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 17, 35, 65): how the pairs are turned into a step-name map
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 7-17): what importing `capabilities.py` loads
- `plugins/tempergraph/engine/src/tempergraph/executors/mcpproxy.py` (lines 1-11, 215): the form of a standalone `python -m` module in `executors/`
- `plugins/tempergraph/engine/tests/conftest.py` (lines 196-257): the timing helper and the precedent for a multiple
- `plugins/tempergraph/engine/tests/test_antigravity_tools.py` (lines 99-147): how the tables are pinned and matched
- `plugins/tempergraph/engine/tests/test_antigravity_records.py` (lines 20-21, 79-83) and `plugins/tempergraph/engine/tests/test_antigravity_classify.py` (lines 468-473): the size guards of the executor specs
- `plugins/tempergraph/engine/tests/fixtures/agy/README.md` (lines 46, 100): the hook rows (`event_hook` assumed, a hook's deny not determined): no recorded hook input exists
- `plugins/tempergraph/docs/research/antigravity-cli-headless.rsrch.md` (A16, A17, A18, A28, A29, open questions at lines 115 and 118): the shapes of the hook's input and answer, the two sets of names, and what is not known of a crashed or timed-out hook
- `plugins/tempergraph/docs/adr/isolated-config-home-for-antigravity.adr.md` (Decision, line 18): the deny-only gatekeeper in the isolated home, not edited
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (lines 1-40): the form of a change note and the last id in use
