---
task: ck1
complexity: complex
status: completed
specs: [plugins/tempergraph/docs/specs/command-run-reuse.spec.md, plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md, plugins/tempergraph/docs/specs/command-run-overlay.spec.md, plugins/tempergraph/docs/specs/killed-commands.spec.md, plugins/tempergraph/docs/specs/outside-command-results.spec.md, plugins/tempergraph/docs/specs/command-turn-short.spec.md, plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md, plugins/tempergraph/docs/specs/version-metadata.spec.md]
---

# Plan: a stored command run is tied to the commits it reads

## 0. Hand-off

- Triage note: `docs/tasks/ck1.triage.md`; hand-off: `docs/tasks/ck1.handoff.md`
- Specs read: `command-run-reuse`, `check-contract-and-command-runs` in full; the cited ids of `command-run-overlay`, `killed-commands`, `outside-command-results`, `command-turn-short` (TRS-B7)
- Why this design: the commits join the key, so a moved commit and a row with none are other keys and every untied key stays byte for byte as today. Git is asked about all words of a call in one process. A preview's run of uncommitted work is marked in its row, so previews keep it and no gate takes it.
- Opened beyond the reading list: `run/check_worker.py` and `run/nodes.py` (how runs alone travel: through `to_json` and `command_run_from`, so neither changes); `tests/test_outside_neutral.py` and `tests/test_outside_base.py` (they pin what the design could break); lines of `verification-commands.spec.md` and the preview's decision record (review notes); `package/changelog.py`, `tests/test_stamp.py`, `data/changelog/0.13.0.json` and VER-B9 (which words a change note may hold).
- The change note's words: the task asks for kind `fixed` for a user, and VER-B9 has neither value (`entry_problems` allows neither, and `tests/test_stamp.py` runs it over every shipped note). The note is kind `behaviour` (the same declaration runs differently) for audience `operator` (the person who runs the engine). No numbered criterion asks for these words.

Design (engine paths are under `plugins/tempergraph/engine/src/tempergraph/`):

- `git.py`, `commits_named(folder, names) -> list[str | None]`: one `git(["cat-file", "--batch-check"], folder, stdin=...)`, one line `<name>^{commit}` for each name (a name starting `:/` is written bare). A name that is empty, starts `-` or holds a newline, CR or NUL is `None` and not sent. A line `<hex id> commit <size>` gives the id, any other `None`. `GitError` when git fails, the line count differs or the input cannot be encoded. No `--no-replace-objects`: the command reads names as git does.
- `git.py`, `in_repository(folder)`: a `.git` entry in the folder or a parent, read from the file system, so that a failing git is never taken for no repository. `refs_checkout(workdir, commit, dest)`: `clone --shared --no-checkout` of the top folder, then `update-ref --no-deref HEAD <commit>`; it writes no file of the tree.
- `run/commands.py`: `history_commands(workdir)` and its text form (list form, `schema_version` 1, plain entries, no cap), matched with `declared_long`. A pure function gives the groups of names of the words after the program: for each word, and the text after its first `=`, the text itself; the text cut at its first `:`, without trailing `^!`, `^@`, `^-<n>` or `^{...}` and without a leading `^`; and for a range (split at `...`, else `..`, at least one end written) the two ends, `HEAD` for an unwritten one. A group ties only when each of its names is a commit.
- `CommandRun` gains `commits: list[str]` and `before_work: bool`, each in `to_json` only when set and read by `command_run_from`.
- `run/checks.py`, `CheckContext._commits(cmd, at_base) -> list[str] | None`, `None` meaning git cannot say: (1) `[]` when the command's folder is in no repository; (2) declared by the workspace's copy, else, when `git.base` is a full commit id that `commits_named` reads as a commit, by the copy `file_at_commit` reads there (a `GitError` of that read declares nothing); (3) `[]` with no group and no declaration; (4) one `commits_named` for all names, plus `HEAD` when declared. At the base it asks in a `refs_checkout` of the base commit, made in a new folder under `_checkout_root()` and removed before it returns; a base the repository lacks gives `None`. Entries are `<group number>:<id>` in order and `head:<id>`, never argument text. A `GitError` or `OSError` outside the read in (2) gives `None`.
- Keys: `reuse_key`, `base_reuse_key` and `overlay_reuse_key` take `commits=()` and add `["commits", [...]]` only when it is non-empty. With `None` there is no key: no lookup, a row with an empty key and `no_reuse`, and no source asked (the existing `key is not None` guard).
- `_run_here` finds the commits when the call asked for reuse or is a preview's, and takes them again with the key after a source gave no answer and after a wait (TRS-B7; only when it had a key).
- `run/outside.py`, `ask` gains `key_of: Callable[[], str | None] | None = None` (default: `reuse_key` as today) for the key before the source and the comparison after it; `_run_here` passes its own key function.
- `_alone_hit` finds the commits only when a run alone matches place, argument list, folder, Python path and overlay, and answers with the latest whose `commits` are equal, none for `None`. `run_alone` finds them after it took the turn, keys with them and sets them on the run (`["?"]` for `None`, which equals no tie, stored `no_reuse`).
- Preview: for a finished or reused workspace run with non-empty commits, in a preview, when `gitmod.fingerprint(workdir)` has no head or a non-empty status at that moment, set `before_work`; the row of a finished one also holds `preview_only: true`. `_stored(..., preview=False)` skips such a row unless the caller is a preview. `run/selfcheck.py` prints, once for each prefix and folder among the runs with `before_work`, a line naming both and holding `judged the commit before the work`.

