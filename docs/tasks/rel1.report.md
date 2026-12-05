# Code report: rel1

## Verification

Phase runs (plain commands, as the session saw them):

- Phase 1, `cd plugins/tempergraph/engine && python -m pytest tests/test_repository_releases.py -n 0 -q`: passed, 26 tests.
- Phase 2, `cd plugins/tempergraph/engine && python -m pytest tests/test_publish_pypi_workflow.py tests/test_ci_tags_job.py -n 0 -q`: passed, 17 tests.

Plan verification commands (run once through the check preview, after the report):

- `cd plugins/tempergraph/engine && python -m pytest tests/test_repository_releases.py tests/test_publish_pypi_workflow.py tests/test_ci_tags_job.py tests/test_repository_tags.py tests/test_repository_versions.py -n 0`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The result of those three is the gate's evidence; this report does not wait for it.

Specs outside the plan's front matter that I searched for the commands, files and messages the changed files give to someone outside (`ci.yml`, `publish-pypi.yml`, `release-versions.py`, `tag-versions.py`): the search of `plugins/*/docs/specs/` found only `version-tags.spec.md`, which the plan names. No other spec is made false.

## Deviations

- `.github/release-versions.py` is not marked executable: the session's shell has no `chmod`. The workflow and the tests run it as `python .github/release-versions.py`, so nothing depends on the mode bit; the plan's words "executable script" are met only in that sense.
- Gaps the plan left open and no row builds, as the plan states: the body for an entry of a kind outside the five of VRL-B4 (the entry is left out) and for an entry with no `note` text (the line ends with `: `); a tag whose entry has no `id`, `subject` or `kind` text gets no failure.
- Owner setting before the first engine tag after the merge (named in `CONTRIBUTING.md`): the required reviewers rule of the environment `pypi` and its deployment rules for the tag ref.
- No row is left unmarked. Every row's test was written before its code; no test was weakened or skipped.
