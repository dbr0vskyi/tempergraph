# Prompt audit

## Purpose

The part of the [workflow audit](workflow-audit.spec.md) that reads every piece of model-facing text a workflow sends and asks four questions of it: does everything it names exist, is anything it names out of date, does it agree with what the step declares and produces, and does it fit. [research `why-runs-fail-stall-repeat-or-overspend`](../research/why-runs-fail-stall-repeat-or-overspend.rsrch.md) found each costing runs: references to a skill, an agent, a prompt file and two tool names that did not exist (F7.2), newer tracker and wiki tool names the judge catalog did not know (F4.6), a step told to change directory before a command the CLI refuses (F4.2), a tracker tool the prompt relied on but the step was not granted (F4.4), and a whole plan written in one response that stalled (F3.3). Prompt lint ([LIF-B12](lifecycle-and-evals.spec.md)) keeps the text-style rules that need only the package; this spec adds names resolved against the executor, the view catalog and the installed plugins on this host, staleness against the last stamp, consistency with the step's declarations, and from history the rendered size and how a prompt change moved its gate ([ADR `audit-joins-existing-checks-and-files-nothing`](../adr/audit-joins-existing-checks-and-files-nothing.adr.md)). Every rule resolves a name or measures how the text is built (its size, what a session must read with it, prohibitions against reasons, sentences repeated across files), never what the text means; the measures are advisory, and staleness is only ever measured against a recorded baseline, never guessed from a name's shape. Workflow authors and the audit depend on it.

## Depends on

- `executor-antigravity-tools.spec.md`: the pairs of names (AGT-B2) and the never-granted tools (AGT-B4) an executor declares
- `improvement-proposals.spec.md`: improvement proposals and trials
- `prompt-rendering.spec.md`: prompt rendering and output contract
- `self-improvement.spec.md`: self-improvement loop
- `tool-surface-audit.spec.md`: tool surface audit
- `workflow-lessons.spec.md`: workflow lessons
- `workflow-package.spec.md`: engine manifest (PKG-B13)

## Does not own

- Which pairs of names and which never-granted tools an executor declares: `executor-antigravity-tools.spec.md`

## Behaviours

### PRA-B5 Model-facing text

WHEN the audit reads a workflow THE audit SHALL read once each of the step templates (inline or file), the judge stances, briefs, criteria text and `check_method`s (criteria text also for the step), the engine's tools block as rendered ([PRM](prompt-rendering.spec.md)), the lessons entries ([LSN](workflow-lessons.spec.md)) and the skills, agents and instruction files a step names from the workflow's authoring surface for that executor ([ADR `portable-authoring-surface`](../adr/portable-authoring-surface.adr.md)), reporting a file shared by several steps once with every step that uses it, and skipping the skill and agent rules with that reason when a step's executor has no authoring surface.

- GIVEN one brief shared by two judges WHEN audited THEN its findings are reported once naming both

### PRA-B6 Names found

WHEN the audit reads a text THE audit SHALL use prompt lint's name reader, shared with [TSA](tool-surface-audit.spec.md), and resolve tool names (`Bash`, `run_command`, `mcp__tracker__get_issue`) against the names the step's executor declares (PRA-B15, PRA-B16) and the view catalog, commands against declared prefixes and resolver output, skills and agents against the workflow's authoring surface then every installed plugin on the host, files and paths against the package then the target repository, artifact keys against the step's `produces` and the judge's `references`, and leave input and engine keys to validation's template grammar.

- GIVEN `{ticket}` in a template WHEN read THEN the audit leaves it to validation

### PRA-B7 Reference rules

WHEN references are resolved THE audit SHALL render `prompt-lint` findings from prompt lint, render `ref-missing` (error/high, `ref_missing`) from prompt lint's `lint-ref-missing` for package paths under `prompts/`, `judges/`, `skills/`, `agents/`, `lessons/` or a top folder of the package's `step_files` ([PKG-B13](workflow-package.spec.md)), fire `step-file-missing` (warning/high, `ref_missing`) for a `step_files` pattern that matches no file of the package, with reason `unreadable` rather than `absent` for a file that cannot be read (F7.2), and fire `ref-resolves-elsewhere` (host, warning/high, `skill_clash`) when a named skill or agent is missing from the workflow's authoring surface but found in another installed plugin (reading `skills/*/SKILL.md` of the newest non-orphaned version of each plugin in Claude Code's plugin cache), or in more than one, a name given as `plugin:skill` that matches being resolved (F4.8).

- GIVEN a named file that cannot be read WHEN audited THEN `ref-missing` gives reason `unreadable`

### PRA-B2 A skill from another plugin

WHEN the host layer runs on a template naming skill `plan-review`, which the workflow does not ship and two installed plugins do THE audit SHALL fire `ref-resolves-elsewhere` naming both plugins.

