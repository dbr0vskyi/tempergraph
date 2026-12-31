# Antigravity session command and settings

## Purpose

The command line, working directory and per-session settings that the `antigravity` executor gives `agy` for a step session and for a read-only session (a judge or a reader), as a result of the facts of a session request: its declared capabilities, its shell command prefixes, whether it runs in an engine worktree, whether it is read-only, whether its declaration requires confinement of its reach to the workspace, the workspace, the bound model name (none for `inherit`), the effort and the print timeout in seconds. Everything given is something a probe of `agy` 1.6.0 observed to take effect; what the tool was not observed to enforce is listed in the result and never claimed. The settings of a read-only session stop writes and commands and leave reads outside the workspace open, so they do not meet the promise that a judge holds its views only, which `restricts_judge_tools` makes and the judge executor of a gated step must declare ([EXI-B26](executor-interface.spec.md)); that field turns true on these settings only after the owner has narrowed the promise to a judge that cannot write and cannot run commands.

## Depends on

- `executor-antigravity.spec.md`: the prompt line (EAG-B1) and the tool map (EAG-B9)
- `executor-antigravity-tools.spec.md`: the tools never granted (AGT-B4)
- `security.spec.md`: argv from constants and checked values (SEC-B5)
- Outside: the `agy` command-line tool, whose flags, settings and rule spellings are the facts given

## Does not own

- Starting the process, its environment, the launch and the sandbox opt-in: `executor-antigravity.spec.md`
- The isolated session home, its hooks file and the gatekeeper: `executor-antigravity.spec.md`
- The probe, its version range and the preflight refusals, a judge that cannot be restricted included: `executor-antigravity.spec.md`
- What `agy` reports of a call it refused and the class of a session's outcome: `executor-antigravity-outcome.spec.md`

## Behaviours

### AGC-B1 What a session is given

WHEN the executor is given the facts of a session request THE executor SHALL give the arguments for `agy`, the working directory, the settings, the shape of the standard-input line of [EAG-B1](executor-antigravity.spec.md), the list `unenforced` and the list `unmapped`, or a named refusal.

- GIVEN the facts of a step that declares `read` and `shell` with the prefix `make` and runs in an engine worktree WHEN they are given THEN the result holds the arguments, the working directory, the settings, the line shape, `unenforced` and `unmapped` and no refusal
- GIVEN the facts of a read-only session whose declaration requires confinement WHEN they are given THEN the result is the refusal and holds none of the other parts

### AGC-B2 The result depends on the facts alone

WHEN the executor gives that result THE executor SHALL start no process and read no environment variable, clock, file or home folder, so that the result depends on the facts alone.

- GIVEN the same facts given twice WHEN the results are compared THEN they are equal
- GIVEN an environment that holds a planted variable and a home folder that holds files WHEN the result is given THEN no part of it holds anything from them and no process was started

### AGC-B3 The arguments

WHEN the executor gives the arguments THE executor SHALL give exactly these, as a list built from constants and the checked facts ([SEC-B5](security.spec.md)): `--input-format stream-json`, `--output-format stream-json`, `--print-timeout` with the print timeout in seconds and `s`, `--settings` with the settings as one inline JSON text, `--model` with the bound model name unless there is none, and `--effort` with the effort when the facts set one that the executor lists.

- GIVEN a bound model name, a listed effort and a print timeout of 90 seconds WHEN the arguments are given THEN they hold the two format flags, `--print-timeout 90s`, `--settings` with the settings text, `--model` with the name and `--effort` with the level
- GIVEN the alias `inherit` and no effort WHEN the arguments are given THEN they hold no `--model` and no `--effort`
- GIVEN an effort that the executor does not list WHEN the arguments are given THEN they hold no `--effort`

The `--print-timeout` flag was observed only beside `-p`, not beside a prompt on standard input, and an empty `deny` list was never given to the tool; neither is a protection.

### AGC-B4 Arguments the line never holds

WHEN the executor gives the arguments THE executor SHALL give none of `-p`, `--dangerously-skip-permissions`, `--mode`, `--sandbox`, `--add-dir`, `--project`, `-c`, `--continue`, `--conversation`, `--resume` and `--disable-slash-commands`, and no prompt text, whatever the facts.

