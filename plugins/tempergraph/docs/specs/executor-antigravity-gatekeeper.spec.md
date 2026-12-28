# Antigravity gatekeeper

## Purpose

The gatekeeper is the PreToolUse hook that the `antigravity` executor runs in an isolated session home ([EAG-B10](executor-antigravity.spec.md)): a standalone process that `agy` starts before a tool call and gives the call on its standard input. It denies a call that the session may not make and a call it cannot read or decide, answers nothing for any other call, and keeps a log of its decisions that holds no content of a call. A hook call is the JSON object `agy` gives a hook; its `toolCall.name` is the tool's name as a hook spells it, which is the step name where the tool has a pair ([AGT-B2](executor-antigravity-tools.spec.md)), and the shapes of the call and of the answer are those of [research `antigravity-cli-headless`](../research/antigravity-cli-headless.rsrch.md) (A28, A29, A41). The allow-list is the set of tool names a session may use, written as list names ([AGT-B1](executor-antigravity-tools.spec.md)), in the file that follows `--allow-list`; the decision log is the file that follows `--log`. These behaviours cover what the gatekeeper answers and writes; what `agy` does when the process ends with no answer is an open question below.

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

WHEN a hook call carries a name that is an entry of the allow-list, or the step name that [AGT-B2](executor-antigravity-tools.spec.md) pairs with an entry, and none of AGK-B3, AGK-B4, AGK-B5 and AGK-B8 denies it, THE gatekeeper SHALL answer nothing: it writes nothing to its standard output and exits with code 0.

- GIVEN an allow-list of `view_file` WHEN a hook call carries `read_file`, the step name paired with it, THEN the gatekeeper answers nothing and exits with code 0
- GIVEN an allow-list of `grep_search`, which has no pair, WHEN a hook call carries `grep_search` THEN the gatekeeper answers nothing

### AGK-B2 A tool the allow-list does not hold is denied

WHEN a hook call carries a name that is no entry of the allow-list and is not the step name that [AGT-B2](executor-antigravity-tools.spec.md) pairs with an entry THE gatekeeper SHALL answer `deny`: its standard output holds one JSON object, whose `decision` is `deny` and whose `reason` is one fixed text, the same for every denial and holding no part of the call, and nothing else, and it exits with code 0.

- GIVEN an allow-list of `view_file` and `run_command` WHEN a hook call carries `write_file` THEN the gatekeeper answers `deny` with the fixed reason
- GIVEN an allow-list that holds no name WHEN any hook call arrives THEN the gatekeeper answers `deny`
- GIVEN an allow-list of `view_*` WHEN a hook call carries `view_file` THEN the gatekeeper answers `deny`

### AGK-B3 A never-granted tool is denied whatever the allow-list holds

WHEN a hook call carries a never-granted name, which is the name of a tool that [AGT-B4](executor-antigravity-tools.spec.md) never grants or, for a name there that ends in `*`, any name that begins with the text before the `*`, THE gatekeeper SHALL answer `deny` as AGK-B2 says, whatever the allow-list holds.

- GIVEN an allow-list that holds `run_workflow` WHEN a hook call carries `run_workflow` THEN the gatekeeper answers `deny`
- GIVEN an allow-list that holds `browser_click` WHEN a hook call carries `browser_click`, a name that begins with the text before the `*` of `browser_*`, THEN the gatekeeper answers `deny`

### AGK-B4 A call that cannot be read is denied

WHEN the standard input is empty, is not JSON, is not an object that holds a `toolCall` object, or holds a `toolCall` whose `name` is missing, is not a string, is empty, is a single hyphen, is longer than 128 characters or holds a whitespace or control character, THE gatekeeper SHALL answer `deny` as AGK-B2 says, whatever the allow-list holds.

- GIVEN an empty standard input WHEN the gatekeeper runs THEN it answers `deny`
- GIVEN a `toolCall` whose `name` is `-` and an allow-list that holds `-` WHEN the gatekeeper runs THEN it answers `deny`
- GIVEN a `toolCall` whose `name` is 129 characters long and an allow-list that holds it WHEN the gatekeeper runs THEN it answers `deny` and the log gains the line `- deny`
- GIVEN a JSON object whose only field is a `toolCall` that holds the `name` `read_file`, and an allow-list of `view_file`, WHEN the gatekeeper runs THEN it answers nothing

### AGK-B5 A failure of its own is a deny

WHEN `--allow-list` is not given, the file it names is missing, cannot be read or is not a UTF-8 JSON array of strings, or any other error occurs while the gatekeeper runs, THE gatekeeper SHALL answer `deny` as AGK-B2 says, whatever the call holds.

- GIVEN an allow-list file that does not exist WHEN a hook call arrives THEN the gatekeeper answers `deny`
- GIVEN an allow-list file that holds a JSON object in place of an array WHEN a hook call arrives THEN the gatekeeper answers `deny`
- GIVEN an allow-list file that holds a JSON array with the number 1 among its names WHEN a hook call arrives THEN the gatekeeper answers `deny`

### AGK-B6 Run as a standalone command

WHEN the gatekeeper is run with `python -m` and the arguments `--allow-list` and `--log`, each followed by a file path, THE gatekeeper SHALL decide the hook call on its standard input by the allow-list in the file after `--allow-list`, a UTF-8 JSON array of tool names.

- GIVEN a file that holds `["view_file"]` and a hook call that carries `read_file` WHEN the gatekeeper is run with `python -m` and both arguments THEN its standard output is empty and its exit code is 0
- GIVEN a file that holds `["view_file"]` and a hook call that carries `write_file` WHEN the gatekeeper is run THEN its standard output is the one JSON object of the answer and nothing else

