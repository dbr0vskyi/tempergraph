# Outside source origin

## Purpose

A gate never passes on a command that did not run on the tree it judges, so the source of a command's result is the base commit's declaration and program, not the step's: nothing the run's own steps write decides whether an outside source is asked, which source it is or which program answers. This spec owns where a source's declaration is read from, what is checked of its program before it starts, the operator's setting for the folders of programs outside the repository, and what a call's `check` entry says when the run has no base commit or the workspace declares another source than the base commit does. A call is open to a source when a check makes it in the workspace, not as the preview, with reuse, while outside results are switched on, and no run stored earlier in the thread answers it (OCR-B2, OCR-B4). The form of a declaration, what a source is asked and answers, the tie of an answer and the closed list of words are in `outside-command-results.spec.md`. Operators and the people who read what a check ran depend on it.

## Depends on

- `outside-command-results.spec.md`: the form of a declaration (OCR-B1), the setting for outside results (OCR-B2), the calls that ask no source (OCR-B4), the words of a call's record (OCR-B16)
- `command-run-reuse.spec.md`: the entry of a command in the `check` record (CRR-B6)
- `run-detail-document.spec.md`: the commands of an attempt's check (RDD-B25)
- `run-settings-and-overrides.spec.md`: layers (RST-B22), refusals before spend (RST-B32)
- `worktree-mode.spec.md`: a run's base commit (WTR-B24)
- Outside: git, read only: whether a commit exists and the bytes of a file at a commit
- Outside: the programs an operator installs outside the repository

## Does not own

- The form of a declaration, what a source is handed and answers, the tie of an answer and the closed list of words: `outside-command-results.spec.md`
- How a command is resolved against an allow list: `check-contract-and-command-runs.spec.md`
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

## Acceptance criteria

- OSO-AC1 (OSO-B1): In a fixture repository whose base commit declares a source, a later commit that changes the declaration, removes it or adds an entry for another prefix leaves the source the base commit declares; with a base commit that declares nothing, lacks the file, or holds a file that is not JSON or has a `schema_version` of 2, a later commit that declares a source starts no source, the command runs on the machine and the gate's verdict is the machine's; a replace ref a step wrote changes none of it
- OSO-AC2 (OSO-B2): With a source declared in the workspace's file only, a call in a run in place, in a run outside git and in a run whose base commit the repository does not hold starts no source, the command runs on the machine and the `check` entry holds `source`, `outside_result` `no base commit` and no `commit_asked`; a call for a command with no declaration in such a run holds none of the outside fields
- OSO-AC3 (OSO-B3): The `check` entry of a command holds `declaration_differs` `true` when its declaration was added, changed or removed in the workspace since the base commit and holds none when the two entries are equal or only the entry of another prefix differs, and the attempt's `check` in the run detail document ([RDD-B25](run-detail-document.spec.md)) holds the entries with that field
- OSO-AC4 (OSO-B4): A source whose command names a script of the base commit starts while the script holds the base commit's bytes; after a commit that changes the script, a change left uncommitted, the script's deletion or a path of the command that the base lacks and the workspace holds it starts no source, the command runs on the machine and the entry's `outside_result` is `source program changed`
- OSO-AC5 (OSO-B5): A source whose command is the absolute path of a program under a folder that `run.outside_program_folders` names starts; with an empty setting, a setting that names another folder, a path whose symbolic links lead into the workspace or the main checkout, or a command that names no file of the base commit and begins with a word that is no absolute path, no source starts, the entry's `outside_result` is `unavailable` and the command runs on the machine
- OSO-AC6 (OSO-B6): With an allow list that holds `@repository`, one that holds a bare `python3` and one that holds only the command asked, a commit of the run that declares a source and adds a script that prints a passing answer, on a base commit that declares none, starts no source, the machine runs the command and the gate's verdict is the machine's; with an allow list that holds only the command asked, a source that the base commit declares starts while its script is unchanged
- OSO-AC7 (OSO-B7): `run.outside_program_folders` is the empty list when no layer sets it, `--set` accepts a list of absolute folders, and a relative path, a path with a `..` segment or a value that is no list is refused `setting_value` before any spend ([RST-B32](run-settings-and-overrides.spec.md))
