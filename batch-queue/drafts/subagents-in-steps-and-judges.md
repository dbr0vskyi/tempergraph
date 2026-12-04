# Can the sessions of steps and judges use sub-agents, and what would make that work well?

Research note in the form of `plugins/temperspec-tgraph/rules/research.rule.md`. Written 2026-12-04 for the owner's request: "We should also verify if our steps, judges can use sub agents - it's crucial for speed of work and quality especially for such node as discovery in temperspec and judges overall."

## Decided 2026-12-04

The owner accepted the recommendations of this note on 2026-12-04, with one condition: nothing specific to one workflow is built into the engine. The engine gets the generic capability, stated in workflow-neutral terms and proven with an engine fixture that names no workflow; a workflow package applies it (record `the-engine-names-no-workflow`; `engine-workflow-boundary.spec.md`, EWB-B2, EWB-B6, EWB-B7; the engine suite scans the engine's source for the names packages declare).

| Id | Decision | Request |
|---|---|---|
| D1 | A unit that declares delegation on an executor that offers neither a native nor an engine-provided form is refused before spend; it never runs alone in silence | `e1-delegation-capability` (criterion 5) |
| D2 | Build order: first the per-requirement reading before a gate, as a concurrent map a package declares (Example (one workflow): before the code gate, `q6-requirement-reading-before-code-gate`); then the capability in the executor interface (`e1`) and the engine-provided form (`e2`); then the first in-session use (Example (one workflow): the readers of one long reading-then-writing step, `e3-discovery-readers`) | `q6`, `e1`, `e2`, `e3` |

How to read the rest: the contract, the guarantees, the conformance cases and the requests R1 and R2 are engine-level and name no workflow and no executor's tool. The findings F2, F10 and F11, the two "smallest first step" paragraphs and R3 are "Example (one workflow)": evidence and package-side use, never engine text.

Paths are relative to the repository root unless they start with `/`. `engine/` stands for `plugins/tempergraph/engine/src/tempergraph/`, `specs/` for `plugins/tempergraph/docs/specs/`.

## Problem statement

Three unknowns:

1. Whether a step session or a judge session that the engine starts can fan work out to child agents inside the session today, and what stops it.
2. What the Claude Code CLI (2.1.332, the version on this machine) does with sub-agents in a headless `-p` session: tool name, rules the child inherits, parallelism, cost and usage reporting.
3. What a delegation capability should be at the executor interface, so that it is bound to no executor. The owner's direction of 2026-12-04: "we should not bound to Claude Code CLI only as we want to support different executors - we should develop generic interface for executors and if needed polyfill capabilities with engine". The Claude Code findings and probes below are one executor's implementation, not the design.
4. Which form fits the two cases the owner named: the temperspec discovery step and the judges.

## Sources consulted

| Source | Type | Where |
|---|---|---|
| Claude Code sub-agents, headless, CLI reference, permissions, permission modes, settings, env vars | docs | `https://code.claude.com/docs/en/{sub-agents,headless,cli-reference,permissions,permission-modes,settings,env-vars}` (fetched 2026-12-04; long pages were read partly through a summary, marked below) |
| Agent SDK sub-agents, cost tracking, streaming output | docs | `https://code.claude.com/docs/en/agent-sdk/{subagents,cost-tracking,streaming-output}` |
| Installed CLI help | docs | `claude --help`, version 2.1.332 |
| Three headless probes on this machine | code | `/var/tmp/batchruns/subagent-probe/out/p{1,2,3}.jsonl` (argv in F12) |
| The `claude` executor | code | `engine/executors/claude.py`, `capabilities.py`, `session.py`, `launcher.py`, `summary.py` |
| Guard, tool-access gate, digest | code | `engine/run/guard.py`, `engine/run/tool_access.py`, `engine/run/nodes.py`, `engine/improve/digest.py` |
| Engine specs | code | `specs/executor-interface.spec.md`, `engine-workflow-boundary.spec.md`, `check-contract-and-command-runs.spec.md`, `caller-provenance.spec.md`, `tool-host.spec.md`, `budgets-and-failures.spec.md`, `independence-guard.spec.md`, `executor-claude-code.spec.md`, `contracts.spec.md`, `executor-{agent-sdk,messages-api,antigravity}.spec.md`, `session-review.spec.md`, `workflow-package.spec.md`, `map-unit.spec.md`, `council-unit.spec.md`, `worktree-mode.spec.md` |
| temperspec workflow | code | `plugins/temperspec-tgraph/workflow/temperspec/__init__.py`, `prompts/discovery.md`, `judges/code.md`, `outcome.json` |
| Run records of this machine | code | `.tempergraph/runs/temperspec/*/sessions/*/{activity.jsonl,meta.json,digest.json,raw.jsonl}` (69 runs, 3,621 activity journals) |

## Key findings

### What the engine does today

#### F1 A step can already declare the sub-agent capability, and the `claude` executor passes the tool `confirmed`

`subagent` is one of the engine's capability names (CON-B11, `specs/contracts.spec.md:107`: "`subagent` (inheriting its caller's restriction)"; `engine/contracts.py:574`; `engine/settings.py:239`). On `claude` it maps to the tool `Agent`, reported as `Task` by older releases (ECC-B7, `specs/executor-claude-code.spec.md:50`; `engine/executors/capabilities.py:16`). A step that lists `subagent` in `tools` gets `Agent` in `--tools` (`claude.py:123-129`, `:159`) and the bare rule `Agent` in `--allowedTools` (`claude.py:92-93`). `tempergraph executors` prints the same map. Probe 1 used this argv shape and children ran (F12).

