---
task: ck1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/command-run-reuse.spec.md, plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md, plugins/tempergraph/docs/specs/command-run-overlay.spec.md, plugins/tempergraph/docs/specs/killed-commands.spec.md, plugins/tempergraph/docs/specs/outside-command-results.spec.md, plugins/tempergraph/docs/specs/command-turn-short.spec.md, plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md]
---

# Plan: a stored command run is tied to the commits it reads

## 0. Hand-off

- Triage note: `docs/tasks/ck1.triage.md`; hand-off: `docs/tasks/ck1.handoff.md`
- Specs read: `command-run-reuse`, `check-contract-and-command-runs` in full; the cited ids of `command-run-overlay`, `killed-commands`, `outside-command-results`, `command-turn-short` (TRS-B7)
- Why this design: the commits join the key, so a moved commit and a row with none are other keys and every untied key stays byte for byte as today. Git is asked about all words of a call in one process. A preview's run of uncommitted work is marked in its row, so previews keep it and no gate takes it.
- Opened beyond the reading list: `run/check_worker.py` and `run/nodes.py` (how runs alone travel: through `to_json` and `command_run_from`, so neither changes); `tests/test_outside_neutral.py` and `tests/test_outside_base.py` (they pin what the design could break); lines of `verification-commands.spec.md` and the preview's decision record (review notes).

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
| R13 | AC 1, AC 3 | One `fixed` note for a user in `data/changelog/0.13.0.json`, next free id at the run's base (`E0.13.0-17` as the file stands), `line` within 25 words and 200 characters, no `OCR-AC1` in `proof`, and no test pins its id | CRR-B12, CRR-B18 |

## 2. Phases

### Phase 1: The commits in the key

Goal: a call in the workspace, at the base, from an outside answer or from a run alone is answered only while the commits its command reads stand (R1 to R5, R8, R9, R11, R12). Tests go in `plugins/tempergraph/engine/tests/test_command_commit_tie.py`; a git failure is made by patching `tempergraph.git.git` to raise `GitError` for `cat-file`. Code: `git.py`, `run/commands.py`, `run/checks.py`, `run/outside.py`.
Weight: heavy (large-context)

### Phase 2: A preview of uncommitted work

Goal: a preview says it judged the commit before the work and no gate takes that run (R6, R7, R11). Tests go in `plugins/tempergraph/engine/tests/test_command_commit_preview.py`, through `selfcheck.issue` and `selfcheck.run` with a fixture check, as `tests/test_base_head.py` does. Code: `run/checks.py`, `run/selfcheck.py`, `run/commands.py`.
Weight: light

### Phase 3: Documents and the change note

Goal: the guide, the documents under section 4 and the change note say what is built (R6, R10, R12, R13).
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: gains the one sentence on `history_commands`, in the paragraph on `long_commands`, not one that names `outside_sources`.
- `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md`: VCG-AC1 and VCG-AC2 speak of a command that "names no commit", which a declared history command also is; both say "tied to no commit".
- `plugins/tempergraph/docs/adr/a-command-that-reads-a-commit-is-keyed-on-that-commit.adr.md`: C1 forbids every result measured on other commits, while history that nothing names or declares is not covered; C1 is limited to named and declared commits, and a "Stands beside" line names the preview's record. The record is not yet on the base branch, so it may be edited.
- `plugins/tempergraph/docs/adr/a-step-previews-its-own-check-in-the-attempt.adr.md`: its gate "can reuse the preview's on an unchanged tree", which CRR-B18 limits; it gains one pointer line under its title to the new record, its body unchanged.
