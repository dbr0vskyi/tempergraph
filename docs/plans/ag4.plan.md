---
task: ag4
complexity: complex
status: in-progress
specs: [plugins/tempergraph/docs/specs/executor-antigravity-admission.spec.md, plugins/tempergraph/docs/specs/executor-antigravity-models.spec.md, plugins/tempergraph/docs/specs/executor-interface.spec.md, plugins/tempergraph/docs/specs/executor-antigravity.spec.md, plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md, plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md, plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md, plugins/tempergraph/docs/specs/budgets-and-failures.spec.md]
---

# Plan: a read-only step runs on `agy` when the operator chooses it for that step

## 0. Hand-off

- Triage note: `docs/tasks/ag4.triage.md`; hand-off: `docs/tasks/ag4.handoff.md`
- Specs read: `executor-antigravity-admission.spec.md` (all), `executor-antigravity-models.spec.md` (all), `executor-interface.spec.md` (EXI-B16 to EXI-B18, EXI-B2 to EXI-B4, EXI-B22, EXI-B26, EXI-B30, EXI-B32 to EXI-B36, EXI-AC19 to EXI-AC21), `executor-antigravity.spec.md` (all), `executor-antigravity-command.spec.md` (all), `executor-antigravity-tools.spec.md` (all), `executor-antigravity-outcome.spec.md` (AGO-B1 to AGO-B3, AGO-B13, AGO-B17, AGO-B18, AGO-B22, the criteria), `budgets-and-failures.spec.md` (BUD-B11, BUD-B17, BUD-B19, BUD-AC17), all under `plugins/tempergraph/docs/specs/`. The discovery output has no defect that stops the plan.
- Extra files opened beyond the reading list, and why: `contracts.py` (the `Executor` protocol, `SessionRequest`, `SessionResult`, `ProbeReport`: the executor class to build has no model in the code yet), `cli/main.py` (line 873, where a check settles and preflights), `run/runner.py` (lines 160-225, `Settled` and `settle_start`, where the winning layer of a setting is known), `tempergraph.commands.json` and `tempergraph.regenerations.json` (declared commands; `data/changelog` is bookkeeping and no regeneration output is a doc here), `docs/plans/ag1b.plan.md` (the complex layout), `plugins/tempergraph/docs/guides/running-workflows.guide.md` (it names no `agy`, so a section is added), `data/changelog/0.14.0.json` (exists).
- Why this design: nothing in the engine starts `agy` today (`antigravity.py` reads streams and classifies outcomes, `antigravity_command.py` builds arguments), so the change adds one executor class that builds a `LaunchSpec` from the command result, calls the shared launcher (which already gives prompt on standard input, time limit, idle limit and caller variables) and ends in the existing outcome. The registry stays `claude` only; one function that every command which settles a run calls adds `antigravity` for that run when an operator layer of `executor` names it, so workflow data naming it is an unknown executor with no further code. Admission, the weaker line, the workspace compare and the Gemini binding are small functions beside it, each carrying the ids of its own spec.
- Complexity: `complex`. Signs: more than 3 phases, a heavy phase and rows in far more than 10 files. The expand step writes the rows and the proof table.

### Settled from the triage and the hand-off