The rest of a step's argv (`claude.py:142-188`): `-p --output-format stream-json --verbose`, `--permission-mode acceptEdits` in the engine's worktree and `default` elsewhere, `--permission-prompts none`, `--model`, `--allowedTools` (`Read(./**)`, `Edit(./**)`, `Write(./**)`, `Bash(<prefix> *)`, a read rule per plugin folder and read root, never `--add-dir`), `--tools` with only the declared built-ins (ECC-B8, ECC-B14), `--disallowedTools EnterWorktree,ExitWorktree` plus every undeclared skill (ECC-B25), `--disable-slash-commands` when no skill is declared, `--strict-mcp-config` (ECC-B18), the session options, `--setting-sources project` (ECC-B16) and `--plugin-dir` for the workflow plugin and its dependencies.

#### F2 No workflow in this repository declares `subagent`, and no recorded session ever used a child `confirmed`

A search of `plugins/temperspec-tgraph`, `release-notes-tgraph` and `doc-refresh-tgraph` finds no `subagent` in a unit's tools. temperspec's units declare `read`, `search`, `list`, `edit`, `write`, `shell`, `web_search`, `web_fetch` only (`workflow/temperspec/__init__.py:104`, `:208-332`). In 3,621 activity journals under `.tempergraph/runs/temperspec/` no line holds `"subagent": true`, and no `session_started` lists `Agent` or `Task`. The field is set at `claude.py:341` from `parent_tool_use_id` (ECC-B11).

#### F3 The parts around the capability are not built: agent definitions, the sub-agent model setting, declared sub-agent types `confirmed`

- The engine never sends `--agents`; no source line holds the flag. Agents are meant to arrive "through the loaded plugin and the `subagent` capability" (PKG-B23, `specs/workflow-package.spec.md:168`), and the temperspec plugin ships no `agents/` folder.
- A step setting `subagent_model` exists in the catalog (`settings.py:192`, `:680`, `:854`; `contracts.py:217`) and reaches nothing: `SessionRequest` has no such field and `step_env` always sets `CLAUDE_CODE_SUBAGENT_MODEL` to the step's own bound model (`claude.py:279-286`), although ECC-B9 says "unless the step names a subagent alias".
- The session digest reads `unit.subagent_types` (`improve/digest.py:239`) and the session-review spec lists "declared tools, skills and subagent types" (`specs/session-review.spec.md:99`), but a step has no field that declares them.

#### F4 A judge cannot use a sub-agent, by rule and by launch `confirmed`

- GRD-B2 (`specs/independence-guard.spec.md:31`): a judge's tool log that shows "a subagent call" discards the judgement at confidence 0.0 and the run escalates. The code is `engine/run/guard.py:77`: `call.name not in allowed or call.subagent`. GRD-AC5 tests a planted sub-agent call on every executor that maps `subagent`.
- A judge's `--tools` holds its views only, `Read,Grep,Glob` by default (`claude.py:52`, `:243-254`), with `--permission-mode dontAsk`, `--setting-sources ""` or `--bare`, and `--allowedTools Read(./**)` plus a read rule per kept plugin folder and read root (the reach rules of #300, GRD-B10 to GRD-B13). `Agent` is never offered.
- The view set is derived from capabilities `read`, `search`, `list` and read views of the step's writes (GRD-B1, `guard.py:17`, `:29-51`); an author can only narrow it. Nothing can add `subagent` to a judge.

#### F5 A child's tool calls would already be journalled and counted; its refusals would look like the parent's `supported`

