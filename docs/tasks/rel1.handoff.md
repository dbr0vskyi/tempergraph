# Hand-off: rel1

## Problem

A plugin version that CI tags on `main` gets no release on the code host, and an engine tag starts no PyPI publish, so a person does both by hand (issue #276). Discovery wrote the release rules and the publish rules as two new specs, changed the tag job's access rules in the tag spec, and ended every open question of the triage note. The plan builds the release step, the start of the publish and their tests.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/version-releases.spec.md` (VRL-B1 to VRL-B7 for the release, its title, its body and the notes at the tagged commit; VRL-B10 to VRL-B14 for the failure rule; VRL-AC1 to VRL-AC7 and VRL-AC10 to VRL-AC13)
- G2: `plugins/tempergraph/docs/specs/version-releases.spec.md` (VRL-B8, VRL-AC8)
- G3: `plugins/tempergraph/docs/specs/version-releases.spec.md` (VRL-B1 for a tag from an earlier run, VRL-B9 for a release that exists; VRL-AC1, VRL-AC9)
- G4: `plugins/tempergraph/docs/specs/engine-pypi-publication.spec.md` (EPP-B1 for the start by an engine tag the job creates and by no other, EPP-B3 for the manual start, EPP-B4 for the environment, EPP-B6 for a version PyPI holds; EPP-AC1, EPP-AC3, EPP-AC4, EPP-AC6)
- G5: `plugins/tempergraph/docs/specs/version-tags.spec.md` (VTG-B20 gains a scenario for a release, VTG-B22 covers writes and the start of a workflow run, VTG-B26 is new; VTG-AC16 reworded, VTG-AC19 new) and `plugins/tempergraph/docs/specs/engine-pypi-publication.spec.md` (EPP-B5, EPP-AC5: the identity token on the upload job only). VTG-B21 and VTG-AC15 stay true as written: the tag job gains `actions: write` beside `contents: write` and every other job stays at the file's default.
- G6: `plugins/tempergraph/docs/specs/engine-pypi-publication.spec.md` (EPP-B4, EPP-AC4), option a

## Uncertainties closed

- U1: Answered: criterion 3 forbids a changed mark on an existing release, and the task's design marks Latest only for the engine tag with the highest version (`batch-queue/tasks/rel1-releases-follow-tags.md`, lines 20 and 36); the code host moves the mark itself when a release is created with it (research note `starting-the-engine-publish-from-the-tag-job.rsrch.md`, F7). VRL-B8 sets the mark at creation only and VRL-B9 leaves every existing release unedited, so there is no repair: a wrong mark that a person caused stays until a person fixes it.
- U2: Answered: VRL-B8 compares a tag with the highest engine version tag the remote holds, so an older engine tag whose release is created later gets no mark (criterion 2, task line 19, "never takes that mark"), and when the newest engine tag has no release the mark stays on the release that holds it. One part is assumed: that a release created with the mark off leaves the current holder where it is (F7 of the research note: the pages imply it, none states it). If wrong: the mark moves to the release the job created, the first run after the merge that creates an engine release shows it, and the spec then needs a rule that restores the mark.
- U3: Answered: the tag job starts the publish as a dispatch for the engine tag. An event the built-in token causes starts no workflow but a dispatch (research F1), and trusted publishing cannot run in a reusable workflow (F2), so `workflow_call` is not a route. `.github/workflows/publish-pypi.yml` holds only `workflow_dispatch` (lines 7-8), its build job checks out the run's own ref (line 18) and `id-token: write` sits on the upload job only (lines 35-36); the tag job's block holds only `contents: write` (`.github/workflows/ci.yml`, lines 120-121), so it needs the right to start a run (VTG-B26). The version uploaded is the one of the tagged commit (EPP-B2), and the identity token stays on the upload job (EPP-B5).
- U4: Answered: EPP-B6 states the result that either way gives, a version PyPI holds ends the run as passed, and the way is left to the plan: the upload's `skip-existing`, which its README advises against for PyPI, or a check of the index before the upload job (research F8). The upload step has no `with:` block today (`.github/workflows/publish-pypi.yml`, lines 38-42).
- U5: Answered: criterion 5 says "when an engine tag is created" (`batch-queue/tasks/rel1-releases-follow-tags.md`, line 22), the triage note leaves out the versions PyPI skipped, and the script passes a tag that exists before it reads any notes (`.github/tag-versions.py`, lines 161-164). EPP-B1 starts the publish if and only if the job created the engine tag, so a re-run starts none and the three skipped versions stay unpublished.
- U6: Assumed: the release is a step of the tag job that runs after the tag script whether or not the script failed a plugin, and VTG-B10 and VTG-B11 keep speaking of tags only. The script cannot carry the release of a tag that exists, because its loop passes a tag the remote holds before any notes are read (`.github/tag-versions.py`, lines 161-164), so the release work needs a pass over the version tags of its own (VRL-B1, VRL-B13). If wrong: the plan puts the release in the same script, a failed release must then count as a failed plugin so that VTG-B10 and VTG-B11 stay true, VTG-B12 to VTG-B14 need a release clause, and the spec changes in the same change.

## Changed documents

- `plugins/tempergraph/docs/specs/version-releases.spec.md`: new
- `plugins/tempergraph/docs/specs/engine-pypi-publication.spec.md`: new
- `plugins/tempergraph/docs/research/starting-the-engine-publish-from-the-tag-job.rsrch.md`: new
- `plugins/tempergraph/docs/specs/version-tags.spec.md`: edited (VTG-B20, VTG-B22, VTG-B26, VTG-AC16, VTG-AC19 and two rows of `Does not own`)
- `plugins/tempergraph/docs/specs/overview.spec.md`: two lines in the list of component specs, one for each new spec. The overview had 2 bytes of room under its 30,720-byte budget, so seven existing description lines were shortened to make room, which is collateral to the task: the telemetry line lost its link to the decision record (three other specs cite it), and the lines of the pull-request read, visit session record, engine identity, review repeats, cause bindings and command run environment specs lost wording that those specs state themselves.

## Decisions

- G6: default taken a. EPP-B4 states that the upload runs only from a job in the environment `pypi` (testable from the workflow file); the approval rule itself is a row of `Depends on` marked Outside, and `CONTRIBUTING.md` and the code report name it. The answers file of the pause lies outside this session's working directory and its read was denied, so no answer was read; if the owner answered b, a behaviour for the reviewers rule is missing.
- Criterion 3's "a tag on `main`'s history that has no release yet" is read as every version tag of a plugin at the head whose commit is in the head's history (VRL-B1), not only the tag of each plugin's current version (stated by the task).
- The Latest mark is set when the release is created and never edited afterwards (stated by criterion 3 and the task's design).
- The engine publish starts as a dispatch from the tag job (research F1, F2, F4); assumption A4's `workflow_call` is not a route.
- The release and the start of the publish are stated for the tag job, not the tag script; the script's exit statuses (VTG-B10, VTG-B11) are unchanged.
- The body form (VRL-B2 to VRL-B5) is the one the task states for the 20 existing releases (A1); it was not read from the live releases, because this step has no shell and the repository's own pages are not fetched.

## Inferred behaviours

- VTG-B26 and VTG-AC19: the tag job's right to start a workflow run; source research F1, F2 and F4, and `.github/workflows/ci.yml` (lines 120-121); criterion 5 asks for a start from the tag job and names no permission.
- EPP-B2: the publish builds the commit it was started for; source `.github/workflows/publish-pypi.yml` (lines 12-28: the build job checks out the run's own ref and builds the version of `pyproject.toml` there) and research F3; criterion 5 asks that "that engine version" is published.
- EPP-B5 and EPP-AC5: the identity token for the upload job only; read in `.github/workflows/publish-pypi.yml` (lines 9-10 and 35-36) and named by the task's design (line 38).
- EPP-B1, its clause "whether or not the job failed another plugin or tag": no criterion asks; source the triage note's Goal and the rule of VTG-B9 that one failure leaves the others.
- VRL-B1, its scenario of a tag outside the head's history getting no release: the converse of criterion 3, which speaks of `main`'s history.
- VRL-B9, its scenario of two pushes: the case of two runs at once, covered by VTG-B25.
- VRL-B12 and VRL-B14: follow VTG-B8 and VTG-B11; criterion 4 asks for "no release" and "the job fails".
- VRL-B13, its clause for a plugin the tag script fails: criterion 4 asks that "the other plugins' releases are still created"; read in `.github/tag-versions.py` (lines 156-178 and 181-184: a failed plugin leaves the others and the run exits 1).
- VTG-B22 widened to cover a release and the start of a workflow run: assumption A2 and the task's design (line 37); research F5.

## Open questions

- None

## Left to the plan

- U7: how the body shows an entry of a kind outside the five (`deprecated`, `renamed` or `removed` of VER-B9, or an unknown kind) and an entry with no `note`; VRL-B4 and VRL-B5 are silent on both. Settle against the notes files and the 20 existing bodies, and drop no entry without a line.
- U8: the number of releases one run creates and their order. The mark is stated on each release, so the order does not decide it.
- How the job learns that it created the engine tag, for EPP-B1: the script prints `tagged <tag> <head>` and writes no output (`.github/tag-versions.py`, line 171; research F10).
- The dispatch for EPP-B1: its ref (the tag, which the deployment rules of the environment `pypi` must admit, or `main` with the tag passed in) and a check that the built version equals the tag's version.
- How EPP-B6 is met, and whether a version PyPI holds still asks for the approval (research F9 leaves it open).
- What the tag job does when the start of the publish is refused and when the code host cannot say which tags have a release: no criterion asks, and each should end the job as failed with the reason.
- What "has a release" means for a draft release of the tag: no criterion asks.
- The order and the conditions of the job's steps, so that the release step and the start of the publish run when the script failed a plugin (VRL-B13, EPP-B1).
- Whether a dry run covers the release step: VTG-B13 and VTG-B14 speak of tags only, and the task's design (line 36) asks for a dry run that no criterion asks for.
- The first run after the merge: all 20 tags have releases, so it creates none and starts no publish; the live proof is the first push that raises a plugin version, read by the operator (task line 24).
- `CONTRIBUTING.md`, "Version tags": says that the release follows the tag, names the required-reviewers rule of the environment `pypi` and that the owner sets it before the first engine tag after the merge (G6, option a); the code report says the same.
- Tests: `test_ci_tags_job.py` (lines 111-123) names `version-tags.spec.md` and the numbers 1 to 18 only, so it needs VTG-AC19 and the line and size budget, the overview link and a test for every criterion of the two new specs; lines 70-77 of the same file (only `tags` has a `permissions:` key) stay true under a dispatch and fail if a job with a `permissions:` key is added.
- Two at once: two tag jobs are serialised by VTG-B25, and a manual publish run beside a started one is settled by EPP-B6.
- A plugin that is renamed or removed: its old tags are not version tags at the head (the Purpose of `version-releases.spec.md`) and get no release.
- A version tag in the head's history whose notes cannot be read fails the job on every run until a person gives it a release by hand (VRL-B10, VRL-B14); no criterion asks for another way out.

## Reach

- `.github/check-versions.py` (lines 34-35 and 280-290): holds the same notes paths and the same "holds an entry" test as the tag script; the release pass reads the same files.
- `plugins/tempergraph/engine/tests/test_repository_versions.py` (lines 485-522): reads the `versions` job of `ci.yml` as text with a block reader like the tag job's; a change to the file's layout must keep it passing.
- `.github/workflows/pages.yml` (lines 44-47): the only other job with an `environment:` and a job-level `id-token: write`; unchanged, a precedent for the layout.
- `plugins/tempergraph/docs/specs/version-metadata.spec.md` (line 29): its `Does not own` names `version-tags.spec.md`, which `test_ci_tags_job.py` (lines 116-118) reads.
- `plugins/tempergraph/docs/specs/overview.spec.md` (lines 83-88): lists each component spec; `test_ci_tags_job.py` (line 114) reads it.

## Reading list

- `plugins/tempergraph/docs/specs/version-releases.spec.md` (VRL-B1 to VRL-B14, VRL-AC1 to VRL-AC13): the behaviours of the release step
- `plugins/tempergraph/docs/specs/engine-pypi-publication.spec.md` (EPP-B1 to EPP-B6, EPP-AC1 to EPP-AC6): the behaviours of the publish and its start
- `plugins/tempergraph/docs/specs/version-tags.spec.md` (VTG-B7, VTG-B9 to VTG-B14, VTG-B20 to VTG-B22, VTG-B25, VTG-B26, VTG-AC15, VTG-AC16, VTG-AC19): the tag job's access, token and failure rules that the new steps sit beside
- `plugins/tempergraph/docs/specs/version-metadata.spec.md` (VER-B19, VER-B21, VER-B22, VER-B29, lines 53-98): where change notes live, what makes them empty, and the engine plugin
- `plugins/tempergraph/docs/research/starting-the-engine-publish-from-the-tag-job.rsrch.md` (F1 to F10): why the start is a dispatch, the permissions, the Latest mark and the held version
- `.github/tag-versions.py` (lines 26-29, 100-131, 146-184): the notes paths, the notes reader, the plugin loop that passes an existing tag, and the exit statuses
- `.github/workflows/ci.yml` (lines 13-17 and 112-136): the file's default permissions, concurrency and the tag job
- `.github/workflows/publish-pypi.yml` (lines 1-42): the trigger, the build job, the upload job, its environment and its permission
- `.github/check-versions.py` (lines 34-35 and 280-290): the same notes constants and the entry test
- `plugins/tempergraph/engine/tests/test_ci_tags_job.py` (lines 17-34, 70-83 and 111-137): the text readers of `ci.yml`, the permission and secret tests, and the budget and criterion test
- `plugins/tempergraph/engine/tests/test_repository_tags.py` (lines 28-103 and 295-380): the scratch repository fixtures and the message and notes tests that the release tests resemble
- `plugins/tempergraph/engine/tests/test_repository_versions.py` (lines 485-522): the other test that reads `ci.yml` as text
- `CONTRIBUTING.md` (lines 210-216): "Where change notes live" and "Version tags", which the plan updates
- `batch-queue/tasks/rel1-releases-follow-tags.md` (lines 12-13, 24-26, 30, 36-40): the body form, the verify commands, the approval and the design the task proposes
