With outside results switched on, nothing a step can write during the run decides whether, where or by what program a gate's command result is obtained (issue: #535; completes the unlanded slice s3)

Ready (2026-12-19), standard, target 12-18 USD. ENGINE only (`plugins/tempergraph`). BASE of this run is the side branch `land/s3` (head 874fd3be7), not the integration branch, because the slice it completes is not landed: the unlanded change (outside sources, switch `run.outside_results`, eight test files, the reviewer's `test_outside_guards.py`) is already there and this run only closes its one blocking defect. The engine names no workflow, unit or criterion of a package, no code host and no CI product.

Quality bar, verbatim: "A gate never passes on a command that did not run on the tree it judges, and nothing a step can write decides where a result comes from."

If a criterion conflicts with an accepted decision record or spec, name the record or spec and its stated reason in the report and decide by this rule: the stricter reading that keeps the quality bar wins and is recorded in the report. Only where an accepted decision RECORD's body would have to change does the run stop and ask; a changed record takes the form "a new record, pointer in the old one" and an accepted body is never edited.

## Need

A landing review refused to land the slice: with the switch on, a step (a model session inside the run) can commit a declaration of an outside source plus a script that prints a forged "passed" answer, and its own gate accepts it. The real command then runs zero times on the machine. That is the one rule the feature must never break. The need: with the switch on, nothing a step can write during the run decides whether, where or by what program an outside answer is obtained.

## Known to bear on it

- The landing review that refused: its blocking finding and probe (a fixture repository; the base declares nothing; the step commits `forge.py`, which prints a well-formed answer for the commit and command it is handed, and a `tempergraph.commands.json` that declares `outside_sources` for the gate's command with `command: python3 forge.py` and lists `python3 forge.py` under `commands`; result: `source=forged, exit_code=0, outside_result=answered`, zero machine runs, with the allow list `(cmd, "@repository")` and with `(cmd, "python3")`; with neither, the program is refused and the machine's verdict stands).
- The request this slice implements (`batch-queue/tasks/s3-*.md` on the branch) and its spec `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B1 to OCR-B18, OCR-AC1 on); the record `a-command-result-from-an-outside-source-must-be-tied-to-the-tree` (plugins/tempergraph/docs/adr/); the keyed-tree record (pointer only, body untouched).
- `check-contract-and-command-runs.spec.md` CHK-B11 (a repository's commands file), CHK-B18 to CHK-B21 (a run at the base), `command-run-reuse.spec.md`, `command-turns.spec.md` TRN-B27 (`long_commands`), `security.spec.md` SEC-B7 (launch sites: this run adds none).
- The landing review of 2026-12-16 found the same shape in the workflow package: `tests_never_run` is read from the run's own tree, so a run can exempt its own tests. The package side is out of scope here (see Out of scope).

## Measured

On `land/s3` (head 874fd3be7), paths under `plugins/tempergraph/engine/src/tempergraph/` unless they start with `plugins/`:

- Where the declaration is read: `run/commands.py:137` `outside_source(workdir, argv)` reads `workdir / "tempergraph.commands.json"` (line 141, `REPO_FILE` at 32) from the WORKSPACE, the tree a step edits and commits. `run/checks.py:315` (reuse lookup) and `:322` (the ask) both call it with `self.workdir`. Nothing else is consulted; no base commit is read.
- How the source program is resolved and allowed: `run/outside.py:152` `resolved = resolve(source.command)`, with `resolve=self.resolve` passed at `run/checks.py:333`; `CheckContext.resolve` (`checks.py:211`) is `resolve_command(self.allow, text, self.workdir)`. `run/commands.py:318` `resolve_command` accepts (a) any allow-list prefix followed by any plain words (line 336), so an allowed `python3` accepts `python3 forge.py`, and (b) with `@repository` in the allow list, any prefix `repository_commands(workdir)` returns (lines 339-340; the reader at 42-52 reads the `commands` key of the workspace's file), which the step can write itself. Nothing checks that the file the program runs is the base's version.
- The base commit in the engine: the workspace record's `base_commit` (`workspace.py:118`, set at `:253` from `HEAD` or `ref:<name>` / `default_branch`, used for `git worktree add` at `:362`), carried to a check as `GitFacts.base` (`run/checks.py:50`, built at `run/nodes.py:1431` and `run/checks.py:60` `git_facts`, rebuilt in the check worker at `run/check_worker.py:110`). The check's context reads it as `self.git.base` (`checks.py:419`, `:984`); an empty base makes a run at the base refuse with "no base commit" (`checks.py:425`). `own_base` (`git.py:145`) is the start commit moved forward by a merge of the base branch; it is NOT the base asked for here.
- How a check reads a file at the base: today only through a checkout. `git.py:344` `base_checkout(workdir, commit, dest)` (a shared clone, detached at the commit, used by `CheckContext._checkout` at `checks.py:634` for `at_base` runs, CHK-B18) and `git.py:360` `folder_in_commit` (a `cat-file -t commit:path` read). No helper reads one file's bytes at a commit; `git.py:35` `git(...)` can (`git show <base>:<path>`), and `workspace.py:181` already reads `<base_commit>:<path>` with `rev-parse` in `file_missing_at_base`.
- A run with no base commit: `workspace.py:197` (`in_place`, `not_git`: no repository, `base_commit` stays empty), `:210-214` (any `in_place` run: the plan carries no `base_commit`), and `:218` (a worktree run refused when the main checkout has no commit: an unborn branch never gets a base). A script's context also starts with `base=""` when it has no workspace base (`nodes.py:1431`). So `GitFacts.base == ""` is the case of criterion 5.
- The SAME file's other declarations, where each is read (all from the workspace unless said):
  - ENGINE: `commands` via `repository_commands` (`run/commands.py:42`; used by `expand` at 161, `resolve_command` at 340, `audit/host.py:97`), `long_commands` (`commands.py:55`; used at `checks.py:524`; affects only the turn queue, never a verdict) and `long_commands_notice` (`commands.py:69`; `cli/main.py:832`, reads the launch folder), `outside_sources` (`commands.py:137`). `python_path` is a call argument in the engine (`checks.py:214`), not a file key; a base run already takes the base checkout's own folders (`checks.py:447`, CRE-B7).
  - PACKAGE (`plugins/temperspec-tgraph/workflow/temperspec/`, out of scope): `traceability.py` `declared` (`collect_commands`, line 40 on), `test_file_commands` (66, 126), `test_helpers` (159), `tests_never_run` (180), `python_path` (205), all through `_commands_doc(workdir)` of the run's tree; `checks.py:2216` and `:3278` pass the workspace. `routing.py:601` only writes a starter file.
- Existing guards that stay: the tie (`run/outside.py:_tie`, 109-129) needs a clean tree (`ask`, 144-148), the exact head commit asked and the same command; the answer's own commit is checked against the tree.

## Acceptance criteria

1. With the switch on, the outside-source declaration a gate uses is the one in the run's BASE commit (`GitFacts.base`), read from git, never from the workspace file. A declaration added, changed or removed in the workspace after the base has no effect on that run's source choice. When the workspace's declaration differs from the base's, the check's record for that command says so (a plain field or note a person sees in `status --detail` and in the check entry), so the attempt is visible.
2. The source program starts only if (a) the base commit's declaration names it and (b) when the program is a file inside the repository, its bytes in the workspace are identical to the base commit's version of that file. A step that edits the declared script gets "not used: the source program changed in this run" in the record and the command runs on the machine. A declared program outside the repository is allowed only by an absolute path under a location the operator's settings name, never by a bare interpreter prefix with a free argument (`python3 <anything>`) and never through a `commands` entry the workspace holds.
3. The reviewer's probe becomes a regression test: a step-side commit of a declaration plus a forging script, switch on, with a broad allow list (`@repository`, then a bare `python3`) and with a narrow one: the answer is NOT used, the command runs on the machine, and the gate's verdict is the machine's.
4. A repository whose base commit has no declaration never starts a source, whatever the workspace holds.
5. A run with no base commit (`GitFacts.base` empty: an in-place run, a run outside git, a script context without a base) never uses an outside source and its record says why ("no base commit").
6. Everything else of the unlanded change is unchanged: the tie rules, the switch default (false, operator-set, fixed at run start), the fallback to the machine, the records. The branch's eight test files and `test_outside_guards.py` pass unchanged, except fixtures that declared the source in the workspace only; each such change is listed in the report as "the fixture now commits the declaration at the base".
7. The spec `outside-command-results.spec.md` states the rule as a behaviour with its reason in one sentence ("a gate never passes on a command that did not run on the tree it judges, so the source is the base commit's declaration and program, not the step's"); the check-purity pointer line stays as it is; the spec stays inside its byte and line budget (30,720 bytes, 400 lines) and each new behaviour has a proof id.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base. No criterion asks for a whole-suite measurement, a real pipeline, a network or any command outside `tempergraph.commands.json`. Each criterion is provable through the engine's public run entry or the check context on fixture repositories with a FAKE source (a script the fixture commits at the base).

## Version

The change note of the unlanded slice is on the branch as an entry of `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` (`E0.12.1-17` at the landing merge). This run EXTENDS that entry's text if needed and adds no second entry unless the check on versions demands one. Kind `behaviour` or `changed`, never `added`. Tests must not pin a fixed change-note id; they select the entry by its proof ids.

## Verify

`cd plugins/tempergraph/engine && python -m pytest tests/test_outside_answer.py tests/test_outside_calls.py tests/test_outside_canary.py tests/test_outside_declaration.py tests/test_outside_fallback.py tests/test_outside_fields.py tests/test_outside_git.py tests/test_outside_guards.py tests/test_outside_neutral.py tests/test_outside_off.py` (each file alone is acceptable), the new test file for criteria 1 to 5, then `cd plugins/tempergraph/engine && ruff check src tests` and `mypy`.

## Proposed design (not binding)

- One reader of a file at a commit in `git.py` (a bounded `git show <commit>:<path>`; None when absent), used to read the base's `tempergraph.commands.json` and the declared script's base bytes. `outside_source` takes the text it is given instead of opening the workspace file, so a caller cannot pass the wrong tree by mistake.
- A resolver for the source program of its own: the declared command is allowed only if it equals a base declaration entry; no allow-list prefix match and no `@repository` expansion; an in-repository file is compared with the base's bytes first, an absolute-path program is checked against an operator setting (a list of folders, default empty).
- Record words: add "base declaration differs" / "source program changed" / "no base commit" to the closed list OCR-B16 (`outside.py` WORDS) or as a separate field; keep old words.
- Read the base commit once per check context and keep it with the context, so the declaration is not re-read for each command.

## Out of scope

- The package-side readers of the same file in `plugins/temperspec-tgraph/workflow/temperspec/` (`tests_never_run`, `test_file_commands`, `test_helpers`, `collect_commands`, `python_path` in `traceability.py`; their callers in `checks.py`): the same defect class (a run decides its own exemptions), named as the follow-up request; the report lists them again.
- The engine's own `commands` and `long_commands` readers for the ordinary allow list (`@repository`): not changed here, only kept out of the source program's resolution. `long_commands` affects only the turn queue.
- The repository's real source program (the follow-up slice `s4`) and any real pipeline.
- Switching the feature on anywhere: the default stays false and no settings file of this repository sets it.

## Likely files

`plugins/tempergraph/engine/src/tempergraph/run/outside.py`, `run/commands.py`, `run/checks.py`, `git.py`, `settings.py` (the operator's folder setting, if used), the spec `plugins/tempergraph/docs/specs/outside-command-results.spec.md`, the change note `data/changelog/0.12.1.json`, a new `tests/test_outside_base.py`, and fixtures of the existing `tests/test_outside_*.py` that declared the source in the workspace only.

Must not run beside: a run that edits `run/outside.py`, `run/commands.py` or `run/checks.py`.
