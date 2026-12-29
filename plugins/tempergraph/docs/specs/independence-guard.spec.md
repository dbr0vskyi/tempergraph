# Independence guard and judge views

## Purpose

A judge can read every system its step can change and can change nothing. The engine derives each judge attempt's view set from the step's declared and actually called tools, using an engine-owned catalog keyed per executor; the judge executor enforces the set as far as it declares it can, and after the session the guard compares what the judge called and changed with what it was allowed and discards the judgement on any difference, without depending on any executor's permission layer ([ADR `judge-isolation-per-executor`](../adr/judge-isolation-per-executor.adr.md), [ADR `cross-executor-judging`](../adr/cross-executor-judging.adr.md), [ADR `the-state-root-is-denied-whole-and-the-kept-content-is-copied-out`](../adr/the-state-root-is-denied-whole-and-the-kept-content-is-copied-out.adr.md)). The judge ([JDG](judge-and-verdict.spec.md)), the executors and security ([SEC](security.spec.md)) depend on it; design notes are in [research `rationale-carried-from-the-engine-specs`](../research/rationale-carried-from-the-engine-specs.rsrch.md).

## Depends on

- `executor-claude-code.spec.md`: the read rules a step is given and the plugins passed to it (ECC-B7, ECC-B16), the `denied` event (ECC-B11)
- `executor-interface.spec.md`: launcher-owned workspace paths (EXI-B30); refusing before any model call (EXI-B1)
- `judge-and-verdict.spec.md`: a re-read is the same judge (JDG-B18)
- `lifecycle-and-evals.spec.md`: the warning for a CLI version outside the recorded range (LIF-B10)
- `local-observability-store.spec.md`: the state root and a run's folder (LOS-B7, LOS-B8)
- `session-contract.spec.md`: the capability a judge executor declares (SSN-B18)
- `thread-package-content.spec.md`: the content a thread keeps (TPC-B2)
- `workflow-package.spec.md`: no judge session loads the workflow plugin (PKG-B23)
- `workspace-and-concurrency.spec.md`: a step in place gets the same copy (WSP-B25)
- Outside: the `claude` command-line tool, whose permission rules hold a judge session to its folders

## Does not own

- What a step may read, search and list: `executor-claude-code.spec.md`
- What a step in place may read of the state root: `workspace-and-concurrency.spec.md`
- The files a proposal's judge is given to read, and what its prompt says about them: `proposal-judge.spec.md`

## Behaviours

### GRD-B1 Derived, not authored

WHEN a judge's view set is built THE engine SHALL compute it with `view_set(step, step_calls, judge_executor) -> ViewSet` (`tools` as executor tool names, `deferred` with reasons) from the always-present base of read, search and list capabilities plus the read views of every write tool the step declared or actually called, an author's `judge.tools` only removing entries, an entry outside the derived set being a validation error.

- GIVEN a step that declared `edit` and, undeclared, called a tracker update tool WHEN its judge's view set is built THEN it holds the base read views and the tracker's read view

### GRD-B2 Outside call discards

WHEN a judge's tool log shows a name outside its view set, including a subagent call, a failed or refused call or an unnamed call THE guard SHALL discard the judgement as an unresolved gap at confidence 0.0 and the run SHALL escalate, a log with no actions because the executor reports none being `unavailable`, recorded and not discarded.

- GIVEN a view set `Read, Grep, Glob` WHEN the judge called `Read` and `Grep` THEN the guard is `clean`
- GIVEN the same view set WHEN the judge called a plugin-registered status tool or a call with no name THEN the judgement is discarded
- GIVEN an executor that reports no actions WHEN the guard runs THEN it is `unavailable` and the judgement stands

### GRD-B3 Workspace fingerprint

WHEN the workspace's head and status differ before and after the judge THE guard SHALL discard the judgement in an engine worktree and only warn in place, where another writer may exist; paths declared as launcher-owned ([EXI-B30](executor-interface.spec.md)) are excluded from both the before and after fingerprint.

- GIVEN an engine worktree whose status changed during the judge WHEN guarded THEN the judgement is discarded
- GIVEN a route with `launcher_owned_paths: [".codemie/"]` and a judge that leaves `.codemie/` changed WHEN guarded THEN the judgement is not discarded for that path

### GRD-B4 Same session

WHEN a judge result's session id equals the step attempt's THE guard SHALL discard it.

- GIVEN a judge result reusing the step's session id WHEN guarded THEN it is discarded