- Each `tool_use` of a child arrives on the stream with `parent_tool_use_id` set (probes, F12), so `tool_started` gets `subagent: true` and the same scrubbed `input_summary` as any call (`claude.py:336-342`, EVT-B21). The `Agent` call itself is summarised as its `subagent_type` only (`summary.py:102-103`), so a child's brief is in `raw.jsonl` and not in the activity journal.
- The digest counts sub-agent calls and their share of output tokens and files `subagent_heavy` (recorded only) when children carry over half of a session's tokens, and `declared_unused` for a declared type never called (`improve/digest.py:262-297`, `specs/session-review.spec.md:30`). The session reviewer has a category `subagent_misused` (`improve/review.py:46`).
- A refused call inside a child becomes a `denied` event that carries the tool name and no child mark (`claude.py:329-330`, `:361-362`). For a step the tool-access gate classes it from the first failed call of that name (`run/tool_access.py:53-78`) and pauses with `tool_access` only when the session also ended not ok or blocked (`run/nodes.py:757-758`). One refusal is counted twice, once from `system/permission_denied` and once from the result's `permission_denials`; that is true without children as well.
- A worktree a child creates is recorded as `foreign` and left in place (`specs/worktree-mode.spec.md:178-184`); probes P-WTR-2 to P-WTR-4 are still open (#48).

#### F6 Cost is read whole; tokens and turns are read from a field that leaves children out `confirmed`

`_usage` (`claude.py:293-307`) takes `total_cost_usd` and `modelUsage` (per model) from the result line, and takes the token counts and `num_turns` from `usage`. The vendor's cost page says `total_cost_usd` and `modelUsage` include sub-agent requests and `usage` "counts only the top-level agent loop". Probe 2 shows it: `usage.output_tokens` 965, `modelUsage` output 1,515, three children. So the cost cap, the run's cost and the per-model table would stay right, and the session's token and turn figures would be low. `--max-budget-usd` counts children (CLI reference: "Spend from subagents counts toward the cap"; at the cap a further spawn fails with `Budget limit reached`).

#### F7 With background children the stream holds several result lines, and the engine is not built for that `supported`

In probe 1 the model started the children in the background (the documented default). The stream then held four `result` lines and four `system/init` lines: the main turn ended while children ran and the session woke on each child's notice. What the engine does with such a stream:

- `summarize` keeps the last `result` (`session.py:66-68`), so the final text is the right one, and the cost is right because it is cumulative. `usage` and `num_turns` are those of the last wake only (359 output tokens of 1,832).
- The launcher stops applying the step's time limit after the first `result` (`launcher.py:252`: `if not saw_result and ...`). A session with background children gets its first `result` within seconds, so only the idle limit would hold it afterwards.
- The CLI stops waiting for background children after 10 minutes by default (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`, env-vars page, read through a summary).

Probe 3 set `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`: the same prompt ran its children in the foreground, two of them at once, and the stream held one `result` line.

#### F8 The other executors: one refuses, one waits on a probe, one maps it `confirmed`

- `messages-api`: no `subagent` in its tool map (`capabilities.py:57-61`); a step that declares it exits 2 at preflight (EMA-B7, `specs/executor-messages-api.spec.md:27`; EXI, `specs/executor-interface.spec.md:69`).
- `agent-sdk`: same tool map as `claude`; a step that declares `subagent` is refused until probe P-AS-2 passes (EAS-B14, `specs/executor-agent-sdk.spec.md:67-71`); the stream mapping sets `subagent` from `parent_tool_use_id` (`specs/executor-agent-sdk.spec.md:75-77`).
- `antigravity`: maps `subagent` to `invoke_subagent` (`capabilities.py:78`), sets the flag from `subagent_info`, and denies `define_subagent` under every allow-list (`specs/executor-antigravity.spec.md:46`, `:69`).

So the capability is already executor-neutral in name. There is no capability flag that says whether an executor reports a child's usage, holds a child to the parent's rules, or can be made to run children in the foreground.

### What the engine offers instead today

#### F9 Fan-out exists at engine level for steps, and none exists for judges `confirmed`

- Concurrent map: one fresh session per item, each gated on its own, up to `concurrency` at once (default 3), read-only unless declared writers, writers in worktrees merged at the join, with one joined check (MAP-B9, MAP-B11, MAP-B12; `contracts.py:333`). temperspec uses it twice for reading: `read_component` and `read_gap`, three at a time (`__init__.py:205-212`, `:235-242`; PRL-B7).
- Sequential map (`phase`), sub-workflows, contests and councils. A council puts one question to several member sessions and a chair or a tally combines them; its output still goes "to the gate's one independent judge" (`specs/council-unit.spec.md:5`). A council is a kind of step, not a panel of judges.
- A gate has one judge session (plus its re-ask and re-read, `run/nodes.py:1993-2042`). There is no map of judges, no per-criterion judge and no join of verdicts.

#### F10 Example (one workflow): a long reading-then-writing step, what the records say `confirmed`

64 first-attempt discovery sessions on this machine (model tier medium, effort max):

| Measure | Median | Range |
|---|---|---|
| Wall time | 25.6 min | 14.1 to 38.9 |
| Cost | 6.1 USD | 3.1 to 11.8 |
| Turns (`num_turns`) | 178 | 100 to 272 |
| Read calls / search calls | 59 / 85 | 25 to 86 / 36 to 166 |
| Distinct files written or edited | 6 | 2 to 15 |
| Time before the first write | 16.7 min (66% of the session) | 9.0 to 27.7 |
| Context at the first write | 320k tokens | 199k to 473k |
| Peak context | 435k tokens | 271k to 632k |
| Cache-read tokens in the session | 23.4 M | 7.1 M to 60.8 M |
| Mean context of each model call after the first write | 375k tokens | 241k to 555k |
| Share of read and search calls made after the first write | 27% | 0 to 62% |

The `read_gap` map before it: 10 items a run (2 to 18), each 0.5 min and 0.2 USD, the whole map 3.4 min (0.3 to 9.4). Discovery is told to confirm every finding in its file (`prompts/discovery.md`, procedure step 2), and it still makes about 144 read and search calls of its own.

Two things follow from the numbers, not from a trial: two thirds of the session is reading that ends in a 320k-token context, and every later writing call re-reads that context (35 calls at 375k is about 13 M of the 23.4 M cache-read tokens).

#### F11 Example (one workflow): judges, what the records say `confirmed`

| Judge (first attempt) | Sessions | Wall time, median | Cost, median | Turns | Read calls |
|---|---|---|---|---|---|
| `code` (29 criteria `ts-code-*` in `outcome.json`) | 33 | 0.6 min (max 1.0) | 0.3 USD | 10 | 6 (max 11) |
| `plan` | 55 | 0.4 min | 0.1 USD | 6 | 4 |
| `discovery` | 46 | 0.5 min | 0.2 USD | 7 | 4 |
| `independent_review` step (the reader) | 49 | 1.4 min | 0.5 USD | 24 | 9 |

Judges are not a wall-time or cost problem: each takes under a minute and at most 0.4 USD, against 25.6 min and 6.1 USD for discovery. The code judge grades 29 criteria, among them alignment with every behaviour of every edited spec, from a median of 6 file reads in 36 seconds. The gain to look for in judges is depth of reading for each requirement, not speed.

### What one executor, the Claude Code CLI, supports

#### F12 Three probes on this machine `confirmed`

Scratch folder `/var/tmp/batchruns/subagent-probe/work` with `a.txt` and `b.txt`; `../outside/c.txt` beside it. Host `CLAUDE*` names removed from the environment as ECC-B14 does, `ENABLE_CLAUDEAI_MCP_SERVERS=false`. Prompt on stdin. Model alias `haiku`. Total spend of the three: 0.0125 USD.

| Probe | Argv after `claude` | What happened |
|---|---|---|
| p1, step shape | `-p --output-format stream-json --verbose --permission-mode default --permission-prompts none --model haiku --allowedTools "Agent,Read(./**)" --tools "Read,Grep,Glob,Agent" --disallowedTools "EnterWorktree,ExitWorktree" --disable-slash-commands --strict-mcp-config --max-budget-usd 0.40 --setting-sources project` | `system/init` lists `Task`; the model calls `Agent`. Two `general-purpose` children ran at once, in the background; each child's `Read` arrived with `parent_tool_use_id`. A third child's read of `outside/c.txt` was refused (`system/permission_denied` with `agent_id`, reason "Permission prompts are not available in this context"). Four `result` lines. Cost 0.0060 USD. |
| p2, judge shape with a custom agent | `-p --output-format stream-json --verbose --setting-sources "" --model haiku --tools "Read,Grep,Glob,Agent" --strict-mcp-config --disallowedTools "mcp__*" --permission-mode dontAsk --allowedTools "Read(./**),Agent" --agents '{"reader":{"description":…,"prompt":…,"tools":["Read"],"model":"haiku"}}' --forward-subagent-text --max-budget-usd 0.40` | Three `reader` children started in one message and ran in the foreground (the model set `run_in_background: false`). The read outside the folder was refused in the child ("denied because Claude Code is running in don't ask mode"). One `result` line. A custom agent's call used about 2,100 tokens against about 5,700 for `general-purpose`. Cost 0.0023 USD. |
| p3, p1 with `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` and `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` | as p1 | Children ran in the foreground, the first two at once. The outside read was refused. One `result` line. Cost 0.0042 USD. |

In all three: each child's end is a `system/task_notification` line with the parent's `tool_use_id` and `usage` (`total_tokens`, `tool_uses`, `duration_ms`), so per-child usage can be attributed; `total_cost_usd` and `modelUsage` are session totals; `usage` leaves children out.

#### F13 What the vendor's documentation says `supported`

Sentences marked (s) were read through a summary of a long page, not verbatim.

- Tool: `Agent`; `Task` is an alias since 2.1.63 (s) and still the name in `system/init` (SDK page, and probes). Allow all with `Agent`, one type with `Agent(<name>)`; deny with `Agent` or `Agent(<name>)` in deny rules or `--disallowedTools` (s). `--tools` decides which built-in tools exist.
- Headless: sub-agents run under `-p`; several at once ("at least 20" by default, `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`) (s); nesting up to three layers by default, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` turns nesting off (s). "By default, custom subagents Claude spawns from the main conversation already start in the background." `--bare` allows no background sub-agents.
- Inheritance: a child inherits the tools of the main conversation unless its definition narrows them with `tools` and `disallowedTools`; a child's actions "go through the same decision order as in the parent session, with the same block and allow rules" (s); an unset `permissionMode` inherits the parent's, and the parent's `bypassPermissions`, `acceptEdits` or auto mode overrides the child's. Path rules use gitignore syntax: `./path` from the working directory, `//path` absolute.
- Definitions: `--agents` takes JSON (or a file path with `--print`) with `description`, `prompt`, `tools`, `disallowedTools`, `model` (`sonnet`, `opus`, `haiku`, `fable`, a full id or `inherit`), `permissionMode`, `mcpServers`, `hooks`, `maxTurns`, `skills`, `effort`, `background`, `omitClaudeMd`, `isolation` and others. Also `.claude/agents/`, `~/.claude/agents/` and a plugin's `agents/`. Plugin agents ignore `hooks`, `mcpServers` and `permissionMode`.
- Context: a child gets its own system prompt and "basic environment details", not the parent's conversation; it loads the CLAUDE.md hierarchy unless `omitClaudeMd` is set (s).
- Output: messages from inside a child carry `parent_tool_use_id`; `--forward-subagent-text` forwards a foreground child's text and thinking. Stream events (partial messages) never carry it.
- Cost: `total_cost_usd` and `modelUsage` include children; `usage` does not; no per-agent breakdown is documented in the result. `total_cost_usd` is a client-side estimate.

### What the executor interface holds today

#### F14 The interface has the slots a delegation capability needs, and one rule that a polyfill must be excepted from `confirmed`

- A workflow names capabilities only; each executor's `tool_map` turns a name into its own tool names (CON-B11, `specs/contracts.spec.md:107`; `engine/contracts.py:655`). No module outside the executor package imports a concrete executor (EXI-AC1).
- Preflight refuses before spend, naming the step, the executor and the missing capability, when a tool capability is not in the executor's `tool_map` (EXI-B1, EXI-B26, `specs/executor-interface.spec.md:54-64`).
- An executor declares its abilities as flags in `Capabilities` (`engine/contracts.py:636-658`: `reports_actions`, `reports_cost`, `enforces_step_tools`, `restricts_judge_tools`, `step_allow_rules`, …). A flag that rests on an unconfirmed fact about a real binary is declared false until a probe result is recorded (EXI-B25). A new executor passes a conformance suite against a recorded stand-in with "every declared capability exercised" (EXI-B11, EXI-AC9); the guard already has such a case for a planted sub-agent call (GRD-AC5).
- There is no flag about delegation: nothing says whether an executor marks a child's calls, reports a child's usage, holds a child to the parent's rules, or gives one result.
- The engine already gives a session one engine command by ticket: `tempergraph self-check <ticket>` (CHK-B17, `specs/check-contract-and-command-runs.spec.md:184`; `engine/run/selfcheck.py`). The ticket is random, names thread, unit, item and attempt, lives for the session, is granted as one exact command "even when the step declares no `shell`", is limited to a number of calls per attempt, and leaves one record per call. It is the only mutating verb an engine session may call; every other one is refused with `engine_session_caller` (`specs/caller-provenance.spec.md:143`).
- The engine's own launch of a session is one site (EXI-B23), and the budget reservations for sessions in flight together exist for parallel branches, concurrent map items, contest slots and council members (BUD-B12 to BUD-B15, `specs/budgets-and-failures.spec.md:111-165`).

#### F15 What each executor could offer natively `supported`

| Executor | Native form | Standing against the guarantees | Can run one declared command |
|---|---|---|---|
| `claude` (registered) | A sub-agent tool; children in parallel; per-child definitions | Probed here (F12): child calls marked, the parent's read rule holds in a child, per-child usage on the stream, the cap counts children (documented). One result needs the foreground switch. Not yet probed: a child's writes, search and list reach, removing undeclared child kinds | Yes (`Bash(<prefix> *)`, ECC-B1) |
| A gateway route of `claude` (a launcher in front of the CLI, EXI-B30) | Whatever the wrapped CLI gives | Unknown per route; a route would need the conformance case run through its launcher | Yes |
| `agent-sdk` (designed) | The same runtime's sub-agent tool and agent definitions | Refused until P-AS-2 (EAS-B14); the mapping marks child calls (`specs/executor-agent-sdk.spec.md:75-77`) | Yes |
| `messages-api` (designed) | None. The engine owns the loop; a response's tool calls run "in order" through the tool host (`specs/executor-messages-api.spec.md:49`), so parallel tool use gives no concurrency | Nothing native to test; every guarantee would be the engine's own | Yes (`run_command`, declared prefixes, at most 600 s and 64 KB, `specs/tool-host.spec.md:72-78`); or an engine tool in the tool host |
| `antigravity` (designed) | `invoke_subagent`; `define_subagent` is denied under every allow-list (`specs/executor-antigravity.spec.md:46`) | `enforces_step_tools` and `restricts_judge_tools` are false until its probes (P-AG-1 to P-AG-3) are recorded; child usage reporting unknown; `reports_cost` false | Yes (`run_command`) |

Every executor can run one declared command. Only one has a native form with evidence behind it, and that evidence is partial.

## Conclusions

1. **Today, on the registered executor only:** a step can use native sub-agents (F1); a judge cannot, by GRD-B2 (F4). That is a fact about one adapter. The engine has no executor-neutral statement of what delegation is or what it guarantees (F14).
2. **The capability belongs at the executor interface, in workflow terms.** A unit declares that it delegates; the engine guarantees the same things whichever executor runs it; an executor's native sub-agents are one implementation, admitted only when a conformance case shows they meet the guarantees; where they do not, or where there are none, the engine supplies the capability itself (F14, F15).
3. **The engine can supply it for every executor** with parts it already has: a ticket command in the shape of the check preview for fan-out decided inside the session, and maps for fan-out known before the session (F9, F14).
4. **For a step that reads much and then writes, cost is a context problem before it is a speed problem**, so its delegation must keep the bulk of the reading out of the writing session's context. Example (one workflow): F10.
5. **For judges the open gain is depth for each requirement, not time**, and it can be had without any session of a judge starting a child. Example (one workflow): F11.

### The contract (proposed, design not binding)

**What a workflow declares.** On a unit, a delegation block with no executor's word in it:

- the kinds of child worker the unit may start, each with a task brief (a prompt template of the package), a tool set that is the unit's or narrower, a model tier and effort;
- bounds: children at once, children in total for an attempt, nesting (none in the first form), a time limit and a cost limit for each child and for all children of the attempt;
- what a child returns: one result of bounded size, handed to the parent.

The package never names a tool, a flag or an executor (CON-B11, EWB-B2, EWB-B6). The existing capability name `subagent` already is such a neutral name; the block is what it lacks.

**What the engine guarantees on every executor.**

- G1 Recorded and attributed: every tool call of a child is in the records with the child's identity and its parent's, in call order.
- G2 Accounted: every child's cost, tokens and turns are recorded for the child and counted in the unit's attempt, in the run's cost cap and in the reservations for sessions in flight.
- G3 Held: a child can do nothing its unit could not. The unit's tools, command prefixes and path rules, or the narrower declared set, hold in the child; for a judge-side child the reach rules of the guard hold (GRD-B10 to GRD-B13). A refused call in a child is recorded as the child's and reaches the tool-access gate with that mark.
- G4 Bounded: the declared bounds are enforced, and the parent's time limit covers the whole attempt, children included. A child of an undeclared kind is refused.
- G5 Scrubbed: a child's brief, calls and result pass the same scrubbing as the parent's before any record or review reads them.
- G6 Reviewable: the loop's session review can read a child's work as it reads a session's.
- G7 Visible: a child that fails, is refused, times out or is cut by a limit is reported to the parent as such, and the records say so; the attempt yields one result after its last child has ended.
- G8 Named: the records say which implementation ran (`native` or `engine`), for the attempt and for each child, so that cost and quality can be compared across executors.

**Two implementations of one contract.**

| | Native | Engine-provided (the polyfill) |
|---|---|---|
| Who starts a child | The executor's own runtime, inside the parent's session | The engine, through its one launch site, as a session of its own |
| What the executor must support | A sub-agent tool that passes the conformance cases below | (a) run one declared command and read its output; (b) nothing |
| Where a child is recorded | Inside the parent's stream; the engine splits it out by child for G1, G2, G6 | A first-class session: own journal, digest, cost row, reservation |
| When it may be used | Only when the executor declares the delegation flags true, each on a recorded probe (EXI-B25), and passes the conformance cases (EXI-B11) | Always |

**The polyfill, form (a): a ticket command for fan-out decided inside the session.** In the shape of the check preview (CHK-B17). For an attempt of a unit that declares delegation, the engine issues a ticket and adds one exact command to the unit's commands, granted even when the unit declares no shell. The session calls it with a list of tasks, each naming a declared child kind and the task's own words. The engine validates the kinds and bounds, reserves budget for each child as it does for a concurrent map item, starts the children through its own step launch in the parent's workspace with the child kind's tools (read-only in the first form; a writing child needs a worktree, as map writers do), and runs them up to the declared number at once.

- Results come back as files the engine writes under a folder of the attempt that the parent may read, one for each child, and the command prints one line for each child: its state (`done`, `failed`, `refused`, `timed out`, `cut by budget`), the result's path and its size. A large result never passes through a tool's output limit.
- Tool time limits differ by executor (600 s in the tool host, minutes in a CLI's shell tool), so the command has two verbs under one ticket: one that starts children and returns at once, one that waits up to a stated time and reports which have ended. A session that ends with children running has them stopped and recorded as such.
- Recorded: one record for each call on the ticket, and each child as a session keyed under its parent's key. The caller rule (`engine_session_caller`) gets this ticket verb as its second exception.
- On an executor where the engine owns the tool loop, the same thing is offered as an engine tool of the tool host instead of a command; the contract is the same.

**The polyfill, form (b): maps for fan-out known before the session starts.** One item for each requirement, gap, file or component is a concurrent map as it exists (MAP-B9), needing nothing of the executor. For a gate, the same idea is a judged fan-out: the engine starts one judge-shaped reader for each requirement, with a judge's views and reach, and joins their findings into the gate's one verdict. No session of a judge starts anything, so GRD-B2 stands unchanged, and "a judge delegates" is met by the engine.

**Conformance cases that decide whether a native form may be used** (stand-in streams in the suite, and a live probe recorded before a flag is declared true):

1. Two children run; each child's calls are attributed to it, in order (G1).
2. A child's call outside the parent's rules is refused, for a read, a write, a search and a command, and the refusal is reported as the child's (G3).
3. The session's cost includes the children's, and each child's share can be read (G2).
4. One result arrives after the last child ends, and a session limit reached while a child runs ends the whole tree (G4, G7).
5. A child that fails or is refused is visible in what the parent receives (G7).
6. A child of an undeclared kind cannot be started, and nesting beyond the bound is refused (G4).
7. The cost cap reached while a child runs stops it and is classified as the cap (G2).

A native form that passes some cases and not others is not used; the engine form runs instead. On the registered executor the probes of F12 are evidence for cases 1, 3 and 5, for case 2 on reads only, and for case 4 with the foreground switch.

**Negotiation.** The unit declares the need. At validation and preflight the engine picks, for each unit and its bound executor: native when the executor's flags and conformance allow it; else the engine form (a) when the executor can run the ticket command; else it refuses before spend, naming the unit, the executor and the capability (EXI-B1). An operator setting may force the engine form, which is also how the two are compared on one executor. Recommended: **refuse, never run without fan-out in silence.** A unit that was written to delegate and runs alone gives a result of another cost and quality under the same name, and the comparison across executors (G8) would be false. Since form (a) needs only one declared command, the refusal should be rare.

### Options

| | What it is | Speed and quality | Cost | Risks against the engine's rules |
|---|---|---|---|---|
| **A. In-session, native** | The executor's own sub-agents, admitted by the conformance cases | Lowest overhead for a child; fan-out shaped by what the session finds. Example (one workflow), for the step of F10, inferred: reading time 16.7 min to perhaps 6 to 8, and after-write cache reads down by more than half if the parent starts writing below about 100k tokens | A child repeats a short prompt (about 2k tokens with a declared kind on the probed executor) | Per-executor behaviour: several results, a time limit that stops applying, low token counts (F6, F7). A child's work is inside the parent's stream. Not on every executor. The model chooses the fan-out, so attempts differ more |
| **B. In-session, engine-provided (polyfill a)** | The ticket command; children are engine sessions | The same shape of work on every executor; every child reviewable and budgeted on its own | A full session start for each child (a reading session here costs 0.2 USD) | A second verb an engine session may call; time limits of the calling tool; children are read-only until worktrees are joined in |
| **C. Engine maps (polyfill b)** | Items known before the session; for a gate, a judged fan-out | Depth for each requirement by construction; deterministic fan-out | As B for each item; grouping keeps it bounded | Needs the list before the session; writing whose parts depend on each other is not split. Example (one workflow): the step of F10 merges criteria into one rule and checks each document against those it links |
| **D. One contract over all three** | The unit declares delegation; the engine picks A or B; C where the parts are known | Each case gets its fitting form; the workflow is written once | As chosen | The contract and its conformance cases must exist before A is trusted |

A judge session that starts children itself is not an option in any form: it breaks GRD-B2, and a brief written by the judge cannot be inspected before it runs. The judged fan-out of C gives judges the same gain.

**Recommendation: D.** State the contract at the executor interface; build the engine form first, because it is the one every executor has and the one whose records are already first-class; admit a native form per executor when its conformance cases pass, starting with the registered executor, where most of the evidence exists.

**Example (one workflow): smallest first in-session use.** Package-side (`e3-discovery-readers`). The engine's ticket command with read-only children (request 2), then `discovery` declares one reader kind and hands each gap's confirming reads to readers, keeping the findings (request 3). A before-and-after trial on the same tasks decides whether it stays, and a second trial with the native form on the same executor shows what the native form saves.

**Example (one workflow): smallest first step for a per-requirement cross-check before a gate.** Package-side (`q6-requirement-reading-before-code-gate`). A read-only concurrent map before the code gate, in the shape of the reading map that exists: one item for each requirement group (the behaviours of one spec the change concerns, the plan's rows, the task's criteria), each returning one findings value, with the code judge briefed on the findings as claims to verify. It needs no engine change and no executor ability. The judged fan-out is the general form to state once the map has shown what an item should hold.

## Draft requests

Design is not binding in any of them. None names an executor's tool, flag or product.

### R1 (engine) Delegation is a capability of the executor interface with stated guarantees and conformance cases

A unit may declare that it delegates bounded work to child workers; what the engine guarantees about children is the same on every executor; an executor's own way of running children is used only when it is shown to meet the guarantees.

1. A workflow declares, on a unit, the kinds of child it may start (brief, tools no wider than the unit's, model tier), the bounds (at once, in total, time and cost) and the size of a child's result, in capability names only.
2. Whichever implementation runs, every child's tool calls, cost, tokens and turns are recorded, attributed to the child and its parent, counted in the attempt and in the run's cost cap, scrubbed like the parent's, and readable by the session review.
3. A child is held to its unit's tools, commands and path rules or the narrower declared set; a refusal or failure of a child is recorded as the child's, reaches the tool-access gate, and is visible to the parent.
4. An executor's own delegation is used only when it passes the interface's conformance cases for delegation and each fact it rests on has a recorded probe; the records name which implementation ran for each attempt and child.
5. A unit that declares delegation on an executor that offers neither implementation is refused before spend, naming the unit, the executor and the capability.

Must not break: GRD-B2 (no judge session starts a child), CON-B11 and EWB-B2 (no executor's or workflow's name in the other's definitions), EXI-B1/B25 (refuse before spend; no unconfirmed flag), the isolation of a launch (ECC-B8, B14, B16, B18, B25), the cost cap and reservations (BUD-B12 to B15), the tool-access gate (RST-B28 to B30), the journal's scrubbing (EVT-B21, SEC-B8).

### R2 (engine) The engine provides delegation itself, so every executor has it

1. A session of a unit that declares delegation can ask the engine, by one granted call, to run a list of tasks as child workers of declared kinds, on any executor that can run one declared command or tool, with no shell declared.
2. The children run at the same time up to the declared bound, each as a recorded session of the engine with its own budget reservation, and the parent learns each child's state and where its result is, within the time limit of the calling tool.
3. A call that names an undeclared kind, passes a bound or would pass the cost cap is refused with the reason, and starts nothing.
4. A parent that ends, is stopped or times out leaves no child running, and each such child is recorded with how it ended.
5. Fan-out whose parts are known before a session starts, a gate's judgement by requirement included, runs as items the engine starts and joins, and a gate still gives one verdict.

Must not break: the caller rule (an engine session calls no mutating verb but the granted ones, `specs/caller-provenance.spec.md:143`), the one launch site (EXI-B23), CHK-B17 (the check preview and its limit), GRD-B1 to GRD-B13 for judge-shaped readers, MAP-B11, the workspace rules for writers (a writing child needs a tree of its own).

### R3 (package; Example (one workflow)) First uses: one step's exploration and a judgement for each requirement

Split on 2026-12-04: points 3 and 4 are request `q6-requirement-reading-before-code-gate`, points 1, 2 and 5 are `e3-discovery-readers`.

1. The discovery step hands the confirming reads of each gap to read-only child workers and writes from their findings; a behaviour still rests only on a claim confirmed in the file it names, with path and lines.
2. On the same tasks, discovery's wall time, cost and context at its first write are lower than before (medians on this machine: 25.6 min, 6.1 USD, 320k tokens) and its gate's first-attempt pass rate is not; the trial's figures are recorded for each implementation that ran.
3. Before the code gate decides, every behaviour of the specs the change concerns (edited or related), every plan row and every acceptance criterion of the task has been read against the code by a reader of its own, at the same time as the others and with nothing of the code step's reasoning; the records show what each found.
4. The code gate still gives one verdict, and a requirement a reader found unmet cannot pass unseen.
5. The package declares child kinds and items only; it names no executor and no tool, and the run completes on any executor the engine accepts for it.

Must not break: PRL-B6 (reading sessions only read), the discovery check and judge, the hand-off's reading list, the judge read share (SRV-B44), the bounds and guarantees of R1.

## Open questions

- Answered (D1, 2026-12-04): a unit may not declare delegation as optional; on an executor with neither implementation the run is refused before spend.
- For the owner: whether a judged fan-out may relax "a gate has one judge session" in the engine's general form, and whether readers on a cheaper tier are acceptable for the per-requirement reading.
- Whether the engine form's children may write in a first version (worktrees and a join for each attempt), or stay read-only until a use needs it.
- Whether a gateway route keeps the wrapped executor's native delegation; no route was probed.
- On the registered executor, not probed: a child's edits under the parent's edit mode; search and list reach in a child; removing the built-in child kinds so that only declared kinds exist; a plugin's agent files reaching a step session; the cost cap stopping a running child and its result subtype (`BUDGET_SUBTYPE` in `claude.py:57` is itself still marked to be confirmed by P-CC-3); the 10-minute wait limit for background children. The switch that keeps children in the foreground was read through a summary of the documentation and confirmed by probe 3.
- What the calling tool's own time limit is on each executor for the ticket command's wait, beyond the tool host's 600 s.
- The effect on discovery's time and cost is inferred from token volumes; no discovery session was run with children. Prices per token class were not used.
- How the session reviewer's view should show a native child's turns was not examined beyond the digest.
