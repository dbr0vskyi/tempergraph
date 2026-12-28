# Antigravity gatekeeper

## Purpose

The gatekeeper is the PreToolUse hook that the `antigravity` executor runs in an isolated session home ([EAG-B10](executor-antigravity.spec.md)): a standalone process that `agy` starts before each tool call and gives the call on its standard input. It denies a call that the session may not make, answers nothing for any other so that `agy`'s own rules decide it, denies what it cannot read or decide, and keeps a log of its decisions that holds no content of a call. A hook call is the JSON object `agy` gives a hook; the gatekeeper reads only its `toolCall.name`, the tool's name as a hook spells it, which is the step name where the tool has a pair ([AGT-B2](executor-antigravity-tools.spec.md)), and the shapes of the call and of the answer are those of [research `antigravity-cli-headless`](../research/antigravity-cli-headless.rsrch.md) (A28, A29). The allow-list is the set of tool names a session may use, written as list names ([AGT-B1](executor-antigravity-tools.spec.md)), in the file that follows `--allow-list`; the decision log is the file that follows `--log`, to which the gatekeeper appends its decisions. These behaviours cover what the gatekeeper answers and writes; what `agy` does when the process ends with no answer is an open question below.

## Depends on

- `executor-antigravity.spec.md`: the isolated session home that runs the gatekeeper (EAG-B10) and the `denied` events made from its decision log (EAG-B5)
- `executor-antigravity-tools.spec.md`: the pairs of list and step names (AGT-B2) and the tools never granted (AGT-B4)
- Outside: the `agy` command-line tool, which starts a PreToolUse hook with the call on its standard input and reads the answer from its standard output
- Outside: the Python interpreter that runs the gatekeeper with `-m`

## Does not own

- The isolated session home, the hooks file that runs the gatekeeper and the `denied` events made from the decision log: `executor-antigravity.spec.md`
- The names of the tools, the pairs of list and step names and the tools never granted: `executor-antigravity-tools.spec.md`

## Behaviours

### AGK-B1 A listed tool passes by the name its call carries

WHEN a hook call carries a tool name that the allow-list holds, or the step name that [AGT-B2](executor-antigravity-tools.spec.md) pairs with a list name the allow-list holds, and the tool is not one that [AGT-B4](executor-antigravity-tools.spec.md) never grants, THE gatekeeper SHALL answer nothing, with an empty standard output and exit code 0, so that `agy`'s own rules decide the call.

- GIVEN an allow-list of `view_file` WHEN a hook call carries `read_file`, the step name paired with it, THEN the gatekeeper answers nothing and exits with code 0
- GIVEN an allow-list of `grep_search`, which has no pair, WHEN a hook call carries `grep_search` THEN the gatekeeper answers nothing

### AGK-B2 A tool the allow-list does not hold is denied

WHEN a hook call carries a tool name that the allow-list does not hold and that is not the step name paired with a list name it holds THE gatekeeper SHALL answer a JSON object whose `decision` is `deny` and whose `reason` is one fixed text, the same for every denial and holding no part of the call, and exit with code 0.

- GIVEN an allow-list of `view_file` and `run_command` WHEN a hook call carries `write_file` THEN the gatekeeper answers `deny` with the fixed reason
- GIVEN an allow-list that holds no name WHEN any hook call arrives THEN the gatekeeper answers `deny`
- GIVEN an allow-list of `view_*` WHEN a hook call carries `view_file` THEN the gatekeeper answers `deny`, an entry of the allow-list being a name and never a pattern

### AGK-B3 A never-granted tool is denied whatever the allow-list holds

WHEN a hook call carries the name of a tool that [AGT-B4](executor-antigravity-tools.spec.md) never grants, a name there that ends in `*` standing for every name that begins with the text before it, THE gatekeeper SHALL answer `deny` as AGK-B2 says, whatever the allow-list holds.

- GIVEN an allow-list that holds `run_workflow` WHEN a hook call carries `run_workflow` THEN the gatekeeper answers `deny`
- GIVEN an allow-list that holds `browser_click` WHEN a hook call carries `browser_click`, a name that begins as the never-granted `browser_*` does, THEN the gatekeeper answers `deny`

### AGK-B4 A call that cannot be read is denied

WHEN the standard input is empty, is not JSON, is not an object that holds a `toolCall` object, or holds a `toolCall` whose `name` is missing, is not a string, is empty or contains a space or a control character, THE gatekeeper SHALL answer `deny` as AGK-B2 says, whatever the allow-list holds.

- GIVEN an empty standard input WHEN the gatekeeper runs THEN it answers `deny`
- GIVEN a JSON object whose `toolCall` holds no `name` WHEN the gatekeeper runs THEN it answers `deny`
- GIVEN a JSON object that holds `toolCall.name` `read_file` and no other field and an allow-list of `view_file` WHEN the gatekeeper runs THEN it answers nothing, no other field being read

### AGK-B5 A failure of its own is a deny

WHEN the gatekeeper meets a failure of its own while it reads the allow-list file or decides, among them a file that is missing, cannot be read or is not a JSON array of strings, THE gatekeeper SHALL answer `deny` as AGK-B2 says, and never answer nothing.

- GIVEN an allow-list file that does not exist WHEN a hook call arrives THEN the gatekeeper answers `deny`
- GIVEN an allow-list file that holds a JSON object in place of an array WHEN a hook call arrives THEN the gatekeeper answers `deny`
- GIVEN an allow-list file that holds a JSON array with the number 1 among its names WHEN a hook call arrives THEN the gatekeeper answers `deny`