- GIVEN two plugins shipping `plan-review` WHEN audited THEN the finding names both

### PRA-B8 Tool name rules

WHEN tool names are resolved THE audit SHALL show prompt lint's `lint-tool-name-foreign` finding as the rule `prompt-lint:lint-tool-name-foreign` (the owner of `tool-name-unknown`, host, error/high, `unknown_tool_name`) for a name that another executor's tool map holds and that is in neither of the step's executor's sets of names (PRA-B15) nor the view catalog, naming the name and the executors whose tool maps hold it, skipping it for MCP names until the view catalog exists, and fire `tool-name-stale` (host, warning/high, `unknown_tool_name`) for a name the catalog or the executor's compatibility table (an optional `renamed` map per executor) marks renamed or retired, or that was in the `tool_set` of the last `stamp.json` and is gone now, giving the new name (F4.6), skipped when neither baseline exists; a hard-coded executor tool name in a portable workflow shows up when audited with `--executor`.

- GIVEN no stamp and no rename map WHEN audited THEN `tool-name-stale` is skipped with its reason
- GIVEN a template naming `Grep` on an `antigravity` step WHEN audited THEN `prompt-lint:lint-tool-name-foreign` names `Grep` and the executors whose tool maps hold it
- GIVEN a template naming `notes`, which no executor's tool map holds, WHEN audited THEN `prompt-lint:lint-tool-name-foreign` is not shown for it

### PRA-B15 A name of either set of names is known

WHEN a step's template names in backticks a tool name that is in one of its executor's sets of names, the names of its tool map and the step names of its pairs ([AGT-B2](executor-antigravity-tools.spec.md)), THE audit SHALL show no `prompt-lint:lint-tool-name-foreign` finding for it.

- GIVEN an `antigravity` step whose template names `view_file`, a list name, and `read_file`, the step name of its pair WHEN audited THEN `prompt-lint:lint-tool-name-foreign` is shown for neither
- GIVEN the pair of `read_file` removed from the executor's declaration WHEN the same template is audited THEN `prompt-lint:lint-tool-name-foreign` names `read_file`
- GIVEN a `claude` step whose template names `read_file` WHEN audited THEN `prompt-lint:lint-tool-name-foreign` names `read_file` and `messages-api`

### PRA-B16 A tool the executor never grants is reported with its reason

WHEN a step's template names in backticks a tool that its executor declares as never granted ([AGT-B4](executor-antigravity-tools.spec.md)), by the declared name or, for a declared name that ends in `*`, by any name that begins with the text before the `*`, THE audit SHALL show a `prompt-lint:lint-tool-name-foreign` finding for it as PRA-B8 does, naming the name and the reason the executor declares for it.

- GIVEN an `antigravity` step whose template names `run_workflow` WHEN audited THEN `prompt-lint:lint-tool-name-foreign` names `run_workflow` and says that it runs arbitrary Python
- GIVEN the same step naming `browser_open`, which begins as the declared `browser_*` WHEN audited THEN `prompt-lint:lint-tool-name-foreign` names `browser_open` and gives the reason declared for `browser_*`
- GIVEN a `claude` step whose template names `run_workflow` WHEN audited THEN `prompt-lint:lint-tool-name-foreign` is not shown for it

### PRA-B1 A renamed tool

WHEN the host layer runs for a step on `claude` whose template says "use `mcp__wiki__get_page`" and a view catalog that lists it as renamed to `mcp__wiki__getConfluencePage` THE audit SHALL fire `tool-name-stale` with both names, TSA's `mcp-tool-not-in-catalog` firing only if the declaration also uses the old name.

- GIVEN that rename WHEN audited THEN `tool-name-stale` names both

### PRA-B9 Consistency rules

WHEN the definition layer runs THE audit SHALL fire `prompt-tool-conflict` (warning/high, `prompt_conflict`) when the text forbids a declared shell, edit, write, web fetch or web search tool, citing the sentence's file and line, the half "tells the step to use a tool it does not declare" being TSA's `needed-not-granted`; `skill-frontmatter-nonstandard` (info/high, `skill_nonportable`) when a workflow skill declared by a step on an executor other than `claude` or `agent-sdk`, or named in `surfaces`, uses frontmatter beyond `name`, `description`, `license`, `compatibility`, `metadata` and `allowed-tools` ([PKG](workflow-package.spec.md)); `artifact-not-asked` (warning/medium, `prompt_conflict`) when a key in `produces` is never named in the template (a default template not read); and `criterion-not-in-reach` (warning/medium, `prompt_conflict`) when a criterion backticks an artifact key another unit produces that the judge neither references nor has as subject.

- GIVEN a `produces` key never named in the template WHEN audited THEN `artifact-not-asked` fires