- U1: the tested range is `1.6.0` alone (the version table gains an `antigravity` row with `recorded` and `range` of 1.6.0, LIF-B18); 1.6.1 and 1.6.4 warn and the run starts. Covered by R3.
- U2: the compare is the existing fingerprint of GRD-B3 with launcher-owned paths left out; an ignored file is not seen (EAD Purpose). Covered by R7.
- U3: each "what to do" line is one constant per reason word in one table, saying which setting, tool or sign-in to change, and the closed words are those of EAD-B5. Covered by R3.
- Two units at once in one workspace used in place: EAD-B14 says "in place alike", so a writing unit beside a read-only unit on `agy` can fail the latter; the plan keeps the spec and does not limit the compare to worktrees. R7.
- Open questions keep their defaults: a changed workspace is class `workspace_changed`, `error_kind` `unknown`, rerun as the retry budget allows (a); the host side of an expired sign-in stays as `improve/causes.py` has it and a test asserts it (a); the raw record stays verbatim and R9's scrub test covers events, records and error texts (a); the launch adds and sets no credential variable and inherits the engine's own environment (a).
- Review notes: (1) the ADR `first-release-ships-the-claude-executor-only` says `claude` is the only registered executor in releases 1 and 2; the plan reads it as the only shipped one (EXI-B33 registers `antigravity` for one run only) and `SHIPPED_EXECUTORS` stays `("claude",)`; the owner may confirm that reading, and a contrary reading is a conflict the run would stop on. (2) EAM-B3 and AGC-B3 do not conflict: the builder is given no effort for this executor, so it adds no `--effort`; `ANTIGRAVITY.efforts` stays. (3) "first word" in EAM-B2 is the part of the name before its first hyphen.
- No row names a `.claude/` file, a stamp or a diagram. Left alone, with the reason: the owned-path prefix match in `run/guard.py` (`startswith`, no test, not changed by this task); the `executors` verb and self-check keep listing `default_registry()` only (EXI-B32).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | An operator layer of `executor` naming `antigravity` registers it for that run and probes it once; workflow data or the engine's defaults naming it is an unknown executor at exit 2; with no such setting no process of `agy` is started or probed by a check, a start, `executors` or the self-check; a rerun or resume resolves the executor again and a retry stays on it; its sessions and status entry carry `not_shipped` | EXI-B16, EXI-B32, EXI-B33, EXI-B34, EXI-B35, EXI-B36, EXI-AC19, EXI-AC20, EXI-AC21, BUD-B19, BUD-AC17 |
| R2 | AC 2 | A step that declares only reading capabilities is started with the arguments, settings and working folder the command builder gives, the prompt on standard input, under the engine's time and idle limits; the stream becomes the session events and its end the outcome; usage is that of the one session and an unreported figure is null, the run's cost line incomplete | EAD-B1, EAD-B13, EAD-AC1, EAD-AC9, EAG-B1, EAG-B2, EAG-B12, EAG-B24, EAG-AC24, AGO-B1, AGO-AC1, AGO-AC4, AGO-AC5, AGO-AC10 |
| R3 | AC 3 | Preflight refuses before any spend, exit 2, one closed word and one line of what to do: a writing, shell or unmapped capability, a judge, reader or re-read, a confinement requirement (also for a step that declares none of `edit`, `write`, `shell`), a missing tool, a signed-out tool as the non-interactive listing shows it, a model or effort the listing lacks; a version outside 1.6.0 warns and names the range | EAD-B2, EAD-B3, EAD-B4, EAD-B5, EAD-AC1, EAD-AC2, EAD-AC3, EAG-B3, EAG-B7, EAG-B15, AGC-B16, AGC-AC5 |
| R4 | AC 4 | The never-granted list is 21 tools with `invoke_subagent` and `manage_inbox` added with a reason each, `subagent` maps to no tool, and every result that is not a refusal lists each never-granted tool and that no other tool is denied, the three observed denies unchanged | AGT-B4, AGT-B8, AGT-B9, AGT-AC4, AGC-B12, AGC-B19, AGC-AC9, EAG-B9, EAG-AC8 |
| R5 | AC 4 | One line names the executor and every `unenforced` entry, in the check output, in each session record and in the unit's status entry, and for no unit on `claude` | EAD-B6, EAD-B7, EAD-B8, EAD-B9, EAD-AC4, EAD-AC5 |
| R6 | AC 4 | The workspace fingerprint is taken before and after a session of a step that declares none of `edit`, `write`, `shell` on an executor without `enforces_step_tools`, in a worktree and in place; a difference gives `ok` false, `error_kind` `unknown`, class `workspace_changed`, with `partial`, `timed_out`, `usage_limit` and denied names as before, and the table of shapes holds a row for the class | EAD-B14, EAD-AC10, AGO-B3, AGO-B22, AGO-AC15, AGO-AC20 |
| R7 | AC 5 | A unit's check and judge run on their own executor (a unit on `agy` with its judge on `claude`); a spent allowance and an expired sign-in pause the run with no retry spent and as the host's cause | EAG-B4, AGO-B17, AGO-B18, AGO-AC14, BUD-B11, BUD-B17, BUD-AC15, EAG-AC10 |
| R8 | AC 6 | The launch path adds and sets no credential, token, config home or `HOME`, a planted sign-in is neither read nor copied, and recorded lines, logs and error texts hold only scrubbed text; the builder's source scan stays | AGC-B17, EAG-B11, EAG-B34, EAG-B31, AGO-B2, EAG-AC14, EAG-AC19, EAG-AC23, AGC-AC7, AGO-AC7 |
| R9 | AC 7 | Each scenario of criterion 7 has a model-free test through a stand-in `agy` that replays recorded streams, and no test starts the real tool | EAD-AC1, EAD-AC3, EAD-AC10, EXI-AC19, EAG-AC10, AGO-AC14, EAG-AC24 |
| R10 | AC 8, AC 9 | The change note, the running guide section, the live-check commands with what to compare and what a writing step still needs, and the list of behaviours of the specs this slice does not build (gatekeeper wiring, `read_decision_log` use, EAG-B10, EAG-B16, the record `isolation = user`) are in the code report; each changed behaviour has a criterion a test decides | EAD-AC4, EAG-B11, EAG-B16 |
| R11 | AC 10 | By default `small`, `medium` and `large` bind to listed Gemini names and `inherit` binds none; a name of another first word from any binding path is refused naming `claude` or `unknown`; the effort is the suffix of the passed model name and no `--effort` is given; a missing pair is refused naming both; the model the stream reports is recorded and a family differing from the asked one is marked in the record and the status | EAM-B1, EAM-B2, EAM-B3, EAM-B4, EAM-B5, EAM-B6, EAM-B7, EAM-AC1, EAM-AC2, EAM-AC3, EAM-AC4, EAM-AC5 |

