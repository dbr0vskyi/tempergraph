# Outside command results

## Purpose

A command that a gate's check asks for with reuse in a clean workspace can take its result from an outside source: a program that the repository declares for a command prefix and that the engine asks for the result of that command on the workspace's head commit. The answer is the command's run only when it is tied to the tree the check judges; in every other case the command runs on the machine as it runs when no source is declared. This spec owns the declaration of a source, the run setting that switches outside results on (off by default), which calls ask a source, what a source is handed and answers, the seconds it may take, the tie of an answer to the tree, how a tied answer is returned, stored and reused, the fallback to a run on the machine and how that run is reused, why an answer is no record of how long a command takes on the machine, the words and fields that say what came of a source, and the scrubbing of an answer's text. A source is a program the repository declares as it declares its verification commands, and what it does to produce its answer is the repository's own; the engine writes nothing outside the run's own state for it, and the result a check gets for a tree is the same on every re-run, because an answer counts only when tied to that tree and is then the stored result ([OVR-B7](overview.spec.md)). The reasons are in the [decision on outside results](../adr/a-command-result-from-an-outside-source-must-be-tied-to-the-tree.adr.md). Workflow authors, operators and the people who read what a check ran depend on it.

## Depends on

- `check-contract-and-command-runs.spec.md`: the check's limit and a clean workspace (CHK-B10), how a command is started, limited and returned (CHK-B12), the reuse of a stored run (CHK-B13), the preview (CHK-B17), a run at the base (CHK-B18)
- `command-run-reuse.spec.md`: the key and the tree's content (CRR-B1, CRR-B2), the paths a call leaves out (CRR-B3), the entry of a command in the `check` record (CRR-B6), whether a run failed (CRR-B11)
- `command-turns.spec.md`: the machine's turn and the record of a wait for it (TRN-B1, TRN-B15), which commands are long (TRN-B25, TRN-B27)
- `command-limit-from-recorded-durations.spec.md`: the seconds a command needs and its recorded duration (CLRD-B1, CLRD-B2)
- `commands-left-to-the-gate.spec.md`: a command is heavy for a preview (LTG-B8)
- `killed-commands.spec.md`: a run alone that answers a call (KIL-B10)
- `outside-source-origin.spec.md`: where a declaration is read from (OSO-B1), the checks of a source's program (OSO-B4, OSO-B5), the field and words of a call with no base commit or a differing declaration (OSO-B2, OSO-B3), the base layout (OSO-B8, OSO-B12)
- `overview.spec.md`: a re-run gate gives the same result (OVR-B7)
- `run-events.spec.md`: the `check` record (EVT-B12)
- `run-settings-and-overrides.spec.md`: layers (RST-B22), refusals before spend (RST-B32)
- `security.spec.md`: the check launch site (SEC-B7), scrubbing (SEC-B8), the publish boundary (SEC-B9)
- Outside: git, read only: whether a commit exists, its tree and what changed in the workspace
- Outside: the program a repository declares as a source

## Does not own

- The key of a stored run, the content of the tree and the paths a call leaves out: `command-run-reuse.spec.md`
- How a command is started, limited and returned, and the check's limit: `check-contract-and-command-runs.spec.md`
- Which commands are long and the wait for the machine's turn: `command-turns.spec.md`
- When a command is heavy for a preview: `commands-left-to-the-gate.spec.md`
- The seconds a command is given from its recorded duration: `command-limit-from-recorded-durations.spec.md`
- How a run setting is set, layered and refused: `run-settings-and-overrides.spec.md`
- How text is scrubbed before it is kept: `security.spec.md`
- Where a source's declaration is read from, what is checked of its program, the base layout it starts in and the operator's folders for programs outside the repository: `outside-source-origin.spec.md`

## Behaviours

### OCR-B1 A repository declares an outside source for a command prefix

