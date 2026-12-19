---
task: s3b
complexity: complex
status: planned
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

### Phase 2: Reading the source's origin from the base commit

Goal: a bounded reader of a file at a commit, a text-taking parser for the declaration, and one module that decides the origin of a call (the base's entry, `declaration_differs`, `no base commit`, `source program changed`, and the resolver of OSO-B5 and OSO-B6) are built and proved on their own, with `outside.ask` gaining the two new words and no other change.
Weight: medium

### Phase 3: The check takes its source from the origin

Goal: `CheckContext` reads the source, the stored-row flag and the marks from that origin, `command_entries` writes `declaration_differs`, the fixtures commit their declaration at the base, `test_outside_fallback.py` expects `no base commit` where it now applies, and the reviewer's probe is a regression test with a broad and a narrow allow list.
Weight: medium

### Phase 4: The documents that describe the rule

Goal: the guide paragraph on outside sources and the change note of the slice state the base commit's declaration and program, the folders setting and the new words, and the change note carries the proof ids of OSO.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The whole engine suite is the one command for every test: it holds every test file that carries an id of the two specs, every test that reads the spec folder (`test_spec_budget.py`, `test_spec_form.py`, `test_specs_name_no_workflow.py` and the temperspec package's own tests, which `test_workflow_packages.py` runs) and every test that names an edited file by its path, so none is left out. The expand step writes the proof table.

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: line 103 says a source's declaration is read from `tempergraph.commands.json` with no word on the base commit, the program check, `run.outside_program_folders` or the words `no base commit` and `source program changed` (`test_outside_neutral.py` reads the paragraphs that hold `outside_sources`)
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`: the change note `E0.12.1-17` describes a source read from the repository's file with no base commit rule; its note and proof ids are extended (the tests select it by its proof ids and pin no id)