### AGK-B7 A decision leaves one line in the log

WHEN the gatekeeper decides a call THE gatekeeper SHALL append one line, ended by a line feed, to the decision log that [EAG-B5](executor-antigravity.spec.md) reads, the file after `--log`, holding the name the call carries, or a hyphen when it carries no name or one that AGK-B4 refuses, one space and the decision word, `allow` when it answers nothing and `deny` when it answers `deny`, and nothing else of the call.

- GIVEN a call to `write_file` that the allow-list does not hold, whose arguments hold a planted string, WHEN it is decided THEN the log gains the line `write_file deny` and the planted string is not in the log
- GIVEN an allow-list of `view_file` WHEN a call to `read_file` is decided THEN the log gains the line `read_file allow`
- GIVEN a call that carries no `name` WHEN it is decided THEN the log gains the line `- deny`

### AGK-B8 A log that cannot be written is a deny

WHEN `--log` is not given, the file after it cannot be opened for appending or a write to it fails, THE gatekeeper SHALL answer `deny` as AGK-B2 says, whatever the call and the allow-list hold.

- GIVEN a log path in a folder that does not exist and an allow-list that holds the call's tool WHEN the call is decided THEN the gatekeeper answers `deny`
- GIVEN no `--log` argument and an allow-list that holds the call's tool WHEN the call is decided THEN the gatekeeper answers `deny`

### AGK-B9 Only the standard library and the engine's own package are loaded

WHEN the gatekeeper is started THE gatekeeper SHALL load, beyond the modules that the same interpreter, run with the same options and environment, loads for a program that does nothing, only modules of the Python standard library and of the engine's own package.

- GIVEN a gatekeeper process that has decided a call WHEN the modules it loaded are listed THEN each is a module of the standard library, of the engine's own package or one that the same interpreter loads for a program that does nothing
- GIVEN an environment in which a package outside the standard library is installed WHEN the gatekeeper decides a call THEN that package is not among the modules it loaded

### AGK-B10 It ends within a multiple of an interpreter start

WHEN the gatekeeper is started for one hook call THE gatekeeper SHALL end with its answer written within twenty times the time that the same interpreter, run with the same options and environment, takes to start and end with a program that does nothing, both timed on the same machine from the start of the process to its end.

- GIVEN a hook call and an interpreter that runs a program that does nothing, timed one after the other on one machine WHEN the gatekeeper runs on the call THEN its time is at most twenty times that of the program that does nothing

## Acceptance criteria

- AGK-AC1 (AGK-B1): A gatekeeper run as a process on a hook call answers nothing and exits with code 0 for a call whose name is an entry of the allow-list, for a call that carries the step name paired with an entry and for a call to a tool with no pair whose name is an entry
- AGK-AC2 (AGK-B2): A gatekeeper run as a process answers `deny`, with one reason that holds no part of the call and nothing else on its standard output, for a call whose name is no entry and not the step name paired with an entry, for any call under an empty allow-list and for a call whose name an entry matches only as a pattern
- AGK-AC3 (AGK-B3): A gatekeeper whose allow-list holds the name of each tool that [AGT-B4](executor-antigravity-tools.spec.md) never grants, and a name that begins with the text before the `*` of a name there, answers `deny` for a call that carries each of them
- AGK-AC4 (AGK-B4): Each of an empty input, input that is not valid UTF-8, input that is not JSON, a JSON array, an object with no `toolCall`, a `toolCall` with no `name`, and a `name` that is not a string, is empty, is a single hyphen, is longer than 128 characters or holds a whitespace or control character is answered `deny` and never with nothing, also when the allow-list holds the name
- AGK-AC5 (AGK-B5): Each of an allow-list file that is missing, one that is not valid UTF-8, one that is not JSON, one that is not an array, one that holds an entry that is not a string, a missing `--allow-list` argument and an error raised inside the decision is answered `deny` and never with nothing
- AGK-AC6 (AGK-B6): The gatekeeper run with `python -m` and both arguments on a hook input of the shape that research A28 records answers nothing for a call that the array in the file after `--allow-list` holds, and answers `deny` for the same call when the file holds an array that does not hold it
- AGK-AC7 (AGK-B7): A call whose arguments, `cwd`, `lastUserInput` and `transcriptPath` each hold a planted string leaves one more line in the decision log, ended by a line feed, that holds the name (a hyphen for a call with no name), one space and `allow` for an answer of nothing or `deny` for an answer of `deny`, and none of the planted strings, for an allowed, a denied and an unreadable call
- AGK-AC8 (AGK-B8): A call that the allow-list holds is answered `deny` when `--log` is not given, when it names a file in a folder that does not exist and when it names a folder
- AGK-AC9 (AGK-B9): The modules that the gatekeeper's process has loaded after it decided a call, less those that the same interpreter, run with the same options and environment, loads for a program that does nothing, are all of the standard library or of the engine's own package
- AGK-AC10 (AGK-B10): The time of the gatekeeper's process on a hook call of the shape that research A28 records is at most twenty times that of the same interpreter, run with the same options and environment, on a program that does nothing, both timed in one test process on one machine

## Open questions

- What does `agy` do with a tool call when its PreToolUse hook process crashes, exits with a code other than 0 or runs past its timeout: does it run the call or block it? The behaviours above state what the gatekeeper answers and logs and say nothing of a process that gives no answer. The hooks page says that the call runs ([research `antigravity-cli-headless`](../research/antigravity-cli-headless.rsrch.md), A41); no probe has shown it on the pinned version. Owner: executor implementer, by the rest of probe P-AG-2.
