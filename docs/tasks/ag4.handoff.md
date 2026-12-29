# Hand-off: ag4

## Problem

A read-only step should be able to run on `agy` when an operator chooses the `antigravity` executor for that unit, and the specs state nothing of choosing it, of the steps it admits, of what is weaker there, of how a session is launched and judged for a changed workspace, or of the models it binds. The main Antigravity spec has 96 bytes of room (30,624 of 30,720), so the new rules are two new specs (admission and launch, model binding) and small in-place changes to the interface, command, tools, outcome, budgets and main Antigravity specs. The code, the tests, the change note and the live-check runbook are the plan's.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/executor-interface.spec.md` (EXI-B16 changed; EXI-B32 to EXI-B36; EXI-AC19 to EXI-AC21): no start or probe without an operator's setting, the operator layers that may choose, workflow data refused, the `not_shipped` mark in the session record and in the status
- G2: `plugins/tempergraph/docs/specs/executor-antigravity-admission.spec.md` (EAD-B1, EAD-B10 to EAD-B13; EAD-AC1, EAD-AC6 to EAD-AC9): admission of a step of reading capabilities, launch, the engine's own limits, the result from the outcome, usage of one session; the cost clause needs no new behaviour, because EAG-B2 records both figures null and marks the usage line incomplete when a slug has no price and OBS-B10 states the run line
- G3: `plugins/tempergraph/docs/specs/executor-antigravity-admission.spec.md` (EAD-B2 to EAD-B5, EAD-AC1 to EAD-AC3), `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B3 reader and re-read, EAG-B7 the tested versions, EAG-B15 reason words), `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (AGC-B16 widened to a step that only reads, AGC-AC5) and `plugins/tempergraph/docs/specs/executor-antigravity-models.spec.md` (EAM-B2 to EAM-B4, EAM-AC2, EAM-AC3): every refusal has a word of one closed list and one line of what to do
- G4: `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (AGC-B19 new, AGC-B12 changed, AGC-AC9): the launch denies by the three observed spellings and names every other tool, the never-granted ones among them, as not denied
- G5: `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md` (AGT-B8 and AGT-B9 changed: `invoke_subagent` and `manage_inbox` join the list with a reason each) and `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B9: `subagent` maps to no tool)
- G6: `plugins/tempergraph/docs/specs/executor-antigravity-admission.spec.md` (EAD-B6 to EAD-B9, EAD-AC4, EAD-AC5): the weaker line is the executor's name and every `unenforced` entry, in the preflight output, in each session record and in the status
- G7: `plugins/tempergraph/docs/specs/executor-antigravity-admission.spec.md` (EAD-B14, EAD-AC10) and `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B22 new, AGO-B3 changed, AGO-AC20): the existing fingerprint of GRD-B3 is taken around a read-only session and a difference gives the class `workspace_changed`
- G8: `plugins/tempergraph/docs/specs/executor-antigravity-models.spec.md` (EAM-B1 to EAM-B7, EAM-AC1 to EAM-AC5): Gemini default binding, the family refusal, the effort in the name, the recorded model and the family mark in record and status
- G9: `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md` (BUD-B19, BUD-AC17: a rerun keeps the executor, no setting names another to fall back to). Already stated and not rewritten: the pause with no counter by BUD-B11 (a sign-in) and BUD-B17 (an allowance), proved for this executor by AGO-AC14 and BUD-AC15, and the allowance as the host's cause by FRC-B4. Not covered: that an expired sign-in is also the host's cause is read in `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (line 173) and no spec states it; `friction-causes.spec.md` has 530 bytes of room (see Open questions)
- G10: `plugins/tempergraph/docs/specs/executor-antigravity-admission.spec.md` (EAD-B15, EAD-B16, EAD-AC11, EAD-AC12): AGC-B17 stated for the launch path, with the environment changed only as EXI-B22 says and every recorded text scrubbed; AGC-B17 itself is unchanged

## Uncertainties closed