## 2. Phases

### Phase 1: Tool lists and the builder

Goal: the never-granted list holds 21 tools, `subagent` maps to none, the builder lists every one as not denied, refuses confinement for a step with no writing capability, and the pins on the old lists (count, `invoke_subagent` granted, `NO_SPELLING`, the gatekeeper's deny names, the prompt audit's names) are updated.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R4 | `plugins/tempergraph/engine/tests/test_antigravity_tools.py` | AGT-AC4 | The never-granted list is the spec's 21 names (count `19` becomes 21, `invoke_subagent` and `manage_inbox` each with a reason); `invoke_subagent` is no longer in the granted set; the `subagent` entry leaves `LIST_NAMES_OF_EAG_B9` so EAG-AC8 holds for the tool map with no `subagent` key and `tool_names(ANTIGRAVITY, "subagent")` is empty. The gatekeeper and prompt-audit tests read the dict itself and need no row | ✓ 2026-12-29 | |
| 1.2 | test | R3, R4 | `plugins/tempergraph/engine/tests/test_antigravity_command.py` | AGC-AC9 | `NO_SPELLING` of the test loses `subagent`; every non-refused result lists each never-granted tool as not denied plus one line that no other tool is denied, for a read-only session and a step; the three observed denies stay. The AGC-AC5 test's last block (a step declaring only `read` with confinement required) now expects the refusal `confinement_unavailable`, and a step declaring `edit` with a worktree and confinement stays as the cases list has it (AGC-AC5) | ✓ 2026-12-29 | |
| 1.3 | test | R4 | `plugins/tempergraph/engine/tests/fixtures/agy/command/readonly-session.golden.json` | AGC-AC9 | The golden `unenforced` list drops the `subagent: no observed rule spelling` line and gains one not-denied line for each of the 21 never-granted tools and the line that no other tool is denied | ✓ 2026-12-29 | |
| 1.4 | test | R4 | `plugins/tempergraph/engine/tests/fixtures/agy/command/step-worktree.golden.json` | AGC-AC9 | The same change to the golden of a step in a worktree: no `subagent` line, the 21 not-denied lines and the no-other-tool-denied line | ✓ 2026-12-29 | |
| 1.5 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` | | `ANTIGRAVITY.tool_map` loses `subagent`; `ANTIGRAVITY_NEVER_GRANTED` gains `invoke_subagent` and `manage_inbox` with a reason each (21 entries). The gatekeeper (`antigravity_gatekeeper.py`) and `model/prompt_lint.py` read the dict and change by it; no test pins their count by position | ✓ 2026-12-29 | |
| 1.6 | code | R3, R4 | `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_command.py` | | `NO_SPELLING` loses `subagent`; the `unenforced` tuple of every non-refused result lists each key of `ANTIGRAVITY_NEVER_GRANTED` as not denied and the line that no other tool is denied; the confinement refusal also applies to a step that declares none of `edit`, `write`, `shell` (AGC-B16); the module keeps no `subprocess`, `environ` or `PATH` text (AGC-AC7) | ✓ 2026-12-29 | |

### Phase 2: Model binding

Goal: Gemini default bindings, the family refusal, the effort in the name and the recorded model with its family mark exist as pure functions with fixtures from the tool's recorded listing.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R11 | `plugins/tempergraph/engine/tests/fixtures/agy/listing/models.txt` | EAM-AC1 | The tool's model listing as the research note `antigravity-cli-headless.rsrch.md` records it, neutralised: Gemini names with the four effort suffixes and names of the other vendor, in the shape the models spec names; the privacy scan of `test_antigravity_shapes.py` reads fixtures, so it holds no path, address or key | ✓ 2026-12-29 | |
| 2.2 | test | R11 | `plugins/tempergraph/engine/tests/test_antigravity_models.py` | EAM-AC1 | New file. `small`, `medium`, `large` bind to listed names beginning `gemini-` and `inherit` binds none (EAM-AC1); a name whose first word (before the first hyphen) is `claude` or another is refused naming `claude` or `unknown`, from a default, an alias, a fallback and the operator's binding table (EAM-AC2); the effort is the suffix of the passed model name and the command result holds no `--effort` (EAM-AC3); a pair the listing lacks is refused naming both, and `max` is refused as `effort_unlisted` (EAM-AC4); the model the stream reports is recorded and a differing family gives the mark `family_mismatch` naming both families in the record the pure function returns (EAM-AC5, record side; the status side is row 4.8 and the run through a stand-in stream is row 4.1) | ✓ 2026-12-29 | |
| 2.3 | code | R11 | `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_models.py` | | New module of pure functions: parse the listing text, the default binding of each size name, the family of a name, the refusal with the words `model_unlisted`, `effort_unlisted`, `model_family`, the suffix form of an effort, and the family comparison that gives `family_mismatch`; no process, no environment | ✓ 2026-12-29 | |

### Phase 3: The executor class

Goal: an `antigravity` executor probes through the non-interactive listing, launches a read-only session through the shared launcher against the stand-in binary, ends in the existing outcome, records usage of one session, compares the workspace around it and gives `workspace_changed`.
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R2, R9 | `plugins/tempergraph/engine/tests/fixtures/agy/standin_agy.py` | EAG-AC24 | New stand-in `agy`: a script that answers `--version`, the non-interactive listing and a session, replays the recorded stream file and exit code that an environment name from the test gives, reads the prompt on standard input, and writes its argv and working folder to a file the test names; it holds no credential and is never the real tool | ✓ 2026-12-29 | |
| 3.2 | test | R2, R6, R8, R9 | `plugins/tempergraph/engine/tests/test_antigravity_executor.py` | EAG-AC24 | New file, one test per scenario through the executor's `run_step` against the stand-in: clean read-only step (AGO-AC1), soft denial (AGO-AC4), error result, engine time-out and idle stop (AGO-AC10), stream that breaks off (AGO-AC5); arguments, settings, working folder and prompt on standard input only (EAG-AC24); usage of one session with an unreported cost null and the usage line incomplete (EAD-AC9); a changed file gives `ok` false, `error_kind` `unknown`, class `workspace_changed` with `partial`, `timed_out` and `usage_limit` as before, in a worktree and in place (EAD-AC10); a planted sign-in file is neither read nor copied and the launch adds no credential variable (EAG-AC19) | ✓ 2026-12-29 | |
| 3.3 | test | R6 | `plugins/tempergraph/engine/tests/test_antigravity_classify.py` | AGO-AC20 | `CLASS_WORDS` gains `workspace_changed`, so `agy.CLASSES` holds exactly the closed list of AGO-B3; the class carries `ok` false and `error_kind` `unknown`. No other test constructs `Outcome` by position | ✓ 2026-12-29 | |
| 3.4 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` | | `CLASSES` gains `workspace_changed` with its reason; `SHAPE_ROWS` gains the row `exit_workspace_changed` (not observed); a function that takes an `Outcome` and returns it as `workspace_changed` with `ok` false and `error_kind` `unknown`, keeping `partial`, `timed_out`, `usage_limit` and `denied` (AGO-B22) | ✓ 2026-12-29 | |
| 3.5 | code | R2, R6, R7, R8, R11 | `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_executor.py` | | New class `AntigravityExecutor` (name `antigravity`, capabilities `ANTIGRAVITY` with the probed version): `probe` runs the version and the non-interactive listing through `run_probe` and gives `missing`, `signed_out` or ok; `run_step` binds the model through `antigravity_models`, builds the command with `antigravity_command`, takes the workspace fingerprint (`git.fingerprint`, launcher-owned paths left out as `run/guard.py` does) before and after, calls `launch` with a `LaunchSpec` (prompt bytes on standard input, `req.timeout_s`, `req.idle_s`, `session_dir`, no overlay or drop of any credential, `HOME` or config variable), reads the lines with `antigravity.read_line`, classifies with `classify_outcome`, applies the workspace result, and returns a `SessionResult` with the usage of the one session and a null cost; `run_judge` returns a refused result; `session_marks` gives `not_shipped`, the weaker line and the reported model with `family_mismatch` | ✓ 2026-12-29 | |
| 3.6 | docs | R6 | `plugins/tempergraph/engine/tests/fixtures/agy/README.md` | AGO-AC20 | The second table gains the row `exit_workspace_changed` (exit 0, class `workspace_changed`, status assumed, not observed with its source), so `test_antigravity_shapes.py` finds one row for each class and one constant for each row | ✓ 2026-12-29 | |

