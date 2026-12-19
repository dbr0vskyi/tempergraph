---
task: ag3
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md, plugins/tempergraph/docs/specs/executor-antigravity.spec.md, plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md, plugins/tempergraph/docs/specs/worktree-mode.spec.md, plugins/tempergraph/docs/specs/security.spec.md, plugins/tempergraph/docs/specs/gate-and-human.spec.md, plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md]
---

# Plan: the engine pins what it would give `agy` for a step and a read-only session

## 0. Hand-off

- Triage note: `docs/tasks/ag3.triage.md`; hand-off: `docs/tasks/ag3.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (all), `executor-antigravity.spec.md` (EAG-B8, B9, B10, B12, B26, B32, B33, AC17, AC18), `executor-antigravity-outcome.spec.md` (AGO-B3, B7, B20, AC15, AC17, AC18), `security.spec.md` (SEC-B5). The specs are already written by discovery; no row of this plan edits a spec, a decision record or `.claude/` (the ADR `isolated-config-home-for-antigravity` is not contradicted: no isolated home or config home is built).
- Extra files opened beyond the reading list, and why: the tests `test_antigravity_shapes.py`, `_classify.py`, `_gate.py`, `_containment.py`, `_stream.py` (lines 255-295) and `test_source_rules.py` (they pin the class-word set, the denied name `Bash`, the table parsers and the module lists that change); `executors/summary.py` (`capability_of`, used to map a failed call's tool name); `0.12.1.json` (the change-note shape); `tempergraph.commands.json` and `tempergraph.regenerations.json` (no row names a regenerated output).
- Why this design: a sibling module `executors/antigravity_command.py` holds constant tables and one pure function; `antigravity.py` changes only in the denied-name table (EAG-B32) and an optional capabilities argument of `classify_outcome` (AGO-B20); `capabilities.py` changes by the one field `step_allow_rules` (operator's ruling G7 = b, U1 = b: criterion 7 is read as "one field changes; the other four stay false; a test pins all five"). Nothing else outside `executors/` or the tests changes, so `contracts.py`, `claude.py`, `launcher.py`, `session.py`, `preflight.py` and `tool_access.py` show no diff.
- Settled "left to the plan" lines:
  - U4: the listed efforts are `ANTIGRAVITY.efforts` (`low`, `medium`, `high`); an effort not in it gives no `--effort` (AGC-B3). SEC-B5 "checked values": a model slug that is not a plain name (letters, digits, `.`, `_`, `-`, `:`, `/`, not starting with `-`) or a print timeout that is not a positive integer makes the function raise `ValueError`; a test carrying SEC-B5 pins both. No spec behaviour is added beyond SEC-B5.
  - U5: the worktree fact is `SessionRequest.in_engine_worktree` (`contracts.py` line 737), passed by the caller; only the three observed deny spellings exist, `edit` being checked as `write` (AGC-B6, AGC-B10).
  - Wording of `unenforced` and `unmapped` entries, the refusal shape (a frozen dataclass with `code` `confinement_unavailable` and the reason text "no workspace boundary observed in agy 1.6.0"), the standard-input line template (the constant `{"event":"user","message":{"content":"<text>"}}`, never a prompt) and the two goldens are chosen by the code step; the goldens are written by the test rows and compared to the output as loaded JSON.
  - A request with prefixes and no `shell`: AGC-B9 denies `command(*)`; no `unenforced` entry is written for the prefix (no spec behaviour states one); the test pins the deny only. A read-only request that also declares `edit`, `write` or `shell`: AGC-B7 gives the same settings; the result reports nothing about it. Empty facts, a capability or prefix given twice: the result is one function of the facts (AGC-B2); duplicates collapse to the first occurrence; no separate behaviour is written.
  - `capabilities` argument of `classify_outcome`: `None` means not given (`tool_failed`); a given set, even empty, is the declared set. A failed call counts when `capability_of` maps its tool name and that capability's family (`mcp`, `skill` before the colon) is outside the set; a call no table maps stays `tool_failed`. A session with a declared and an undeclared failed call is `rule_denied` with the undeclared name only in `denied` and both in `failed_calls`.
  - RST-B29 says "a `denied` event": a `rule_denied` session has none, so the gate stand-in test builds the `SessionResult` from the `Summary` with `denied` replaced by the outcome's `denied` names (as `session.py` lines 62-63 do for events); `nodes.py` lines 839-851 are read, not changed.
  - A denied action with no display name keeps the empty name; no test row.
  - The sandbox opt-in of EAG-B16 has no request fact: AGC-B4 pins `--sandbox` absent from the given arguments.
  - Open question 1 (a denied name that maps to `shell`): the default `a` stands. Criterion 9's "class `undeclared_tool` when undeclared" is not what HUM-B24, TSA-B7 and `tool_access.py` line 86 give for a shell name; the proof follows EAG-AC18: capability `shell`, class `unclassified` with no call record, and `command` with the prefix fix when a failed call record exists, declared or not. Open question 2 (`rule_denied` for a capability no setting denies): as AGO-B20 is written.
- Tests left out of the verification list: none that names an edited file; the list below holds every test file carrying an id of EAG, AGO, AGC or WTR-B25 (`test_worktree_executors.py`, `test_worktree_probes.py`, `test_writer_branches.py`, `test_map_concurrent_writers.py`), every test that globs the specs folder, and every test that names `0.12.1.json` or the changelog folder or `fixtures/agy`.
- Existing tests that pin what changes, each given a row by the expand step: `test_antigravity_classify.py` (`CLASS_WORDS` line 32, `denied == ("Bash",)` line 181, the table-row loop at line 130), `test_antigravity_stream.py` (denied event name and `summarize(...).denied` at lines 275 and 280), `test_antigravity_gate.py` (`res.denied`, entry name and `capability is None` of the two soft-denial tests), `test_antigravity_shapes.py` (`_all_texts`, the new third table, the `rule_denied` row of the second table), `test_antigravity_containment.py` and `test_source_rules.py` (module lists).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A pure function takes the session facts and returns arguments, working directory, settings, the standard-input line shape, `unenforced` and `unmapped`, or a refusal; it depends on the facts alone and a skill or MCP capability goes in `unmapped` | AGC-B1, AGC-B2, AGC-B15, AGC-AC1, AGC-AC6 |
| R2 | AC 2 | The arguments are exactly the constants and checked values of AGC-B3, never a flag, path or prompt text of AGC-B4, and the workspace is only the working directory; the permission-skipping flag is pinned absent from built lines, and settings never hold `toolPermission`, a hook, an allow entry, a bare name, a path or `regex:` pattern | AGC-B3, AGC-B4, AGC-B5, AGC-B6, SEC-B5, AGC-AC2 |
| R3 | AC 3 | A read-only session's settings are exactly the three deny entries, equal to the golden, with the spec saying why `command(*)` is there, 4 of 4 runs, and reads outside the workspace not prevented | AGC-B7, AGC-AC3 |
| R4 | AC 4 | A step's settings deny file writes when it may not write or is outside a worktree, deny commands when `shell` is undeclared, deny no write when only one of `edit` and `write` is declared (the other in `unenforced`), list a declared shell as wider than declared and every capability with no observed spelling as unenforced; proven for each capability alone, together and none | AGC-B8, AGC-B9, AGC-B10, AGC-B11, AGC-B12, AGC-AC4 |
| R5 | AC 5 | When the declaration requires confinement of a step that may write, or of a read-only session, the result is the refusal `confinement_unavailable` with no arguments or settings; otherwise `unenforced` lists reads outside the workspace and, for a step that may write, writes outside it | AGC-B13, AGC-B14, AGC-B16, AGC-AC5 |
| R6 | AC 6 | The README of the fixtures gains a table with one row for each argument, settings key and rule spelling given, "observed" with its capture name, plus a "not determined" list; a test refuses an observed row with no capture name and a given spelling no row names | AGC-B18, AGC-AC8 |
| R7 | AC 7 | `ANTIGRAVITY.step_allow_rules` becomes false and the builder gives no allow rule; no other field changes; a test pins `step_allow_rules`, `restricts_judge_tools`, `enforces_step_tools`, `isolates_user_config` and `judge_mcp` false | EAG-B8, EAG-B33, AGC-B6, EAG-AC17 |
| R8 | AC 8 | No parameter, return part, flag or setting holds a credential, config home or `HOME`; a source scan of the new module finds no sign-in or token file name, no `HOME` variable and no file read | AGC-B17, AGC-AC7 |
| R9 | AC 9 | A soft denial's `denied` event and session `denied` names carry the engine tool name for a mapped (display name, action) pair (`Bash`, `command` to `run_command`) and the display name unchanged otherwise; given to the gate the mapped name has capability `shell`, the unmapped one stays `unclassified` | EAG-B26, EAG-B32, EAG-AC18 |
| R10 | AC 10 | `classify_outcome` takes optional declared capabilities; an exit 0, SUCCESS session with no denied event and a failed call of a mapped capability outside the set is `rule_denied` with `ok` true, the engine tool name in `denied`, the error type kept and no message read; otherwise `tool_failed`; on the gate stand-in an ok session is not paused, a blocked or not ok one pauses with `tool_access` offering the grant and spends no retry or infra try | AGO-B3, AGO-B7, AGO-B20, AGO-AC17, AGO-AC18 |
| R11 | AC 11 | Two golden files under `tests/fixtures/agy/command/`, a read-only session and a step declaring `read`, `shell` (one prefix) and `write` in a worktree, are compared as loaded JSON to the output | AGC-AC3, AGC-AC4 |
| R12 | AC 12 | Nothing reaches a user or a real tool: no process, `PATH`, sign-in, network, home folder or environment variable is used; no module outside `executors/` imports the new module (the two test lists gain it only); the registry, `SHIPPED_EXECUTORS`, `EXECUTOR_NAMES` and `executor_compat.json` are unchanged; `contracts.py`, `claude.py`, `launcher.py`, `session.py` and `preflight.py` are untouched; one change note in `0.12.1.json` says no user-visible behaviour changes | AGC-B2, AGC-AC1, EAG-AC17 |
| R13 | AC 13 | The new golden files and README rows hold placeholders only, and the privacy scan of `test_antigravity_shapes.py` reads them | AGC-AC8 |

## 2. Phases

### Phase 1: The command builder

Goal: a pure `antigravity_command` function returns the arguments, working directory, settings, line shape, `unenforced`, `unmapped` or the refusal `confinement_unavailable`, proven by tests and two goldens, with the capability field and credential rules pinned.
Weight: medium

### Phase 2: Soft-denial naming and the `rule_denied` class

Goal: a soft denial names the engine tool of a known display name, and `classify_outcome` names a failed call of an undeclared capability `rule_denied`, with the gate's decision proven on stand-ins.
Weight: heavy (large-context)

### Phase 3: Table, containment, privacy and change note

Goal: the README rows, their table test, the containment and source-rule lists, the privacy scan of the new files and the one change note state and guard what phases 1 and 2 give.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_command.py tests/test_antigravity_classify.py tests/test_antigravity_containment.py tests/test_antigravity_gate.py tests/test_antigravity_shapes.py tests/test_antigravity_stream.py tests/test_preflight.py tests/test_claude_executor.py tests/test_conformance.py tests/test_launcher.py tests/test_source_rules.py tests/test_scrub.py tests/test_docs.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_cause_bindings_documents.py tests/test_check_back_target_documents.py tests/test_improvement_aims.py tests/test_engine_names_no_workflow_setting.py tests/test_blueprint.py tests/test_release_content.py tests/test_engine_distribution.py tests/test_version_places.py tests/test_upgrade.py tests/test_subworkflow_upgrade.py tests/test_repository_tags.py tests/test_repository_versions.py tests/test_package.py tests/test_command_turn_text.py tests/test_worktree_executors.py tests/test_worktree_probes.py tests/test_writer_branches.py tests/test_map_concurrent_writers.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/engine/tests/fixtures/agy/README.md`: gains the table of emitted spellings with capture names and the "not determined" list (criterion 6), the row for the class `rule_denied` in the second table, and the command folder in its description of the fixtures
