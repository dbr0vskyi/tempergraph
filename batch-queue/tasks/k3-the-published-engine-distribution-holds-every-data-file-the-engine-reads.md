The engine's published Python distribution (the wheel and the source archive that the publish workflow builds) holds every data file the engine reads from its own package at run time, shown by a CI test that builds the distribution and lists its contents and by one verb that reads change notes from an installed copy (found at the 0.12.0 release; companion of `k2`)

Ready (2026-12-15), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-15, operator): the owner decided the direction of this request on 2026-12-15 (queue documents, the decisions of that day). Where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate.

Owner decision (2026-12-15). Every data file the engine reads from its own package at run time is in the built distribution, proven by a test in CI that builds the distribution and lists its contents, and by running one verb that reads change notes from an installed copy. Whether the skills and the bundled workflow content belong in the distribution is not decided here (owner question in the report); this request covers only the data the engine itself reads.

Known to bear on it, read before the plan:

- `engine-pypi-publication.spec.md` (5,561 bytes): EPP-B1 to EPP-B6 own when a publish run starts, its commit, its environment and a version PyPI holds; none says what the files hold. The guide `getting-started.guide.md` says "the engine alone is also on PyPI ... This route gives you the command but not the skills": the PyPI route is a supported second way to install, for the command only. The plugin's launcher (`plugins/tempergraph/bin/tempergraph`) is the way to the skills and the managed engine. The record `the-engine-is-a-src-layout-python-package-inside-its-plugin` lists the PyPI release as its revisit condition and is not changed.
- `version-metadata.spec.md` (VER-B9, the change notes) and `engine-update.spec.md` (UPD-B27, change reports) name the notes the verbs show.

## Measured

Base: trunk `238876cc1`, engine 0.12.1 (unreleased). Paths under `plugins/tempergraph/engine/`.

- `pyproject.toml`: `[tool.setuptools.package-data] tempergraph = ["py.typed", "data/*.json"]` and `packages.find` with `where = ["src"]`. The glob is not recursive and `src/tempergraph/data/` has no `__init__.py`, so `data/changelog/*.json` (19 files, one per release) is in no distribution. The release preparation of 0.12.0 read the published 0.11.1 wheel: it holds `executor_compat.json`, `promotion.json`, `release.json` and no change note; the file is unchanged for 0.12.0.
- What the engine reads from its own folder at run time: `src/tempergraph/` `data/executor_compat.json` (`executor_compat.py`), `data/gate_design_rules.json` (`gate_design_rules.py`), `data/release.json` (`release.py`), `data/promotion.json` (`improve/promotion.py`, through `importlib.resources`) and `data/changelog/<version>.json` (`package/changelog.py` near line 23, `CHANGELOG_DIR`). No other non-Python file lives in the package. The skills, hooks and bundled workflows are outside `engine/`, so no setting of this `pyproject.toml` could ship them.
- Verbs that read the change notes: `upgrade` and `upgrade-check` (`cli/upgrade.py`, pending items and the `changes` report), `workflows list` and `update --check` (counts and reports, `package/change_report.py`), the loader's `workflow_api_behind` warning (`package/loader.py` near line 126). From an installation with no `data/changelog` they show no pending item and no change, with no error: a wrong answer, not a refusal. `update`, `install` and the managed environment need the plugin's staged engine and do not run from a wheel.
- CI (`.github/workflows/ci.yml`) installs `python -m pip install -e '.[dev]'` (pytest, pytest-xdist, python-dateutil, ruff, mypy) and has no build tool; `publish-pypi.yml` installs `build` and `twine` in its own job. `tests/test_publish_pypi_workflow.py` reads the workflow file as text. Nothing builds a distribution in CI.

## Acceptance criteria

1. A test that CI runs builds the sdist and the wheel of the engine from the repository and lists their contents. It fails when any file the engine reads from its own package (the list above, found by the test from the package's non-Python files, not typed by hand) is missing from either, and it names each missing file. Must-fail: on the base it fails for the 19 files of `data/changelog/`. The test uses a build tool that is installed where CI runs it: `pip` and the `setuptools` the build backend names are there, `build` is not, so the run adds `build` to the `dev` extra (a visible change of `pyproject.toml`, stated in the report) and builds with it without network where it can; it never skips silently when the tool is missing.
2. The distribution ships those files: the package-data setting covers `data/**/*.json` (or the packaging the run chooses), and the test of criterion 1 passes. Files the engine does not read, such as tests, are not required to be in it.
3. One verb that reads change notes runs from an installed copy of the built wheel: the wheel is unpacked or installed into a scratch folder with no dependencies fetched, the engine's own repository folder is not on the path of that process, and `upgrade-check <fixture package>` with `--json` (read-only, model-free) on a fixture package stamped for an older engine lists the pending items and the `changes` report that its change notes hold. The test shows the process imported `tempergraph` from the scratch folder. Must-fail: with the change notes missing the same call lists none.
4. The spec states what the published distribution holds and claims: the engine and the data it reads, the verbs that need the plugin (`install`, `update`) and are not claimed, and that skills, hooks and bundled workflows are not in it. It goes to `engine-pypi-publication.spec.md` (about 25,000 bytes free) as a behaviour with an acceptance line. Everything else is as on the base: the publish workflow (EPP-B1 to EPP-B6, `test_publish_pypi_workflow.py` unchanged), the version, the entry point and every other test.

Existing tests change by one rule: none is expected to change; a test that counts the `dev` extra's entries may, and is named in the report. Each new test carries its spec behaviour id.

Generated files stay as the generators write them. One change note, with a human `line` of at most 25 words and a `group` already in use (`Release notes`), goes in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite; the new test builds twice at most and says so if it is slow.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_publish_pypi_workflow.py` (add each new test file), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- `package-data` `tempergraph = ["py.typed", "data/**/*.json"]`; a test that unpacks the wheel with `zipfile` and the archive with `tarfile`, compares against the files under `src/tempergraph` that are not `.py`; `PYTHONPATH` at the scratch folder with `-I` off for the one verb.
- If an installed copy cannot find a note, `upgrade-check` could say so instead of listing nothing; that is a second request.

## Out of scope

- Skills, hooks and bundled workflow content in the distribution (owner question); publishing 0.11.2 to 0.11.4, which were released on the code host and never uploaded; a release or an upload.
- The minimum engine of a package (`k2`).

Likely files: `plugins/tempergraph/engine/pyproject.toml`, a new test file, `docs/specs/engine-pypi-publication.spec.md`, one change note.

Must not run beside a request that edits `pyproject.toml` of the engine or `engine-pypi-publication.spec.md`. May run beside `k2` (no shared file).
