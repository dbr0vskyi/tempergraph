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

## Visit after the independent review

The review's blocking finding 1 (`.github/release-versions.py`): `released_tags()` ran before the publish start, so a code host that could not list releases ended the run with status 2 before any publish was started, and the engine tag the job had just created never got its publish (EPP-B1, AC 5). Fixed in `.github/release-versions.py` (row 1.2) and `plugins/tempergraph/engine/tests/test_repository_releases.py` (row 1.1); the tests were written first and failed for that reason:

- The script now starts the publish for the engine tag named in the `--tagged` file first, before it reads the remote's tags and before it lists the releases. A listing failure afterwards still prints `error: cannot list the releases: <reason>`, creates no release and exits 2; a refused start still prints its `FAIL <tag>: the publish was not started: <reason>` line before that. The docstring says so.
- New tests: `test_the_publish_of_a_new_engine_tag_starts_though_the_releases_cannot_be_listed` (the log holds exactly one `workflow run publish-pypi.yml --ref tempergraph--v0.11.0`, none for the other plugin's tag, no release created, exit 2) and `test_a_refused_start_and_releases_that_cannot_be_listed_both_end_the_run_without_a_release` (both reasons printed, exit 2, no release). The existing listing-failure test is unchanged.
- Phase re-run, `cd plugins/tempergraph/engine && python -m pytest tests/test_repository_releases.py -n 0 -q`: passed, 28 tests.

Non-blocking findings, not changed here: finding 2 (the overview's index lines): the lines the review names (TEL, CRE, EID, VSR, BND, OUT, SRV and others) come from earlier runs on this trunk, which `git log main..HEAD` for that file shows; this run's discovery added only the three index lines of `version-tags.spec.md`, `version-releases.spec.md` and `engine-pypi-publication.spec.md`, and the plan names no row for that file. Finding 3 (`--limit 1000` of the release listing): left as the plan states; past 1000 releases a released tag would look unreleased and `gh release create` would be refused, which fails the job.

## Deviations

- `.github/release-versions.py` is not marked executable: the session's shell has no `chmod`. The workflow and the tests run it as `python .github/release-versions.py`, so nothing depends on the mode bit; the plan's words "executable script" are met only in that sense.
- Gaps the plan left open and no row builds, as the plan states: the body for an entry of a kind outside the five of VRL-B4 (the entry is left out) and for an entry with no `note` text (the line ends with `: `); a tag whose entry has no `id`, `subject` or `kind` text gets no failure.
- Owner setting before the first engine tag after the merge (named in `CONTRIBUTING.md`): the required reviewers rule of the environment `pypi` and its deployment rules for the tag ref.
- No row is left unmarked. Every row's test was written before its code; no test was weakened or skipped.