- U1: Assumed: the tested range is the versions that an observed row of the table of shapes names, which is 1.6.0 alone (`plugins/tempergraph/engine/src/tempergraph/executors/antigravity_command.py`, line 28, and the Purpose of AGC), so 1.6.1 and 1.6.4 warn and the run starts. No file names another range: the table holds a `claude` row only (`plugins/tempergraph/engine/src/tempergraph/data/executor_compat.json`, lines 1-12) and a missing row gives the state `no_table`, so `agy` gets no warning today (`plugins/tempergraph/engine/src/tempergraph/executor_compat.py`, lines 40-56). Written in EAG-B7, with the warning of LIF-B10 and the recorded versions of LIF-B18. If wrong: a version that behaves like 1.6.0 draws a warning (a warning only), and a later probe recorded on it widens the range
- U2: Answered: the comparison is the existing workspace fingerprint, the head and the sorted `git status` lines without the state root, or the manifest digest outside git (`plugins/tempergraph/engine/src/tempergraph/git.py`, lines 128-151; `plugins/tempergraph/engine/src/tempergraph/run/guard.py`, lines 54-89; GRD-B3, EXI-B30, WSP-B17), so the files that may not change are every file that fingerprint sees and a change to a file the version control ignores is not found (stated in the Purpose of EAD). In place the guard only warns for a judge (`guard.py`, lines 83-86) and EAD-B14 fails the session in both modes, because the criterion makes no difference between them. If wrong: a person's edit during an in-place session fails it, and EAD-B14 narrows to engine worktrees

## Changed documents

- `plugins/tempergraph/docs/specs/executor-antigravity-admission.spec.md`: new (EAD-B1 to EAD-B16, EAD-AC1 to EAD-AC12)
- `plugins/tempergraph/docs/specs/executor-antigravity-models.spec.md`: new (EAM-B1 to EAM-B7, EAM-AC1 to EAM-AC5)
- `plugins/tempergraph/docs/specs/executor-interface.spec.md`: EXI-B16 changed, EXI-B32 to EXI-B36 and EXI-AC19 to EXI-AC21 new, one Depends on row
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: EAG-B3, EAG-B7, EAG-B9, EAG-B15 and EAG-AC8 changed in place; the file is 30,068 bytes, 255 fewer than before, because EAG-B9 now leaves the allow-rule clause to AGC-B6, the never-granted clause to AGT-B4 and the refusal of a skill to EAD-B3, which own them
- `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md`: AGC-B12 and AGC-B16 changed, AGC-AC5 changed, AGC-B19 and AGC-AC9 new, one Depends on row
- `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md`: AGT-B8 and AGT-B9 changed
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`: AGO-B3 changed, AGO-B22 and AGO-AC20 new, one Depends on row
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md`: BUD-B19 and BUD-AC17 new
- `plugins/tempergraph/docs/specs/README.md`: two lines for the new specs

## Decisions

- The triage note lists no owner decision, and none was asked
- No conflict with ADR `first-release-ships-the-claude-executor-only` is read, so no record is written and the run does not stop: its item 4 (a workflow naming another executor is refused at exit 2 as an unknown executor) stays true (EXI-B34), the shipped set stays `claude`, and an operator's setting registers `antigravity` for that run only (EXI-B33). The ADR's words "the only registered executor" are read as the only shipped one; a reader who takes them as a bar on any operator choice makes the task's criterion 1 a conflict with that record, and the task says to stop and ask then
- The refusal words, the marks and the changed-workspace class are closed in the specs and not left to the plan (triage U3): `not_read_only`, `capability_unmapped`, `confinement_unavailable`, `restricts_judge_tools`, `missing`, `signed_out`, `model_unlisted`, `effort_unlisted`, `model_family` (EAD-B5), the mark `not_shipped` (EXI-B35), the mark `family_mismatch` (EAM-B6) and the class `workspace_changed` (AGO-B22); only the text of each "what to do" line stays with the plan
- The weaker line is the executor's name and every entry of the command result's `unenforced` list, and no entry is invented for it: AGC-B13 gives the reads outside the workspace and AGC-B19 gives each tool that no observed deny spelling reaches, so criterion 4's "denied by the means its launch has" is the three observed denies and the naming of the rest
- The effort is passed in the model's name and no separate effort argument (EAM-B3): AGC-B3 stays as it is, because its builder is given no effort for such a session
- A changed workspace gives `error_kind` `unknown`, as AGO-B11, AGO-B12 and AGO-B14 give for a failure no other rule names, and `usage_limit`, `timed_out`, `partial` and the denied names stay as the other rules give them
- AGC-B16 is widened so that a step that declares none of `edit`, `write` and `shell` is refused when its declaration requires confinement: its settings close writes and commands and it is not a judge or reader session, so the old text gave it arguments and only listed the reach outside the workspace, which criterion 3 does not allow
- The decision-record pair leads of the check preview are among accepted records that name each other by path, and no record was written or changed in this run, so they are left as they are

## Architectural behaviours