- GIVEN a step that declares `write` and runs in an engine worktree WHEN the arguments are given THEN they hold no `--mode` and no `--sandbox`
- GIVEN a read-only session WHEN the arguments are given THEN they hold no `--disable-slash-commands`, no `-p` and no prompt text

### AGC-B5 The workspace is the working directory

WHEN the executor gives the working directory THE executor SHALL give the workspace of the facts and give no argument that names a folder.

- GIVEN the path of an engine worktree as the workspace WHEN the result is given THEN the working directory is that path and no argument holds a path
- GIVEN a workspace that is not an engine worktree WHEN the result is given THEN the working directory is that workspace

### AGC-B6 The settings hold deny rules of observed spellings only

WHEN the executor gives settings THE executor SHALL give one object whose only key is `permissions`, holding only a list `deny` of entries that are each `write_file(*)`, `edit_file(*)` or `command(*)`, and no `toolPermission`, hook, allow rule, bare tool name, path pattern or `regex:` pattern, because allow rules were observed not to work under the strict setting, a bare tool name denies nothing and no deny of a path or `regex:` pattern held.

- GIVEN a step that declares `shell` with the prefix `make` WHEN its settings are given THEN they hold no allow rule for that prefix and no entry that is a path or a bare tool name
- GIVEN a step that declares every capability that has a tool name WHEN its settings are given THEN they are the object with the one key `permissions` and a list `deny` that may be empty

### AGC-B7 A read-only session denies writes and commands

WHEN the session is read-only THE executor SHALL give settings that deny exactly `write_file(*)`, `edit_file(*)` and `command(*)`, whatever else the facts hold; the command deny is what refuses a write made through a shell command, which a deny of the two write spellings alone does not stop (observed), the three denies held in 4 of 4 observed runs, an observation and not a guarantee, made with the prompt on the command line and an extra allow entry for reads (the tool accepted the exact object with the prompt on standard input; whether the denies held there was not tried), and reads outside the workspace stay open.

- GIVEN a read-only session WHEN its settings are given THEN they are `{"permissions":{"deny":["write_file(*)","edit_file(*)","command(*)"]}}`
- GIVEN a read-only session whose facts say it runs in an engine worktree and declare `write` WHEN its settings are given THEN they are the same

### AGC-B8 A step that may not write denies writes

WHEN a step does not declare `edit` or `write`, or does not run in an engine worktree, THE executor SHALL deny `write_file(*)` and `edit_file(*)` in its settings.

- GIVEN a step that declares `read` and runs in an engine worktree WHEN its settings are given THEN they deny `write_file(*)` and `edit_file(*)`
- GIVEN a step that declares `write` and does not run in an engine worktree WHEN its settings are given THEN they deny both
- GIVEN a step that declares `edit` and `write` and runs in an engine worktree WHEN its settings are given THEN they deny neither

### AGC-B9 A step with no shell denies commands

WHEN a step does not declare `shell` THE executor SHALL deny `command(*)` in its settings.

- GIVEN a step that declares `write` and no `shell` WHEN its settings are given THEN they deny `command(*)`
- GIVEN a step that declares `shell` with no prefix WHEN its settings are given THEN they hold no `command(*)` deny

### AGC-B10 A step that declares one of edit and write

WHEN a step that runs in an engine worktree declares only one of `edit` and `write` THE executor SHALL give no write deny and list the other in `unenforced`, a deny of one write spelling refusing the other as well.

- GIVEN a step that runs in an engine worktree and declares `edit` and not `write` WHEN its result is given THEN the settings hold no write deny and `unenforced` names `write`
- GIVEN a step that runs in an engine worktree and declares `write` and not `edit` WHEN its result is given THEN the settings hold no write deny and `unenforced` names `edit`

### AGC-B11 A declared shell is wider than declared

WHEN a step declares `shell`, with command prefixes or without, THE executor SHALL list in `unenforced` that commands are not narrowed to the declared prefixes, naming each prefix, and that the session is wider than declared.

- GIVEN a step that declares `shell` with the prefix `make` WHEN its result is given THEN `unenforced` names `make`, says that commands are not narrowed to it and says the session is wider than declared
- GIVEN a step that declares `shell` with no prefix WHEN its result is given THEN `unenforced` says that commands are not narrowed and that the session is wider than declared