### GRD-B5 Out of reach

WHEN an artifact kind's read view cannot be given by the judge executor (for example an MCP view deferred by `judge_mcp = false`, or a filtering MCP proxy that fails to start, recorded for that attempt) THE engine SHALL render the artifact out of reach with a fixed reason, the dependent criterion only UNVERIFIABLE or N/A, never MET.

- GIVEN a deferred tracker view WHEN the judge renders THEN the tracker artifact is out of reach and its criterion cannot be MET

### GRD-B6 Preflight reports deferrals

WHEN `validate` runs THE engine SHALL list per step which views are deferred on which judge executor and why, refuse a step that changes a system its judge cannot see unless its criteria mark that system unverified, and refuse a judge executor that declares `restricts_judge_tools = false`, the judge having to move.

- GIVEN a step that updates a wiki on a judge executor with no wiki view WHEN validated THEN it is refused unless its criterion marks the wiki unverified

### GRD-B7 View catalog

WHEN read views are looked up THE engine SHALL use a constant table per executor keyed by full tool name, no entry inferred from a name pattern or an MCP hint, mapping `edit`, `write` and workspace `shell` to `Read`, `Grep`, `Glob` on `claude` and `agent-sdk` (which shares Claude Code's rows), `read_file`, `search_files`, `list_files` on `messages-api` and `view_file`, `grep_search`, `list_dir`, `find_by_name` on `antigravity`; a tracker create or update tool to its `get_issue` read view, a wiki update tool to its `get_page` read view (on `messages-api` through the tool host, on `antigravity` per P-AG-6); and a `pull_request` artifact to read-only GitHub commands, opt-in, on each; add newer tracker and wiki tool names beside the old ones, never renaming, so a workflow pinned to an older server keeps its views; and map a generic write tool that can write to several systems to the union of their read views marked `partial`, its criterion MET only if every system it may have changed is in the view set; workflow data narrowing a view set and never widening it.

- GIVEN a generic tracker tool that can update two systems WHEN its views are looked up THEN both read views are listed and marked `partial`
- GIVEN a step that declares an MCP tool the catalog does not list WHEN its judge's view set is built THEN the set holds no view of that tool and the tool is recorded as deferred

### GRD-B8 Enforcement layers

WHEN a judge session starts THE engine SHALL apply, strongest first, judge-only credentials laid over the judge's environment on every executor (on `antigravity` a credentials profile in the session home); write tools absent from the session (`--tools`, strict MCP config and `--bare` on `claude`; `tools`, `strict_mcp_config` and `setting_sources=[]` on `agent-sdk`; only views offered on `messages-api`; an isolated home and deny rules on `antigravity`, probe-gated); calls refused by rule (`dontAsk` with allow rules on `claude`; an in-process gatekeeper hook with `dontAsk` on `agent-sdk`; the tool host refusing any other name on `messages-api`; a gatekeeper hook `deny` on `antigravity`, probe-gated); and always the guard after the session, `guard(views, judge_calls, before, after, workspace_mode, step_session_id, judge_session_id) -> GuardResult` with `status` `clean`, `discarded`, `warned` or `unavailable` and a reason; discarding a judgement that used a read-only command outside the engine's exact-option allow-list, the read-only GitHub commands needing operator opt-in, an executor that can restrict the shell and report actions, a judge-only token and an engine worktree.

- GIVEN a judge that ran `gh pr view --web` WHEN guarded THEN the judgement is discarded for an option outside the allow-list

### GRD-B9 Guard records

WHEN a judgement is guarded THE engine SHALL record in the run log the view set used and the guard status, and a discarded judgement SHALL never route PROCEED.

- GIVEN a discarded judgement WHEN the gate decides THEN the verdict is ESCALATE and the run log holds the view set and `discarded`

### GRD-B10 A judge reads only the folders its request names

WHEN a judge session on `claude` launches THE engine SHALL let it read, search and list a path only inside its working folder, the plugin folders its request names and the read roots its request names ([ECC-B7](executor-claude-code.spec.md)), so that a call on any other path is refused.

- GIVEN a judge whose request names no plugin folder and no read root WHEN it reads, searches and lists inside its working folder THEN each call succeeds
- GIVEN the same judge WHEN it reads, searches or lists a path in a sibling of its working folder THEN each call is refused
- GIVEN a judge whose request names a folder as a read root WHEN it reads, searches and lists inside that folder THEN each call succeeds

### GRD-B11 A gate's judge reads its workflow's plugin folders

WHEN a judge session of a gate in a run launches on `claude`, a re-ask, a re-read ([JDG-B18](judge-and-verdict.spec.md)) or an audit of the judge included, THE engine SHALL let it read, besides its working folder, only the workflow plugin's folder, when the workflow has one, and the folder of each plugin that plugin depends on and that is found beside it ([ECC-B16](executor-claude-code.spec.md)), leaving out a folder that GRD-B13 excludes.

- GIVEN a workflow plugin that depends on a plugin found beside it WHEN its gate's judge reads a file in either plugin's folder THEN the read succeeds
- GIVEN a workflow plugin whose dependency is found nowhere WHEN its gate's judge launches THEN the workflow plugin's folder is the only folder it reads besides its working folder
- GIVEN a gate's judge that is re-read WHEN the re-read reads a file in the workflow plugin's folder THEN the read succeeds

### GRD-B12 A judge outside every gate of a run reads its working folder and its read roots only

WHEN a judge session that belongs to no gate of a run launches on `claude` with tools THE engine SHALL name no plugin folder in its request, so that it reads, searches and lists inside its working folder and the read roots its request names only.

- GIVEN a judge that grades a calibration case of a workflow's gate WHEN it reads a file in that workflow plugin's folder THEN the read is refused
- GIVEN a judge that grades a proposal's patch WHEN it reads a path in the proposal's worktree outside its working folder and its read root THEN the read is refused
- GIVEN a judge that grades a proposal's patch WHEN it reads a file in its read root THEN the read succeeds

### GRD-B13 A judge's request names no folder of engine state or above its working folder

WHEN the engine builds the request of a judge session THE engine SHALL name in it no plugin folder and no read root that is the state root, holds it, lies inside it (a run's folder included, [LOS-B7, LOS-B8](local-observability-store.spec.md)) or lies above the judge's working folder, a plugin folder holding the content a thread keeps ([TPC-B2](thread-package-content.spec.md)) alone excepted.

- GIVEN a judge whose working folder lies below the state root WHEN its request is built THEN the state root is neither a plugin folder nor a read root of it
- GIVEN a launch given a folder inside another run's folder as a read root WHEN its argv is built THEN the argv holds no rule for that folder
- GIVEN a gate's judge of a workflow whose plugin folder is not above the judge's working folder, or is the content its thread keeps WHEN its request is built THEN the plugin's folder is named

### GRD-B14 A judge launched with no tools has no tool, no MCP server and no allow rule

WHEN a judge is launched with no tools on `claude` THE engine SHALL give its session no built-in tool, no MCP server and no allow rule, so that it reads, searches and lists no path.

- GIVEN a judge launched with no tools WHEN its argv is read THEN `--tools` has an empty value, `--strict-mcp-config` is present and `--allowedTools` is absent
- GIVEN a judge launched with the read, search and list views WHEN its argv is read THEN `--tools` is `Read,Grep,Glob`

### GRD-B15 A call refused for its path leaves the judgement standing

WHEN a call to a tool of a judge's view set is refused because its path lies outside the folders of GRD-B10 THE guard SHALL leave the judgement standing.

- GIVEN a judge whose `Read` of a path outside its folders was refused and that then graded every criterion WHEN the guard runs THEN the judgement is not discarded
- GIVEN a judge that called a tool outside its view set and was refused WHEN the guard runs THEN the judgement is discarded as GRD-B2 says

### GRD-B16 A judge reads nothing of engine state through its working folder

WHEN a judge session with tools on `claude` launches in a working folder that holds the state root ([LOS-B7](local-observability-store.spec.md)) THE engine SHALL let it read, search and list no path inside the state root, a path made after the session started included, so that no record of any run reaches it by path. The rule governs the judge's file tools: a file that a command the judge's views grant opens is outside it, as it is for a step ([WSP-B25](workspace-and-concurrency.spec.md)). The shipped packages grant their judges no command, and the views of `shell` are `Read`, `Grep` and `Glob`; the read-only git commands that an opt-in view may add read tracked content only, and the state root is not tracked.

- GIVEN a judge of a run in place WHEN its argv is read THEN `--disallowedTools` holds a deny rule that covers the whole state root
- GIVEN the same judge WHEN a run's folder is made inside the state root after it started and it reads a file of that folder and searches its working folder THEN the read is refused and no search result is a path inside the state root
- GIVEN a judge whose views hold a command tool WHEN its argv is read THEN the deny rule is a `Read` rule and none names the command tool
- GIVEN a judge of a run in a worktree, whose working folder does not hold the state root WHEN its argv is read THEN it holds no deny rule for the state root

### GRD-B17 A judge executor that cannot hold a judge out of engine state is refused for a run in place

WHEN a run that works in a folder holding the state root is preflighted and the executor chosen for a gate's judge, or for the audit judge of a run that audits, does not declare `denies_judge_paths` ([SSN-B18](session-contract.spec.md)) THE engine SHALL refuse the run with exit 2 and the finding `judge-executor-reaches-state-root`, naming the step and the executor, before any model call ([EXI-B1](executor-interface.spec.md)).

- GIVEN a run in place whose gate's judge executor does not declare `denies_judge_paths`, as an executor with no adapter that sends the rule does not WHEN it is preflighted THEN it exits 2 with `judge-executor-reaches-state-root` naming the step and the executor, and no session starts
- GIVEN a run in place that audits with an audit executor that does not declare `denies_judge_paths` WHEN it is preflighted THEN it exits 2 with `judge-executor-reaches-state-root` naming the audit judge and the executor, and a run that does not audit is not refused for it
- GIVEN the same run whose judge executor declares `denies_judge_paths` WHEN it is preflighted THEN the judge executor is accepted
- GIVEN a run in a worktree whose judge executor does not declare `denies_judge_paths` WHEN it is preflighted THEN this behaviour refuses nothing

### GRD-B18 A CLI version the judge reach was not recorded on is flagged before a judge launches

WHEN a run that works in a folder holding the state root is preflighted and the `claude` version is not one on which the live check of GRD-B16 was recorded as passed THE engine SHALL warn `executor-version-untested` naming the version, the probe making no model call to test the rule ([LIF-B10](lifecycle-and-evals.spec.md)).

- GIVEN `claude` with the live check recorded as passed on one version and a newer version probed WHEN a run in place is preflighted THEN it warns `executor-version-untested` naming the newer version, makes no model call and starts
- GIVEN the version the live check was recorded on WHEN the same run is preflighted THEN it gives no `executor-version-untested` warning for that reason

### GRD-B19 A judge reads the content its thread keeps from a copy outside the state root

WHEN a judge session with tools on `claude` launches in a working folder that holds the state root and its request names a plugin folder holding the content a thread keeps ([TPC-B2](thread-package-content.spec.md)) THE engine SHALL give the session that content as a copy made for it in a folder outside the state root and removed when the session ends, naming the copy and not the kept folder as the plugin folder it may read.

- GIVEN a gate's judge of a run in place whose thread keeps content WHEN its argv is read THEN the read rule for its plugin's folder names a folder outside the state root
- GIVEN the same judge WHEN it reads a file of its plugin's folder THEN the read serves the file the thread keeps
- GIVEN the same judge WHEN its session ends, whether it succeeds or fails, THEN the copy is gone

### GRD-B20 A launch whose copy of the kept content cannot be given is refused before any session

WHEN the copy of GRD-B19 cannot be made, or cannot be read back by the engine in the folder it was made in, for a judge or a step in place ([WSP-B25](workspace-and-concurrency.spec.md)) THE engine SHALL end the launch before any session with the closed reason `held_copy_failed` or `held_copy_unreadable`, naming no path, and remove what it made.

- GIVEN a judge whose copy cannot be made WHEN it launches THEN no session starts and the reason is `held_copy_failed`
- GIVEN a judge whose copy folder cannot be entered or read WHEN it launches THEN no session starts, the reason is `held_copy_unreadable` and no copy remains
- GIVEN the same judge whose copy can be read WHEN it launches THEN its session starts

## Acceptance criteria

- GRD-AC1 (GRD-B1, GRD-B7): Every catalog entry is keyed by full executor tool name; a source test forbids pattern matching in the catalog
- GRD-AC2 (GRD-B2, GRD-B3, GRD-B4, GRD-B5, GRD-B6, GRD-B8): Each guard case is covered for every executor's tool names
- GRD-AC7 (GRD-B3): A declared launcher-owned path that changes during a judge session does not cause the guard to discard the judgement
- GRD-AC3 (GRD-B9): A discarded judgement never routes PROCEED
- GRD-AC4 (GRD-B9): The run log records, per judgement, the view set used and the guard status
- GRD-AC5 (GRD-B2): A planted subagent call in a judge stream is detected on the stream fixtures of every executor that maps `subagent`
- GRD-AC6 (GRD-B1, GRD-B7): A step that declares an MCP write tool the view catalog lists gives its judge that tool's read view and never the write tool itself, and a declared MCP tool the catalog does not list gives its judge no view and is recorded as deferred
- GRD-AC8 (GRD-B10): Against a stand-in `claude` that lets a call on a path inside the working folder or an allow rule's folder succeed and refuses any other with the CLI's `permission_denied` line, a judge launch whose scripted call names a path outside its folders gets the refusal and a session record holding one `denied` event ([ECC-B11](executor-claude-code.spec.md)), and the same launch with that folder named as a read root succeeds
- GRD-AC9 (GRD-B10): Live, on the signed-in `claude`, a judge launch with one read root cannot read, search or list a sibling of its working folder and can do all three under the root
- GRD-AC10 (GRD-B11): The requests of a gate's judge, its re-ask, its re-read and its audit name the workflow plugin's folder and the folders of its dependencies found beside it as plugin folders and no read root, and no judge argv holds `--plugin-dir` ([PKG-B23](workflow-package.spec.md))
- GRD-AC11 (GRD-B12): The request of a judge that grades a calibration case names no plugin folder and no read root, and the request of one that grades a proposal's patch names no plugin folder and one read root
- GRD-AC12 (GRD-B13): The request of each judge launch site, built from a fixture, names no plugin folder or read root that is the state root, holds it, lies inside it or lies above its working folder, except a plugin folder holding the content its thread keeps, and a launch given a read root inside another run's folder has no rule for it in its argv
- GRD-AC13 (GRD-B14): On every launch site that gives a judge no tools, the argv holds `--tools` with an empty value and `--strict-mcp-config` and holds no `--allowedTools`
- GRD-AC14 (GRD-B15): The guard returns `clean` for a session whose `Read` of a path outside its folders was refused and `discarded` for a session that called a tool outside its view set
- GRD-AC15 (GRD-B16): Against a stand-in `claude` that refuses a path a deny rule's pattern matches before it looks at any allow rule, a judge launched in a working folder that holds a fixture state root gets the refusal of a read inside a run's folder, also one made after the launch, and finds no path inside the state root in a search or a listing; launched in a working folder that does not hold it, its argv holds no deny rule; a judge whose views hold a command tool has only `Read` deny rules
- GRD-AC16 (GRD-B16, GRD-B19): Live, on the signed-in `claude`, a judge launched in a working folder that holds a scratch state root cannot read, search or list a file inside it, a run's folder made after the launch included, and reads the file of the plugin folder its request names from the copy outside it, and its pass is recorded with the Claude Code version it ran on
- GRD-AC17 (GRD-B17): Against a stand-in executor whose capabilities lack `denies_judge_paths`, a run in place is refused at preflight with exit 2 and `judge-executor-reaches-state-root` naming the step and the executor, with no session started; the same stand-in as the audit executor of a run that audits is refused alike; the same stand-in on a run in a worktree, a stand-in that declares the capability on a run in place and `claude` on a run in place, are not refused for it
- GRD-AC18 (GRD-B18): Against a stand-in `claude` that declares `denies_judge_paths` and whose version is not among the versions the live check of GRD-B16 was recorded on, preflight of a run in place warns `executor-version-untested` naming the version with no session started, and a recorded version gives no such warning
- GRD-AC19 (GRD-B19): Against a stand-in `claude`, a gate's judge launched in a working folder that holds a fixture state root and the content its thread keeps names no folder inside the state root as a plugin folder it may read, reads a file of that plugin's folder from the copy and gets the content the thread keeps, and the copy is gone after a session that succeeds and after one that fails
- GRD-AC20 (GRD-B20): Against a stand-in `claude`, a launch whose copy cannot be made returns a refusal with the reason `held_copy_failed`, one whose copy folder cannot be read returns `held_copy_unreadable`, neither starts a session or names a path or leaves a copy, and the same launch with a readable copy starts one

## Open questions

- Should a refused (not executed) outside call void a complete verdict? Until answered: yes, any outside call voids the judgement, because the engine cannot always tell refused from executed across executors. Owner: engine owner.
- Not built yet: GRD-AC5 holds for `claude` on streams recorded on 2.1.330; the other executors are not built. Owner: engine owner.
