---
task: gr1
complexity: complex
status: planned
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

### Phase 2: A judge executor that cannot deny is refused for a run in place

Goal: `denies_judge_paths` is declared and printed, and a start or resume in place whose gate's judge executor lacks it exits 2 with `judge-executor-reaches-state-root` before any model call.
Weight: medium

### Phase 3: A CLI version the reach was not recorded on is flagged

Goal: preflight of a run in place warns `executor-version-untested` for a `claude` version not listed under `judge_reach_recorded`, with no model call.
Weight: light

### Phase 4: The live check and the notes

Goal: the live row L-46 and its probe test exist, the author skill's capability list names the new field, and the open version's change notes carry the entry.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py`

## 4. Docs to update

- `plugins/tempergraph/docs/plans/live-checks.plan.md`: the table of live checks gains the row L-46 for the probe P-CC-15 (GRD-AC16)
- `plugins/tempergraph/skills/author/references/steps-and-executors.md`: the list of capability fields an author reads gains `denies_judge_paths`, which decides whether a run in place can use the executor as its judge
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`: the notes of the open version gain the entry `E0.14.0-9`