WHEN a check asks for a command THE engine SHALL take as its outside source its declaration, the `outside_sources` entry of `tempergraph.commands.json` (OSO-B1, `schema_version` 1) with the longest `prefix` that begins the command's words as TRN-B27 matches, ignoring entries whose `prefix` or `command` is not plain words (a `command` may begin with an absolute path), whose `name` is not 1 to 40 lower-case letters, digits, `-` or `_`, or whose `bound_s` is not a number above 0 and at most 86,400.

- GIVEN an entry with `prefix` `make test`, `command` `make outside`, `name` `elsewhere` and `bound_s` 600 WHEN `make test unit` and `cd sub && make test` are asked for THEN `elsewhere` is the source of both, and `make testing` has none
- GIVEN entries whose `bound_s` is 0 or a text, whose `name` holds a capital letter or a space, or that lack `command` WHEN a command of their prefix is asked for THEN it has no source
- GIVEN the same entry in a file whose `schema_version` is 2, or that is not JSON WHEN `make test` is asked for THEN it has no source

### OCR-B2 Outside results are a run setting, off by default

WHEN the settings catalog is read THE engine SHALL hold at scope `run` the key `outside_results`, a boolean, default `false`, which a settings file or a profile sets and the flag layer overrides like every run key ([RST-B22](run-settings-and-overrides.spec.md)).

- GIVEN no layer sets `run.outside_results` WHEN a run starts THEN its value is `false`
- GIVEN `--set run.outside_results=true` WHEN it is validated THEN it is accepted, and `--set run.outside_results=maybe` is refused `setting_value` before any spend ([RST-B32](run-settings-and-overrides.spec.md))

### OCR-B3 A call with no source or no setting is as it is without the capability

WHEN a command is asked for and outside results are not switched on (OCR-B2) or the command has no outside source (OCR-B1) THE engine SHALL leave the call, the run it returns, the row it stores and the `check` entry it leaves exactly as they are for a repository that declares no source, but for what OSO-B2 and OSO-B3 add to the entry.

- GIVEN a source declared for `make test` and the setting off WHEN `make test` is asked for with reuse THEN no source starts, no file is written for one, and the run, its row and the entry hold no field that names a source
- GIVEN the setting on and a source declared for `make test` only WHEN `make lint` is asked for THEN the same holds
- GIVEN a stored run that a source answered and the setting off in a later run of the thread WHEN the same command is asked for on the same tree with reuse THEN the command runs on the machine and its run names no source

### OCR-B4 A preview, a call at the base, a call with no reuse or kept out of it and a call a stored run answers ask no source

WHEN a call is made by the check preview ([CHK-B17](check-contract-and-command-runs.spec.md)), runs at the base with an overlay or without ([CHK-B18](check-contract-and-command-runs.spec.md)), asks for no reuse, is kept out of reuse because git cannot say what its words stand for ([CRR-B17](command-run-reuse.spec.md)), or is answered by a run stored earlier in the thread ([CHK-B13](check-contract-and-command-runs.spec.md)) or by a run alone ([KIL-B10](killed-commands.spec.md)) THE engine SHALL start no source for it.

- GIVEN a source, the setting on and a clean workspace WHEN the preview, a call at the base with an overlay of one file and a call with `reuse=False` each ask for the command THEN no source starts for any of them and the preview stores no row that names a source
- GIVEN a source, the setting on, a clean workspace and git failing to answer about the command's words WHEN the command is asked for with reuse THEN no source starts and the command runs on the machine
- GIVEN a run stored earlier in the thread for the command's key WHEN a call asks for it with reuse THEN the stored run is returned and no source starts
- GIVEN a command that was run alone since the check last ran WHEN a check asks for it THEN the result of that run is returned and no source starts

### OCR-B5 A clean workspace at a commit asks the source once

WHEN a call that OCR-B3 and OCR-B4 leave to a source finds the workspace clean ([CHK-B10](check-contract-and-command-runs.spec.md)) at a head commit and a bound above 0 (OCR-B7), and a source that OSO-B4, OSO-B5 and OSO-B12 admit, THE engine SHALL start the source once for the call.