### PRA-B3 Text against declaration

WHEN the definition layer runs on a step that declares `shell` with prefix `pytest` and a template that says "never run commands" THE audit SHALL fire `prompt-tool-conflict` once, citing the sentence's file and line.

- GIVEN "run `npm test`" with `shell` and `pytest` declared WHEN audited THEN TSA's `needed-not-granted` reports it, not this spec
- GIVEN "use `Grep` to search" with `search` on `claude` WHEN audited THEN nothing fires
- GIVEN "use `Grep` to search" with `search` on `antigravity` WHEN audited THEN `prompt-lint:lint-tool-name-foreign` fires

### PRA-B10 Size rules

WHEN sizes are measured THE audit SHALL fire `one-shot-long-output` (warning/low, `long_response`) when a template asks for a whole long document in one answer (one `file` artifact and words such as "write the whole" or "complete plan") with no instruction to write it in parts (F3.3); render `prompt-oversized` (warning/high, `prompt_size`) from prompt lint's `lint-oversized` (a rendered template over 32,000 characters, a skill or agent file over 40,000, a table cell over 2,000), measuring the template without inputs and saying so when there are no start examples; fire `rendered-near-cut` (history, warning/high, `missing_input`) when a recorded rendered prompt or request was cut by the renderer's limit (F1.5); and render `prompt-change-moved-gate` from the post-release watch of [SIL](self-improvement.spec.md) and [PRP](improvement-proposals.spec.md) with the digest dates.

- GIVEN "write the whole plan" with one `file` artifact WHEN audited THEN `one-shot-long-output` fires

### PRA-B4 No double count

WHEN a prompt names an undeclared tool THE audit SHALL report the finding once under its owner, whichever of prompt lint, validation and TSA owns it, missing tools being reported only by TSA's `needed-not-granted` and `artifact-needs-write`.

- GIVEN a fixture built to raise each owner's finding once WHEN audited THEN no finding appears twice

### PRA-B11 The prompts matrix

