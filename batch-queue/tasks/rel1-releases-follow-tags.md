A plugin version that CI tags on `main` gets its GitHub Release with the version's change notes, without a person (issue: #276)

Ready, all five criteria. Repository files only (`.github/`, the tag script's tests and spec, `CONTRIBUTING.md`); no engine source and no workflow package changes. Owner decision of 2026-12-03 (D14, was Q7): "go with recommendations": the PyPI publish follows the engine tag by itself, with one approval step the owner clicks.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

- The job `tags` of `.github/workflows/ci.yml` runs `python .github/tag-versions.py --head "$GITHUB_SHA" --remote origin` on a push to `main` and creates the annotated tag `<plugin>--v<version>` (`version-tags.spec.md`, VTG-B1 to VTG-B15; `CONTRIBUTING.md`, "Version tags"). Nothing in the repository creates a GitHub Release (`git grep -i 'gh release'` on `main` finds no command).
- Owner decision of 2026-11-29 on #276: each version tag also gets a GitHub Release; the tag job is to create it. Owner, 2026-12-03: create the missing ones now and automate ("I thought it was automated").
- On 2026-12-03 the remote held 20 tags and 11 releases; the newest release was `tempergraph--v0.6.0` (2026-12-01). The nine missing ones were created by hand that day: engine 0.7.0, 0.7.1, 0.8.0, 0.8.1, 0.9.0, 0.10.0, `temperspec-tgraph` 0.6.0 and 0.7.0, `tempergraph-monitor` 0.4.1. All 20 tags now have a release; `tempergraph--v0.10.0` is "Latest".
- The form of all 20 releases: title `<plugin> <version>`; body `` Commit `<8 hex of the tag's commit>`. Change notes from `<path of the notes file>`. ``, then one `### <Kind>` section for each kind the notes hold, in the order Added, Behaviour, Changed, Tightened, Executor, each entry a line `- **<id>** <subject>: <note>` in file order; no draft, no prerelease; only the newest engine release is marked latest. A generator of this form reproduced the 11 older bodies byte for byte.
- Notes files: `plugins/tempergraph/engine/src/tempergraph/data/changelog/<version>.json` for the engine, `plugins/<plugin>/changes/<version>.json` for every other plugin (`CONTRIBUTING.md`, "Where change notes live"); the notes are read at the tagged commit.
- `.github/workflows/publish-pypi.yml` is started by hand (`workflow_dispatch` only) and uploads through PyPI trusted publishing with the environment `pypi`. PyPI holds `tempergraph` 0.7.1 (2026-12-02) and 0.10.0 (2026-12-03, a manual run on `729263d1`); 0.8.0, 0.8.1 and 0.9.0 were tagged and never published.

## Acceptance criteria

1. When CI tags a plugin version on `main`, a GitHub Release for that tag exists when the job ends, with no step by a person: its title and body have the form of the existing releases, built from that version's change notes as the tagged commit holds them; it is neither a draft nor a prerelease.
2. After the job, the release the repository shows as "Latest" is the release of the newest engine version; a release of another plugin, or of an older engine version, never takes that mark.
3. A re-run of the job, and a run for a tag that already has a release, creates no second release and changes no title, body or mark of an existing release; a tag on `main`'s history that has no release yet gets one on the next run.
4. A tag whose change notes are missing, unreadable or without an entry gets no release, the job fails and names the tag and the file, and the other plugins' releases are still created; a refusal by the code host fails the job the same way and is never passed over silently.
5. When an engine tag is created, the publish of that engine version to PyPI starts by itself through the repository's trusted-publishing workflow, and waits for one approval by the owner before anything is uploaded: the publish job runs in a protected environment (`pypi`) and uploads nothing before the approval. A tag of another plugin starts no publish; a version PyPI already holds is not a failure of the job; the manual start stays possible.

Each new test carries the id of the criterion it proves and reads notes files as the repository holds them; the tests of the tag script and of the job's workflow file pass, and `ruff check` passes. No criterion depends on a command the run cannot start: the live proof is the first push to `main` after the merge, read by the operator.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_repository_tags.py tests/test_ci_tags_job.py -n 0` with each test file the run creates, and `cd plugins/tempergraph/engine && ruff check .`; from the repository root, `python .github/check-versions.py`.

## Decided (was Q7 of `OWNER-QUESTIONS.md`)

The publish follows a new engine tag, with an approval in front. The approval is the protection rule of the environment `pypi` (required reviewers), which the owner sets in the repository settings: it is not in a file, so no test of this request can prove it; the workflow file names the environment and the report says that the rule must be set before the first tag after the merge. Evidence for the change: three engine versions of one week (0.8.0, 0.8.1, 0.9.0) never reached PyPI, and 0.10.0 reached it only by a manual run on the day of its merge.

## Proposed design (not binding)

Checked: `version-tags.spec.md`, `CONTRIBUTING.md` ("Versions and change notes": "Where change notes live", "Version tags"), the comments of #276 (the owner's decisions of 2026-11-29; the result comment that names releases as the next slice). Discovery may choose otherwise and says why.

- Extend `.github/tag-versions.py`, or add a script beside it that the job `tags` runs after it: for each plugin tag on the head's history that has no release, build the body from the notes at the tag and create the release with the tag verified; mark latest only for the engine tag with the highest version. `--dry-run` prints what it would create.
- The job `tags` keeps `contents: write` on this job only and gains nothing else; `gh` with the job's own token, or the REST API. Actions stay pinned by SHA.
- For criterion 5: a release event or a `workflow_call` from the tag job starts `publish-pypi.yml` for an engine tag; `id-token: write` stays on the publish job only; the approval is the environment's protection rule, set by the owner in the repository settings, not in a file. A tag pushed with the job's own token starts no other workflow by a push event, so the start is a call from the tag job or a dispatch, not `on: push: tags`.
- The body form is stated in `version-tags.spec.md` (or a spec beside it), so that the hand-made releases and the job's agree; `CONTRIBUTING.md`, "Version tags", says that the release follows the tag.
- No tag is created, moved or deleted by the new part; no existing release is edited.

## Out of scope

Editing the 20 existing releases; `released_at` (#15); the site's release list (`site/blog/releases.json`); the three other "Wanted" points of #276 (the tag exists; the build's commit in the release record; the dependency range); publishing the engine versions PyPI skipped.

Likely files: `.github/tag-versions.py` (or a new script beside it), `.github/workflows/ci.yml`, `.github/workflows/publish-pypi.yml`, `plugins/tempergraph/docs/specs/version-tags.spec.md`, `plugins/tempergraph/engine/tests/test_repository_tags.py`, `tests/test_ci_tags_job.py`, `CONTRIBUTING.md`.

Must not run beside: a request that edits `.github/` (workflow files, `tag-versions.py`, `check-versions.py`, `labels.yml`), `version-tags.spec.md` or the "Versions and change notes" section of `CONTRIBUTING.md` (`i307b` edits `CONTRIBUTING.md`: check the section). May run beside an engine-source or package run by files. Expected lane: standard. It does not fit the quick lane (`ts-tri-route`, `ts-code-lane`: at most 3 acceptance criteria, 2 code files, 200 changed lines, 2 behaviour ids, 30 spec lines): 5 criteria, a script, a workflow file and two test files, and more than 2 new behaviours in the spec.

Order: after `f2b-gate-judge-and-criteria`; before `i325`.