- GIVEN a clean workspace at a commit, a source and the setting on WHEN a check asks for the command with reuse THEN the source starts once
- GIVEN the same call made by two units one after the other, the first answered by the source WHEN the second asks THEN the source has started once in all (OCR-B12)

### OCR-B6 A workspace that is not clean, or no seconds to spare, leaves a call not asked

WHEN a call that OCR-B3 and OCR-B4 leave to a source finds the workspace not clean (CHK-B10) or finds no bound above 0 (OCR-B7) THE engine SHALL leave the call `not asked` (OCR-B16), starting no source for it.

- GIVEN a tracked file changed, a file staged, a tracked file marked assume-unchanged or skip-worktree, or an untracked file that git does not ignore WHEN the command is asked for with reuse THEN no source starts and the command runs on the machine
- GIVEN 100 s left of the check's limit and a recorded duration of 80 s, which shows a need of 100 s WHEN the command is asked for with reuse THEN no source starts and the entry holds `not asked`

### OCR-B7 The seconds a source may take are counted against the check's limit

WHEN a call is left to a source THE engine SHALL bound the source's seconds to the smaller of the declaration's `bound_s` and the seconds left of the check's limit (CHK-B10) less the larger of the command's minimum start ([CHK-B12](check-contract-and-command-runs.spec.md)) and the seconds its recorded duration shows it needs ([CLRD-B1](command-limit-from-recorded-durations.spec.md)), ending the source with its process tree at the bound.

- GIVEN `bound_s` 600, 100 s left of the check's limit and a recorded duration of 20 s, which shows a need of 25 s WHEN the source starts THEN it is ended at 75 s
- GIVEN `bound_s` 600, 100 s left, no recorded duration and a minimum start of 10 s WHEN the source starts THEN it is ended at 90 s
- GIVEN a check limit of 90 s, `bound_s` 15 and a source that never answers WHEN the check asks for the command THEN the source is ended at 15 s, the command then runs on the machine, the check returns inside its limit and the limit has not moved

### OCR-B8 The source is started with the command, the commit and the seconds

WHEN the engine asks a source (OCR-B5) THE engine SHALL start the declaration's `command` as CHK-B12 starts a command, in the base layout (OSO-B8), with `TEMPERGRAPH_OUTSIDE_COMMAND`, `TEMPERGRAPH_OUTSIDE_COMMIT`, `TEMPERGRAPH_OUTSIDE_TREE` and `TEMPERGRAPH_OUTSIDE_SECONDS` in its environment, holding the command's text (its words, led by `cd` into its folder if it has one), the full id of the head commit, the id of that commit's tree and the bound rounded down to whole seconds.

- GIVEN `cd sub && make test -j 4` asked for at commit C with tree T and a bound of 90.6 s WHEN the source starts THEN its environment holds that text, C, T and 90
- GIVEN a source whose `command` OSO-B5 refuses or whose program the machine lacks WHEN the call asks THEN no process starts and the call is `unavailable` (OCR-B16)

### OCR-B9 A source answers in one JSON line

WHEN a source ends with the exit code 0 within its bound THE engine SHALL read as its answer the last line of its output, standard output and standard error together, that is not blank: one JSON object that holds `commit` (a full commit id), `command` (text), `finished` (true or false), `exit_code` (a whole number or null), `seconds` (a number of at least 0), `tail` (text) and `output` (text), ignoring any other field.

- GIVEN a source that prints progress lines and then the answer line WHEN it ends with 0 THEN the answer is read from the last line
- GIVEN an answer with a field the engine does not know WHEN it is read THEN that field is ignored
- GIVEN an answer with no `seconds`, with a `seconds` that is a text, with a `commit` that is not a full commit id, or a last line that is not JSON WHEN it is read THEN the call is `unreadable` (OCR-B16)

### OCR-B10 An answer is used only when it is tied to the tree

