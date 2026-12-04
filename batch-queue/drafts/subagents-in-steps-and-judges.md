# Can the sessions of steps and judges use sub-agents, and what would make that work well?

Research note in the form of `plugins/temperspec-tgraph/rules/research.rule.md`. Written 2026-12-04 for the owner's request: "We should also verify if our steps, judges can use sub agents - it's crucial for speed of work and quality especially for such node as discovery in temperspec and judges overall."

Paths are relative to the repository root unless they start with `/`. `engine/` stands for `plugins/tempergraph/engine/src/tempergraph/`, `specs/` for `plugins/tempergraph/docs/specs/`.

## Problem statement

Three unknowns:

1. Whether a step session or a judge session that the engine starts can fan work out to child agents inside the session today, and what stops it.
2. What the Claude Code CLI (2.1.332, the version on this machine) does with sub-agents in a headless `-p` session: tool name, rules the child inherits, parallelism, cost and usage reporting.
3. Which form fits the engine (in-session sub-agents, engine-level fan-out, or both) for the two cases the owner named: the temperspec discovery step and the judges.

## Sources consulted

| Source | Type | Where |
|---|---|---|
| Claude Code sub-agents, headless, CLI reference, permissions, permission modes, settings, env vars | docs | `https://code.claude.com/docs/en/{sub-agents,headless,cli-reference,permissions,permission-modes,settings,env-vars}` (fetched 2026-12-04; long pages were read partly through a summary, marked below) |
| Agent SDK sub-agents, cost tracking, streaming output | docs | `https://code.claude.com/docs/en/agent-sdk/{subagents,cost-tracking,streaming-output}` |
| Installed CLI help | docs | `claude --help`, version 2.1.332 |
| Three headless probes on this machine | code | `/var/tmp/batchruns/subagent-probe/out/p{1,2,3}.jsonl` (argv in F12) |
| The `claude` executor | code | `engine/executors/claude.py`, `capabilities.py`, `session.py`, `launcher.py`, `summary.py` |
| Guard, tool-access gate, digest | code | `engine/run/guard.py`, `engine/run/tool_access.py`, `engine/run/nodes.py`, `engine/improve/digest.py` |
| Engine specs | code | `specs/independence-guard.spec.md`, `executor-claude-code.spec.md`, `contracts.spec.md`, `executor-{agent-sdk,messages-api,antigravity}.spec.md`, `session-review.spec.md`, `workflow-package.spec.md`, `map-unit.spec.md`, `council-unit.spec.md`, `worktree-mode.spec.md` |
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

#### F10 Discovery: what the records say `confirmed`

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

#### F11 Judges: what the records say `confirmed`

| Judge (first attempt) | Sessions | Wall time, median | Cost, median | Turns | Read calls |
|---|---|---|---|---|---|
| `code` (29 criteria `ts-code-*` in `outcome.json`) | 33 | 0.6 min (max 1.0) | 0.3 USD | 10 | 6 (max 11) |
| `plan` | 55 | 0.4 min | 0.1 USD | 6 | 4 |
| `discovery` | 46 | 0.5 min | 0.2 USD | 7 | 4 |
| `independent_review` step (the reader) | 49 | 1.4 min | 0.5 USD | 24 | 9 |

Judges are not a wall-time or cost problem: each takes under a minute and at most 0.4 USD, against 25.6 min and 6.1 USD for discovery. The code judge grades 29 criteria, among them alignment with every behaviour of every edited spec, from a median of 6 file reads in 36 seconds. The gain to look for in judges is depth of reading for each requirement, not speed.

### What the CLI supports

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

## Conclusions

1. **Steps: yes, today, on `claude`.** A unit that lists `subagent` gets the `Agent` tool; children are held to the same path rules and their calls are journalled with `subagent: true` (F1, F5, F12). Nothing in the engine blocks it. No workflow uses it, and four things around it are unfinished: background children break the one-result reading and switch off the step's time limit (F7); tokens and turns leave children out (F6); agent definitions cannot be declared or passed, and `subagent_model` reaches nothing (F3); a refusal inside a child is not marked as a child's (F5).
2. **Judges: no, by rule.** GRD-B2 and `guard.py:77` discard a judgement whose log shows a sub-agent call, and the launch never offers the tool (F4). Changing that means changing an accepted behaviour of the independence guard, not adding a flag. The reach rules of #300 would hold in a child (F12, p2), so reach is not the obstacle; the obstacles are GRD-B2 itself, the single-verdict contract, and that a child is one more place where the judge's reading cannot be seen whole by the loop.
3. **The CLI does what is needed** (F12, F13): parallel children under `-p`, the parent's allow and deny rules in the child, a model and tool list per agent through `--agents`, a foreground mode by one environment name, child calls and per-child usage on the stream, and the cost cap over the whole tree.
4. **Discovery's cost is a context problem before it is a speed problem** (F10). The reading sessions that already exist do not shrink it, because the writing session re-reads to confirm. Whatever is chosen must keep the bulk of the reading out of the writing session's context.
5. **For judges the open gain is depth for each requirement, not time** (F11).

