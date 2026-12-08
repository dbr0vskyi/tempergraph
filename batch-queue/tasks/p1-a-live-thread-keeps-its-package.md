A thread that started under one version of a workflow package keeps grading by that version's checks, judges, criteria and prompts when the package is registered again while the thread is live or paused, and a person can see which version it runs on (issue: #480; related #313)

Ready (2026-12-09), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture package registered twice with a changed check; the engine names no workflow and no check of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: `state-and-run-migration.spec.md` (MIG-B15, a workflow changed under a thread; the engine already records `workflow_changed` and applies change rules on resume), and the accepted decision records on a package registered from a local source. No accepted record is rewritten: pointer or superseding record only, or ask the owner.

## Measured

- Registration records a path, not a copy. `package/registry.py:131`, `register`, validates a local source folder and writes an entry whose `path` is that folder (the entry is kept in `registry.json` under the home folder); registering again from the same folder rewrites the entry and keeps no earlier content.
- Every command loads the package afresh from that path. `cli/main.py:1479` builds `Env(catalog=from_registry())` for every verb but the light ones; `catalog.py:73`, `from_registry`, calls `load_package(Path(entry["path"]))` for each entry (`catalog.py:47`, `package/loader.py`), and `cli/main.py:431`, `_spec`, hands the run the spec from that catalog. A resumed thread therefore gets the checks, judges, criteria and prompts that are on disk in the registered folder when the command runs.
- What the engine does about a change today. At resume `run/runner.py:457` compares the thread's recorded `workflow_version` with `_content_version(spec)` (`runner.py:287`, `full_version`) and, when they differ, writes `workflow_changed` and applies the change rules of MIG-B15 (`runner.py:1092`); it does not keep the old content. The record holds a version string, not the package files.
- Evidence (issue #480): on 2026-12-06 thread `temperspec/l1` failed a check, `ts-code-named`, that did not exist when it started, added by the landing of `h1` (#418); `temperspec/q7b`, `temperspec/g4b` and `temperspec/q8` were live at the same landing and were exposed the same way. A failure of a check the run's plan could not have known costs a retry session and may spend the retry budget.
- Not confirmed from the code: whether a thread that is running (not paused) between two commands re-imports the package; the run reads the content again at each resume, which is the path measured above. The run confirms it with the fixture.

## Acceptance criteria

1. A thread that started under one version of a package and is live or paused keeps grading by that version's checks, judges, criteria and prompts after the package is registered again with a changed check; proven with an engine fixture package registered twice (the second time with a check that now fails), where the live thread's gate result is the first version's and the result of the changed check never appears in its records.
2. A person can see which package version a thread runs on and whether a newer one is registered: `status` and `why` show the thread's version and the registered version, as ids and numbers only.
3. A move to the new version is an explicit act (a resume option or a separate verb, not prescribed), refused without it, and it is recorded in the thread's records with the old and the new version and who asked; the existing `workflow_changed` rules of MIG-B15 apply at the move.
4. A thread started after the registration uses the new version; a package registered once and never changed behaves exactly as today, and the existing registration, catalog and migration tests pass unchanged.

The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the change adds one note, with a short human `line` and a `group`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a model call or on a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_source_rules.py` with each existing registration, catalog and migration test file the run touches or beside which it adds a test, each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked on trunk: `package/registry.py` (`register`), `catalog.py` (`from_registry`), `cli/main.py` (`_spec`), `run/runner.py` (`workflow_changed`, `_content_version`); discovery may choose otherwise and says why.

- At a thread's start keep a snapshot of the package content the thread runs on (a copy in the thread's state or a content digest plus a copy keyed by it), and load a resumed thread from its snapshot.
- Show the snapshot's version and the registered version in `status` and `why`.
- The move is a resume option (for example `--use-registered`) that records `workflow_changed` with the actor and reason.

## Out of scope

Versions a run raises that belong to the merge (#313); the migration rules for a changed workflow (MIG-B15 stay); a new check that tells the next attempt which checks are new (the second direction of the issue) unless the same change settles it, and the request says which; the plugin cache path and installed packages (`installed_into`).

Likely files: `package/registry.py`, `catalog.py`, `package/loader.py`, `cli/main.py` (`_spec`, the resume options), `run/runner.py`, `observe/detail.py` and the verbs that print `status` and `why`, the state layout files, `state-and-run-migration.spec.md`, tests beside them; the version files and one change note.

Must not run beside: a request that edits `cli/main.py` (the resume path), `run/runner.py` or `catalog.py` (`o1b` and `o2` edit `cli/main.py`; `o1b` reads `why`), or one that edits `package/loader.py`. Shares `cli/main.py` with `o1b` and `o2`; no file with `q1` to `q6`. May run beside a package-only run. Cost class: standard.

Order: slot 1 or 2, after `o1b` and `o2` where they share `cli/main.py`.