WHEN an answer is read THE engine SHALL use it only when its `command` is the text the source was handed (OCR-B8), it states `finished` true with a whole-number `exit_code`, it names a commit of the repository whose tree equals the workspace's tree in every path the call does not leave out (CRR-B3), that commit is the commit the source was handed, and no file or commit the call's key holds ([CRR-B1](command-run-reuse.spec.md)) changed while the source worked.

- GIVEN a head commit made by amending another, or with another message WHEN an answer names that commit THEN it is used, and an answer that names the commit the amend replaced, whose tree is the same, is not used
- GIVEN a call that leaves out `notes.md` and an answer that names a commit differing from the head commit only in `notes.md` WHEN it is read THEN it is not used, and it is not used when the commit differs in another path as well
- GIVEN an answer that names another command, states `finished` false or no exit code, names a commit the repository does not hold, or comes after the source edited a file of the tree WHEN it is read THEN it is not used

### OCR-B11 A used answer is the command's run, marked reused

WHEN an answer is used THE engine SHALL return it as the command's run, with the command's own `argv`, `prefix`, `cwd` and `python_path`, the answer's `exit_code`, its `seconds` as `duration_s`, its `tail`, `finished` true, `reused` true, the declaration's `name` as `source` and a file at `output_path` that holds its `output`.

- GIVEN an answer with exit code 0 that reports 540 s, with last lines and output lines WHEN the check asks for the command THEN its run reads that exit code, a `duration_s` of 540, those last lines and the declaration's name as `source`, its `output_path` file holds the output lines, and no process of the command has started
- GIVEN an answer with exit code 1 and failing lines in its output WHEN the check asks THEN the run is finished, `ran_and_failed` ([CRR-B11](command-run-reuse.spec.md)) is yes and the failing lines are in the file at `output_path`

### OCR-B12 A used answer is stored and answers the same tree

WHEN an answer is used THE engine SHALL store its run as [CHK-B13](check-contract-and-command-runs.spec.md) stores a run, so that every later call of the thread for the same command under the same key ([CRR-B1](command-run-reuse.spec.md)) is answered with that run, `reused` true and `source` named, and no source is started ([OVR-B7](overview.spec.md)).

- GIVEN an answer used for a call WHEN another unit, attempt or visit of the thread asks for the same command under the same key THEN the run is returned with `reused` true and `source` named, and the source has started once in all
- GIVEN that stored run WHEN a tracked file is changed or a file that git does not ignore is added, the change is committed and the command is asked for THEN the source is started for the changed tree
- GIVEN an answer whose exit code the command's prefix lists in `no_reuse_exit_codes` WHEN it is used THEN it is returned and not stored
- GIVEN a file of a git-untracked kind that is in the workspace when the call begins and gone when the source is asked, and an answer used for the tree without it WHEN the file is back and the command is asked for THEN the stored run is not returned and the source is started again

### OCR-B13 What is not used leaves the call to the machine

WHEN a source cannot be started, is ended at its bound, ends with a code other than 0, prints no line, or gives an answer that is not used THE engine SHALL leave the call to the machine: the command runs as it runs with no source ([CHK-B12](check-contract-and-command-runs.spec.md), [TRN-B1](command-turns.spec.md)), and nothing of the answer is returned or stored.

- GIVEN a source that is not installed, one that exits 1 after printing a passing answer, one that prints nothing and one that does not answer within its bound WHEN the check asks for a command that fails on the machine THEN each call returns the failing run that the machine made, the check raises no error and no row names a passing answer
- GIVEN an answer of a pass for a commit whose tree is not the workspace's WHEN the check asks for a command that fails on the machine THEN the check's result rests on the failing run of the machine
- GIVEN a source that ends with the code 0 within its bound and prints an answer that OCR-B10 uses WHEN the check asks for the command THEN the call is not left to the machine and its run is the one of OCR-B11

### OCR-B14 A source's own process is no command of the check and takes no turn

