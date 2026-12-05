# Engine publication to PyPI

## Purpose

Each engine version reaches PyPI through one publish workflow that builds the engine's files from a commit and uploads them under trusted publishing, once the repository's owner has approved the upload. This spec owns when a publish run starts, which commit it builds, the environment its upload waits in, the identity token it requests and what it does with a version PyPI already holds. In this spec a publish run is one run of that workflow, an engine tag is the version tag of the engine plugin ([VER-B19](version-metadata.spec.md)) that the tag job creates ([VTG-B1](version-tags.spec.md)), and PyPI holds a version when it lists a release of the project with that version.

## Depends on

- `version-tags.spec.md`: the version tag and its creation (VTG-B1)
- `version-metadata.spec.md`: the engine plugin (VER-B19)
- Outside: PyPI, which holds the engine's files, refuses a file it already holds and accepts an upload from the repository's publish workflow and its environment `pypi` under trusted publishing
- Outside: the repository's CI service, which runs the workflow, issues an identity token to a job that requests one, holds a job that names an environment until the environment's protection rules have passed, and holds the owner's approval rule (required reviewers) of the environment `pypi`

## Does not own

- The tag of a plugin version, the tag job and its access to the repository: `version-tags.spec.md`
- The release that each version tag also has on the code host: `version-releases.spec.md`

## Behaviours

### EPP-B1 The tag job starts a publish run for the engine tag it creates

WHEN the tag job ends THE tag job SHALL have started one publish run for the tag of the engine plugin ([VER-B19](version-metadata.spec.md)) if and only if the job itself created that tag ([VTG-B1](version-tags.spec.md)), whether or not the job failed another plugin or tag.

- GIVEN a push that raises the engine plugin's version and another plugin's WHEN the tag job ends THEN one publish run was started, for the engine plugin's tag
- GIVEN a push that raises only another plugin's version WHEN the tag job ends THEN no publish run was started
- GIVEN an engine tag that exists and was never published WHEN the tag job runs for a later push THEN no publish run is started

### EPP-B2 A publish run builds the commit it was started for

WHEN a publish run is started for a branch or a tag THE publish SHALL build the files it uploads from the commit that branch or tag points to when the run is started.

- GIVEN a publish run started for the engine tag of version 0.11.0 after the main branch moved on to a commit that holds version 0.12.0 WHEN the run uploads THEN the files it uploads hold version 0.11.0
- GIVEN a publish run started by hand for the main branch WHEN it builds THEN it builds the version that the main branch holds

### EPP-B3 The publish can be started by hand

WHEN a person with write access to the repository asks for a publish run for a branch or a tag THE CI SHALL start it.

- GIVEN a person with write access WHEN they start the publish workflow for the main branch THEN a publish run starts for it

### EPP-B4 Files are uploaded only from the protected environment

WHEN a publish run uploads files to PyPI THE publish SHALL upload them only from a job that runs in the environment `pypi`.

- GIVEN a publish run WHEN the job that builds the files runs THEN nothing has been uploaded to PyPI
- GIVEN a rule of the environment `pypi` that needs a reviewer's approval WHEN a publish run reaches the upload job THEN the job does not start, and nothing is uploaded, until a reviewer approves

### EPP-B5 Only the upload job may request an identity token

WHEN a publish run starts its jobs THE CI SHALL allow only the job that uploads to request an identity token.

- GIVEN a publish run WHEN the job that builds the files requests an identity token THEN the request is refused
- GIVEN a publish run WHEN the upload job requests an identity token THEN the request is granted

### EPP-B6 A version PyPI holds is not a failure

WHEN a publish run would upload a version that PyPI already holds THE publish SHALL end the run as passed.

- GIVEN a version that PyPI holds WHEN a publish run for it ends THEN the run is passed
- GIVEN a version that PyPI does not hold and an upload that PyPI refuses WHEN the run ends THEN the run is failed

## Acceptance criteria

- EPP-AC1 (EPP-B1): In a scratch repository with a stand-in for the code host, a run of the tag job that creates the engine plugin's tag and another plugin's tag records one start of the publish workflow, for the engine plugin's tag; a run that creates only the other plugin's tag and a second run for the same push record none; and a run in which another plugin fails still records the start
- EPP-AC2 (EPP-B2): In the publish workflow file, the checkout of the job that builds the files names no fixed branch, tag or commit
- EPP-AC3 (EPP-B3): The publish workflow file keeps its manual trigger
- EPP-AC4 (EPP-B4): In the publish workflow file, the one job that holds the upload step runs in the environment `pypi`, and no other job holds an upload step
- EPP-AC5 (EPP-B5): In the publish workflow file, the permission `id-token: write` is set in the job that uploads and in no other job, and the file's default is `contents: read`
- EPP-AC6 (EPP-B6): The publish workflow file either sets the upload to skip the files PyPI holds, or checks PyPI for the version before the upload job and skips that job when PyPI holds it