### Phase 4: Admission and preflight

Goal: preflight admits a reading step and refuses every case of EAD-B5 with its closed word and line, warns on a version outside 1.6.0, binds only listed Gemini names, and forms the weaker line into the check output, each session record and the status entry.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 4.1 | test | R3, R5, R9, R11 | `plugins/tempergraph/engine/tests/test_antigravity_admission.py` | EAD-AC1, EAM-AC5 | New file, preflight against a registry holding the executor on the stand-in: a reading step is admitted (EAD-AC1); each refusal gives its closed word and one line of what to do at exit 2 with no session started: `not_read_only`, `capability_unmapped`, a judge, reader or re-read as `restricts_judge_tools`, `confinement_unavailable` also for a step declaring none of `edit`, `write`, `shell`, `missing`, `signed_out`, `model_unlisted`, `effort_unlisted`, `model_family` (EAD-AC2, EAD-AC3); versions 1.6.1 and 1.6.4 warn naming the range 1.6.0 and start; the weaker line names the executor and every `unenforced` entry in the check output, in the record and in the status, and no unit on `claude` has one (EAD-AC4, EAD-AC5); EAM-AC5 end to end through the executor and the stand-in: a stream whose `init` line names a `claude-` model for a session asked for a `gemini-` name gives an `agent_run` record and, read by `observe/detail.py` as `status --detail --unit` does, a session entry that both hold `family_mismatch` with `gemini` and `claude`, the session's outcome unchanged, and a stream of `gemini-` alone gives neither key | ✓ 2026-12-29 | |
| 4.2 | code | R3, R11 | `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_admission.py` | | New module: one table of the closed words with one constant "what to do" line each (the setting, tool or sign-in to change), and a function that takes a step's declared capabilities, its judge, reader and re-read use, `requires_confinement`, the probe and the listing and returns the first refusal or none | ✓ 2026-12-29 | |
| 4.3 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/data/executor_compat.json` | | The executors table gains an `antigravity` row with `recorded` `["1.6.0"]` and `range` `">=1.6.0,<=1.6.0"`, so `executor_compat.finding` warns for 1.6.1 and 1.6.4 and names the range (LIF-B18, EAG-B7) | ✓ 2026-12-29 | |
| 4.4 | code | R3, R5 | `plugins/tempergraph/engine/src/tempergraph/executors/preflight.py` | | For a step whose executor declares `enforces_step_tools` false and offers `admit`, call the admission function and add its refusal as a `Finding` with the closed word as code and the line as message; add the weaker line (executor name and every `unenforced` entry) to `rep.warnings` as a finding that `check` prints; an executor with no admission hook (`claude`) adds nothing | ✓ 2026-12-29 | |
| 4.5 | code | R3, R5 | `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_executor.py` | | Add the optional method `admit` that preflight reads with `getattr`: it calls `antigravity_admission` with the executor's probe, the model listing and the command result for the step and returns the refusal or the weaker line | ✓ 2026-12-29 | |
| 4.6 | code | R5, R11 | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` | | The `agent_run` log line (line 548) and the attempt record carry what an executor's optional `session_marks(res)` returns (`not_shipped`, the weaker line, the reported model and `family_mismatch` with both families); an executor with no such method (`claude`) adds no key, so no record of a unit on `claude` changes. `run.executors` (line 933) stays a name-to-version map | ✓ 2026-12-29 | |
| 4.7 | code | R5, R11 | `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` | | `_on_agent_run` copies `not_shipped`, the weaker line, `ran_model` and `family_mismatch` from the `agent_run` record into the session entry of `status --detail --unit` only when the record holds them, so the status shows the mark and both families (EAM-B7) and an entry of a session on `claude` gains no key; the added keys are optional, so no existing detail test pins a different shape | ✓ 2026-12-29 | |
| 4.8 | test | R11 | `plugins/tempergraph/engine/tests/test_antigravity_detail.py` | EAM-AC5 | New file, the status side of EAM-B7 moved here from row 2.2: an `agent_run` record holding `model_record` output with a differing family, read by `observe/detail.py` `detail(...)` for `--unit`, gives a session entry holding `family_mismatch` with both families, and a record with a matching family, and one of a session on `claude`, gives an entry with no such key | ✓ 2026-12-29 | |