WHEN the engine starts a source THE engine SHALL take no turn of the machine for it, write no `turn_wait` record ([TRN-B1](command-turns.spec.md), [TRN-B15](command-turns.spec.md)) and leave no run, row or `check` entry for its own process, whether or not the command asked or the source's own command is long ([TRN-B25](command-turns.spec.md), [TRN-B27](command-turns.spec.md)) and whichever run holds the turn.

- GIVEN a command the repository declares long, another run holding the turn and a source that answers WHEN the check asks for the command THEN the run is returned with no wait and the run log holds no `turn_wait` record for it
- GIVEN a source whose own command begins with a prefix the repository declares long WHEN the source starts THEN no turn is taken and the check's record lists one entry for the command asked and none for the source
- GIVEN a source that does not answer for that command WHEN the command then runs on the machine THEN it takes the turn as TRN-B1 says

### OCR-B15 A run a source answered is no record of the machine's seconds

WHEN the engine reads the thread's runs of a command to decide whether it is long ([TRN-B25](command-turns.spec.md)), whether it is heavy ([LTG-B8](commands-left-to-the-gate.spec.md)) or what its recorded duration is ([CLRD-B2](command-limit-from-recorded-durations.spec.md)) THE engine SHALL read the runs the machine made, whatever came of a source for them (OCR-B16), and none that a source answered.

- GIVEN a command the repository does not declare long, 1,000 s that it can be given, the default `command_turn_short_share` and `self_check_defer_share`, and a stored run that a source answered after 900 s WHEN the command is about to start on the machine THEN it is neither long nor heavy
- GIVEN a finished run of the command on the machine of 40 s and a stored run that a source answered after 900 s WHEN its recorded duration is read THEN it is 40 s, and with the answered run alone it has none
- GIVEN a run that the machine made for 900 s after a source was `unavailable`, with the same limits WHEN the command is about to start and its recorded duration is read THEN it is long and heavy and its recorded duration is 900 s

### OCR-B16 What came of a source is one word of a closed list

WHEN the engine names what came of a source for a call THE engine SHALL use the first that applies of `no base commit` (OSO-B2), `source program changed` (OSO-B4), `not asked` (OCR-B6), `no base layout` (OSO-B12), `unavailable` (it did not start, ended at its bound, exited non-zero or printed no line), `unreadable` (OCR-B9), `other command`, `not finished`, `commit unknown`, `tree differs`, `other commit` and `changed while asked` (OCR-B10, in order), else `answered`, and no other word.

- GIVEN an answer that names another command and a commit whose tree differs WHEN the word is chosen THEN it is `other command`
- GIVEN answers that name the commit an amend replaced, whose tree is the head commit's, a commit the repository lacks and a commit whose tree differs WHEN the words are chosen THEN they are `other commit`, `commit unknown` and `tree differs`
- GIVEN a source ended at its bound, whatever it printed WHEN the word is chosen THEN it is `unavailable` and holds none of the source's own text

### OCR-B17 The run, its row and its entry name the source and what came of it

