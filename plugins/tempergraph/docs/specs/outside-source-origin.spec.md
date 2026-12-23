# Outside source origin

## Purpose

A gate never passes on a command that did not run on the tree it judges, so the source of a command's result is the base commit's declaration and program, not the step's: nothing the run's own steps write decides whether an outside source is asked, which source it is, which program answers or what that program loads. This spec owns where a source's declaration is read from, what is checked of its program before it starts, the base layout (a folder of the base commit's files, outside the workspace, that a source starts in), what of the workspace a source is handed, the operator's setting for the folders of programs outside the repository, and what a call's `check` entry says when the run has no base commit, the base layout cannot be made or the workspace declares another source than the base commit does. A call is open to a source when a check makes it in the workspace, not as the preview, with reuse, while outside results are switched on, and no run stored earlier in the thread answers it (OCR-B2, OCR-B4). The form of a declaration, what a source is asked and answers, the tie of an answer and the closed list of words are in `outside-command-results.spec.md`. Operators and the people who read what a check ran depend on it.

## Depends on

- `outside-command-results.spec.md`: the form of a declaration (OCR-B1), the setting for outside results (OCR-B2), the calls that ask no source (OCR-B4, OCR-B6), the variables a source is handed (OCR-B8), the words of a call's record (OCR-B16)
- `check-contract-and-command-runs.spec.md`: the environment a command starts with (CHK-B12)
- `workspace-and-concurrency.spec.md`: the state root (WSP-B8)
- `command-run-reuse.spec.md`: the entry of a command in the `check` record (CRR-B6)
- `run-detail-document.spec.md`: the commands of an attempt's check (RDD-B25)
- `run-settings-and-overrides.spec.md`: layers (RST-B22), refusals before spend (RST-B32)
- `worktree-mode.spec.md`: a run's base commit (WTR-B24)
- Outside: git: whether a commit exists, the bytes of a file at a commit and a checkout of a commit into a new folder, which writes nothing in the repository
- Outside: the programs an operator installs outside the repository

## Does not own

- The form of a declaration, the four variables a source is handed, what it answers, the tie of an answer and the closed list of words: `outside-command-results.spec.md`
- How a command is resolved against an allow list, the checkout of the base commit that a check's command at the base runs in and its removal when the check ends: `check-contract-and-command-runs.spec.md`
- How far a command run at the base is kept apart from the workspace: `command-run-overlay.spec.md`
- How a run setting is layered and refused: `run-settings-and-overrides.spec.md`
- How a run's base commit is chosen and recorded: `worktree-mode.spec.md`

## Behaviours

### OSO-B1 The declaration of a source is the base commit's

WHEN a call open to a source asks for a command THE engine SHALL take its outside source (OCR-B1) from the `tempergraph.commands.json` that the run's base commit (WTR-B24) holds, and never from the workspace's copy of that file.

- GIVEN a base commit that declares a source for `make test` and a later commit of the run that changes or removes that declaration WHEN `make test` is asked for THEN the source is the one the base commit declares
- GIVEN a base commit that declares no source and a later commit of the run that declares one for `make test` WHEN `make test` is asked for THEN no source starts and the command runs on the machine
- GIVEN a base commit that lacks the file, or holds one that is not JSON or has a `schema_version` of 2, and a workspace file that declares a source WHEN a command is asked for THEN no source starts
- GIVEN a replace ref that a step wrote, which makes git serve another commit for the base id, WHEN a command is asked for THEN the declaration and the program are those the base commit holds, read without replace refs

### OSO-B2 A run with no base commit asks no source

WHEN a call open to a source is made in a run whose base commit is empty or names no commit that the repository holds, and the workspace's `tempergraph.commands.json` declares a source for the command (OCR-B1), THE engine SHALL leave the call `no base commit` (OCR-B16), starting no source for it.

- GIVEN a run in place, or outside git, and a source declared for `make test` in the workspace WHEN `make test` is asked for THEN no source starts, the command runs on the machine and its entry holds `source`, `outside_result` `no base commit` and no `commit_asked`
- GIVEN a base commit that the repository does not hold, and the same declaration WHEN `make test` is asked for THEN its entry holds `outside_result` `no base commit`
- GIVEN a run in place and no declaration for `make test` WHEN it is asked for THEN its entry holds none of the outside fields

