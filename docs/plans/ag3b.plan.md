---
task: ag3b
complexity: simple
status: completed
specs: [plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md, plugins/tempergraph/docs/specs/executor-antigravity.spec.md, plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md, plugins/tempergraph/docs/specs/budgets-and-failures.spec.md, plugins/tempergraph/docs/specs/gate-and-human.spec.md]
---

# Plan: pin what the engine would give `agy` for a step and a read-only session, and the class of a soft denial

## 0. Hand-off

- Triage note: `docs/tasks/ag3b.triage.md`; hand-off: `docs/tasks/ag3b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (AGC-B1 to AGC-B18, AGC-AC1 to AGC-AC8), `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B32, EAG-B33, EAG-AC17, EAG-AC18), `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B20, AGO-B21, AGO-AC17 to AGO-AC19), `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md` (BUD-B11, BUD-B18, BUD-AC16). `plugins/tempergraph/docs/specs/gate-and-human.spec.md` (HUM-B24) is unchanged and was read through the hand-off.
- Why this design: the builder, the table of soft-denial names, the class `rule_denied`, the `ANTIGRAVITY` field change and the spec edits of this thread are already on the branch; discovery wrote EAG-AC18's class, BUD-B18, BUD-AC16 and the narrowing sentence. No source file changes, because each criterion already holds in `antigravity_command.py`, `antigravity.py`, `capabilities.py` and `tool_access.py`. The plan adds the tests that make each criterion carry its id and closes the gaps the review of the first thread named in tests (the emitted spellings read from a built result, each capability alone, the closed sets of `contracts.py`).
- Extra files opened beyond the reading list: `plugins/tempergraph/engine/tests/test_antigravity_shapes.py` (lines 550-638), to see how the spelling check reads the builder; `plugins/tempergraph/engine/tests/test_antigravity_containment.py`, to see what AC 12 already pins; `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 640-650), to read `ErrorKind`; `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` (grep), which already holds the note of this change; `tempergraph.commands.json` and `tempergraph.regenerations.json`, for the commands and the outputs.
- Left to the plan: U5 (efforts and print timeout): the builder's checks (`ANTIGRAVITY.efforts`: low, medium, high; a positive integer timeout; a plain model name) are pinned by `test_agc_ac2_*` and covered by R1; no behaviour says what the executor does with a fact that fails them, so none is added. U6 (worktree, `edit` against `write`): covered by R1 through AGC-B8 and AGC-B10 and the each-capability-alone test of row 1.1. A request with prefixes and no `shell`, a read-only request that also declares `edit`, `write` or `shell`, repeated capabilities and empty facts: no behaviour states them and none is added. The carrying of a `rule_denied` outcome's names by the later real executor is that executor's task, not this one's. The review findings 4 and 6 of the first thread (`now=NOW` in `tests/test_filing.py`) are a harmless edit of a test of no executor; the plan does not touch that file. Finding 7 (a mutable `settings` dict) is no criterion's and gets no row.
- Test files left out of the verification list: none. The verification list runs the whole engine suite, which holds every file that carries an id of the four specs this run edits, every test that globs the spec folder and every test that names an edited file.
- The ok-and-unblocked gate test (`test_an_ok_rule_denied_session_is_not_paused_AGO_AC18`) is kept as it is: it asserts that no pause has cause `tool_access`, which is what BUD-B18 states.
- The change a person makes in a file under `.claude/`: none.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1, AC 2, AC 3, AC 4, AC 5, AC 8, AC 11 | The pure builder returns the arguments, working directory, settings, `unenforced` and `unmapped`, or the refusal `confinement_unavailable`, from the facts alone; the line holds constants and checked values only; the read-only deny is the three entries; a step's denies follow its declaration for each capability alone, together and none; no credential, home or environment is handled; both goldens equal the output | AGC-B1, AGC-B2, AGC-B3, AGC-B4, AGC-B7, AGC-B8, AGC-B9, AGC-B10, AGC-B16, AGC-B17, AGC-AC1, AGC-AC2, AGC-AC3, AGC-AC4, AGC-AC5, AGC-AC7 |
| R2 | AC 6, AC 13 | Each spelling and flag the builder emits has a row of the observation table, an observed row names a capture, the not-determined list is stated, and the privacy scan reads the new fixtures | AGC-B18, AGC-AC8 |
| R3 | AC 7, AC 12 | Only `step_allow_rules` changed among the `ANTIGRAVITY` fields and the five fields stay false; the new module is reachable from nothing outside `executors/`, registers nothing and starts nothing; the closed sets of `contracts.py` hold no `rule_denied` | EAG-B8, EAG-B33, EAG-AC17, AGC-AC1, AGC-AC6 |
| R4 | AC 9 | A soft denial names the engine's tool for a mapped row and the display name unchanged otherwise; given to the gate with no failed call of its name, the mapped one lists capability `shell` with class `unclassified`, a feedback fix and no grant, and the unmapped one lists no capability with the same class | EAG-B32, EAG-AC18, HUM-B24 |
| R5 | AC 10 | A failed call of an undeclared tool is the class `rule_denied` with `ok` true; an ok one is not paused, a blocked or not ok one pauses with cause `tool_access` offering the grant and spends no retry and no infra try | AGO-B20, AGO-B21, AGO-AC17, AGO-AC18, AGO-AC19, BUD-B18, BUD-AC16 |

