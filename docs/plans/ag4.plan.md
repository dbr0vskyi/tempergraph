---
task: ag4
complexity: complex
status: planned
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

### Phase 2: Model binding

Goal: Gemini default bindings, the family refusal, the effort in the name and the recorded model with its family mark exist as pure functions with fixtures from the tool's recorded listing.
Weight: medium

### Phase 3: The executor class

Goal: an `antigravity` executor probes through the non-interactive listing, launches a read-only session through the shared launcher against the stand-in binary, ends in the existing outcome, records usage of one session, compares the workspace around it and gives `workspace_changed`.
Weight: heavy (large-context)

### Phase 4: Admission and preflight

Goal: preflight admits a reading step and refuses every case of EAD-B5 with its closed word and line, warns on a version outside 1.6.0, binds only listed Gemini names, and forms the weaker line into the check output, each session record and the status entry.
Weight: medium

### Phase 5: Operator opt-in

Goal: an operator layer of `executor` registers `antigravity` for that run at every command that settles a run, workflow data cannot, nothing starts or probes `agy` otherwise, a rerun keeps the executor, and the record and the status carry `not_shipped`.
Weight: medium

### Phase 6: Whole-run proofs

Goal: stand-in runs prove a clean step, a soft denial, an error result, an engine time-out, a broken stream, a spent allowance, an expired sign-in, a changed file, the mixed run of a unit on `agy` and its judge on `claude`, no setting and no start, and the credential and scrub checks on the launch path.
Weight: medium

### Phase 7: Notes and guide

Goal: the change note, the running guide section and the table-of-shapes row exist, and the code report holds the live-check commands, what to compare, what a writing step needs and the unbuilt behaviours.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

The first command runs every engine test file, so each file that carries an id of an edited spec or names an edited file by its path runs. The expand step adds the proof table.

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: it must say how an operator chooses `antigravity` for one unit, which steps it admits, and what is weaker there
- `plugins/tempergraph/engine/tests/fixtures/agy/README.md`: the table of shapes needs a row for the class `workspace_changed` (AGO-AC15)
