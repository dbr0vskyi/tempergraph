This repository's own `tempergraph.commands.json` declares the source folders, the command that runs one test file of each test folder and the helpers, so that the code gate's base proof can fail a vacuous test here, and a test of the repository fails when a test folder exists that no declaration covers (issue: #592; follow-up of n6; hand-over #617)

Ready (2026-12-14), standard, after `n6b` has landed (if the package does not yet read a declared "ran and failed" form and refuse a plan's extra arguments, stop and say so). REPOSITORY CONFIGURATION, run on the workflow package temperspec: it changes this repository's declaration file and one test of the repository, no code of the package or the engine. Where this request needs something the package or engine does not do, it stops and states the need in workflow-neutral terms.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-14, operator): where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run. Inside the run it is enough that the report says, by reading the base code, why each new test would fail there. The missing base run is not a blocker for any gate. Version note (2026-12-14, operator): engine 0.12.0 and temperspec 0.9.0 were released on 2026-12-14; their change-note files are released and are not edited. Trunk is at engine 0.12.1 and temperspec 0.9.1, both unreleased: where this request names `0.12.0.json` or `changes/0.9.0.json` for the change note, read `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` and `plugins/temperspec-tgraph/changes/0.9.1.json`. The plan gate's check of this package can take 15 to 30 minutes on this repository until request `n7` lands; that is known and is not a fault of this run.

Known to bear on it, read before the plan:

- Package: `repository-commands.spec.md` (RCM-B1, RCM-B7, RCM-B12 to RCM-B14 and what `n6b` added), `proving-tests-at-the-base.spec.md` (PTB-B2, PTB-B3, PTB-B9).
- The repository's other declarations: `tempergraph.regenerations.json` (its `python_path` entries are the precedent for source folders), `plugins/tempergraph/engine/tests/test_long_commands_declaration.py` (a test that reads this file; the precedent for where the new test lives).
- Left as built, not settled here: Q70 (no changed environment for a base command) and Q71 (a pass at the base with unknown source folders is "not verified"). This request ends Q71's effect HERE by declaring the folders; it does not change the rule.
- `commands` and `long_commands` stay as they are: the gates run the same commands as today.

## Measured

Base: trunk `4d39112c1`; `tempergraph.commands.json` holds `schema_version`, `commands`, `long_commands` only.

- Test folders in the repository (`git ls-files`, outside the case fixtures under `evals/`): `plugins/tempergraph/engine/tests` (493 files, with `conftest.py` and `fixtures/` inside, and `plugins/tempergraph/engine/conftest.py` beside the folder), `plugins/temperspec-tgraph/tests` (96, `conftest.py`; `pytest.ini` beside), `plugins/doc-refresh-tgraph/tests` (2), `plugins/release-notes-tgraph/tests` (1), `site/tests` (8, `conftest.py`) and `plugins/tempergraph-monitor/tests` (TypeScript and fixtures; no runner is tracked or declared).
- Cost of one proving file, from 310 finished single-file `pytest` rows of the stored command runs of every thread of the package (`.tempergraph/runs/temperspec/*/command_runs.jsonl`): median 11 s, 75th percentile 35 s, 95th 985 s; 74% take 30 s or less, 17% over 300 s; slow files by median: `test_workflow_packages.py` 890 s, `test_parallel_reading.py` 530 s, `test_independent_review.py` 110 s. No base-run row exists in `n6`, `n5b` or `n7` (their gates ran before `n6` landed); a new test at the base mostly stops at collection and costs less than these gate runs, plus one checkout each.
- Proving test files per plan (the `test` rows of 98 plans in `docs/plans`): median 4, mean 5, maximum 21.
- Expected cost per code gate once declared: a median plan, 4 files, about 1 minute of base runs; a mean plan, 5 files with the tail, about 3 minutes; a plan that names a slow file adds 2 to 15 minutes, once per changed test file (a second visit starts none). Each base run also takes the long-command turn (`python -m pytest` is a long command), and a thread has waited up to 37,000 s for it when other runs hold it; such a run is "not verified" and the gate goes on.

## Acceptance criteria

1. `tempergraph.commands.json` declares, in the keys the package reads (`python_path`, `test_file_commands`, `test_helpers`, and the "ran and failed" form `n6b` defines): the source folders the tests import from (at least the engine's source folder; the run reads how each package's modules are found and lists what a base run needs, or says why a folder is not listable); for each test folder with a runner the command that runs one file of it, from the folder where its tests run and starting with a declared `commands` entry; the helper files and folders outside the test folders (the `conftest.py` beside the engine's tests, each package's `pytest.ini`); and the exit codes of that runner that mean tests ran and one failed. Observable through the package's own readers: for a changed file in each such folder they give a command whose last word is the file, a changed helper is laid over the base, and a base run of an added test that imports a module the change adds still counts as proof (PTB-B4, as on trunk).
2. A test of the repository, beside `test_long_commands_declaration.py`, reads this repository's file and its tracked folders and fails when a folder named `tests` outside the case fixtures has no command covering it and is not named, with its reason, in the test's own short list of folders that have no runner (today: the monitor's). Must-fail fixtures both ways: a scratch tree with an added test folder that no entry covers fails the test; a declared command, helper or source folder that names no path of the tree fails it.
3. Everything else as on the base: `commands` and `long_commands` unchanged; `prepare` writes no file for this repository (RCM-B7); the existing tests pass. Existing tests change by one rule: only one that pins this file's exact content may change; each is listed in the report with its reason.

The report states, per test folder, the declared command and how the run checked it. The run cannot start a base run (a step runs only read-only git and the declared test commands); the operator proves enforcement at the landing review: one engine and one package test file, each a vacuous new test, must fail `ts-code-without`, and each a test that fails at the base must go on. Generated files are renewed by the regeneration step or at merge. One change note (`line` at most 25 words, `group` `Setup` or a group in `changes/0.9.0.json`) goes in `plugins/temperspec-tgraph/changes/0.9.0.json` only if the package's own files change; otherwise none. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_long_commands_declaration.py` with the test file the run creates, and `cd plugins/temperspec-tgraph && python -m pytest tests/test_commands_file.py tests/test_repository_commands.py tests/test_package_neutrality.py` and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- Declare the engine's and each package's commands with a `cd <folder> &&` prefix, as `test_file_commands` reads them.
- The new test lists test folders from `git ls-files` and compares them with the declaration through the package's readers or the engine's `repository_commands`.

## Out of scope

- Any change to the package's or the engine's code; per-test decisions; Q70 and Q71; running the monitor's tests; a base run inside the run.

Likely files: `tempergraph.commands.json`, one new test beside `plugins/tempergraph/engine/tests/test_long_commands_declaration.py`.

May run beside any request that does not edit `tempergraph.commands.json`. Must run after `n6b`.