### OSO-B3 A workspace declaration that is not the base commit's is named

WHEN a call open to a source is made in a run that has a base commit and the entry that OCR-B1 selects for the command from the workspace's `tempergraph.commands.json` is not the one it selects from the base commit's, because one is missing or `prefix`, `command`, `name` or `bound_s` differ, THE engine SHALL give the call's `check` entry (CRR-B6) the field `declaration_differs` with the value `true`.

- GIVEN a base commit that declares no source for `make test` and a workspace that declares one WHEN `make test` is asked for THEN the entry holds `declaration_differs` `true` and no source starts
- GIVEN a source declared for `make test` at the base commit and a later commit of the run that gives the entry another `bound_s` WHEN `make test` is asked for THEN the entry holds `declaration_differs` `true` and the source starts with the base commit's bound
- GIVEN the same entry for `make test` in both files and a workspace entry for another prefix that the base commit lacks WHEN `make test` is asked for THEN the entry holds no `declaration_differs`

### OSO-B4 A program of the base commit starts only unchanged

WHEN the `command` of a declared source has a word that names a file of the base commit, read as a path relative to the workspace, THE engine SHALL start the source only when every such file holds the same bytes in the workspace as in the base commit and no word names a path that the workspace holds and the base commit lacks, and otherwise leave the call `source program changed` (OCR-B16).

- GIVEN a source whose command is `python3 fake.py` and a `fake.py` with the same bytes in the workspace and in the base commit WHEN the command is asked for THEN the source starts
- GIVEN the same source and a later commit of the run that changes `fake.py` WHEN the command is asked for THEN no source starts, the entry holds `outside_result` `source program changed` and the command runs on the machine
- GIVEN the same source and a `fake.py` that is changed and not committed, or deleted, WHEN the command is asked for THEN the entry holds `outside_result` `source program changed`
- GIVEN a source whose command is `python3 later.py fake.py`, a base commit that lacks `later.py` and a later commit or workspace file that creates it, WHEN the command is asked for THEN the entry holds `outside_result` `source program changed` and the command runs on the machine

### OSO-B5 A program outside the repository lies in a folder the operator names

WHEN the `command` of a declared source begins with an absolute path or has no word that names a file of the base commit THE engine SHALL start the source only when its first word is an absolute path that, symbolic links followed, lies inside a folder that `run.outside_program_folders` names and outside the workspace and the main checkout, and otherwise leave the call `unavailable` (OCR-B16).

- GIVEN a source whose command is `/opt/outside/ask-source` and a setting that names `/opt/outside` WHEN the command is asked for THEN the source starts
- GIVEN the same command and an empty setting, a setting that names only `/srv/other`, or a program whose symbolic links lead into the workspace WHEN the command is asked for THEN no source starts, the entry holds `outside_result` `unavailable` and the command runs on the machine
- GIVEN a source whose command is `make outside`, which names no file of the base commit, WHEN the command is asked for THEN the entry holds `outside_result` `unavailable`, whatever the setting names

### OSO-B6 Only the declaration admits a source's command

WHEN the engine decides whether the `command` of a declared source may start THE engine SHALL decide it by the base commit's declaration (OSO-B1), OSO-B4 and OSO-B5 alone, so that no prefix of the check's allow list, no `@repository` and no entry that a file lists under `commands` admits or refuses it.

- GIVEN an allow list that holds `@repository` and a bare `python3`, a workspace file that lists `python3 other.py` under `commands` and declares it as the source, and a base commit that declares no source WHEN the command is asked for THEN no source starts and the command runs on the machine
- GIVEN an allow list that holds only the command asked and a base commit that declares `python3 fake.py` as the source, with `fake.py` unchanged, WHEN the command is asked for THEN the source starts

### OSO-B7 The operator names the folders of programs outside the repository