Kept green, and pins to respect:

- `tests/test_check_at_base.py`: a `git show HEAD:...` run at the base is still reused, with no checkout left in `base_dir`.
- `tests/test_outside_base.py`: a base the repository lacks still reads `no base commit` for a command whose words name no commit and that nothing declares.
- `tests/test_outside_neutral.py`: exactly one entry of `0.13.0.json` lists `OCR-AC1` in `proof`, so the new note does not.
- The temperspec checks ask `git diff --numstat ... <base>` and `git log <base>..HEAD` with reuse (`plugins/temperspec-tgraph/workflow/temperspec/checks.py`, near lines 540 and 2268): both are now tied, so package tests that count their reuse are searched before the rows are written.

The hand-off's `Left to the plan`, line by line, and the review notes:

- U10, one git process: R1. A failed question told from a name that is nothing: R5. Names at the base before the lookup: R4. Commits of a run alone: R8. The preview's mark: R6. The preview's line for calls with no reuse: R7.
- `tree_moved` for a commit moved during a wait: TRS-B7 marks a key that differs, and the key holds the commits (R3); nothing more.
- A `run --check` warning and a list length for `history_commands`: none. No spec states either, and CRR-B14 ties every listed prefix.
- A ref moving while a check runs: none. The key holds what stood when the command started, which criterion 1 asks.
- A nested repository or submodule: R1 (asked in that folder); at the base the outer repository is read, as the checkout holds (R4).
- A word equal to a ref name by chance: none; the new record accepts the extra run. Upgrade, one extra run: R3.
- The default resolver refuses `~{}!`: tests of those forms pass a `ResolvedCommand` to `run`. Guide sentence: R10. Change note: R13.
- A history command in this repository's `tempergraph.commands.json`: none; no criterion asks, and `check-versions.py` names its refs.
- A declared command in a repository with no commit: git answers that `HEAD` names nothing, so it ties nothing (CRR-B14); this is no failure under CRR-B17 (R2, R5).
- VCG-AC1 and VCG-AC2 say "names no commit" where VCG-B2 says "tied to no commit": R12. C1 of the new record and the preview record's pointer line: R12 and R6.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | Git, asked once per call in the command's folder, says which words, texts after `=` and range ends are commits; a name that is none changes nothing | CRR-B12, CRR-B13, CRR-AC10, CRR-AC11 |
| R2 | AC 2 | A prefix listed under `history_commands` in the workspace's or the base commit's copy ties its command to `HEAD`; history nothing names or declares stays unrecognised | CRR-B14, CRR-B15, CRR-AC12, CRR-AC13 |
| R3 | AC 1, AC 4, AC 5 | A key holds the commits only when there are any: a moved commit runs again, a row stored with none is not returned for a tied call, and an untied key is unchanged | CRR-B1, CRR-B2, CRR-AC1, CRR-AC18 |
| R4 | AC 1 | A run at the base, with or without an overlay, is keyed on what the base checkout reads, found before the lookup with no checkout | CRR-B16, CHK-B20, CRO-B5, CRR-AC14, CRO-AC5 |
| R5 | AC 1 | When git cannot say in a repository, no stored run or run alone answers the call and its run answers none; outside git reuse is as today | CRR-B17, CRR-AC15 |
| R6 | AC 3 | A tied command finished in a preview on a workspace that is not clean answers no gate's call | CRR-B18, CHK-B13, CHK-B17, CRR-AC16, CHK-AC6, CHK-AC12 |
| R7 | AC 3 | A preview prints that such a command, run or reused, judged the commit before the work | CRR-B19, CRR-AC17 |
| R8 | AC 1 | A run alone answers a tied command only while its commits stand | KIL-B10, KIL-AC7 |
| R9 | AC 6 | An outside answer is stored under the key with the commits, and is not used when one moves while the source works | OCR-B10, OCR-B12, OCR-AC8, OCR-AC14 |
| R10 | AC 2 | The guide says in one sentence how to declare a command that reads history | CRR-B14 |
| R11 | AC 7 | Model-free tests that use only names the base has, each failing at the base: preview fail then gate pass; preview pass then gate fail; a moved remote ref; a range; a declared prefix; a file-reading command reused after a commit, asserted beside a `HEAD` command that starts again; an old row | CRR-AC10, CRR-AC11, CRR-AC12, CRR-AC16, CRR-AC18 |
| R12 | AC 8 | Each changed behaviour keeps an id with a criterion a test carries, and no document states the rule more widely or narrowly than it is built | CRR-AC1, VCG-B2, VCG-AC1, VCG-AC2 |
| R13 | AC 1, AC 3 | One note in `data/changelog/0.13.0.json` of kind `behaviour` for audience `operator`, next free id at the run's base (`E0.13.0-17` as the file stands), `line` within 25 words and 200 characters, no `OCR-AC1` in `proof`, and no test pins its id | CRR-B12, CRR-B18, VER-B9 |