WHEN `audit prompts <workflow>` runs THE audit SHALL print JSON rows instead of findings, one per model-facing file, every file the package declares in `step_files` ([PKG-B13](workflow-package.spec.md)) included, with `file` (package path or `inline:<unit>`), `role`, `used_by` (units and roles), `size` and `structure` (PRA-B12), `names` (found, unresolved, stale), `findings` (count by severity, prompt lint included) and `changed` (the version of the last digest change with the gate's first-pass yield before and after, `not recorded` without history).

- GIVEN a new workflow WHEN `audit prompts` runs THEN `changed` reads `not recorded`

### PRA-B12 How a text is built

WHEN `audit prompts` measures a model-facing file THE audit SHALL report its characters; for a step template, the characters of the prompt the engine renders for a first attempt with the first start example as the request, and the must-read size: that rendered prompt plus every model-facing file of the package the template names; prohibitions and reasons, each counted over a fixed word list, and prohibitions per reason; the share of its text in paragraphs that open with a condition; and the number of its sentences that PRA-B13 finds repeated.

- GIVEN a template that names one of the package's rule files WHEN measured THEN its must-read size is its rendered size plus that file's characters, and the rule file's row is used by that step
- GIVEN a sentence of 40 characters or more in three files WHEN measured THEN each of the three rows counts one repeated sentence

### PRA-B13 Structure rules

WHEN the definition layer reads the model-facing files THE audit SHALL fire `prompt-constraint-heavy` (warning/medium, `prompt_structure`) on a file whose prohibitions per reason are at or above `prompt_prohibitions_per_reason` (default 20) and `prompt-repeated-text` (info/medium, `prompt_structure`; shared boilerplate is often deliberate, so it does not block a stamp) on a sentence found in `prompt_repeat_files` (default 3) or more files, both thresholds marked `default_no_data`, and no rule of them refuses a start.

- GIVEN a template with 22 prohibitions and no reason WHEN audited THEN `prompt-constraint-heavy` fires on its step
- GIVEN a sentence in two files WHEN audited THEN `prompt-repeated-text` does not fire

### PRA-B14 Dated prompt patterns

WHEN the definition layer reads the model-facing files THE audit SHALL fire, each `info`/`medium` with cause `prompt_structure`, one finding per file and rule that names the first line, the count and `rule_version` in its evidence: `prompt-pressure-words` on a sentence that holds `MUST`, `NEVER`, `CRITICAL` or `IMPORTANT` in capitals and no reason word of PRA-B12 in it (a label ending in `:` takes the reason from the sentence after it); `prompt-verification-ritual` on an instruction to double-check, re-verify or review one's own work or answer that names no check (a code span, a command, a test, a diff, a schema); `prompt-scripted-reasoning` on "think step by step", "let's think", or a scratchpad, thinking or reasoning tag; `prompt-standing-delegation` on an instruction to always delegate or always use subagents; and `prompt-unenforced-output-cap` on a hard numeric cap on words, characters, tokens, lines, sentences or bullets in a file whose units have no gate `check`. The patterns are a set under a version that is data: the parameter `prompt_pattern_version` (default 1, `default_no_data`) names it, a package pins another with `audit.prompt_pattern_version` in `tempergraph.json` (0 reads no pattern, a number above the newest reads the newest), and the source names no workflow and no model. Text in fenced code, a skill's front matter and a quoted title is not read. As `info`, the findings stay out of the quiet default view of [AUD-B12](workflow-audit.spec.md) and show under `--all`; `audit.ignore` with a reason accepts one ([AUD-B14](workflow-audit.spec.md)); none refuses a start.

- GIVEN a template with "You MUST keep it short." and "Double-check your work before you finish." WHEN audited THEN `prompt-pressure-words` and `prompt-verification-ritual` each fire once
- GIVEN a template that gives its reason in the sentence and names `grep -c TODO notes.md` as its check WHEN audited THEN no pattern rule fires
- GIVEN a package that pins `audit.prompt_pattern_version` to 0 WHEN audited THEN no pattern rule fires

## Acceptance criteria

- PRA-AC1 (PRA-B7, PRA-B8, PRA-B9, PRA-B10): Every prompt-audit rule has a fixture that raises it and a clean fixture that does not
- PRA-AC2 (PRA-B3): PRA-B3's scenarios hold as a table test across the four executors' tool maps
- PRA-AC3 (PRA-B6): The name reader is shared with prompt lint and TSA, one function, by a source test
- PRA-AC4 (PRA-B4): No finding is reported twice across prompt lint, validation, TSA and this spec on a fixture built to raise each once
- PRA-AC5 (PRA-B1, PRA-B2, PRA-B5, PRA-B11): Fixtures cover a renamed tool, a skill in two plugins, a shared file reported once and the prompts matrix
- PRA-AC6 (PRA-B7): A fixture package whose `step_files` holds a pattern that matches no file gets one `step-file-missing`, and a prompt that names a missing path under a declared folder gets `lint-ref-missing` while an existing one gets none

- PRA-AC7 (PRA-B11, PRA-B12): `audit prompts` on a fixture package gives a template's rendered size above its characters, a must-read size that adds the rule file it names, the measures of `structure`, and a row for the declared step file used by that step
- PRA-AC8 (PRA-B13): A fixture template with 22 prohibitions and no reason raises `prompt-constraint-heavy` and the clean fixture raises neither rule; a sentence in three files raises `prompt-repeated-text` and the same sentence in two does not; both thresholds are parameters marked `default_no_data`
- PRA-AC9 (PRA-B14): A fixture template with a booster and a verification ritual yields two findings and one that gives its reason and names a check yields none; each of the five rules has a fixture that fires and one that does not; the cap rule is quiet where the gate has a check; a pinned version 0 reads nothing; the findings are `info`, so the default view omits them, and an `audit.ignore` entry with a reason silences one
- PRA-AC10 (PRA-B8, PRA-B15): A table test over the four executors, with a template that names `view_file`, `read_file` and `Grep`, finds one `prompt-lint:lint-tool-name-foreign` finding on `antigravity` (naming `Grep` with `claude` and `agent-sdk`), two on `claude` and on `agent-sdk` (`view_file` with `antigravity`, `read_file` with `messages-api`) and two on `messages-api` (`view_file` with `antigravity`, `Grep` with `claude` and `agent-sdk`)
- PRA-AC11 (PRA-B15, PRA-B16): A test that changes only the executor's declaration changes what a template naming the changed name gets: with the pair of `read_file` removed it gets a `prompt-lint:lint-tool-name-foreign` finding naming `read_file` and with the pair back it gets none, and with `run_workflow` taken off the never-granted tools it gets none and with it back it gets one that gives its reason
- PRA-AC12 (PRA-B16): On an `antigravity` step a template naming `run_workflow` gets a `prompt-lint:lint-tool-name-foreign` finding that names it and gives its declared reason, one naming `browser_open` gets one that names it and gives the reason declared for `browser_*`, and on a `claude` step neither gets one
- PRA-AC13 (PRA-B8): A template naming `notes`, which no executor's tool map holds, gets no `prompt-lint:lint-tool-name-foreign` finding on any of the four executors

## Open questions

- Not built yet: `step-file-twice`, a step file that the executor attaches by path and that the step's prompt or check also requires. It waits for the record of the context at a session's start, since an attached file is in no record today. Owner: engine owner.

- Should the catalog's rename table be filled from executor release notes by hand, or from a probe that lists tool names per version? Owner: executor implementer.