- EWB-B2: met. The two new specs and the edits name no workflow package and copy no identifier a package declares
- EWB-B6: met. The need is stated as general executor capabilities (an executor outside the shipped set, admission, model binding) with stand-in fixtures, and no workflow mechanism

## Inferred behaviours

- EXI-B33, the operator layers `project:defaults` and `user:defaults` beside `flag`, `profile` and the two overrides: read in RST-B22 (the layers are the operator's files and flags); the task says only "an operator's setting"
- EXI-B34, the engine's own defaults as a refused source: read in RST-B22 (the layer `engine`); the task names the workflow default, the alias and the package
- EAD-B14, the rule keyed on an executor that does not declare `enforces_step_tools`: read in `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 69-87, where `antigravity` declares it false and `claude` true) and EAG-B33; the task names this executor only. In place alike: read in `plugins/tempergraph/engine/src/tempergraph/run/guard.py` (lines 83-86), which warns only
- EAD-B13, one conversation for each session: read in AGC-B4 (no resume or continue argument) and EAG-B8 (`fresh_session`), and `usage_cumulative` is set only by `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (line 289), which nothing else in the source reads
- EAD-B15, the environment is the engine's own changed only as EXI-B22 says: read in EXI-B22 and EXI-B23; the task asks AGC-B17 on the launch path
- EAM-B2, the family read from the first word of a name: the research note names `gemini-4-neon-high` (row A10) and the issue #86 probe model `gemini-3.8-flash-low`; no file I read holds a name of the other vendor, so `claude` as that vendor's first word is assumed. If wrong: such a name is refused naming `unknown` and not `claude`, still refused
- EAM-B3, `max` has no listed suffix: read in RST-B18 (the effort words `low`, `medium`, `high`, `xhigh`, `max`) against the four suffixes of the task; refused as `effort_unlisted`
- AGO-B22, no change to `partial`, `timed_out` and `usage_limit`: follows AGO-B13, where the stop is carried by `timed_out`, `stalled` and `partial`
- BUD-B19: read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 725-730 and 911), where the executor is taken from the slot, the step or the default and only the model alias changes on an escalation; no setting names an executor to fall back to (RST-B18 holds `fallback_alias` for models only)
- AGC-B16, a step that declares none of `edit`, `write` and `shell`: read in `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_command.py` (lines 82-104), where the refusal needs `read_only` or open writes and such a step has neither, and tested the other way in `plugins/tempergraph/engine/tests/test_antigravity_command.py` (lines 247-250: a step that declares only `read` is not refused). The spec ranks above that test, and criterion 3 lists the refusal of a step whose declaration requires confinement: this slice admits only steps that declare reading capabilities and refuses every writing step first, so without the widening that refusal could never apply to a step it admits. If wrong: AGC-B16 and AGC-AC5 return to their earlier text, the test stands, and EAD-B4 and EAD-AC2 lose the confinement refusal
- EAG-B9, the clauses it no longer holds (no allow rule, never grant a tool of AGT-B4, refuse a skill): each is stated by the spec that owns it, AGC-B6 and AGC-AC3, AGT-B4 and AGT-AC4, and EAD-B3; the sentence was 798 characters and is now under 500
- AGT-B9, the reason of `manage_inbox`: inferred from the tool's name alone (research rows A32 and the list of issue #86), marked so in the spec by its one-line reason

## Open questions

- What does a session that changed the workspace spend, and does the changed file stay for the retry? Options: a) the outcome is `unknown` as AGO-AC12 says, so it is not accepted, spends no infra try and is rerun at most as often as the retry budget allows, with the changed file left in place; b) it escalates at once to a person, with no retry. Until answered: a
- Should the host side of an expired sign-in be stated, as FRC-B4 states it for a spent allowance? Options: a) leave it, the code gives class `infra`, side `host` and a remedy that proposes no change (`improve/causes.py`, line 173) and the plan's test asserts that; b) split `friction-causes.spec.md`, at 30,190 of 30,720 bytes, and state it. Until answered: a

## Left to the plan