WHEN the settings catalog is read THE engine SHALL hold at scope `run` the key `outside_program_folders`, a list of absolute folder paths with no `..` segment, default the empty list, which a settings file or a profile sets and the flag layer overrides like every run key (RST-B22).

- GIVEN no layer sets `run.outside_program_folders` WHEN a run starts THEN its value is the empty list
- GIVEN `--set` with a list that holds `/opt/outside` WHEN it is validated THEN it is accepted
- GIVEN a value that holds `tools/bin`, a path with a `..` segment, or a number WHEN it is validated THEN it is refused `setting_value` before any spend (RST-B32)

### OSO-B8 A source starts in a base layout

WHEN the engine starts a source THE engine SHALL start it in a base layout, in the folder that the workspace's folder has in the repository: a tree outside the workspace and the repository's top folder that holds every file of the base commit as the base commit holds it, no file that only the workspace holds and no file the base commit lacks that names the workspace.

- GIVEN a source `python3 fake.py` whose program imports a standard-library module and reads a helper module the command does not name, and a step that made a file named like the library module (committed, staged, left unstaged or hidden by the repository's local exclude file), changed the helper and left a compiled-cache file beside the program, WHEN the command is asked for THEN the program imports the library's module, reads the base commit's bytes of the helper, its start folder holds no cache file of the step and the call is answered as the base commit's program answers it
- GIVEN a run in a worktree and `cd sub && make test` asked for WHEN the source starts THEN its start folder lies in a base layout outside the workspace, in the folder that the workspace's folder has in the repository, not `sub`
- GIVEN a run in place, whose state root (WSP-B8) lies inside its workspace, WHEN a command is asked for THEN no source starts, because no tree outside the workspace can be laid out for it (OSO-B12)
- GIVEN a base layout whose place the run's folder holds as a link, or whose place lies inside the workspace or the repository's top folder WHEN a command is asked for THEN no source starts and the call is `no base layout`

### OSO-B9 A run makes its base layout once

WHEN a source is about to start in a run whose state root lies outside its workspace and the repository's top folder THE engine SHALL use for it the one base layout that the run's base commit has, making it when the run holds none, in the folder `outside` of the state root (WSP-B8), in subfolders named for the run's workflow, its task id and the base commit's id.

- GIVEN a run in a worktree and a gate that asks for three commands that have sources, two of them from two units at once WHEN the sources start THEN one base layout has been made in all, in the state root's folder `outside`
- GIVEN outside results switched off, a call that asks no source (OCR-B4), a call that is `not asked` (OCR-B6) or a run in place, whose state root lies inside its workspace, WHEN the run goes on THEN no base layout is made
- GIVEN a check ended at its limit while the base layout was being made WHEN the next call starts a source THEN it starts in a base layout that holds every file of the base commit

### OSO-B10 A base layout changes nothing in the workspace or the repository

WHEN the engine makes a base layout THE engine SHALL write nothing in the workspace and leave in the repository no worktree entry, branch, ref or changed file for it.

- GIVEN a workspace with a commit and an uncommitted edit since the base WHEN a base layout is made THEN the bytes of every file of the workspace and the repository's worktree list, branch list, refs and status are the same before and after
- GIVEN a base layout that cannot be finished WHEN the attempt ends THEN the repository holds nothing of it

### OSO-B11 A base layout is removed when its run ends

WHEN a run finishes, is stopped or fails THE engine SHALL remove the base layout made for it.

- GIVEN a run that made a base layout WHEN it finishes, is stopped or fails THEN the folder of the base layout is gone
- GIVEN a paused run that made a base layout WHEN it is resumed THEN its next source starts in that base layout and no other is made
- GIVEN a run whose engine process was killed after it made a base layout WHEN the run is resumed and ends THEN no base layout of the run is left

### OSO-B12 A call whose base layout cannot be made asks no source

WHEN a call that OSO-B4 and OSO-B5 admit finds that the base commit's files cannot be laid out, or that the run's state root lies inside its workspace or the repository's top folder, THE engine SHALL leave the call `no base layout` (OCR-B16), starting no source.

- GIVEN a run in a worktree, a file where the folder `outside` of the state root belongs and a source declared for `make test` WHEN `make test` is asked for THEN no source starts, the command runs on the machine and its entry holds `source`, `outside_result` `no base layout` and neither `commit_asked` nor `isolation`
- GIVEN a run in place, whose state root lies inside its workspace, and the same declaration WHEN `make test` is asked for THEN no source starts, the command runs on the machine and its entry holds the same fields
- GIVEN the same file and a run with no base commit or outside git, or a command that OSO-B5 refuses, WHEN it is asked for THEN the word is `no base commit` (OSO-B2) or `unavailable`

### OSO-B13 A source is handed nothing of the workspace but the four variables and the base layout

WHEN the engine starts a source THE engine SHALL hand it of the workspace and the run only the four variables of OCR-B8 and the base layout, its environment being the one CHK-B12 gives a command less every variable whose value, symbolic links followed, names the workspace or a place inside it and less every entry that names such a place in a variable that lists paths.

- GIVEN an engine environment whose `PYTHONPATH` lists a folder of the workspace and then a folder outside it, and whose `PATH` begins with a folder of the workspace WHEN a source prints its environment THEN its `PYTHONPATH` lists only the outside folder and its `PATH` lists no folder of the workspace
- GIVEN a variable whose whole value is the workspace's folder and a variable that names a folder beside it whose name begins with the workspace folder's name WHEN a source prints its environment THEN the first is absent and the second is as the engine holds it
- GIVEN the four variables of OCR-B8 WHEN a source prints its environment THEN it holds them

### OSO-B14 A program outside the repository is the operator's own and is not compared

WHEN the command of a declared source begins with an absolute path that OSO-B5 admits THE engine SHALL start that program as the operator's own, comparing it with no file of the base commit or the workspace.

- GIVEN an admitted program whose bytes differ from one call to the next WHEN each call asks for its command THEN each source starts, in a base layout
- GIVEN the same command with a later word that names a file of the base commit that a step changed WHEN the command is asked for THEN the call is `source program changed` (OSO-B4), for that file alone

### OSO-B15 The record says that a source started in a base layout

WHEN a call returns THE engine SHALL give its run, its stored row and its `check` entry (CRR-B6) the field `isolation` with the word `base layout` when the source's process was started, and none when it was not, and never a path or a line of a file of the base layout.

- GIVEN a source that answered WHEN the entry is read THEN it holds `isolation` `base layout` and no field holds a path or a line of a file
- GIVEN a source that gave no answer and a command that then ran on the machine WHEN the entry is read THEN it holds `isolation` `base layout` and the state `run`
- GIVEN a call left `no base layout`, `not asked`, `no base commit` or `source program changed` WHEN the entry is read THEN it holds no `isolation`

## Acceptance criteria

- OSO-AC1 (OSO-B1): In a fixture repository whose base commit declares a source, a later commit that changes the declaration, removes it or adds an entry for another prefix leaves the source the base commit declares; with a base commit that declares nothing, lacks the file, or holds a file that is not JSON or has a `schema_version` of 2, a later commit that declares a source starts no source, the command runs on the machine and the gate's verdict is the machine's; a replace ref a step wrote changes none of it
- OSO-AC2 (OSO-B2): With a source declared in the workspace's file only, a call in a run in place, in a run outside git and in a run whose base commit the repository does not hold starts no source, the command runs on the machine and the `check` entry holds `source`, `outside_result` `no base commit` and no `commit_asked`; a call for a command with no declaration in such a run holds none of the outside fields
- OSO-AC3 (OSO-B3): The `check` entry of a command holds `declaration_differs` `true` when its declaration was added, changed or removed in the workspace since the base commit and holds none when the two entries are equal or only the entry of another prefix differs, and the attempt's `check` in the run detail document ([RDD-B25](run-detail-document.spec.md)) holds the entries with that field
- OSO-AC4 (OSO-B4): A source whose command names a script of the base commit starts while the script holds the base commit's bytes; after a commit that changes the script, a change left uncommitted, the script's deletion or a path of the command that the base lacks and the workspace holds it starts no source, the command runs on the machine and the entry's `outside_result` is `source program changed`
- OSO-AC5 (OSO-B5): A source whose command is the absolute path of a program under a folder that `run.outside_program_folders` names starts; with an empty setting, a setting that names another folder, a path whose symbolic links lead into the workspace or the main checkout, or a command that names no file of the base commit and begins with a word that is no absolute path, no source starts, the entry's `outside_result` is `unavailable` and the command runs on the machine
- OSO-AC6 (OSO-B6): With an allow list that holds `@repository`, one that holds a bare `python3` and one that holds only the command asked, a commit of the run that declares a source and adds a script that prints a passing answer, on a base commit that declares none, starts no source, the machine runs the command and the gate's verdict is the machine's; with an allow list that holds only the command asked, a source that the base commit declares starts while its script is unchanged
- OSO-AC7 (OSO-B7): `run.outside_program_folders` is the empty list when no layer sets it, `--set` accepts a list of absolute folders, and a relative path, a path with a `..` segment or a value that is no list is refused `setting_value` before any spend ([RST-B32](run-settings-and-overrides.spec.md))
- OSO-AC8 (OSO-B8): With a fake source `python3 fake.py` in a scratch repository, a step's file named like a standard-library module that the program imports, committed, staged, unstaged or hidden by the local exclude file, leaves the answer as the base commit's program gives it; a helper or data file of the base commit that a step changed is read with the base commit's bytes; a compiled-cache file a step left beside the program is not in the start folder; no file under the start folder that the base commit lacks names the workspace; and a command led by `cd`, in a run in a worktree, starts in the folder that the workspace's folder has in the repository; in a run in place, whose state root lies inside its workspace, no source starts; a link at the layout's place leads to no layout
- OSO-AC9 (OSO-B9): With a fake source and a count of base layouts made, three commands asked in one run in a worktree, two of them from two units at once, make one base layout in the state root's folder `outside`; a run with outside results off, a call that asks no source, a call `not asked` and a run in place, whose state root lies inside its workspace, make none; and a check ended while the base layout was being made leaves the next source a base layout that holds every file of the base commit
- OSO-AC10 (OSO-B10): After a base layout is made in a scratch repository with an uncommitted edit, every file of the workspace holds the bytes it held and the repository's worktree list, branch list, refs and status are the same before and after, also after a base layout that could not be finished
- OSO-AC11 (OSO-B11): After a fixture run finishes, is stopped or fails, and after a resumed run whose first process was killed ends, no folder of its base layout is left; after a pause the folder is there and the resumed run's next source starts in it with no other made
- OSO-AC12 (OSO-B12): With a file where the folder `outside` of the state root belongs, or in a run in place whose state root lies inside its workspace, a call whose source OSO-B4 and OSO-B5 admit starts no source, the command runs on the machine, the gate's verdict is the machine's and the entry holds `source`, `outside_result` `no base layout` and neither `commit_asked` nor `isolation`; with the same file a call in a run with no base commit holds `no base commit` and a call that OSO-B5 refuses holds `unavailable`
- OSO-AC13 (OSO-B13): A fake source that prints its environment, started while the engine's `PYTHONPATH` lists a folder of the workspace and a folder outside it, its `PATH` begins with a folder of the workspace and a variable's whole value is the workspace's folder, prints the outside folder alone in `PYTHONPATH`, no folder of the workspace in `PATH`, no such variable, a variable that names a folder beside the workspace as the engine holds it and the four variables of OCR-B8
- OSO-AC14 (OSO-B14): A fake source whose command is the absolute path of a program under a named folder, whose bytes differ from one call to the next, starts at each call in a base layout; the same command with a later word that names a changed file of the base commit leaves the call `source program changed`
- OSO-AC15 (OSO-B15): The run, stored row and `check` entry of a call whose source's process started, answered or not, hold `isolation` `base layout`; those of a call left `no base layout`, `not asked`, `no base commit` or `source program changed` hold none; and no field of either holds a path or a line of a file