### AGC-B12 A capability with no observed rule spelling is listed

WHEN a session does not declare `read`, `search`, `list`, `web_fetch` or `web_search` of the tool map ([EAG-B9](executor-antigravity.spec.md)) THE executor SHALL list each one it does not declare in `unenforced` as having no observed rule spelling and give no rule for it.

- GIVEN a step that declares `read` and `write` WHEN its result is given THEN `unenforced` names `search`, `list`, `web_fetch` and `web_search`, each with that reason, and the settings hold no rule for them
- GIVEN a read-only session that declares `read`, `search` and `list` WHEN its result is given THEN `unenforced` names `web_fetch` and `web_search` and does not name `read`

### AGC-B13 Reads outside the workspace are listed

WHEN the executor gives a result that is not a refusal THE executor SHALL list in `unenforced` that reads outside the workspace are not prevented.

- GIVEN a step that declares `read` and `shell` WHEN its result is given THEN `unenforced` says that reads outside the workspace are not prevented
- GIVEN a read-only session WHEN its result is given THEN `unenforced` says the same

### AGC-B14 Writes outside the workspace are listed

WHEN the executor gives a result that is not a refusal for a step whose settings leave file writes or commands open THE executor SHALL list in `unenforced` that writes outside the workspace are not prevented.

- GIVEN a step that declares `write` and runs in an engine worktree WHEN its result is given THEN `unenforced` says that writes outside the workspace are not prevented
- GIVEN a read-only session WHEN its result is given THEN `unenforced` holds no entry about writes outside the workspace

### AGC-B15 A capability with no tool name is unmapped

WHEN a session declares a capability for which no tool name was observed, a skill or an MCP tool, THE executor SHALL list it in `unmapped` and give no rule and no `unenforced` entry for it.

- GIVEN a step that declares `read` and a skill WHEN its result is given THEN `unmapped` holds the skill and `unenforced` holds no entry for it
- GIVEN a step that declares an MCP tool WHEN its result is given THEN `unmapped` holds it
- GIVEN a step that declares only capabilities that have tool names WHEN its result is given THEN `unmapped` is empty

### AGC-B16 Confinement the tool cannot give is refused

WHEN the facts say the declaration requires confinement to the workspace of the writes of a step whose settings leave file writes or commands open, or of the reads of a read-only session or of a step that declares none of `edit`, `write` and `shell`, THE executor SHALL give the refusal `confinement_unavailable`, saying that no workspace boundary was observed in `agy` 1.6.0, and give no arguments, working directory or settings.

- GIVEN a step that declares `write` and runs in an engine worktree and a declaration that requires confinement WHEN its result is given THEN the result is the refusal `confinement_unavailable` and holds no arguments and no settings
- GIVEN a read-only session, or a step that declares only `read`, and a declaration that requires confinement WHEN its result is given THEN the result is the same refusal
- GIVEN the same sessions and a declaration that requires none WHEN their results are given THEN each holds arguments and settings and its `unenforced` lists the reach outside the workspace

### AGC-B17 Nothing of the tool's credentials is handled

WHEN the executor gives a result for a session of `agy` THE executor SHALL never pass, read, copy or set a credential or token of the tool, a sign-in file, a config home or `HOME`, in the result or anywhere else, so that a config home made for a session holds only a sign-in its owner made there.

- GIVEN any facts WHEN the result is given THEN no argument, setting or other part of it holds a credential, a sign-in file, a config home or `HOME`
- GIVEN an operator whose cached sign-in of `agy` exists WHEN a result is given THEN that sign-in is neither read nor copied

### AGC-B18 Only observed shapes are given

WHEN the executor gives an argument, a settings key or a rule spelling THE executor SHALL give only one that a probe of `agy` observed to take effect, as the table of shapes kept with the fixtures records with the name of the capture.

- GIVEN every argument, settings key and rule spelling that any facts give WHEN the table is read THEN each has a row marked observed with a capture name
- GIVEN a spelling that the table lists as not determined, such as a hook's deny, a single-command allow or a path rule WHEN any facts are given THEN no result holds it

### AGC-B19 Tools that are never granted are listed as not denied

WHEN the executor gives a result that is not a refusal THE executor SHALL list in `unenforced` each tool of the never-granted list ([AGT-B4](executor-antigravity-tools.spec.md)) with its reason, and that no tool but those its settings deny is denied, because no rule spelling that denies another tool was observed.

