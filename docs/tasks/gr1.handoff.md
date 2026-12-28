# Hand-off: gr1

## Problem

A judge of a run in place works in the checkout, whose `.tempergraph/` is the state root, so its allow rule `Read(./**)` reaches every run's records. The specs state a judge's reach (GRD-B10) and what its request names (GRD-B13) but no deny of a folder inside its working folder, no rule for a step there, no mark for the other executors, and no word on a CLI that stops honouring a rule. The change adds those rules; the argv and refusal code are the plan's.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/independence-guard.spec.md` (GRD-B13 restated, GRD-B16, GRD-AC12, GRD-AC15, GRD-AC16)
- G2: `plugins/tempergraph/docs/specs/executor-claude-code.spec.md` (ECC-B2, ECC-B10, ECC-AC4), the reach itself in GRD-B16
- G3: `plugins/tempergraph/docs/specs/workspace-and-concurrency.spec.md` (WSP-B25, WSP-AC36). Not in ECC, which the row names: ECC holds 30,628 of 30,720 bytes after three collateral compressions (Changed documents), and ECC-B7 already maps a step's rule to `Read(./**)`
- G4: `plugins/tempergraph/docs/specs/independence-guard.spec.md` (GRD-B17, GRD-AC17) and `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B18, SSN-AC15: the capability `denies_judge_paths`)
- G5: `plugins/tempergraph/docs/specs/independence-guard.spec.md` (GRD-B18, GRD-AC18; the live check is GRD-AC16). Not in ECC, which the row names and which is full: the warning is LIF-B10's, applied to the version the live check of GRD-B16 passed on
- G6: `plugins/tempergraph/docs/specs/independence-guard.spec.md` (GRD-B13, GRD-AC12). The code leaves such a root out and never refuses (open question 2)

## Uncertainties closed

- U1: Answered: a step in place can read the state root today. `allow_rules` gives `Read(./**)` and no rule for search and list (`plugins/tempergraph/engine/src/tempergraph/executors/claude.py`, lines 94-97); `step_argv` adds only plugin and read-root allow rules, `EnterWorktree,ExitWorktree` and skill denies (lines 149-161); the request names `session_dir` and `plugin_dir` only (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 812-818); the state root lies in the checkout (WSP-B8). Assumed: a step may need it. The delivery workflow's prepare step writes a file under the working folder's `.tempergraph/` and its later steps read it (`plugins/temperspec-tgraph/docs/specs/capability-list.spec.md` line 16; `plugins/temperspec-tgraph/workflow/temperspec/routing.py` line 260), and in a run in place that folder is the state root, so WSP-B25 keeps the read and no deny is written for steps. If wrong: steps can be denied the state root too, reversing WSP-B25 and adding deny rules to ECC-B8
- U2: Answered: only `claude` is registered (`plugins/tempergraph/engine/src/tempergraph/executors/registry.py`, lines 65-71); `agent-sdk`, `messages-api` and `antigravity` are declared sets (`plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py`, lines 36-83) declaring `restricts_judge_tools` true, true and false. No field says an executor holds a deny rule, so SSN-B18 defines `denies_judge_paths` (true for `claude` alone) and GRD-B17 refuses a run in place whose judge executor lacks it
- U3: Answered: a refusal before spend is a preflight finding with a kebab-case code and exit 2 (`plugins/tempergraph/engine/src/tempergraph/executors/preflight.py`, lines 108-124; EXI-B1, `plugins/tempergraph/docs/specs/executor-interface.spec.md` line 56). No code names this case, so GRD-B17 defines `judge-executor-reaches-state-root`
- U4: Answered: no preflight can tell that the CLI stops honouring a deny rule. The probe runs `--version`, `--help` and `auth status` and no session (`plugins/tempergraph/engine/src/tempergraph/executors/claude.py`, lines 500-528; EXI-B17), and the CLI applies a rule to a tool call inside a model session. What exists is the range warning `executor-version-untested` (`plugins/tempergraph/engine/src/tempergraph/executor_compat.py`, lines 40-56; LIF-B10). GRD-B18 states that warning for a version the live check was not recorded as passed on
- U5: Answered: no deny rule is sent when the state root lies outside the working folder. `judge_argv` sends none today (`claude.py`, lines 248-275) and GRD-B10 already refuses a path outside the working folder; GRD-B16's third scenario pins it. A working folder inside the state root (outside git with no workspace, WSP-B16) gets none either, since GRD-B16 applies to a folder that holds the state root
- U6: Answered: no launch site names a read root inside a run's folder. Gate judges, re-asks, re-reads and audits name none (`plugins/tempergraph/engine/tests/test_judge_launch_sites.py`, lines 84-127), the calibration judge none (lines 197-212), the proposal judge one folder beside its worktree (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`, lines 1181-1208; test lines 215-232), and the tool-less judges none, so no read is lost. The one path inside the state root a judge reads is the thread's kept content named as a plugin folder (`nodes.py`, lines 266-280; test lines 84-101), the exception of GRD-B13 and GRD-B16. The executor's filter drops only a folder that is or holds the session's records or lies above the working folder (`claude.py`, lines 285-292; test lines 168-184), so a root inside another run's folder passed it

## Changed documents

- `plugins/tempergraph/docs/specs/independence-guard.spec.md`: edited. GRD-B13 and GRD-AC12 restated; GRD-B16 to GRD-B18 and GRD-AC15 to GRD-AC18 new; `Depends on` rows for EXI-B1, LIF-B10, SSN-B18 and TPC-B2
- `plugins/tempergraph/docs/specs/executor-claude-code.spec.md`: edited. ECC-B2, ECC-B10 and ECC-AC4 changed; a `Depends on` section added with the three rows the changed behaviours need (GRD-B16, SSN-B14 and SSN-B16, WSP-B5). Collateral, to stay within 30,720 bytes: three scenarios removed, each proven by an acceptance criterion that stays: two of ECC-B14 (a retry's `--tools` and "no `--add-dir`", ECC-AC6) and one of ECC-B3 (a stand-in `tracker` proxy that lists only `get_issue`, ECC-AC7)
- `plugins/tempergraph/docs/specs/workspace-and-concurrency.spec.md`: edited. WSP-B25 and WSP-AC36 new; a `Depends on` row for ECC-B7. The older row for `executor-interface.spec.md` is linked by no behaviour (a lead of the check); it stays, since no behaviour or criterion of it changed
- `plugins/tempergraph/docs/specs/session-contract.spec.md`: edited. SSN-B18 and SSN-AC15 new (the capability `denies_judge_paths`); a `Depends on` row for GRD-B16. SSN-B4 is left as it was: its sentence is over 500 characters, so the new capability has a behaviour of its own
- `docs/tasks/gr1.handoff.md`: new

## Decisions

- The triage note's `Owner decisions` is `None`: no owner decision to answer or default
- A judge in a folder that holds the state root reads nothing inside it except the plugin folders its request names, which is the thread's kept content in practice (criteria 1 and 2; GRD-B16)
- A step in place keeps its read of the state root and gets no deny (criterion 6, U1; WSP-B25); open question 1
- No preflight probe tests the rule; the spec states the version warning and that no model call is made (criterion 4, second branch; GRD-B18)
- The other executors are marked by the capability `denies_judge_paths` and refused with `judge-executor-reaches-state-root` before spend (criterion 5; GRD-B17, SSN-B18)
- No decision record is written or changed: the one choice that rests on an accepted record is open question 3, which is the owner's; the `ts-dis-adrpair` leads of the check name pairs of older records, none of which a line of this change edits

## Architectural behaviours

- EWB-B2: met. No new line names a workflow or an identifier a package declares; `denies_judge_paths` and `judge-executor-reaches-state-root` are engine words
- EWB-B6: met. The need is stated as engine mechanisms any workflow's judge gets: a request rule, a reach rule, a capability and a preflight refusal

## Inferred behaviours

- GRD-B13 (a folder that holds the state root is left out): tested in `plugins/tempergraph/engine/tests/test_judge_launch_sites.py` (lines 168-184), read in `claude.py` (lines 278-292)
- GRD-B13 (the thread's kept content is the one plugin folder inside the state root): tested in `test_judge_launch_sites.py` (lines 84-101, 149-165), read in `nodes.py` (lines 266-280)
- GRD-B17 and SSN-B18 (the word and the capability name): criterion 5 asks for a closed reason word; both follow the pattern of `preflight.py` (lines 108-124) and of the capability list of SSN-B4
- GRD-B18: criterion 4's second branch; its source is LIF-B10 and `executor_compat.py` (lines 40-56)
- ECC-B2 (deny rules go in `--disallowedTools`): read in `claude.py` (line 161), where skill denies already do

## Open questions

- Should a step of a run in place also be denied the state root? Options: a) no deny, as WSP-B25 states; b) deny the engine-owned entries of the state root (LOS-B7, LOS-B8) and leave files a workflow keeps there readable; c) deny the whole state root as for a judge. Until answered: a
- Criterion 7 says a request naming another run's folder as a read root is "refused at build time". Options: a) the request leaves the root out and the launch goes on, as the executor does for a root that holds the session's records (GRD-B13); b) the launch fails with a closed reason word. Until answered: a
- May `claude` declare `denies_judge_paths` true before the live row of GRD-AC16 is recorded? EXI-B25 and EXI-AC15, with the accepted record `plugins/tempergraph/docs/adr/judge-isolation-per-executor.adr.md`, declare false a capability that rests on a fact about a binary no probe has confirmed, and false would make GRD-B17 refuse every run in place on `claude`, the one registered judge executor. Options: a) true from the landing, the row run before the release as L-45 was, and GRD-B18 warning each version not yet recorded; this departs from EXI-B25 until the row is recorded; b) false until the row is recorded, which refuses every run in place until then. Until answered: a

## Left to the plan

- U7: the wording of the change note `line` and the next free note id at the base
- The CLI's own rule order: "an allow rule can't carve an exception out of a deny rule" (Claude Code permissions page), and a `Read` deny reaches Grep and Glob on a best-effort basis. A deny of the whole state root would also refuse the kept content GRD-B16 leaves readable. The plan finds a deny set that leaves the named plugin folders open and still covers a run folder made after the launch (concurrent runs make them), or gives the judge its kept content from outside the state root; the live row decides
- The live row after L-45: a new probe id, a test, the CLI version it passed on, run once at the landing as GRD-AC9 was; the version table records the versions the check passed on (today one range, `>=2.1.329,<=2.1.332`)
- The stand-in `claude` (`plugins/tempergraph/engine/tests/fixtures/standin_cli.py`, lines 24-48) reads allow rules only; it must read `--disallowedTools` and let a deny win
- `preflight()` takes no workspace; GRD-B17 and GRD-B18 need the judge's working folder, and a resume reads the stored one (WSP-B9)
- The declaration of `denies_judge_paths` in `capabilities.py` and `Capabilities`, and whether `agent-sdk` and `messages-api` stay false (no adapter, EXI-B25)
- Tool-less judges (the friction judge, the session reviewer, the artifact review) get no tool under GRD-B14, so GRD-B16 does not apply and they get no deny
- A working folder in a worktree, or above the state root (outside git, a root found by walking up), gets no deny
- A calibration case's workspace copied from a folder holding a `.tempergraph/` copy: a copy is not the state root and no criterion asks for it
- A judge of an in-place workflow whose own files sit under `.tempergraph/` of the checkout loses that read; no engine launch site names one
- ECC-B10's sentence was over 500 characters before this change and holds one clause more; ECC has 92 bytes left, so splitting it by capability waits for a change that can pay for the split

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/readers.py` (lines 99-102): reader sessions launch as judges with the gate's plugin folder
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 543-557): the calibration judge works in a temporary copy and names no folder
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 1181-1220): the proposal judge's one read root; its re-read reuses the request
- `plugins/tempergraph/engine/src/tempergraph/improve/analysis.py` (lines 430-457): a step session with read roots, not a judge, so GRD-B13 does not apply
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 680-683) and `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (lines 950-954): tool-less judges
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 962-987) and `plugins/tempergraph/engine/src/tempergraph/audit/surface.py` (line 183): read `restricts_judge_tools`

## Reading list

- `plugins/tempergraph/docs/specs/independence-guard.spec.md` (GRD-B13, GRD-B16 to GRD-B18, GRD-AC12, GRD-AC15 to GRD-AC18): the behaviours the plan implements
- `plugins/tempergraph/docs/specs/executor-claude-code.spec.md` (ECC-B2, ECC-B7, ECC-B10, ECC-AC4): the argv facts; the spec has 92 bytes left
- `plugins/tempergraph/docs/specs/workspace-and-concurrency.spec.md` (WSP-B25, WSP-AC36): the step case
- `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B4, SSN-B18, SSN-AC15): the capability list and the new capability
- `plugins/tempergraph/docs/specs/executor-interface.spec.md` (EXI-B1, EXI-B17, EXI-B24, EXI-B25, EXI-B26): preflight refusal and selection
- `plugins/tempergraph/docs/adr/judge-isolation-per-executor.adr.md` (lines 14-16): the rule that a capability resting on an unconfirmed fact is declared false (open question 3)
- `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md` (LIF-B10): the range warning
- `plugins/tempergraph/engine/src/tempergraph/executors/claude.py` (lines 83-104, 137-188, 248-292, 500-534, 581-604): the argv builders, the filter and the probe
- `plugins/tempergraph/engine/src/tempergraph/executors/preflight.py` (lines 79-125): where the refusal and the warning go
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 20-85) and `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 684-741): the declared sets, `Capabilities` and `SessionRequest`
- `plugins/tempergraph/engine/src/tempergraph/executors/registry.py` (lines 42-63): judge executor selection
- `plugins/tempergraph/engine/src/tempergraph/executor_compat.py` (lines 40-56) and `plugins/tempergraph/engine/src/tempergraph/data/executor_compat.json`: the version table
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 266-280, 335-341, 812-818, 2482-2585): the gate judge request, the working folder and the step request
- `plugins/tempergraph/engine/src/tempergraph/package/held.py` (lines 113-115, 205-212): the thread's kept content
- `plugins/tempergraph/engine/tests/test_judge_launch_sites.py` (the whole file; lines 84-101, 168-184): the launch-site test the plan extends
- `plugins/tempergraph/engine/tests/test_claude_executor.py` (lines 171-214): the ECC-AC4 and ECC-AC13 tests
- `plugins/tempergraph/engine/tests/fixtures/standin_cli.py` (lines 24-48): the stand-in's rule reading
- `plugins/tempergraph/docs/plans/live-checks.plan.md` (rows L-45 at line 74 and its result at line 124): the model of the new row
