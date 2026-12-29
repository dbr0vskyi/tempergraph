# Antigravity tool names

## Purpose

The names the `agy` CLI gives its tools, the pairs the `antigravity` executor knows between them, and the tools it never grants a session. `agy` names a tool in two sets: the list names of the tool list its `init` line reports (`view_file`, `write_to_file` and others) and the step names that its tool steps and its hook calls carry (`read_file`, `write_file`, `edit_file`, `run_command`). Its permission rules for files take the step names as their actions, and its permission rule for the shell is spelled `command(*)`. The sets agree on some tools and differ on others. What a tool does is taken from the probes and pages of [research `antigravity-cli-headless`](../research/antigravity-cli-headless.rsrch.md), and a reason that rests on a tool's name alone is marked so there. A tool that neither the tool map nor the list of never-granted tools names is outside every allow-list, so the gatekeeper denies it ([AGK-B2](executor-antigravity-gatekeeper.spec.md)).

## Depends on

- `executor-antigravity.spec.md`: the tool map (EAG-B9) that uses the list names
- Outside: the `agy` command-line tool, whose tool list, tool steps and hook calls carry the names given

## Does not own

- Which declared capability maps to which tools, and how a name read from the stream is given: `executor-antigravity.spec.md`
- The spellings of deny rules: `executor-antigravity-command.spec.md`

## Behaviours

### AGT-B1 The tool map uses the list names

WHEN the `antigravity` executor declares its tool map ([EAG-B9](executor-antigravity.spec.md)) THE executor SHALL give every entry as list names and say so in the declaration, except the entry for MCP tools, which it gives as the spelling of a permission rule and says is of neither set.

- GIVEN the declared tool map WHEN the entry for `read` is read THEN it names `view_file` and says its names are list names
- GIVEN the declared tool map WHEN the entry for MCP tools is read THEN it says that it is a permission-rule spelling of neither set

### AGT-B2 A tool seen in both sets is a pair

WHEN the executor declares its pairs THE executor SHALL declare as a pair the list name and the step name of each of the two tools that issue #86 (drift point 1) gives under both sets, `view_file` with `read_file` and `write_to_file` with `write_file`, and of `run_command`, a pair only because its step and hook name is spelled as its list name: the tool list was not seen to hold it. It SHALL declare no pair for a tool seen under one name only, nor for `edit_file` and `replace_file_content`, which #86 lists in the two sets without saying they are one action.

- GIVEN the list name `write_to_file` WHEN its pair is read THEN the step name is `write_file`
- GIVEN the list name `grep_search`, which no tool step or hook was seen to carry WHEN its pair is read THEN there is none

### AGT-B3 A name is mapped one way

WHEN the executor declares its pairs and its tool map THE executor SHALL pair each name of either set with at most one name of the other set and list no name under two capabilities.

- GIVEN the declared pairs WHEN every name of either set is counted THEN none is paired with two names of the other set
- GIVEN the declared tool map WHEN its entries are read THEN no name stands under two capabilities

### AGT-B4 Tools never granted

WHEN the `antigravity` executor declares its capabilities THE executor SHALL declare the tools it never grants a session, whatever capabilities a step declares, as the tools of AGT-B5 to AGT-B9 each with a reason of one line, and name none of them in an entry of its tool map.

- GIVEN the declaration WHEN the never-granted tools are read THEN each has a reason without a line break and none is named by an entry of the tool map
- GIVEN a step that declares every capability WHEN its tools are mapped THEN no never-granted tool is among them

### AGT-B5 Tools that run code

WHEN the executor declares the tools it never grants THE executor SHALL include these, which run code outside the `shell` capability: `run_workflow` (runs arbitrary Python), `notebook_execution` (runs notebook cells), `execute_browser_javascript` (runs script in a browser) and `send_command_input` (sends input to a command already running).

- GIVEN the declaration WHEN `run_workflow` is looked up THEN it is declared never granted with the reason that it runs arbitrary Python

### AGT-B6 Tools that write

WHEN the executor declares the tools it never grants THE executor SHALL include these, which write outside the `edit` and `write` capabilities: `sed_file` (edits files by script), `notebook_edit` (edits notebooks) and `generate_image` (creates or edits image files).

- GIVEN a step that declares `edit` and `write` WHEN its tools are mapped THEN `sed_file` is not among them

### AGT-B7 Tools that reach the network

WHEN the executor declares the tools it never grants THE executor SHALL include these, which reach the network or a server outside the `web_fetch`, `web_search` and `mcp:` capabilities: `browser_*` (every tool that drives a browser), `call_mcp_tool` (calls an MCP tool by name), `list_resources` and `read_resource` (read from an MCP server).

- GIVEN a step that declares `web_fetch` and an `mcp:` capability WHEN its tools are mapped THEN `call_mcp_tool` is not among them

### AGT-B8 Tools that start, steer or message agents

WHEN the executor declares the tools it never grants THE executor SHALL include these, which act on agents outside the step: `invoke_subagent` (starts an agent whose own tools the engine does not see), `define_subagent` (creates an agent with tools the engine did not grant), `manage_subagents` (lists or ends agents) and `send_message` (sends a message to other agents).

- GIVEN a step that declares `subagent` WHEN its tools are mapped THEN neither `invoke_subagent` nor `define_subagent` is among them
- GIVEN the declaration WHEN `invoke_subagent` is looked up THEN it is declared never granted with the reason that the tools of the agent it starts are not seen

### AGT-B9 Tools that leave work running, act on an inbox or ask a person

WHEN the executor declares the tools it never grants THE executor SHALL include these, which leave work running, act on an inbox or wait for an answer nobody gives: `schedule` (sets timers and cron jobs that outlive the session), `manage_task` (acts on background tasks), `manage_inbox` (acts on an inbox that no capability names), and `ask_question`, `ask_permission` and `ask_custom_permission` (ask a person, and nobody answers during a run).

- GIVEN the declaration WHEN `ask_question` is looked up THEN it is declared never granted with the reason that nobody answers during a run
- GIVEN the declaration WHEN `manage_inbox` is looked up THEN it is declared never granted with a reason of one line

## Acceptance criteria

- AGT-AC1 (AGT-B1): The declaration of `antigravity` says that each entry of its tool map but the one for MCP tools uses list names, and says that the MCP entry is a permission-rule spelling of neither set
- AGT-AC2 (AGT-B2): The declared pairs are exactly `view_file` with `read_file`, `write_to_file` with `write_file` and `run_command` with `run_command` (the one pair whose list name was not seen), and a list name with no step name seen, `replace_file_content` among them, has no pair
- AGT-AC3 (AGT-B3): A test fails when a name of either set is paired with two names of the other set or stands under two capabilities, shown by a table with one such name planted in each place
- AGT-AC4 (AGT-B4, AGT-B5, AGT-B6, AGT-B7, AGT-B8, AGT-B9): The tools declared never granted are exactly the tools these behaviours name, each with a one-line reason, none is named by an entry of the tool map ([EAG-B9](executor-antigravity.spec.md)), and a test fails when the declared list and the list of these behaviours differ or a name of the declared list is also in the tool map