WHEN a call that OCR-B3 and OCR-B4 leave to a source returns, or a stored run that a source answered is returned, THE engine SHALL give the run, its stored row and its `check` entry ([CRR-B6](command-run-reuse.spec.md), [EVT-B12](run-events.spec.md)) `source` (the declaration's `name`), `outside_result` (OCR-B16) and, when a source was started, `commit_asked` (the full id handed to it) and, for an answer used, `reported_s` (its `seconds`).

- GIVEN an answer used WHEN the entry is read THEN it holds `source`, `commit_asked`, `outside_result` `answered` and `reported_s`, and no field holds a line of the answer
- GIVEN a source that did not answer and a command that then ran on the machine WHEN the entry is read THEN it holds `source`, `commit_asked`, `outside_result` `unavailable` and the state `run`
- GIVEN a call that was `not asked` WHEN the entry is read THEN it holds `source` and `outside_result` `not asked` and no `commit_asked`

### OCR-B18 The text of an answer is scrubbed before it is kept

WHEN an answer is used THE engine SHALL pass its `tail` and `output` through the scrubber before it keeps either ([SEC-B8](security.spec.md)), so that a secret in the answer is in none of the run's `tail`, the file at `output_path`, a stored row, the run log and the text the engine publishes ([SEC-B9](security.spec.md)).

- GIVEN an answer whose `tail` and `output` hold a string shaped like an API key WHEN it is used THEN the string is in none of the run's `tail`, the file at `output_path`, the stored row, the `check` record, the rest of the run log and the text the run publishes
- GIVEN a scrubber that raises WHEN an answer is used THEN the text is replaced by the fixed word of SEC-B8 and the check goes on

### OCR-B19 A run the machine made is reused whatever came of a source for it

WHEN a call asks for a command whose stored run the machine made for an earlier call that OCR-B3 and OCR-B4 left to a source THE engine SHALL answer the call with that run as with any stored run of the machine ([CHK-B13](check-contract-and-command-runs.spec.md)), whether or not outside results are switched on and whether or not the command has a source.

- GIVEN a command that ran on the machine because its source was `unavailable`, and a later run of the thread with the setting off WHEN the same command is asked for on the same tree with reuse THEN the stored run is returned with `reused` true, no process starts and neither the run nor its entry names a source
- GIVEN the same stored run, the setting on and the source declared WHEN the command is asked for on the same tree with reuse THEN the stored run is returned and no source starts (OCR-B4)

## Acceptance criteria

- OCR-AC1 (OCR-B1, OCR-B2): An entry of the form of OCR-B1 in the base commit's file gives its prefix a source in a fixture repository, also for a command led by a `cd` into a folder and for the longest of two prefixes; an entry whose `bound_s` is 0 or a text, whose `name` holds a capital letter or a space or that lacks `command`, and a file whose `schema_version` is 2 or that is not JSON, give no source; `run.outside_results` is `false` when no layer sets it, `--set run.outside_results=true` is accepted and `--set run.outside_results=maybe` is refused `setting_value` before any spend ([RST-B32](run-settings-and-overrides.spec.md))
- OCR-AC2 (OCR-B3): With a fake source that counts its starts, a fixture repository that declares no source, one that declares a source for another prefix, one whose declaration cannot be read as a source and one with a declaration and `run.outside_results` off each leave the count at 0, write no file for the source and give no run, stored row or `check` entry a field that names a source, and a stored run that a source answered is not returned when the setting is off in a later run of the thread
- OCR-AC3 (OCR-B4, OCR-B6): The fake source's count stays 0 for a preview, a call at the base, a call at the base with an overlay, a call with `reuse=False` and a call answered by a stored run or a run alone, and stays 0 with the word `not asked` for a workspace with a changed tracked file, a staged file or an untracked file that git does not ignore and for a call with no seconds above the command's need
- OCR-AC4 (OCR-B5, OCR-B8, OCR-B9): The fake source starts once for a call in a clean workspace at a commit, through the check launch site and no other ([SEC-B7](security.spec.md)), with the four variables of OCR-B8 holding the command's text, the head commit's id, its tree's id and the bound rounded down to whole seconds; its answer is read from the last line of its output that is not blank when progress lines come before it, an unknown field is ignored, and an answer with a field missing or of the wrong type, a `commit` that is not a full commit id, or no JSON line, is `unreadable`
- OCR-AC5 (OCR-B7): With a check limit of 90 s in a fixture and a source that never answers, the source is ended at its bound, the check returns inside the limit with no worker ended at it and its limit has not moved; with a recorded duration of 20 s the bound leaves 25 s of the seconds left, with no recorded duration it leaves the command's minimum start, and a command whose recorded duration shows a need of all the seconds left is not asked
- OCR-AC6 (OCR-B10, OCR-B16): With one fake source and a variant for each, an answer that names a commit with a different tree, one that names a commit the repository does not hold, one that names another commit whose tree is the head commit's, one that names another commit that differs from the head commit only in a path the call leaves out, another command, `finished` false, no exit code, or comes after the source edited a file of the tree is never returned, never stored and never reused and the command runs on the machine, the `check` entry holding `tree differs`, `commit unknown`, `other commit`, `other commit`, `other command`, `not finished`, `not finished` and `changed while asked`; an answer that names the head commit the source was handed is used, also when that commit is an amended commit or has another message, and an edit of a file that the call leaves out while the source runs leaves it used
- OCR-AC7 (OCR-B11): The run of a call that a fake source answers with exit code 0 reads that exit code, the answer's `seconds` as `duration_s`, the answer's last lines, `finished` true, `reused` true and `source` the declaration's name, its `output_path` file holds the answer's output lines and no process of the command was started; an answer with exit code 1 and failing lines gives a run for which `ran_and_failed` ([CRR-B11](command-run-reuse.spec.md)) is yes and whose failing lines are in that file
- OCR-AC8 (OCR-B12): After a fake source answers, a call of the same thread for the same command under the same key from another unit, attempt or visit returns the run with `reused` true and `source` named while the fake's count of starts stays 1, a re-run gate gets the same result (OVR-B7), a call after a change that is committed to a tracked file or an added file that git does not ignore starts the source for the changed tree, and an answer whose exit code the prefix lists in `no_reuse_exit_codes` is returned and not stored, and an answer for a tree that differed from the tree the call began with is not returned for that first tree
- OCR-AC9 (OCR-B13): A fake source that is not installed, one that exits 1 after printing a passing answer, one that prints nothing, one that does not answer within its bound and one that ends at once with a non-zero code and prints nothing each leave the command to run on the machine, the check raises no error and the gate's verdict is the one the run on the machine gives, so that a source that says a pass for a tree that is not the workspace's passes no gate
- OCR-AC10 (OCR-B14, OCR-B15): For a command the repository declares long with another run holding the turn, a call that a fake source answers returns with no wait and no `turn_wait` record, also when the source's own command begins with a prefix the repository declares long, and the check's record lists no entry for the source; a command that a source answered twice in turn, each time after more than `command_turn_short_share` and `self_check_defer_share` times the seconds it can be given, is neither long nor heavy when it is next started on the machine; a recorded duration is read from no run that a source answered; and a run the machine made after a source did not answer is read for the recorded duration, for whether the command is long and for whether it is heavy, as any run of the machine is
- OCR-AC11 (OCR-B16, OCR-B17): The `check` entry of a command a fake source answered holds `source`, `commit_asked`, `outside_result` `answered` and `reported_s`; that of a command whose source did not answer holds `source`, `commit_asked` and the word of its case; that of a `not asked` or `no base layout` call holds `source`, that word as `outside_result` and no `commit_asked`; no entry holds a word outside the list of OCR-B16 or a line of an answer; and the entry of a call with no source holds none of the four fields ([CRR-B6](command-run-reuse.spec.md))
- OCR-AC12 (OCR-B18): A string shaped like an API key planted in the `tail` and in the `output` of a fake source's answer is, after the run, in none of the run's `tail`, the file at `output_path`, the thread's `command_runs.jsonl`, the run log with its `check` record and the text the run publishes ([SEC-B9](security.spec.md)), and an answer is kept with the fixed word of SEC-B8 in place of its text when the scrubber raises
- OCR-AC13 (OCR-B19): After a fake source gave no answer and the machine ran the command, a call of the same thread for the same command on the same tree made with `run.outside_results` off, and one made with it on and the source declared, each return that run with `reused` true, start no process of the command and no source (the fake's count of starts stays 1), and name no source in the run or in its `check` entry
- OCR-AC14 (OCR-B10, OCR-B12): A fake source's answer for a command that names a branch is `changed while asked` when the branch moves while the source works, and an answer stored before the branch moved is not returned after it