### Phase 5: Operator opt-in

Goal: an operator layer of `executor` registers `antigravity` for that run at every command that settles a run, workflow data cannot, nothing starts or probes `agy` otherwise, a rerun keeps the executor, and the record and the status carry `not_shipped`.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 5.1 | test | R1, R9 | `plugins/tempergraph/engine/tests/test_antigravity_optin.py` | EXI-AC19 | New file: a `--set <unit>.executor=antigravity` flag, a profile and the two defaults files register the executor for that run and probe it once (EXI-AC19); workflow data, an alias and the engine's defaults naming it exit 2 as an unknown executor (EXI-AC20); with no such setting a check, a start, `executors` and the self-check start no process of `agy` (a stand-in that records every call is on `PATH`); a rerun and a resume resolve the executor again and a retry stays on it, with no fallback executor (BUD-AC17); the session record and the status entry carry `not_shipped` (EXI-AC21) | | |
| 5.2 | test | R1 | `plugins/tempergraph/engine/tests/test_antigravity_containment.py` | EXI-AC19 | The registry and shipped-set pins keep `default_registry().available() == ["claude"]` and `SHIPPED_EXECUTORS == ("claude",)`; the module-scan tests keep the builder free of `subprocess` and `environ`; the scan of who imports `antigravity.py` allows the new executor module and the opt-in module only | | default registry stays `claude` only; builder source scan (AGC-AC7) |
| 5.3 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/executors/optin.py` | | New module: read the operator layers (`OPERATOR_LAYERS` of `settings.py`) of `options.settings` for a key ending `.executor` or `executor` whose value is `antigravity`, and register `AntigravityExecutor` in the given registry once; nothing from workflow, package or engine layers counts | | |
| 5.4 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/run/runner.py` | | `_start` and the resume path call the opt-in after `settle_start` and `settle_resume`, before `preflight`, with the run's registry, so a resume and a rerun resolve the executor again from the snapshot of the operator layers | | |
| 5.5 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` | | The rerun path calls the opt-in after `settle_resume` and before `preflight` | | |
| 5.6 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/cli/main.py` | | The check path calls the opt-in after `settle_start` and before `preflight` (line 873); `config show` and the `executors` verb and the self-check keep `default_registry()` and start no `agy` | | |