## 2. Phases

### Phase 1: The builder, the table of spellings and the containment

Goal: each criterion of the builder, the observation table and the capability and containment limits is carried by a test under its id.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `plugins/tempergraph/engine/tests/test_antigravity_command.py` | AGC-AC4 | Add a test, carrying AGC-AC4 and AC 4 in a comment, that builds a step in a worktree with each of the nine capabilities of `TOOL_CAPS` declared alone (and with `shell` alone, with and without a prefix) and checks, for each, that `write_file(*)` and `edit_file(*)` are denied unless `edit` or `write` is declared, that `command(*)` is denied unless `shell` is declared, that a lone `edit` or lone `write` emits no write deny and lists the other in `unenforced`, that a declared tool appears in no deny rule and that every undeclared capability with no observed spelling is in `unenforced` with its reason. Also add the task's criterion number to the comment of each existing test of the file that lacks it: `AC 1` on `test_agc_ac1_*`, `AC 2` on `test_agc_ac2_*`, `AC 3` on `test_agc_ac3_*` and `AC 5` on `test_agc_ac5_*`. No test is broken by it: it adds a test and comments and changes no signature | ✓ 2026-12-22 | The deny rules, `unenforced` and `unmapped` the builder gives today for any facts |
| 1.2 | test | R2 | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py` | AGC-AC8 | Change `_given_spellings` so that the settings key, the deny key and the three deny spellings come from the `settings` of a built read-only result and of a built step result (the nested keys and the deny entries of the returned object), not from the module's constants `READ_ONLY_DENY`, `SETTINGS_KEY` and `DENY_KEY`; the `--` flags stay read from a built result. The test `test_every_spelling_the_builder_gives_has_an_observed_row_AGC_AC8` then refuses an emitted spelling that no row names. Carries AC 6 and AGC-AC8 in its comment. Only this helper and its caller change | ✓ 2026-12-22 | The observation table and the rows of observed and not-determined spellings, which the change must not alter |
| 1.3 | test | R3 | `plugins/tempergraph/engine/tests/test_antigravity_containment.py` | AC 12 | Add a test, carrying AC 7, AC 12 and EAG-AC17 in a comment, that reads the values of the `ErrorKind` set of `tempergraph.contracts` and the class constants of `tempergraph.executors.antigravity` and checks that `rule_denied` is in the second and in no closed set of `contracts.py` (`ErrorKind`), and that the five fields `step_allow_rules`, `restricts_judge_tools`, `enforces_step_tools`, `isolates_user_config` and `judge_mcp` of `ANTIGRAVITY` are false. Existing tests of the file stay as they are | ✓ 2026-12-22 | The closed sets of `contracts.py`, the registry and the constants, which the change must not alter |

### Phase 2: The soft denial and the gate's decision on refused names

Goal: the class and fix of both soft denials and the gate's decision on a refused name are carried by tests under EAG-AC18, AGO-AC18 and BUD-AC16.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R4, R5 | `plugins/tempergraph/engine/tests/test_antigravity_gate.py` | BUD-AC16 | Put BUD-AC16 into the comment of `test_an_ok_rule_denied_session_is_not_paused_AGO_AC18`, `test_a_blocked_rule_denied_session_pauses_for_tool_access_and_spends_nothing_AGO_AC18` and `test_a_rule_denied_session_that_is_not_ok_pauses_for_tool_access_AGO_AC18`, add AC 9 and AC 10 to the comments of the tests that lack them, and rename nothing. Make the ok-and-unblocked test also assert that `res.error_kind` is `None`, so that the result it hands the gate is the ok one BUD-B18's first scenario names; its other assertions stay. The tests that pin `unclassified`, the `--feedback` fix and no `--grant` for the mapped denial, and no capability for the unmapped one, stay as they are. No signature or type changes | ✓ 2026-12-22 | The gate's decision on a refused name, and the class `unclassified` with a feedback fix and no grant for the mapped denial (HUM-B24, `tool_access.py`) |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_antigravity_command.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_antigravity_command.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_antigravity_command.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_antigravity_command.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_antigravity_command.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 6 | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 7 | `plugins/tempergraph/engine/tests/test_antigravity_containment.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 8 | `plugins/tempergraph/engine/tests/test_antigravity_command.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 9 | `plugins/tempergraph/engine/tests/test_antigravity_gate.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 10 | `plugins/tempergraph/engine/tests/test_antigravity_gate.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 11 | `plugins/tempergraph/engine/tests/test_antigravity_command.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 12 | `plugins/tempergraph/engine/tests/test_antigravity_containment.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 13 | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- None. The four specs the run edits (`executor-antigravity.spec.md`, `executor-antigravity-command.spec.md`, `executor-antigravity-outcome.spec.md`, `budgets-and-failures.spec.md`) were written in the discovery step of this run, and the change note of the first thread in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` (a bookkeeping path) already says what this change does.