## 2. Phases

### Phase 1: The commits in the key

Goal: a call in the workspace, at the base, from an outside answer or from a run alone is answered only while the commits its command reads stand (R1 to R5, R8, R9, R11, R12). Tests go in `plugins/tempergraph/engine/tests/test_command_commit_tie.py`; a git failure is made by patching `tempergraph.git.git` to raise `GitError` for `cat-file`. Code: `git.py`, `run/commands.py`, `run/checks.py`, `run/outside.py`.
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1, R11 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | CRR-AC10, CRR-AC11 | New module, real runs in a scratch git repository through `CheckContext.run(..., reuse=True)`, names the base has only, fixtures of its own. Each form of CRR-AC10 (a moved remote-tracking ref among them) and each range of CRR-AC11 starts again after what it names moved; file, tree and commit id words and `./...` stay reused across a commit of files already in the tree; the forms `^!`, `^@`, `^-` and `^{type}` go in as a `ResolvedCommand`. Carries AC 1 and AC 7 | ✓ 2026-12-24 | |
| 1.2 | test | R2 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | CRR-AC12 | A prefix under `history_commands` (also after `cd <folder> &&`, and listed by the base commit's copy alone) starts again after `HEAD` moves; a file that is not JSON, another `schema_version` and an entry that is not plain words declare nothing, asserted beside a listed prefix that starts again. Carries AC 2 and AC 7 | ✓ 2026-12-24 | |
| 1.3 | test | R2 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | CRR-AC13 | A log read with no revision written, a revision joined to a short option and a declared command after a ref it reads beside `HEAD` moved are reused. Carries AC 2 | ✓ 2026-12-24 | History that nothing names or declares stays out of the key |
| 1.4 | test | R3, R11 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | CRR-AC18 | A row written with the key `reuse_key(cmd, workdir)`, which holds no commit, is not returned for a `HEAD` command or for a declared command. Carries AC 5 and AC 7 | ✓ 2026-12-24 | |
| 1.5 | test | R3, R11, R12 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | CRR-AC1 | After one commit of files already in the tree, a file-reading command is reused while a `HEAD` command asked for beside it starts again. Carries AC 4, AC 7 and AC 8 | ✓ 2026-12-24 | |
| 1.6 | test | R4 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | CRR-AC14, CRO-AC5 | At the base, with and without an overlay: a `HEAD` run is reused after the workspace's `HEAD` moved with no checkout left, and an `origin/<branch>` run starts again after the repository's branch of that name moved. Carries AC 1 | ✓ 2026-12-24 | |
| 1.7 | test | R5 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | CRR-AC15 | With `tempergraph.git.git` patched to raise `GitError` for `cat-file`, a command starts although the store and `alone` hold its run, and once git answers again the run of that call is not returned; outside git a `HEAD` command is reused. Carries AC 1 | ✓ 2026-12-24 | |
| 1.8 | test | R8 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | KIL-AC7 | A run alone of a `HEAD` command, made by `run_alone`, answers the next call while `HEAD` stands and not after a commit. Carries AC 1 | ✓ 2026-12-24 | |
| 1.9 | test | R9 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | OCR-AC14, OCR-AC8 | With a fake declared source and a command that names a branch: a branch moved while the source works gives `changed while asked`; a stored answer is returned while the branch stands and not after it moved; a listed exit code is still not stored. Carries AC 6 | ✓ 2026-12-24 | |
| 1.10 | code | R1, R4, R5 | `plugins/tempergraph/engine/src/tempergraph/git.py` | | Add `commits_named(folder, names)` (one `cat-file --batch-check`; a name that is empty, starts `-` or holds a newline, CR or NUL is `None` and not sent; a name starting `:/` is written bare; `GitError` when git fails, the line count differs or the input cannot be encoded), `in_repository(folder)` (a `.git` entry in the folder or a parent, read from the file system) and `refs_checkout(workdir, commit, dest)` (`clone --shared --no-checkout` of the top folder, then `update-ref --no-deref HEAD <commit>`), as section 0 states them. No existing signature changes, so no test pins one | ✓ 2026-12-24 | |
| 1.11 | code | R1, R2, R8 | `plugins/tempergraph/engine/src/tempergraph/run/commands.py` | | Add `history_commands(workdir)` and its text form (list form, `schema_version` 1, plain entries, no cap), the pure function that gives the groups of names of the words after the program (section 0), and `CommandRun.commits: list[str]`, in `to_json` only when set. `CommandRun` is keyword-only and no test compares its whole document, so no test breaks | ✓ 2026-12-24 | |
| 1.12 | code | R1, R2, R3, R5 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | Add `CheckContext._commits(cmd, at_base)` as section 0 states it (the declaration read from the workspace's and the base commit's copy, one `commits_named`, entries `<group number>:<id>` and `head:<id>`, `None` when git cannot say). `reuse_key` takes `commits=()` and adds `["commits", [...]]` only when non-empty. `_run_here` finds the commits when the call asked for reuse, keys with them, keeps them on the run and on a hit, has no key for `None` (no lookup, an empty key and `no_reuse`, no source asked), and takes them again with the key after a source gave no answer and after a wait when it had a key; it passes its key function to `outside.ask`. `command_run_from` reads `commits`. The new defaults leave the tests that call `reuse_key` as they are | ✓ 2026-12-24 | |
| 1.13 | code | R3, R4, R5 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | `base_reuse_key` and `overlay_reuse_key` take `commits=()` and add it only when non-empty; `_run_at_base_here` finds the commits before the lookup, in a `refs_checkout` of the base commit made in a new folder under `_checkout_root()` and removed before it returns, keys with them (the killed row's key too) and has no key for `None`; a base the repository lacks gives `None` and still reads `no base commit` for a command tied to nothing | ✓ 2026-12-24 | |
| 1.14 | code | R5, R8 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | `_alone_hit` finds the commits only when a run alone matches place, argument list, folder, Python path and overlay, and answers with the latest whose `commits` are equal, none for `None`; `run_alone` finds them after it took the turn, keys with them and sets them on the run (`["?"]` for `None`, stored `no_reuse`) | ✓ 2026-12-24 | |
| 1.15 | code | R9 | `plugins/tempergraph/engine/src/tempergraph/run/outside.py` | | `ask` gains `key_of: Callable[[], str \| None] \| None = None` (default: `reuse_key` as today) for the key before the source and the comparison after it. The tests that call `ask` pass keywords and are unchanged | ✓ 2026-12-24 | |

### Phase 2: A preview of uncommitted work

Goal: a preview says it judged the commit before the work and no gate takes that run (R6, R7, R11). Tests go in `plugins/tempergraph/engine/tests/test_command_commit_preview.py`, through `selfcheck.issue` and `selfcheck.run` with a fixture check, as `tests/test_base_head.py` does. Code: `run/checks.py`, `run/selfcheck.py`, `run/commands.py`.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R6, R11 | `plugins/tempergraph/engine/tests/test_command_commit_preview.py` | CRR-AC16 | New module, a scratch git repository and a fixture check run by `selfcheck.issue`, `selfcheck.run` and `run_check` over one reuse store: a preview on uncommitted work that fails is followed, after the commit, by a gate that passes; a preview that passes is followed by a gate that fails; a tied command's preview run is not returned to a gate with no commit since. Carries AC 3 and AC 7 | ✓ 2026-12-24 | |
| 2.2 | test | R7 | `plugins/tempergraph/engine/tests/test_command_commit_preview.py` | CRR-AC17 | A preview on uncommitted work prints, for a tied command that runs, is reused or asks for no reuse, a line with its prefix, folder and `judged the commit before the work`, and none for a command tied to no commit or on a clean workspace. Carries AC 3 | ✓ 2026-12-24 | |
| 2.3 | test | R6 | `plugins/tempergraph/engine/tests/test_command_commit_preview.py` | CHK-AC6, CHK-AC12, CRR-AC16 | A tied command's run from a preview on a clean workspace, and an untied command's run from a preview on uncommitted work once committed, are returned to the gate. Carries AC 3 and AC 4 | ✓ 2026-12-24 | A preview on a clean workspace, and of a command tied to no commit, still saves the gate's run |
| 2.7 | test | R6 | `plugins/temperspec-tgraph/tests/test_temperspec.py` | CHK-AC12, CRR-AC16 | In `test_the_gate_takes_the_previews_runs_though_the_files_were_committed_after_them`, require `reused` of the gate's runs whose document holds no `commits` (the `git --version` plan command among them), not of every run: the check's own reads that name a commit, such as `git diff --numstat ... <base>`, may start again after a preview of uncommitted work. The assertions on `ts-code-verify`, `ts-code-reuse` and the first evidence line stay. Carries AC 3 and AC 4 | ✓ 2026-12-24 | The gate still takes the preview's runs of commands tied to no commit after the files are committed |
| 2.4 | code | R6, R7 | `plugins/tempergraph/engine/src/tempergraph/run/commands.py` | | Add `CommandRun.before_work: bool`, in `to_json` only when set | ✓ 2026-12-24 | |
| 2.5 | code | R6, R7 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | `_run_here` finds the commits for every call of a preview; for a finished or reused workspace run with non-empty commits in a preview, when `gitmod.fingerprint(workdir)` has no head or a non-empty status at that moment, set `before_work`, and give a finished one's row `preview_only: true`. `_stored(..., preview=False)` skips such a row unless the caller is a preview. `command_run_from` reads `before_work` | ✓ 2026-12-24 | |
| 2.6 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` | | `run` prints, once for each prefix and folder among the result's runs with `before_work`, a line that names both and holds `judged the commit before the work` | ✓ 2026-12-24 | |

### Phase 3: Documents and the change note

Goal: the guide, the documents under section 4 and the change note say what is built (R6, R10, R12, R13).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | docs | R10 | `plugins/tempergraph/docs/guides/running-workflows.guide.md` | | In the paragraph on `long_commands`, add one sentence: list under `history_commands` in `tempergraph.commands.json` a command prefix that reads history without naming it, and its results are tied to `HEAD`. The sentence stays out of any paragraph that names `outside_sources` | ✓ 2026-12-24 | |
| 3.2 | docs | R12 | `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md` | | VCG-AC1 and VCG-AC2 say "tied to no commit" where they say "names no commit"; nothing else changes | ✓ 2026-12-24 | |
| 3.3 | docs | R12 | `plugins/tempergraph/docs/adr/a-command-that-reads-a-commit-is-keyed-on-that-commit.adr.md` | | Limit C1 to the commits a command's words name and the `HEAD` of a declared prefix, and add the "Stands beside" line that names `a-step-previews-its-own-check-in-the-attempt` | ✓ 2026-12-24 | |
| 3.4 | docs | R6, R12 | `plugins/tempergraph/docs/adr/a-step-previews-its-own-check-in-the-attempt.adr.md` | | One pointer line directly under the title that names `a-command-that-reads-a-commit-is-keyed-on-that-commit`; the body is unchanged | ✓ 2026-12-24 | |
| 3.5 | chore | R13 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` | | Append one entry to `entries` with the next free id (`E0.13.0-17` as the file stands): `audience` `operator`, `kind` `behaviour`, `breaking` false, `surface` `cli`, `group` `Runs`, `detect` `[]`, `migrate` action `none` with the reason that no setting or stored document changes, `proof` `CRR-AC10`, `CRR-AC11`, `CRR-AC12`, `CRR-AC16`, `CRR-AC18`; `subject` "a stored command result is tied to the commits the command reads"; `line` "A command that reads a commit is run again when that commit moves, and its preview of uncommitted work never answers a gate."; `note`, one paragraph: the key holds the commit each name in the command's words stands for, and `HEAD` for a prefix listed under `history_commands` in `tempergraph.commands.json`, also at the base commit, for a stored outside answer and for a run alone; a preview of such a command on uncommitted work says it judged the commit before the work and no gate takes its run; a command that names no commit and has no listed prefix is reused as before; history that no word names and no prefix declares is not seen; a tied command runs once more after the upgrade. No other entry and not `release` changes | ✓ 2026-12-24 | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd site && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_command_commit_preview.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 6 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 7 | `plugins/tempergraph/engine/tests/test_command_commit_preview.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 8 | `plugins/tempergraph/engine/tests/test_command_commit_tie.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: gains the one sentence on `history_commands`, in the paragraph on `long_commands`, not one that names `outside_sources`.
- `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md`: VCG-AC1 and VCG-AC2 speak of a command that "names no commit", which a declared history command also is; both say "tied to no commit".
- `plugins/tempergraph/docs/adr/a-command-that-reads-a-commit-is-keyed-on-that-commit.adr.md`: C1 forbids every result measured on other commits, while history that nothing names or declares is not covered; C1 is limited to named and declared commits, and a "Stands beside" line names the preview's record. The record is not yet on the base branch, so it may be edited.
- `plugins/tempergraph/docs/adr/a-step-previews-its-own-check-in-the-attempt.adr.md`: its gate "can reuse the preview's on an unchanged tree", which CRR-B18 limits; it gains one pointer line under its title to the new record, its body unchanged.