### Phase 6: Whole-run proofs

Goal: stand-in runs prove a clean step, a soft denial, an error result, an engine time-out, a broken stream, a spent allowance, an expired sign-in, a changed file, the mixed run of a unit on `agy` and its judge on `claude`, no setting and no start, and the credential and scrub checks on the launch path.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 6.1 | test | R7, R8, R9 | `plugins/tempergraph/engine/tests/test_antigravity_run.py` | EAG-AC10 | New file, whole runs through `run` with the opt-in flag and the stand-in on `PATH`: a unit on `antigravity` whose judge is on `claude` (a scripted stand-in) runs to the end (EAG-AC10); a spent allowance and an expired sign-in each pause the run with no retry spent, and `improve/causes.py` gives the host as the cause of both (AGO-AC14, BUD-AC15); a changed file fails the session with `workspace_changed` and the retry budget reruns it; the scrub test of events, records and error texts and the credential test of the launch path (EAG-AC14, EAG-AC23, AGO-AC7); with no setting no process of `agy` starts (EXI-AC19) | | |
| 6.2 | test | R7 | `plugins/tempergraph/engine/tests/test_antigravity_gate.py` | AGO-AC14 | The sign-in and allowance tests (lines 197-214) also assert the pause payload names the executor `antigravity` and the cause as the host's; they stay as they are otherwise | | the sign-in and allowance pauses spend no counter and escalate with `auth` and `usage_limit` as before |