### AGK-B6 Run as a standalone command

WHEN the gatekeeper is run as a standalone command with `python -m`, given the arguments `--allow-list` and `--log`, each followed by the path of a file, THE gatekeeper SHALL decide the hook call on its standard input by the allow-list in the file after `--allow-list`, a UTF-8 JSON array of tool names, and write nothing but its answer to its standard output.

- GIVEN a file that holds `["view_file"]` and a hook call that carries `read_file` WHEN the gatekeeper is run with `python -m` and both arguments THEN its standard output is empty and its exit code is 0
- GIVEN an allow-list that does not hold the call's tool WHEN the gatekeeper is run THEN its standard output is the one JSON object of the answer and nothing else

### AGK-B7 A decision leaves one line and no content of the call

WHEN the gatekeeper decides a call THE gatekeeper SHALL append one line to the decision log that [EAG-B5](executor-antigravity.spec.md) reads, holding the name the call carries (a hyphen when the call carries no name, or one that AGK-B4 refuses), one space and the decision word `allow` or `deny`, and write no other part of the call, no argument, path or prompt, to the log, to its answer or to its standard error.

- GIVEN a call to `write_file` that the allow-list does not hold, whose arguments hold a planted string, WHEN it is decided THEN the log gains the line `write_file deny` and the planted string is in neither the log, the answer nor the standard error
- GIVEN a call to `read_file` that the allow-list allows WHEN it is decided THEN the log gains the line `read_file allow`
- GIVEN a call that carries no `name` WHEN it is decided THEN the log gains the line `- deny`

### AGK-B8 A log that cannot be written is a deny

WHEN the gatekeeper cannot append its line to the decision log, because `--log` is not given, the file cannot be opened for appending or the write fails, THE gatekeeper SHALL answer `deny` as AGK-B2 says, whatever the call and the allow-list hold, so that no call passes without its line.

- GIVEN a log path in a folder that does not exist and an allow-list that holds the call's tool WHEN the call is decided THEN the gatekeeper answers `deny`
- GIVEN no `--log` argument and an allow-list that holds the call's tool WHEN the call is decided THEN the gatekeeper answers `deny`

### AGK-B9 Only the standard library and the engine's own package are loaded

WHEN the gatekeeper is started THE gatekeeper SHALL load, beyond what a bare interpreter start loads, only modules of the Python standard library and of the engine's own package.

- GIVEN a gatekeeper process that has decided a call WHEN the modules it loaded are listed THEN each is a module of the standard library, of the engine's own package or one that a bare interpreter start also loads
- GIVEN an environment in which a package outside the standard library is installed WHEN the gatekeeper decides a call THEN that package is not among the modules it loaded

### AGK-B10 It ends within a multiple of an interpreter start

WHEN the gatekeeper is started for one hook call THE gatekeeper SHALL end with its answer written within twenty times the time that the same interpreter takes to start and end with a program that does nothing, both timed on the same machine from the start of the process to its end.

- GIVEN a hook call and an interpreter that runs an empty program, timed one after the other on one machine WHEN the gatekeeper runs on the call THEN its time is at most twenty times that of the empty program

## Acceptance criteria

- AGK-AC1 (AGK-B1, AGK-B2): A gatekeeper run as a process on a hook call of the recorded shape answers nothing and exits 0 for a call that carries a list name, the step name paired with it or a name with no pair, each held by the allow-list, and answers `deny` with one reason for a call whose name the list does not hold, for any call under an empty list and for a call under a list that holds the name only as a pattern
- AGK-AC2 (AGK-B3): Each tool that [AGT-B4](executor-antigravity-tools.spec.md) never grants, and a name that begins as `browser_*` does, is answered `deny` by a gatekeeper whose allow-list holds that name
- AGK-AC3 (AGK-B4, AGK-B5): Each of an empty input, input that is not JSON, input that is not valid UTF-8, a JSON array, an object with no `toolCall`, a `toolCall` with no `name`, a `name` that is not a string, is empty or holds a space, an allow-list file that is missing, one that is not JSON, one that is not an array, one that holds an entry that is not a string and an error raised inside the decision is answered `deny` and never with nothing
- AGK-AC4 (AGK-B6): The gatekeeper run with `python -m` on a hook input of the shape recorded for the tool gives an empty standard output and exit code 0 for an allowed call and, for a denied call, a standard output that is the one JSON object of the answer and exit code 0
- AGK-AC5 (AGK-B7): A call whose arguments, `cwd`, `lastUserInput` and `transcriptPath` each hold a planted string leaves one more line in the decision log, the name and the decision word, or a hyphen for a call with no name, and the planted string is in none of the log, the answer and the standard error, for an allowed, a denied and an unreadable call
- AGK-AC6 (AGK-B8): A call that the allow-list holds is answered `deny` when `--log` is not given, when it names a file in a folder that does not exist and when it names a folder
- AGK-AC7 (AGK-B9): The modules that the gatekeeper's process has loaded after it decided a call, less those a bare interpreter start loads, are all of the standard library or of the engine's own package
- AGK-AC8 (AGK-B10): The time of the gatekeeper's process on a stand-in hook call is at most twenty times that of an interpreter running an empty program, both timed in one test process on one machine

## Open questions

- What does `agy` do with a tool call when its PreToolUse hook process crashes or runs past its timeout: does it run the call or block it? The behaviours above state what the gatekeeper answers and logs and say nothing of a process that gives no answer. Owner: executor implementer, by the rest of probe P-AG-2 ([research `antigravity-cli-headless`](../research/antigravity-cli-headless.rsrch.md), A28 and its open questions).
