---
task: s3b
complexity: complex
status: in-progress
specs: [plugins/tempergraph/docs/specs/outside-source-origin.spec.md, plugins/tempergraph/docs/specs/outside-command-results.spec.md]
---

# Plan: an outside answer is decided by the base commit, never by what a step writes

## 0. Hand-off

- Triage note: `docs/tasks/s3b.triage.md`; hand-off: `docs/tasks/s3b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B1 to OSO-B7, OSO-AC1 to OSO-AC7), `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B1, OCR-B3, OCR-B5, OCR-B6, OCR-B8, OCR-B16, OCR-AC1, OCR-AC3 as edited). Both are already written by discovery; this plan edits neither.
- Extra files opened beyond the reading list, and why: `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (where `outside_results` joins the run context and the worker's request, to carry the new setting the same way); `plugins/tempergraph/engine/tests/test_settings.py` (how a run key's tests are written); `plugins/tempergraph/engine/tests/test_outside_off.py`, `test_outside_neutral.py` and `test_outside_declaration.py` (they declare in the workspace or call `outside_source` by its current signature); `tempergraph.commands.json` and `tempergraph.regenerations.json` (verification commands; the change note is `bookkeeping`, not a regeneration output, so it gets a docs row).
- Checked against the hand-off: `git.py` holds no reader of a file at a commit (its one `cat-file` use, line 366, reads an object's type); `git_bytes` (lines 48-56) has a fixed 120 s timeout and no size bound. G5 therefore needs no document of its own, as the hand-off says.
- Why this design: the source is chosen by one new module (`run/outside_origin.py`, named for the capability of OSO) that reads the declaration and each program file from the base commit with a bounded git read, so the rule lives in one place and `outside.ask` keeps its signature (its tie rules and words stay as they are). `commands.py` keeps `outside_source(workdir, argv)` as the workspace reader, now built on a text-taking parser, so the workspace's entry can be compared with the base's (OSO-B3) and `test_outside_declaration.py` stays unchanged. The call site in `checks.py` takes the source from the base's declaration only, and the source's command is resolved by OSO-B5 and OSO-B6, never by the allow list.

Decisions that settle the lines left to the plan (each is covered by the requirement named):

- U5, the bound of a read (R1, R3): the declaration and each program file are read at the base commit with a size limit of 1,048,576 bytes and a git timeout of 30 s, in a new reader in `git.py` that returns nothing for an absent path and raises `GitError` for any other failure. A declaration that is over the limit or cannot be read is no declaration (OSO-B1, third scenario). A program file that is over the limit or cannot be read is `source program changed`: the safe reading is no source, and no word is added.
- A held base commit whose read fails for a reason other than absence (R1, R3): same safe reading as above; OSO-B2 stays limited to an empty or unheld base.
- What "the same bytes" means (R3): the raw blob of the base commit against the raw bytes of the workspace file, no line-ending or attribute conversion, no executable bit. A file that git converts on checkout therefore reads as changed and the command runs on the machine. A word names "a file of the base commit" only when the base commit holds a regular file at that path; a symbolic link, a folder or an absent path is no such file, so such a command falls to OSO-B5. A workspace path that is a symbolic link, a folder or absent while the base holds a regular file reads as changed.
- The entry check (R4): only the first word of an entry's `command` may be an absolute path; `..` and shell metacharacters stay refused and `prefix` stays as it is. The source's words are used as declared.
- The reads are made once for each open call (R1, R2): the base's declaration text and the workspace entry are read at the start of `_run_here`, and the stored-row lookup takes its `outside` flag from the base's entry, never the workspace's. `outside_source` stays the workspace reader; a new text-taking parser is the one the base's entry goes through, so no caller can pass the wrong tree.
- Order (R3, R8): the no-base-commit and program checks come before `outside.ask`, so a script edited and left uncommitted reads `source program changed`, not `not asked`; OSO-B5 is applied inside `ask` through the resolver it is handed, after the clean and bound checks, which keeps the order of OCR-B16. `ask` keeps its own `not asked` for a git error.
- Where the mark is carried (R2): a field `declaration_differs` on the run, written by `to_json` only when true and read back by the run's reader, and written into the entry by `command_entries` under a gate of its own, not the `source` gate. A call answered from a stored run carries no mark (OCR-B4). `status --detail` needs no change: `observe/detail.py` copies the check's `commands` whole.
- The new setting (R5): `outside_program_folders` at scope `run`, default the empty list, validated as a list of absolute paths with no `..` segment (a string is refused, as the spec says "no list"); it travels as `outside_results` does, through the settings catalog, `runner.py`, `RunContext` and its worker request in `nodes.py`, `check_worker.py` (a JSON list round trip) and `CheckContext`.
- Tests that pin what changes: every fixture that builds a `CheckContext` with the default `GitFacts()` has no base commit, so each is given `git=GitFacts(base=<the commit that holds the declaration>)` (the shared `Repo.ctx` of `test_outside_calls.py`, which `test_outside_fallback.py`, `test_outside_neutral.py`, `test_outside_off.py` and `test_outside_canary.py` use, and `_context` of `test_outside_fields.py`); the code report lists each as "the fixture now commits the declaration at the base". `test_outside_fallback.py` lines 155-168 (a folder outside git and a repository with no commit) expect `not asked` and change to `no base commit`; that change is named in the report. `test_outside_answer.py` calls `outside.ask` directly with its own resolver and stays. `test_outside_declaration.py` calls `outside_source(workdir, argv)` and stays. The local `WORDS` sets are used for membership only and are widened by the two new words where a test asserts the closed list.
- SEC-B7 and CHK-B11 (R4): a source's command is started at the same launch site (`run_command`) and admitted by OSO-B6; the wording "allow-listed commands" of SEC-B7 is not edited because the triage names it unchanged and no launch site is added. If the owner reads SEC-B7 as the check's allow list only, that is a conflict to ask; it is not planned around.
- `docs/plans/s3.plan.md` is a record of the unlanded slice and stays as written; the package-side readers of the same file stay out of scope and are named in the code report as the follow-up request.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1, AC 4 | With outside results on, the declaration a call uses is the `tempergraph.commands.json` of the run's base commit, read from git (`prefix`, `command`, `name` and `bound_s` from the base); a declaration added, changed or removed in the workspace after the base has no effect on the source choice, and a base commit with no declaration starts no source whatever the workspace holds | OSO-B1, OSO-AC1, OCR-B1, OCR-AC1 |
| R2 | AC 1 | When the entry the workspace's file selects for a command is not the one the base commit's selects, the call's `check` entry holds `declaration_differs` `true`, which the attempt's `check` in the run detail document shows | OSO-B3, OSO-AC3 |
| R3 | AC 2 | A source whose command names files of the base commit starts only when each such file holds the same bytes in the workspace as at the base commit; otherwise the call is `source program changed`, the entry says so and the command runs on the machine | OSO-B4, OSO-AC4, OCR-B16 |
| R4 | AC 2 | A source's command is admitted by the base declaration, OSO-B4 and OSO-B5 alone: a program outside the repository starts only by an absolute path under a folder `run.outside_program_folders` names and outside the workspace and the main checkout, never by an allow-list prefix such as a bare `python3`, never by `@repository` and never through a `commands` entry the workspace holds | OSO-B5, OSO-B6, OSO-AC5, OSO-AC6, OCR-B5, OCR-B8 |
| R5 | AC 2 | The settings catalog holds `run.outside_program_folders`: a list of absolute folders with no `..` segment, default the empty list, set by the layers of every run key and refused `setting_value` before any spend when it is not that | OSO-B7, OSO-AC7 |
| R6 | AC 3 | The reviewer's probe is a regression test: a step-side commit of a declaration plus a forging script, with the switch on, a broad allow list (`@repository`, then a bare `python3`) and a narrow one, starts no source, runs the command on the machine and leaves the gate's verdict the machine's | OSO-AC6, OSO-AC1 |
| R7 | AC 5 | A run with no base commit (an empty `GitFacts.base`, a run in place, a run outside git, or a base the repository does not hold) never asks a source for a command the workspace's file declares one for, and its entry holds `source`, `outside_result` `no base commit` and no `commit_asked` | OSO-B2, OSO-AC2, OCR-B16 |
| R8 | AC 6 | Everything else of the unlanded change is as it was: the tie rules, the switch default (false, fixed at run start), the fallback to the machine, the records and the closed list order; the existing outside tests pass, and each fixture that declared the source in the workspace only is changed to commit it at the base and listed in the report | OCR-B3, OCR-B5, OCR-B6, OCR-AC1, OCR-AC3 |
| R9 | AC 7 | The specs state the rule as OSO-B1 to OSO-B7 with a proof id each and inside the spec budget (done by discovery); the engine's own change note and guide name the rule and carry its proof ids | OSO-B1, OSO-B2, OSO-B3, OSO-B4, OSO-B5, OSO-B6, OSO-B7, OSO-AC1, OSO-AC2, OSO-AC3, OSO-AC4, OSO-AC5, OSO-AC6, OSO-AC7 |

## 2. Phases

### Phase 1: The setting for folders of programs outside the repository

Goal: `run.outside_program_folders` is in the catalog with the default empty list, is validated as OSO-B7 says, and reaches `CheckContext` through the run context, the worker's request and the worker's reading of it.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R5 | `plugins/tempergraph/engine/tests/test_outside_folders.py` | OSO-AC7 | New file: the catalog holds `outside_program_folders` at scope `run` with the default empty list; `--set`/settings-file values that are a list of absolute folders (`/opt/outside`) are accepted; `tools/bin`, a path with a `..` segment, a number and a plain string are refused `setting_value`; a `CheckContext` built with the folders survives the worker's request and its reading back as a list | ✓ 2026-12-19 | |
| 1.2 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/settings.py` | | Add the validator `_folders` (a list or tuple of strings, each absolute, none with a `..` segment, else `SettingError("setting_value", …)`) and the catalog entry `"outside_program_folders": Entry(RUN, _folders, [])` beside `outside_results` | ✓ 2026-12-19 | |
| 1.3 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | Add the field `outside_program_folders: tuple[str, ...] = ()` to `CheckContext` beside `outside_results`; no test constructs `CheckContext` by position, so no other test row | ✓ 2026-12-19 | |
| 1.4 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` | | Add `outside_program_folders: tuple[str, ...] = ()` to the run context beside `outside_results` (line 210) and `"outside_program_folders": list(self.ctx.outside_program_folders)` to `_turn_fields` beside `outside_results` (line 2173) | ✓ 2026-12-19 | |
| 1.5 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/run/runner.py` | | Pass `outside_program_folders=tuple(str(p) for p in rv.get("outside_program_folders") or ())` into the run context beside `outside_results` (line 359) | ✓ 2026-12-19 | |
| 1.6 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` | | Write `"outside_program_folders": list(ctx.outside_program_folders)` into the worker's request beside `outside_results` (line 61) and read it back in `_context_from` as `tuple(str(p) for p in c.get("outside_program_folders") or ())` | ✓ 2026-12-19 | |

### Phase 2: Reading the source's origin from the base commit

Goal: a bounded reader of a file at a commit, a text-taking parser for the declaration, and one module that decides the origin of a call (the base's entry, `declaration_differs`, `no base commit`, `source program changed`, and the resolver of OSO-B5 and OSO-B6) are built and proved on their own, with `outside.ask` gaining the two new words and no other change.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R1, R2, R3, R4, R7 | `plugins/tempergraph/engine/tests/test_outside_origin.py` | OSO-AC4, OSO-AC5 | New file, on a fixture git repository, of the origin module and the git reader: a file read at a commit returns its bytes, nothing for an absent path and `GitError` for a bad commit or a file over the bound; the origin carries the base's entry and sets `declaration_differs` only when the two entries differ (equal entries and an entry of another prefix: none); `no base commit` for an empty or unheld base; a script with the base's bytes starts, one changed, uncommitted or deleted reads `source program changed`; an absolute program under a named folder is admitted, an empty or other setting, links into the workspace or a command that names no file of the base (`make outside`) read `unavailable`; the resolver never reads an allow list | ✓ 2026-12-19 | |
| 2.2 | code | R1, R3 | `plugins/tempergraph/engine/src/tempergraph/git.py` | | Add `file_at_commit(workdir, commit, path, *, limit=1_048_576, timeout_s=30)`: reads the blob with `git cat-file` (refs and the path as constant-form arguments, `commit:path` checked safe), returns `None` for an absent path or a non-regular file, raises `GitError` for any other failure or a blob over `limit`; `git` and `git_bytes` keep their signatures | ✓ 2026-12-19 | |
| 2.3 | code | R1, R4 | `plugins/tempergraph/engine/src/tempergraph/run/commands.py` | | Add `outside_source_from_text(text, argv)` (the JSON parse, the `schema_version` 1 check and the longest-prefix choice of today's body) and make `outside_source(workdir, argv)` read the workspace file and call it; `_source_entry` admits an absolute path as the first word of `command` only (`..` and shell metacharacters stay refused, `prefix` stays as `_plain` has it); add `declaration_differs: bool = False` to `CommandRun`, written by `to_json` only when true and no other field changed | | |
| 2.4 | code | R1, R2, R3, R4, R7 | `plugins/tempergraph/engine/src/tempergraph/run/outside_origin.py` | | New module: `origin(workdir, base, argv, folders, main_checkout)` reads the base's `tempergraph.commands.json` with `git.file_at_commit` (no text or unreadable or over the bound is no declaration), takes the entry from `outside_source_from_text`, compares it with the workspace's `outside_source` for `declaration_differs`, answers `no base commit` for an empty or unheld base when the workspace declares a source, checks each command word naming a regular file of the base against the workspace's bytes (`source program changed`), and returns a resolver for OSO-B5 and OSO-B6 (first word absolute, symbolic links followed, inside a named folder and outside the workspace and the main checkout, else a `CommandRefusal`) that reads no allow list | ✓ 2026-12-19 | |
| 2.5 | code | R3, R7, R8 | `plugins/tempergraph/engine/src/tempergraph/run/outside.py` | | Add `"no base commit"` and `"source program changed"` to the closed list `WORDS` (after `"answered"`, the existing order kept); `ask` keeps its signature and its tie rules | ✓ 2026-12-19 | |

### Phase 3: The check takes its source from the origin

Goal: `CheckContext` reads the source, the stored-row flag and the marks from that origin, `command_entries` writes `declaration_differs`, the fixtures commit their declaration at the base, `test_outside_fallback.py` expects `no base commit` where it now applies, and the reviewer's probe is a regression test with a broad and a narrow allow list.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R8 | `plugins/tempergraph/engine/tests/test_outside_calls.py` | OCR-AC1 | `Repo.ctx` gives the context `git=checkmod.GitFacts(base=<HEAD at the call>)` unless the caller passes `git` (the fixture now commits the declaration at the base); `test_outside_fallback.py`, `test_outside_neutral.py`, `test_outside_off.py` and `test_outside_canary.py` share it and need no edit of their own | | Existing outside tests pass unchanged apart from the fixture |
| 3.2 | test | R7, R8 | `plugins/tempergraph/engine/tests/test_outside_fallback.py` | OCR-AC3 | `test_ocr_ac3_no_git_and_no_commit_are_not_asked` (lines 155-168): the folder outside git and the repository with no commit expect `outside_result` `no base commit` (and still no `commit_asked`, exit 1); carry `AC 6` in the comment | | |
| 3.3 | test | R2, R8 | `plugins/tempergraph/engine/tests/test_outside_fields.py` | OSO-AC3 | `WORDS` gains `no base commit` and `source program changed`; `_context` gets `git=checkmod.GitFacts(base=<the commit holding the declaration>)` and `_declare` commits the file (the fixture now commits the declaration at the base); the run round trip and the `check` entry test assert `declaration_differs` is written only when true and read back by `command_run_from`, and appears in `command_entries` | | |
| 3.4 | test | R1, R2, R7 | `plugins/tempergraph/engine/tests/test_outside_base.py` | OSO-AC1, OSO-AC2, OSO-AC3 | New file, through `ctx.run(COMMAND, reuse=True)` on the shared `Repo`: a later commit that changes, removes or adds another prefix leaves the base's source; a base with no declaration, a missing file, non-JSON or `schema_version` 2 starts no source and the verdict is the machine's; a run in place, outside git and with an unheld base gives `source`, `no base commit` and no `commit_asked`, and no outside fields for an undeclared command; `declaration_differs` `true` on the check entry (`command_fields`) when added, changed or removed, none when equal; a stored run carries no mark | | |
| 3.5 | test | R3, R4, R6 | `plugins/tempergraph/engine/tests/test_outside_probe.py` | OSO-AC6, OSO-AC4 | New file: the reviewer's probe. A step-side commit of a declaration plus a forging script, on a base with none, with allow lists `@repository`, a bare `python3` and the command alone: no source starts (`Repo.starts() == 0`), the machine runs the command and the verdict is the machine's; with the allow list holding only the command asked and a source declared at the base, it starts while `fake.py` is unchanged and reads `source program changed` after it is edited | | |
| 3.6 | code | R2 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | `command_run_from` reads `declaration_differs` (`bool(doc.get(...))`) and `command_entries` writes `declaration_differs: true` into the entry under its own gate, not the `source` gate | | |
| 3.7 | code | R1, R2, R3, R4, R7, R8 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | In `_run_here`, take the origin once per call (base `self.git.base`, the workspace entry and `self.outside_program_folders`): the stored-row lookup's `outside` flag comes from the base's entry; the source is the base's entry; a `no base commit` or `source program changed` origin skips `outside.ask` and sets `marks` with that word and no `commit_asked`; `outside.ask` is handed the origin's resolver as `resolve`; `declaration_differs` is set on the run the call returns, and never on a call a stored run answers | | |

### Phase 4: The documents that describe the rule

Goal: the guide paragraph on outside sources and the change note of the slice state the base commit's declaration and program, the folders setting and the new words, and the change note carries the proof ids of OSO.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 4.1 | test | R9 | `plugins/tempergraph/engine/tests/test_outside_neutral.py` | AC 7 | A test that the change note whose proof holds `OCR-AC1` also holds `OSO-AC1` to `OSO-AC7` and that the guide's `outside_sources` paragraph names `no base commit`, `source program changed` and `run.outside_program_folders`; the product-name check on the note and guide stays | | |
| 4.2 | docs | R9 | `plugins/tempergraph/docs/guides/running-workflows.guide.md` | | Line 103: the source's declaration and program are the run's base commit's (a later change in the workspace has no effect and is shown as `declaration_differs`), a program of the repository starts only unchanged (`source program changed`), a program outside it only by an absolute path under `run.outside_program_folders`, a run with no base commit asks none (`no base commit`); no product name | | |
| 4.3 | docs | R9 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` | | Entry `E0.12.1-17`: extend `proof` with `OSO-AC1` to `OSO-AC7` and the `note` with the base-commit rule, the program check, the folders setting and the new words; its id and `OCR-AC1`, `OCR-AC9` stay | | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The whole engine suite is the one command for every test: it holds every test file that carries an id of the two specs, every test that reads the spec folder (`test_spec_budget.py`, `test_spec_form.py`, `test_specs_name_no_workflow.py` and the temperspec package's own tests, which `test_workflow_packages.py` runs) and every test that names an edited file by its path, so none is left out.

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_outside_base.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_outside_origin.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_outside_probe.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_outside_base.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_outside_base.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 6 | `plugins/tempergraph/engine/tests/test_outside_fallback.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 7 | `plugins/tempergraph/engine/tests/test_outside_neutral.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: line 103 says a source's declaration is read from `tempergraph.commands.json` with no word on the base commit, the program check, `run.outside_program_folders` or the words `no base commit` and `source program changed` (`test_outside_neutral.py` reads the paragraphs that hold `outside_sources`)
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`: the change note `E0.12.1-17` describes a source read from the repository's file with no base commit rule; its note and proof ids are extended (the tests select it by its proof ids and pin no id)