### Phase 7: Notes and guide

Goal: the change note, the running guide section and the table-of-shapes row exist, and the code report holds the live-check commands, what to compare, what a writing step needs and the unbuilt behaviours.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 7.1 | test | R10 | `plugins/tempergraph/engine/tests/test_antigravity_optin.py` | EAD-AC1, AC 8, AC 9 | A test reads the change notes and finds one entry whose `proof` lists the criteria of this change (EXI-AC19, EAD-AC1, EAD-AC10, EAM-AC1), of kind `behaviour`, audience `operator`, with a `migrate` action and a line of at most 25 words, and the running guide holding the section on `antigravity` (AC 8); every behaviour id the plan's requirements list has a criterion id carried by a test of the engine's suite (AC 9); the same file's earlier tests of row 5.1 stay | | |
| 7.2 | code | R10 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` | | One new entry: an operator can choose `antigravity` for one unit by a setting of their own, which steps it admits, what is weaker there, the Gemini-only models and the new failed-session word `workspace_changed`. The entries E0.14.0-9 and -11, whose text tests pin, stay as they are | | |
| 7.3 | docs | R10 | `plugins/tempergraph/docs/guides/running-workflows.guide.md` | EAD-AC4 | A new section after "Rerun from a step": how an operator chooses `antigravity` for one unit with `--set <unit>.executor=antigravity` or a defaults file, why workflow data cannot, which steps it admits (reading ones only; no judge, reader or re-read), the closed refusal words, the weaker line, the Gemini-only models, the `workspace_changed` failure and the tested version 1.6.0 | | |
| 7.4 | docs | R10 | `docs/tasks/ag4.report.md` | AC 8 | The code report: the exact live-check commands (one unit on `antigravity` in a scratch repository, `check` then `run`, then `status --detail`), what to compare, what a writing step still needs (the gatekeeper hook, the isolated home, `isolation = user` record), and the behaviours of the specs not built (gatekeeper wiring, `read_decision_log` use, EAG-B10, EAG-B16) | | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

The first command runs every engine test file, so each file that carries an id of an edited spec or names an edited file by its path runs, among them `test_antigravity_tools.py`, `test_antigravity_command.py`, `test_antigravity_classify.py`, `test_antigravity_shapes.py`, `test_antigravity_gatekeeper.py`, `test_antigravity_containment.py`, `test_antigravity_gate.py`, `test_prompt_audit_name_sets.py` and `test_workflow_packages.py`; no test file is left out.

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_antigravity_optin.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_antigravity_executor.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_antigravity_admission.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_antigravity_command.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_antigravity_run.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 6 | `plugins/tempergraph/engine/tests/test_antigravity_executor.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 7 | `plugins/tempergraph/engine/tests/test_antigravity_run.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 8 | `plugins/tempergraph/engine/tests/test_antigravity_optin.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 9 | `plugins/tempergraph/engine/tests/test_antigravity_optin.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 10 | `plugins/tempergraph/engine/tests/test_antigravity_models.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: it must say how an operator chooses `antigravity` for one unit, which steps it admits, and what is weaker there
- `plugins/tempergraph/engine/tests/fixtures/agy/README.md`: the table of shapes needs a row for the class `workspace_changed` (AGO-AC15)