### Options

| | What changes | Speed and quality | Cost | Risks against the engine's rules |
|---|---|---|---|---|
| **A. In-session sub-agents for steps** | Finish the existing capability: children in the foreground; child usage, turns and refusals in the records; declared agent definitions (prompt, tools no wider than the unit's, model tier) passed by the executor; a bound on children and depth. Executor capability flags say which of these an executor can do. | Discovery's reading runs 3 or more at once and stays out of the writer's context. Inferred: reading wall time 16.7 min to perhaps 6 to 8; after-write cache reads fall by more than half if the parent starts writing below about 100k tokens. Unverified until a trial. | Children repeat a system prompt each (about 2k tokens with a custom agent). A model may over-delegate; `subagent_heavy` already records it. | Records: a child's reasoning is in `raw.jsonl` only; the session review reads one session with child turns marked. Determinism: the model decides the fan-out, so two attempts differ more. Cost cap holds (F6). Tool-access pauses work but cannot say a child did it. "One session, one attempt" holds: children are inside the session. Not available on `messages-api`; refused on `agent-sdk` until P-AS-2. |
| **B. In-session sub-agents for judges** | Change GRD-B2 to admit calls of declared read-only children; pass `Agent` and reader definitions to the judge; keep one verdict block. | One reader per requirement gives depth. No time gain worth having (judges take under a minute). | Small. | Breaks an accepted guard behaviour. A child's brief is written by the judge, which the engine cannot inspect before it runs; the guard could only check after the fact. The judge's read share (SRV-B44, `judge_unread_pass`) would have to count children's reads. Cross-executor judging needs the capability on every judge executor. Not recommended. |
| **C. Engine-level fan-out, extended** | Discovery split so that the parts known before the session are map items; for judges a per-requirement fan-out: one read-only session for each requirement (behaviour, plan row, task criterion), each returning a finding the engine records, and a join that turns them into the gate's one verdict. | Every child is a first-class session: budgeted, journalled, reviewable, executor-neutral. Depth for each requirement by construction. | A fresh session per item pays a prompt each time (read_gap: 0.2 USD an item). 30 behaviours at that rate is about 6 USD unless items are grouped or cheap-tier. | None against GRD (each reader is a judge-shaped session with the same reach rules). Needs a new engine capability (a gate that fans out, or a judged map over requirements) stated without naming a workflow (EWB). Splitting discovery's writing is risky: its documents are not independent (procedure steps 5 and 8 make it merge criteria into one rule and check each spec against the specs it links). |
| **D. Both** | Engine maps where the parts are known before the session starts (per requirement, per gap, per component); in-session children where the shape is found inside the session (discovery's own confirming and follow-up reading). | Best fit to both cases. | As A plus C. | As A plus C; B is not needed. |

**Conceptual fit.** C is the engine's own form: executor-neutral, every session recorded. A fits as a declared capability that an executor may or may not offer, which is what `subagent` already is; its executor-specific parts are the foreground switch, the agent-definition format, how child usage is reported and whether the child is held to the parent's rules, and each needs a capability flag or a preflight refusal (as EMA-B7 and EAS-B14 already do). B does not fit. **D is the recommendation: A for steps, C for judges, B rejected.**

**Smallest first step for discovery.** An engine request that makes A safe to use (foreground children, child usage and turns in the session's figures, the time limit kept, a bound on children and depth), then a temperspec change that gives `discovery` the capability with one declared read-only reader and tells it to hand each gap's confirming reads to a reader and keep only the findings. A before-and-after trial on the same tasks decides whether it stays. Before the engine change lands, the same can be tried by hand on one run with `subagent` added to the unit's tools, to measure only (F7 makes it unsafe to leave on).

**Smallest first step for the code judge's per-requirement cross-check.** Do not touch the judge session. Add a read-only concurrent map before the code gate, in the shape of `read_gap`: one item for each requirement group (the behaviours of one spec the change concerns, the plan's rows, the task's criteria), each item reading the code against its requirements and returning one findings value; the code judge is briefed with the findings as claims to verify, as discovery is with gap findings. This needs no engine change. The engine-level judged fan-out (C) is the later, general form once the map shows what a requirement item should hold.

## Draft requests

Design is not binding in any of them.

### R1 (engine) A step's declared sub-agents run inside its session without loosening its records, limits or rules

A unit that declares the sub-agent capability gets children that the engine bounds, records and accounts for like the rest of the session, on every executor that offers the capability, and is refused before spend on one that does not.

1. A session whose children have all ended yields one result, and the step's time limit holds until that result.
2. The session's recorded cost, tokens per model and turns include its children's, and each child's share can be read from the records.
3. A child can do nothing its unit could not: its tool calls are held to the unit's declared tools, commands and path rules, and a refusal inside a child is recorded as a child's and classed by the tool-access gate.
4. A workflow can declare the kinds of child a unit may start (its brief, tools no wider than the unit's, model tier), a child of an undeclared kind is refused, and the number of children at once and their nesting are bounded by a setting.
5. An executor that cannot give 1 to 4 refuses the unit at preflight.

Must not break: GRD-B2 (a judge still gets no sub-agent), ECC-B8/B14/B16/B18/B25 (tool, setting and plugin isolation of the launch), the cost cap and reservations (BUD), the tool-access gate (RST-B28 to B30), the activity journal's scrubbing (EVT-B21, SEC-B8).

### R2 (temperspec) Discovery hands its reading to read-only children and keeps the findings

1. The discovery session writes its documents from findings that read-only children return, and its own context at the first write is smaller than today's (median 320k tokens on this machine).
2. A behaviour still rests only on a claim confirmed in the file it names, with the path and lines.
3. On the same tasks, discovery's wall time and cost are lower than before and its gate's first-attempt pass rate is not; the trial's figures are recorded.
4. A run on an executor without the capability still completes, reading in the session as today.

Must not break: PRL-B6 (reading sessions only read), the discovery check and judge, the hand-off's reading list, R1's bounds.

### R3 (temperspec first, engine later) Each requirement of a change is read against the code on its own before the code gate decides

1. For every behaviour of the specs the change concerns (edited or related), every plan row and every acceptance criterion of the task, the records show that a reader opened the code that implements it and what it found.
2. The readers run at the same time, read only, and see nothing of the code step's reasoning.
3. The code gate still gives one verdict, and a requirement a reader found unmet cannot pass unseen.
4. The added cost of a run is bounded and recorded, and requirements are grouped when their number would pass the bound.
5. The engine's general form (a gate that fans a judgement out by requirement and joins the results) is stated without naming a workflow.

Must not break: GRD-B1 to GRD-B13 (each reader has a judge's views and reach, no sub-agent), JDG's single verdict and re-read, the judge read share (SRV-B44), the cost cap, MAP-B11 (no line back from an item).

## Open questions

- Whether `acceptEdits` in the parent lets a child edit inside the worktree as the parent can (the documentation says the parent's mode overrides the child's; not probed, no write tool was offered).
- Whether a child is held by `Grep` and `Glob` to the workspace as the parent is (only `Read` was probed).
- Whether a plugin's `agents/` folder reaches a step session through `--plugin-dir` under `--setting-sources project`, and whether built-in agent types (`general-purpose`, `Explore`, `Plan`, `web-fetch`) can be removed so that only declared kinds exist; `Agent(<name>)` deny rules are documented, not probed.
- `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS` and `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` were read through a summary of the env-vars page; the first was confirmed by probe 3, the second was not probed.
- Whether `--max-budget-usd` stops a running child at the cap (documented, not probed) and what the result subtype is then (`BUDGET_SUBTYPE` in `claude.py:57` is itself still marked to be confirmed by P-CC-3).
- The effect on discovery's time and cost is inferred from token volumes; no discovery session was run with children. Prices per token class were not used.
- How the session reviewer's view should show a child's turns, and whether replay of a session with children is the same record shape, was not examined beyond the digest.
- For the owner: whether a judged fan-out (R3, engine form) may relax "a gate has one judge session", and whether readers on a cheaper tier are acceptable for the per-requirement cross-check.
