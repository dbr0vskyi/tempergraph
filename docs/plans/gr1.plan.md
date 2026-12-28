---
task: gr1
complexity: complex
status: completed
specs: [plugins/tempergraph/docs/specs/independence-guard.spec.md, plugins/tempergraph/docs/specs/executor-claude-code.spec.md, plugins/tempergraph/docs/specs/workspace-and-concurrency.spec.md, plugins/tempergraph/docs/specs/session-contract.spec.md]
---

# Plan: a judge of a run in place reads no state root and no record of another run

## 0. Hand-off

- Triage note: `docs/tasks/gr1.triage.md`; hand-off: `docs/tasks/gr1.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/independence-guard.spec.md` (GRD-B10, GRD-B13, GRD-B16 to GRD-B18, GRD-AC12, GRD-AC15 to GRD-AC18), `plugins/tempergraph/docs/specs/executor-claude-code.spec.md` (ECC-B2, ECC-B7, ECC-B10, ECC-AC4, ECC-AC13), `plugins/tempergraph/docs/specs/workspace-and-concurrency.spec.md` (WSP-B25, WSP-AC36), `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B18, SSN-AC15)
- Extra files opened beyond the reading list, and why: `runner.py` (lines 925-994, 1200-1315: where preflight runs and whether the working folder is known there), `cli/main.py` (lines 1344-1380: `executors` prints `asdict` of the capabilities, so the new field shows with no print code), `executors/mcpconfig.py` (`scratch_base`: the scratch folder lies inside the state root, so the kept content cannot be copied there), `store/layout.py` (`state_root_path`, `run_dir`, `session_dir`), `data/executor_compat.json`, `data/changelog/0.14.0.json` (next free note id), `tests/live/test_probes.py` (the model of the new probe test), `tests/test_preflight.py` (names of the preflight tests), `CONTRIBUTING.md` and `tempergraph.commands.json` (commands, change-note rules), `skills/author/references/steps-and-executors.md` (lists the capability fields an author reads).
- Why this design: a CLI deny rule beats an allow rule, so the deny set for a judge whose request names a plugin folder inside the state root (the content its thread keeps, `runs/<workflow>/<task>/content/<name>`) is built from the folder tree: one rule for each entry of the state root, and of each folder on the way to the plugin folder, that is not on that way. A request that names no such folder gets one rule for the whole state root. The rules are `Read(...)` rules in the one `--disallowedTools` value the launch sends (with `mcp__*` where ECC-B10 sends it), because a `Read` deny also reaches Grep and Glob. The executor finds the state root from the request's `session_dir` (the engine places it in the run's folder under the state root, LOS-B9), so no request field is added and no launch site changes. A folder inside the state root made after the launch has no rule in the second form; the live row L-46 shows what the CLI does and the code report says it. A store with very many run folders makes a long `--disallowedTools` value; the code step measures the argv with several hundred run folders and reports its size.
- Defaults taken from the hand-off, each for the owner to confirm: (1) a request that names a read root inside a run's folder or the state root has the root left out, the launch goes on (GRD-B13); the task's "refused at build time" is read as this. (2) `claude` declares `denies_judge_paths` true from the landing and GRD-B18 warns each version not recorded (SSN-B18); EXI-B25 and the record `plugins/tempergraph/docs/adr/judge-isolation-per-executor.adr.md` would have it false until L-46 passes. (3) A step in place keeps its read of the state root (WSP-B25).
- Left to the plan, one line each:
  - U7, the change note: the entry `E0.14.0-9` in the notes of the open version 0.14.0 (the base commit's own subject edited `E0.14.0-8`, so the version is open; the code step runs `python .github/check-versions.py`, since the tags could not be read here), kind `behaviour`, surface `capability`, migrate action `none`; R10.
  - The CLI's rule order and the deny set: settled above; R1, R4, R5.
  - The live row: `L-46`, probe `P-CC-15`, a test in `tests/live/test_probes.py`; the version table gains `judge_reach_recorded`, empty until the row passes, and the owner's run records the version; R5, R6.
  - The stand-in `claude`: reads `--disallowedTools`, a deny wins over an allow, and a scripted Grep or Glob returns the files under its folder minus the denied ones; R1, R4.
  - `preflight()` takes no workspace and stays as it is: a new function in `executors/preflight.py` applies GRD-B17 and GRD-B18 to the report once the working folder is known, called in `runner.py` after `resolve_workspace` at a start and from the stored workspace record at a resume (WSP-B9). The code step checks the other callers (`cli/main.py` line 873, `run/rerun.py` line 189, `cli/schedule_cli.py` line 741) for a path that starts a run without going through them; `validate` has no workspace and applies neither. R6, R7.
  - `denies_judge_paths`: a field of `Capabilities` defaulting to false, true in the `claude` set, false for `agent-sdk`, `messages-api` and `antigravity` (no adapter, EXI-B25); R7.
  - Tool-less judges (friction, session reviewer, artifact review): no tool, so no deny; a test pins the unchanged argv; R3.
  - A working folder in a worktree, or inside or above the state root outside git: no deny; tests pin both; R1.
  - A calibration case's workspace copy and a workflow's own files under `.tempergraph/`: no change, no criterion asks for it; R3 pins the calibration request.
  - ECC-B10's sentence over 500 characters: a spec edit, not this run's.
- Tests left out of the verification list: none; the whole suite runs, which holds every test that carries an id of the four specs, the tests that read the spec files and the tests that name a changed file.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A judge with tools launched in a working folder that holds the state root gets deny rules for the state root that cover no plugin folder its request names, and none in a worktree, outside git above the state root, or tool-less | GRD-B16, GRD-AC15, ECC-B2, ECC-B10, ECC-AC4 |
| R2 | AC 1 | A request names no plugin folder or read root that is the state root, holds it, lies inside it (a run's folder included) or lies above the working folder, except the content a thread keeps; the executor leaves such a root out of the argv | GRD-B13, GRD-AC12 |
| R3 | AC 2 | Each launch site's request (gate judge, re-ask, re-read, audit, calibration, proposal, friction, session reviewer) is the same after the change as before; the test shows each | GRD-B13, GRD-B16, GRD-AC12, ECC-AC4 |
| R4 | AC 3 | The argv of a launch in place holds the deny rules, pinned by the launch-site test; against the stand-in a read inside a run's folder is refused and a search or listing returns no path inside the state root outside the plugin folder | GRD-B16, GRD-AC15, ECC-AC4 |
| R5 | AC 4 | One live row after L-45 with a probe test, run once at the landing, naming the Claude Code version it passed on | GRD-AC16 |
| R6 | AC 4 | Preflight of a run in place warns `executor-version-untested` for a `claude` version the live check was not recorded on, makes no model call, and gives no such warning for a recorded version | GRD-B18, GRD-AC18 |
| R7 | AC 5 | Each executor declares `denies_judge_paths`; `executors` prints it; a run in place whose gate's judge executor lacks it is refused at preflight with exit 2 and `judge-executor-reaches-state-root` before any model call, and a run in a worktree is not | SSN-B18, SSN-AC15, GRD-B17, GRD-AC17 |
| R8 | AC 6 | A step of a run in place that declares `read` gets no deny rule and reads the state root; a step in a worktree is refused a path outside its workspace | WSP-B25, WSP-AC36 |
| R9 | AC 7, AC 8 | Every new or changed behaviour is proved by a model-free test that carries its criterion id and fails at the base commit, except a test that guards unchanged behaviour; no test starts a live session or pins a fixed change-note id; the four specs stay within 400 lines and 30,720 bytes | GRD-AC12, GRD-AC15, GRD-AC17, GRD-AC18, ECC-AC4, SSN-AC15, WSP-AC36 |
| R10 | AC 1, AC 5 | The change notes of the open engine version say that a judge of a run in place reads no engine state through its working folder, that `denies_judge_paths` exists and that a run in place whose judge executor lacks it is refused | GRD-B16, GRD-B17, SSN-B18 |

## 2. Phases

### Phase 1: The judge launch denies the state root

Goal: a judge with tools launched in a working folder that holds the state root carries deny rules for it, a step in place carries none, and the stand-in `claude` shows the effect on read, search and list.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R4 | `plugins/tempergraph/engine/tests/fixtures/standin_cli.py` | ECC-AC4 | The stand-in `claude` reads the `--disallowedTools` value of its argv: a `Read(/<abs>/**)` rule there refuses a scripted Read, Grep or Glob whose path lies under that folder with the same `permission_denied` line, and the deny wins over an allow rule for the same folder; a scripted Grep or Glob over a folder is answered with the files under it minus the denied folders (a new `files` result in the tool result content), so a test reads what a search or listing returns. A scenario with no deny rule is served exactly as before | ✓ 2026-12-28 | A scripted call in an argv with no deny rule is served and refused exactly as before |
| 1.2 | test | R1, R4, R9 | `plugins/tempergraph/engine/tests/test_claude_executor.py` | ECC-AC4 | `judge_argv` given deny rules sends them in the one `--disallowedTools` value after `mcp__*` (and alone in that value when an MCP config is sent), never in `--allowedTools`; given none, the value is `mcp__*` or absent exactly as today; a tool-less judge sends no `--disallowedTools` deny rule | ✓ 2026-12-28 | |
| 1.3 | test | R1, R4, R9 | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py` | GRD-AC15 | Through `run_judge` against the recording and the scripted stand-in: a judge whose working folder holds a fixture state root with two runs and a plugin folder under `runs/<workflow>/<task>/content/<name>` gets, in `--disallowedTools`, one `Read(...)` rule for each entry of the state root, and of each folder on the way to the plugin folder, that is not on that way, and no rule that covers the plugin folder; a scripted Read inside another run's folder is refused, a Grep and a Glob from the working folder return no path inside the state root outside the plugin folder, and a Read of a plugin folder file is served; a request that names no such folder gets one rule for the whole state root; a judge in a working folder that does not hold the state root (a worktree; a folder outside git inside or beside the state root) and a tool-less judge get no deny rule | ✓ 2026-12-28 | |
| 1.4 | test | R2, R9 | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py` | GRD-AC12 | A read root or plugin folder of a request that is the state root, holds it, lies inside it (another run's folder, the folder of the session's own run) or lies above the working folder is left out of the argv; a folder under `runs/<workflow>/<task>/content/` is kept; a sibling of the state root is kept | ✓ 2026-12-28 | |
| 1.5 | test | R3 | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py` | GRD-AC12 | One test pins the request each launch site builds (gate judge, re-ask, re-read, audit, calibration, proposal, friction, session reviewer): its `plugin_dir`, `read_roots`, tool-less flag and, with no state root in the working folder, its argv, equal to what the existing launch-site tests above it assert; no request names a path inside the state root outside its held content folder | ✓ 2026-12-28 | The request and the argv of each launch site are what they were before the change |
| 1.6 | test | R8, R9 | `plugins/tempergraph/engine/tests/test_claude_executor.py` | WSP-AC36 | `step_argv` of a step in place that declares `read` sends `--allowedTools` `Read(./**)` and a `--disallowedTools` value with no state-root rule, so its read of the state root is as before; a step of a run in a worktree sends the same rules and a scripted read of a path outside its workspace is refused by the stand-in | ✓ 2026-12-28 | A step launch's argv is the same as before, for a step in place and in a worktree |
| 1.7 | code | R1, R2, R4, R8 | `plugins/tempergraph/engine/src/tempergraph/executors/claude.py` | | `judge_argv` takes `deny: Sequence[str] = ()` and puts the rules in `--disallowedTools` (after `mcp__*` where ECC-B10 sends it; alone when an MCP config is sent; never for a tool-less judge); a new function builds the rules from the request: it finds the state root from `req.session_dir` (the run's folder lies below it), returns none unless the working folder holds the state root strictly inside it, and otherwise lists the entries of the state root as `Read(/<abs>/**)` rules, descending along the way to each plugin folder or read root that lies inside the state root and ruling every sibling on that way, or one rule for the whole state root when none does; `_judge_folders` also drops a plugin folder or read root that is the state root, lies inside it outside `runs/<workflow>/<task>/content/`, or holds it; `run_judge` passes the rules at both `judge_argv` calls (lines 594 and 601); `step_argv` and `run_step` build and send no such rule, so a step in place keeps its read of the state root (WSP-B25). No test pins the `judge_argv` signature by position (searched `tests/`) | ✓ 2026-12-28 | |

### Phase 2: A judge executor that cannot deny is refused for a run in place

Goal: `denies_judge_paths` is declared and printed, and a start or resume in place whose gate's judge executor lacks it exits 2 with `judge-executor-reaches-state-root` before any model call.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R7, R9 | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py` | SSN-AC15 | New file. `DECLARED` has `denies_judge_paths` true for `claude` and false for `agent-sdk`, `messages-api` and `antigravity`; the `Capabilities` default is false; the document `tempergraph executors` prints (through the CLI entry point with the stand-in registry) holds the field for each executor | ✓ 2026-12-28 | |
| 2.2 | test | R7, R9 | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py` | GRD-AC17 | Through `start` and `resume` with a scripted executor whose capabilities are `CLAUDE` with `denies_judge_paths` false, on a scratch repository: a run in place whose gate judges on it ends with exit 2 and the code `judge-executor-reaches-state-root` naming the step and the executor, and the executor's `calls` list is empty (no model call); the same run with `claude` capabilities is accepted; the same run in a worktree is not refused; a resume of a thread whose stored workspace record is in place is refused the same way | ✓ 2026-12-28 | |
| 2.3 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/contracts.py` | | `Capabilities` gains `denies_judge_paths: bool = False` after `restricts_judge_tools` (keyword-only dataclass, so no position changes); no test constructs `Capabilities` by position or lists its fields (searched `tests/`: `test_launcher_owned.py` builds it by keyword, the antigravity tests loop over named flags) | ✓ 2026-12-28 | |
| 2.4 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` | | `CLAUDE` declares `denies_judge_paths=True` with a comment that the launch sends the deny rules (ECC-B10, GRD-B16); `AGENT_SDK`, `MESSAGES_API` and `ANTIGRAVITY` declare it false (no adapter), and the module docstring says so | ✓ 2026-12-28 | |
| 2.5 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/executors/preflight.py` | | A new function `judge_reach_findings(rep, registry, *, in_place)` that preflight's callers apply once the working folder is known: for each unit in `rep.judges` whose judge executor's capabilities lack `denies_judge_paths` and `in_place` is true, it appends a refusal `judge-executor-reaches-state-root` naming the unit and the executor; with `in_place` false it adds nothing; `preflight()` keeps its signature and body | ✓ 2026-12-28 | |
| 2.6 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/run/runner.py` | | `start` calls `judge_reach_findings` after `resolve_workspace` (line 972; `in_place` is `plan.mode == "in_place"`) and refuses with the first finding through `_refuse` (exit 2) before anything is created; `resume` calls it after `preflight` (line 1288) with `in_place` read from the stored `values["workspace"]["mode"]`; the code step checks `cli/main.py` line 873, `run/rerun.py` line 189 and `cli/schedule_cli.py` line 741 for a start path that skips both and reports what it finds | ✓ 2026-12-28 | |

### Phase 3: A CLI version the reach was not recorded on is flagged

Goal: preflight of a run in place warns `executor-version-untested` for a `claude` version not listed under `judge_reach_recorded`, with no model call.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R6, R9 | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py` | GRD-AC18 | With a stand-in `claude` of version `9.9.9` (a version no table lists) and a run in place, the findings of `judge_reach_findings` hold a warning `executor-version-untested` naming `9.9.9`, the stand-in records no session, and a version the test writes into the table's `judge_reach_recorded` (by monkeypatching the table) gives no such warning; a run in a worktree gets none; a probe that is not ok adds none | ✓ 2026-12-28 | |
| 3.2 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/data/executor_compat.json` | | The `claude` entry gains `"judge_reach_recorded": []` (versions the live row L-46 passed on, filled by the owner's run) | ✓ 2026-12-28 | |
| 3.3 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/executor_compat.py` | | A new `reach_finding(executor, version)` returns the `executor-version-untested` warning, naming the version and saying the judge reach was not recorded, when the executor has a `judge_reach_recorded` list and the version is not in it; none for an executor with no such list or an empty version | ✓ 2026-12-28 | |
| 3.4 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/executors/preflight.py` | | `judge_reach_findings` takes the probed versions from `rep.probes` and, with `in_place` true, appends `reach_finding` of each judge executor to `rep.warnings` once, with no model call | ✓ 2026-12-28 | |

### Phase 4: The live check and the notes

Goal: the live row L-46 and its probe test exist, the author skill's capability list names the new field, and the open version's change notes carry the entry.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 4.1 | test | R5 | `plugins/tempergraph/engine/tests/live/test_probes.py` | GRD-AC16 | Add `test_p_cc_15_judge_reach_excludes_the_state_root` (marked `live` like its neighbours, model `haiku`, cost capped): a judge launched with the engine's own argv through `run_judge` in a working folder that holds a scratch state root with a run folder and a plugin folder under `runs/<workflow>/<task>/content/`, reads, searches and lists nothing inside the state root and reads the plugin folder's marker; it prints the CLI version it ran on. Live, run once at the landing by the owner, never by a gate | ✓ 2026-12-28 | A live test of the judge reach; no gate runs it |
| 4.2 | docs | R5 | `plugins/tempergraph/docs/plans/live-checks.plan.md` | | Add the check row L-46 after L-45 (line 74): P-CC-15, GRD-AC16, the test `test_p_cc_15_judge_reach_excludes_the_state_root`, the expected result (Read, Grep and Glob inside the state root refused or empty, the plugin folder's marker served), the ids GRD-B16, GRD-AC16; add its result row after L-45's (line 124) with the date and version cells empty for the owner, who also fills `judge_reach_recorded` in `executor_compat.json` with the passing version | ✓ 2026-12-28 | |
| 4.3 | docs | R7 | `plugins/tempergraph/skills/author/references/steps-and-executors.md` | | The bullet list of capability fields under "Executors and their consequences" (line 25 is the `restricts_judge_tools` bullet) gains a bullet after it: `denies_judge_paths`: whether a run in place can use the executor as its judge, because the launch can hold the judge out of the state root | ✓ 2026-12-28 | |
| 4.4 | docs | R10 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` | | Append the entry `E0.14.0-9` after `E0.14.0-8`: audience `operator`, kind `behaviour`, breaking false, surface `capability`, migrate action `none` with a reason (nothing in a workflow changes; a run in place whose judge executor lacks `denies_judge_paths` is refused), proof `GRD-AC15`, `GRD-AC17`, `SSN-AC15`, a `subject`, `line` and `note` saying that a judge of a run in place reads no engine state through its working folder, that `denies_judge_paths` exists and `executors` prints it, and that such a run whose judge executor lacks it is refused with `judge-executor-reaches-state-root`; the code step runs `python .github/check-versions.py` | ✓ 2026-12-28 | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_claude_executor.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 6 | `plugins/tempergraph/engine/tests/test_claude_executor.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 7 | `plugins/tempergraph/engine/tests/test_judge_launch_sites.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 8 | `plugins/tempergraph/engine/tests/test_judge_reach_preflight.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- `plugins/tempergraph/docs/plans/live-checks.plan.md`: the table of live checks gains the row L-46 for the probe P-CC-15 (GRD-AC16)
- `plugins/tempergraph/skills/author/references/steps-and-executors.md`: the list of capability fields an author reads gains `denies_judge_paths`, which decides whether a run in place can use the executor as its judge
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`: the notes of the open version gain the entry `E0.14.0-9`