- U3 (Detail): the text of each "what to do" line of a refusal, which the specs leave to the plan beside the words they close
- The default Gemini names for `small`, `medium` and `large` come from the tool's listing on the operator's machine and from the recorded listing in the fixtures; EAM-B1 fixes only that each is listed and begins with `gemini-`, and whether a default carries a price (none by default, so EAG-B2 and OBS-B10 give an incomplete usage line)
- How an operator setting registers `antigravity` for a run: `default_registry` registers `claude` only and `Registry.register` takes any constant name; where the winning layer of `executor` is read, and how the `executors` verb and the self-check list it with no probe (EXI-B32)
- The version table row for `antigravity` (`recorded` and `range` of 1.6.0, LIF-B18); the pins on the changed tool lists: the count `19` and the assertion that `invoke_subagent` is granted (`plugins/tempergraph/engine/tests/test_antigravity_tools.py`, lines 135 and 145) become 21 and its opposite, the `subagent` entry of `LIST_NAMES_OF_EAG_B9` (line 32) and of the tool map leave, the `NO_SPELLING` tuple of the command builder, and the gatekeeper's deny names (one per key of the dict) and the prompt audit's name set, which read the same dict
- The effort path: `ANTIGRAVITY.efforts` and the `--effort` argument of AGC-B3 stay in the builder while the executor passes the effort in the model's name (EAM-B3); whether the capability field and EAG-B8's `session_options` `effort` need no change
- The launch module starts a process and passes an environment, so the source scan of AGC-AC7 (one file's text, no `subprocess`, no `environ`) cannot cover it unchanged: the scan is widened with a new file, or EAD-AC11 carries the proof on the launch path
- Owned launcher paths match by plain `startswith` (`guard.py`, lines 59 and 67), so an owned path `a` also covers `ab`; no test found
- A read-only step's changed file stays in an engine worktree until a person looks (see Open questions); the manifest fingerprint outside git is the digest of WSP-B17, whose 20,000-file ceiling applies only when the workflow has a judge
- The `workspace` mode of a thread (in place or engine worktree) must reach the comparison of EAD-B14; the guard takes it as `workspace_mode`
- Criterion 5's allowance and sign-in tests run through the launch path and carry AGO-AC14 and BUD-AC15, and criterion 7's mixed run (a unit on this executor and its judge on the other) carries EAG-AC10
- The change note of the engine's 0.14.0 file, the running guide, the live-check runbook with the commands to compare, and what a writing step still needs (the gatekeeper hook and the isolated home of AGK, P-AG-1 to P-AG-3) are the code step's and its report's
- Criterion 9 asks the report to name the behaviours of the specs this slice does not build, and the plan reads the code for that list. Leads read now: the gatekeeper command (AGK-B1 to AGK-B10, `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_gatekeeper.py`) and the reader of its log (EAG-B5, `read_decision_log`, `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py`, line 105) exist and no session starts or calls either; no code exists for EAG-B10 (the isolated session home) or EAG-B16 (the sandbox opt-in); and no code writes the record `isolation = user` of EAG-B11 and EAG-AC7, which each session of this slice's launch needs
- The builder's refusal for confinement (`plugins/tempergraph/engine/src/tempergraph/executors/antigravity_command.py`, line 103) tests `read_only` or open writes, so AGC-B16 as written needs a third case, a step that declares none of `edit`, `write` and `shell`, and the last block of the AGC-AC5 test (`plugins/tempergraph/engine/tests/test_antigravity_command.py`, lines 247-250) asserts the earlier result for such a step; how the launch gives a read-only step to the builder is the plan's

## Reach

- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (line 1835): builds the run's registry through `default_registry`
- `plugins/tempergraph/engine/src/tempergraph/install/selfcheck.py` (lines 16-19) and `plugins/tempergraph/engine/src/tempergraph/install/reconcile.py` (line 36): list or probe what `default_registry` registers, which EXI-B32 keeps free of `agy`
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (line 410), `plugins/tempergraph/engine/src/tempergraph/improve/lost.py` (line 158) and `plugins/tempergraph/engine/src/tempergraph/improve/report_sets.py` (lines 16-34, 191): call `default_registry` or read `EXECUTOR_NAMES`
- `plugins/tempergraph/engine/src/tempergraph/executors/preflight.py` (lines 71-73, 133-135, 225): reads the version table and validates `launcher_owned_paths`
- `plugins/tempergraph/engine/src/tempergraph/executors/binding.py` (lines 21-91): `DEFAULT_TIERS` holds `claude` and `agent-sdk` only and `Binding.model` checks the name pattern only
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_gatekeeper.py` (line 72) and `plugins/tempergraph/engine/src/tempergraph/model/prompt_lint.py` (line 85): read the never-granted dict, so its two new names change both
- `plugins/tempergraph/engine/src/tempergraph/schedule/credentials.py` (lines 26-29, 85-91): the engine's one place that names a credential of this tool, used by preflight and not by the builder
- `plugins/tempergraph/engine/src/tempergraph/run/readers.py` (lines 42, 107, 113): a reader shares its gate's judge executor, so EAG-B3 covers it
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 22-24, 379-381): the escalation causes `auth` and `usage_limit` and the reset instant in the pause payload

## Reading list

- `plugins/tempergraph/docs/specs/executor-antigravity-admission.spec.md` (EAD-B1 to EAD-B16, EAD-AC1 to EAD-AC12): the admission, the weaker line, the launch and the comparison the plan implements
- `plugins/tempergraph/docs/specs/executor-antigravity-models.spec.md` (EAM-B1 to EAM-B7, EAM-AC1 to EAM-AC5): the binding, the family refusal and the model record
- `plugins/tempergraph/docs/specs/executor-interface.spec.md` (EXI-B16, EXI-B32 to EXI-B36, EXI-AC19 to EXI-AC21; EXI-B3, EXI-B4, EXI-B17, EXI-B22, EXI-B26, EXI-B30): the opt-in and the launcher rules it rests on
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B2, EAG-B3, EAG-B7, EAG-B9, EAG-B12, EAG-B15, EAG-B17, EAG-B24, EAG-B25, EAG-B35): the changed behaviours and the stream, usage and cost rules the launch reuses
- `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md` (AGC-B1, AGC-B3, AGC-B4, AGC-B7, AGC-B12, AGC-B13, AGC-B16, AGC-B17, AGC-B19, AGC-AC3, AGC-AC5, AGC-AC7, AGC-AC9): the arguments, settings and `unenforced` list
- `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md` (AGT-B4 to AGT-B9, AGT-AC4): the never-granted list that grows to 21
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B3, AGO-B13, AGO-B17, AGO-B18, AGO-B22, AGO-AC14, AGO-AC20): the class words and the changed-workspace class
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md` (BUD-B11, BUD-B17, BUD-B19, BUD-AC15, BUD-AC17): the pauses and the executor of a rerun
- `plugins/tempergraph/docs/specs/independence-guard.spec.md` (GRD-B3): the fingerprint rule that EAD-B14 reuses
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md` (RST-B18, RST-B22): the `executor` setting and the layers that make a setting the operator's
- `plugins/tempergraph/docs/specs/friction-causes.spec.md` (FRC-B4): the spent allowance as the host's cause
- `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md` (LIF-B10, LIF-B18): the version table and the warning
- `plugins/tempergraph/docs/specs/observability-and-cost.spec.md` (OBS-B2, OBS-B10): the run line that ends `incomplete`
- `plugins/tempergraph/engine/src/tempergraph/executors/registry.py` (lines 14-71): the registry and `default_registry` that the opt-in extends
- `plugins/tempergraph/engine/src/tempergraph/constants.py` (lines 84-85): `EXECUTOR_NAMES` and `SHIPPED_EXECUTORS`
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 69-126): the `ANTIGRAVITY` entry, its tool map and the never-granted dict
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_command.py` (lines 17-118): the builder, its denies, `NO_SPELLING` and the `unenforced` entries, and the refusal for confinement at line 103
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 280-500): the stream reader, the stop reasons and the outcome classes the launch ends in, and the `CLASSES` dict at line 323, the closed list of AGO-B3, which gains `workspace_changed`
- `plugins/tempergraph/engine/src/tempergraph/run/guard.py` (lines 54-89): the owned-path filter and the fingerprint comparison
- `plugins/tempergraph/engine/src/tempergraph/git.py` (lines 128-151): the fingerprint
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 725-730, 850, 878-898, 2537): the executor of an attempt, the escalation causes and the guard call
- `plugins/tempergraph/engine/src/tempergraph/executor_compat.py` (lines 28-56) and `plugins/tempergraph/engine/src/tempergraph/data/executor_compat.json` (lines 1-12): the version table and the warning
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (lines 166-180): `auth` and `usage_limit` as the host's causes
- `plugins/tempergraph/engine/tests/test_antigravity_tools.py` (lines 32, 132-153): the pins on the never-granted list and the tool map
- `plugins/tempergraph/engine/tests/test_antigravity_containment.py` (lines 44-77): the pins on the registry, the shipped set and the builder's imports
- `plugins/tempergraph/engine/tests/test_antigravity_command.py` (lines 76-97, 232-250, 282-296): the builder tests, the AGC-AC5 test whose last block pins the earlier result, and the credential scan
- `plugins/tempergraph/engine/tests/test_antigravity_gate.py` (lines 197-214): the sign-in and allowance pauses
- `plugins/tempergraph/engine/tests/fixtures/agy/README.md` (lines 3-81): the table of shapes, the recorded and hand-written streams the stand-in replays