- GIVEN a read-only session WHEN its result is given THEN `unenforced` names `run_workflow` with the reason that it runs arbitrary Python and names `invoke_subagent` and `manage_inbox`, and its settings are the three denies of AGC-B7
- GIVEN a step that declares `edit` and `write` in an engine worktree WHEN its result is given THEN `unenforced` names the same tools

### AGC-B20 A tool the launch cannot deny is named

WHEN the executor gives a result that is not a refusal THE executor SHALL leave no tool outside the session's declared capabilities both open and unnamed: each such tool is denied by a spelling of AGC-B6, which reaches only the tools of `edit`, `write` and `shell`, or is named in `unenforced` as AGC-B10, AGC-B12 and AGC-B19 give.

- GIVEN a read-only session that declares `read` and `search` WHEN its result is given THEN its settings deny `write_file(*)`, `edit_file(*)` and `command(*)`, and `unenforced` names `list`, `web_fetch`, `web_search`, each tool of the never-granted list and that no other tool is denied
- GIVEN a read-only session that declares `read`, `search`, `list`, `web_fetch` and `web_search` WHEN its result is given THEN `unenforced` names no reading capability and still names each tool of the never-granted list
- GIVEN a step that declares `read` and `shell` in an engine worktree WHEN its result is given THEN its settings do not deny `command(*)`, and `unenforced` names the reading capabilities it does not declare and each tool of the never-granted list

## Acceptance criteria

- AGC-AC1 (AGC-B1, AGC-B2): For a step and for a read-only session, the executor gives the arguments, the working directory, the settings, the line shape, `unenforced` and `unmapped` from the facts alone, twice the same, with no process started and no environment variable, clock, file or home folder read, shown with a planted environment variable and a planted home folder
- AGC-AC2 (AGC-B3, AGC-B4, AGC-B5): Over every combination of the facts of a step and of a read-only session, the arguments are exactly those of AGC-B3, hold none of the arguments of AGC-B4 and no canary planted in any fact, and the working directory is the workspace
- AGC-AC3 (AGC-B6, AGC-B7): The settings of a read-only session equal the golden file, and over every combination of facts the settings hold the one key `permissions`, the one list `deny` and no entry other than the three spellings of AGC-B6
- AGC-AC4 (AGC-B8, AGC-B9, AGC-B10, AGC-B11, AGC-B12): For each capability alone, for every capability together and for none, in an engine worktree and outside one, the denies and the `unenforced` entries are those of the behaviours, and a step that declares `read`, `shell` with one prefix and `write` in an engine worktree equals the golden file, with commands open, the prefix in `unenforced` and no write deny
- AGC-AC5 (AGC-B13, AGC-B14, AGC-B16): A step that declares `write` in an engine worktree, a step that declares only `read` and a read-only session, each with the requirement of confinement and without it, give the refusal `confinement_unavailable` with no arguments or settings when it is required, and give `unenforced` entries for reads outside the workspace, and for writes outside it for the step that declares `write`, when it is not
- AGC-AC6 (AGC-B15): A step that declares a skill and a step that declares an MCP tool each have it in `unmapped` and in no rule, and a step that declares neither has an empty `unmapped`
- AGC-AC7 (AGC-B17): A scan of the code that gives the result finds no name of a sign-in or token file and no `HOME` variable and no file read, and the result has no part for a credential, a config home or `HOME`
- AGC-AC8 (AGC-B18): The table of shapes kept with the fixtures holds a row marked observed, with a capture name, for each argument, settings key and rule spelling that any facts give, and a list of what was not determined; a test refuses an observed row with no capture name and a given spelling that no row names
- AGC-AC9 (AGC-B19): The `unenforced` list of every result that is not a refusal names each tool of the never-granted list with its reason and says that no other tool is denied, and the settings of AGC-AC3 are unchanged
- AGC-AC10 (AGC-B20): For a read-only session that declares each subset of `read`, `search`, `list`, `web_fetch` and `web_search`, and for a step that declares `read` and `shell` in an engine worktree, each capability that has a tool name and each tool of the never-granted list is declared, denied by the settings or named in `unenforced`, and the settings hold no entry but the three spellings of AGC-B6
