# Version tags of plugins

## Purpose

Each plugin version that reaches the repository's main branch is marked by one annotated Git tag, `<name>--v<version>`, which CI creates once and never moves, so that a released version can be found by name together with its change notes. This spec owns the tag (its name, its message and the rule that it is never moved), the script that creates it (`.github/tag-versions.py`, run with `--head <revision>`, `--remote <name>` and optionally `--dry-run`) and the CI job that runs the script, the tag job. In this spec the head is the revision given to the script, and a commit is in the head's history when it is the head or can be reached from it through parent commits.

## Depends on

- `version-metadata.spec.md`: the plugins the version check covers (VER-B6), where change notes live (VER-B21), what makes them empty (VER-B29) and the CI job that runs the version check on a push (VER-B26)
- Outside: git, which holds the head, its history and the tags of the remote, and takes the push
- Outside: the repository's CI service, which starts the workflow, applies its permissions and concurrency settings and supplies the built-in token
- Outside: the plugin manifest file of Claude Code, whose `name` and `version` name the tag

## Does not own

- That a plugin's version rises with its shipped content, and the CI job that checks it: `version-metadata.spec.md`
- The release that each version tag also has on the code host, which the tag job creates: `version-releases.spec.md`
- The publication of the engine to PyPI, which the tag job starts: `engine-pypi-publication.spec.md`

## Behaviours

### VTG-B1 A plugin version without a tag gets one

WHEN the script runs without `--dry-run` and the remote holds no tag named `<name>--v<version>` for a plugin at the head ([VER-B6](version-metadata.spec.md)), `<name>` being the `name` and `<version>` the `version` of its manifest at the head, and the script does not fail the plugin, THE tag script SHALL create an annotated tag of that name on the head commit and push it to the remote.

- GIVEN a plugin named `a` at version 1.2.0 with change notes for it and no tag `a--v1.2.0` on the remote WHEN the script runs THEN the remote holds an annotated tag `a--v1.2.0` that points to the head commit
- GIVEN a plugin whose folder name differs from the `name` of its manifest WHEN the script runs THEN the tag is named from the manifest's `name`
- GIVEN two plugins whose versions have no tag and a third whose tag is on an earlier commit of the head's history WHEN the script runs THEN both new tags point to the head commit and the third plugin gets none

### VTG-B2 Only new tags are written

WHEN the script runs, whatever its result, THE tag script SHALL change the refs of the remote only by adding the tags it creates, so that no branch changes and no existing tag is moved, replaced or deleted.

- GIVEN a remote with a branch, a tag on another commit and a plugin whose version has no tag WHEN the script runs THEN the remote's refs differ from before only by the new tag
- GIVEN a run in which every plugin fails WHEN the script ends THEN the remote's refs are the same before and after the run

### VTG-B3 A tag in the head's history stays

WHEN the remote holds the tag of a plugin's version and the tag points to the head commit or to another commit in the head's history THE tag script SHALL pass that plugin and leave the tag as it is, annotated or not.

- GIVEN a version whose annotated tag points to the head commit WHEN the script runs THEN the plugin passes and no tag is created
- GIVEN a version whose tag points to an earlier commit of the head's history and is not annotated WHEN the script runs THEN the plugin passes and the tag is neither replaced nor changed

### VTG-B4 A tag outside the head's history fails the plugin

WHEN the remote holds the tag of a plugin's version and the tag points to a commit that is not in the head's history THE tag script SHALL fail that plugin with a line that names the tag, the commit the tag points to and the head commit.

- GIVEN a tag that points to a commit the head's history does not hold WHEN the script runs THEN the plugin fails with a line that names the tag, that commit and the head commit, and the tag still points to that commit
- GIVEN a tag that points to a commit of the head's history WHEN the script runs THEN the plugin does not fail

### VTG-B5 A tag on the remote counts, whether or not the clone holds it

WHEN the remote holds the tag of a plugin's version and the local repository holds no tag of that name THE tag script SHALL apply VTG-B3 and VTG-B4 to the remote's tag.

- GIVEN a clone that fetched no tag and a remote tag on the head commit WHEN the script runs THEN no tag is created and the plugin passes
- GIVEN a clone that fetched no tag and a remote tag on a commit outside the head's history WHEN the script runs THEN the plugin fails as VTG-B4 says

### VTG-B6 The message of a tag

WHEN the script creates the tag of a plugin's version THE tag script SHALL give it a message whose first line holds the plugin's name and the version and whose following lines are the entries of that version's change notes ([VER-B21](version-metadata.spec.md)) in the order of the file, one line for each: the entry's `id`, a space and its `subject`.

- GIVEN the engine plugin's change notes for its version with two entries WHEN its tag is created THEN the message has three lines: the name and version, then the `id` and `subject` of the first entry, then those of the second
- GIVEN another plugin's change notes with one entry WHEN its tag is created THEN the message has two lines, read from the file VER-B21 names for that plugin

### VTG-B7 Change notes that cannot be read fail the plugin

WHEN a plugin's version has no tag on the remote and its change notes are missing at the head, or are empty, not valid JSON or without an entry ([VER-B29](version-metadata.spec.md)), THE tag script SHALL fail that plugin with a line that names the notes file.

- GIVEN a plugin whose version has no tag and no change notes file WHEN the script runs THEN the plugin fails with a line that names the file looked for
- GIVEN a plugin whose version has no tag and change notes whose `entries` list holds no object WHEN the script runs THEN the plugin fails with a line that names the file
- GIVEN a plugin whose version has its tag in the head's history and no change notes file WHEN the script runs THEN the plugin does not fail

### VTG-B8 A failed plugin gets no tag

WHEN the script fails a plugin THE tag script SHALL create no tag for that plugin.

- GIVEN a plugin whose change notes cannot be read WHEN the script runs THEN no tag is created for it, in the local repository or on the remote

### VTG-B9 One plugin's failure leaves the others

WHEN the script fails a plugin THE tag script SHALL create and push the tags that VTG-B1 calls for in the other plugins.

- GIVEN three plugins, one with its tag on a commit outside the head's history and two whose versions have no tag WHEN the script runs THEN the remote holds the two new tags

### VTG-B10 A run with no failed plugin exits 0

WHEN a run that found the head revision and reached the remote ends and no plugin failed THE tag script SHALL exit with status 0, whether or not it created a tag.

- GIVEN a run that created two tags and failed no plugin WHEN it ends THEN the exit status is 0
- GIVEN a run in which every version already has its tag in the head's history WHEN it ends THEN the exit status is 0

### VTG-B11 A run with a failed plugin exits 1

WHEN a run that found the head revision and reached the remote ends and at least one plugin failed THE tag script SHALL exit with status 1.

- GIVEN three plugins of which one fails and two get tags WHEN the run ends THEN the exit status is 1
- GIVEN one plugin whose tag is on a commit outside the head's history WHEN the run ends THEN the exit status is 1

### VTG-B12 A run that creates nothing says so

WHEN a run that is not a dry run creates no tag THE tag script SHALL print that nothing was created.

- GIVEN a second run for the same head WHEN it ends THEN it prints that nothing was created
- GIVEN a run that creates one tag WHEN it ends THEN it does not print that nothing was created

### VTG-B13 A dry run prints the tags it would create

WHEN the script runs with `--dry-run` THE tag script SHALL print each tag it would create together with the commit it would point to.

- GIVEN two plugins whose versions have no tag WHEN the script runs with `--dry-run` THEN it prints the two tag names, each with the head commit
- GIVEN a plugin whose version has its tag in the head's history WHEN the script runs with `--dry-run` THEN it prints no tag for that plugin

### VTG-B14 A dry run writes nothing

WHEN the script runs with `--dry-run` THE tag script SHALL write no tag, neither in the local repository nor on the remote.

- GIVEN a plugin whose version has no tag WHEN the script runs with `--dry-run` THEN afterwards neither the local repository nor the remote holds a tag for it

### VTG-B15 A missing revision or an unreachable remote exits 2

WHEN the head revision does not exist in the repository, or git cannot reach the remote, THE tag script SHALL exit with status 2, naming the revision or the remote.

- GIVEN a head revision the repository does not hold WHEN the script runs THEN it exits with status 2 and names that revision
- GIVEN a remote that git cannot reach WHEN the script runs THEN it exits with status 2 and names that remote

### VTG-B16 The tag job runs for a push to the main branch only

WHEN a CI run starts THE CI SHALL run the tag job in it only when a push to the main branch started the run.

- GIVEN a push to the main branch WHEN CI runs THEN the run holds a tag job
- GIVEN a pull request into the main branch that is opened or updated WHEN CI runs THEN the run holds no tag job
- GIVEN a run started with the workflow's manual trigger on the main branch WHEN CI runs THEN the run holds no tag job

### VTG-B17 The tag job waits for the version check

WHEN a push to the main branch starts a CI run THE CI SHALL start the tag job of that run only after the job that runs the version check on that push ([VER-B26](version-metadata.spec.md)) has passed.

- GIVEN a push whose version check job fails WHEN CI runs THEN the tag job does not run
- GIVEN a push whose version check job passes WHEN CI runs THEN the tag job runs after it

### VTG-B18 The tag job tags the pushed commit

WHEN the tag job runs THE tag job SHALL run the tag script with the last commit of the push as its head.

- GIVEN a push of two commits WHEN the tag job runs THEN the tags it creates point to the second commit
- GIVEN a later push that reached the main branch before the job started WHEN the job runs THEN its head is still the last commit of its own push

### VTG-B19 The tag job sees the whole history

WHEN the tag job runs THE CI SHALL provide the job with every commit in the history of the pushed commit.

- GIVEN a version whose tag points to a commit three commits before the pushed commit WHEN the tag job runs THEN the plugin passes as VTG-B3 says

### VTG-B20 The tag job may write to the repository

WHEN the tag job runs THE CI SHALL give it write access to the repository's contents.

- GIVEN the tag job WHEN it pushes a tag THEN the push is not refused for lack of access
- GIVEN the tag job WHEN it creates a release on the code host THEN the creation is not refused for lack of access

### VTG-B21 Other jobs may only read the repository

WHEN a job other than the tag job runs THE CI SHALL give it read-only access to the repository's contents.

- GIVEN the job that runs the version check WHEN it runs THEN it can read the repository's contents and a push from it is refused
- GIVEN a job added to the workflow with no access setting of its own WHEN it runs THEN it has read-only access

### VTG-B22 The tag job writes with the built-in token

WHEN the tag job writes to the repository or starts a workflow run THE CI SHALL authenticate with the workflow's built-in token, the workflow using no other secret.

- GIVEN the workflow WHEN the secrets each job uses are read THEN no secret other than the built-in token is named

### VTG-B23 A push to the main branch lets a run in progress finish

WHEN a commit is pushed to the main branch while a CI run for the main branch is in progress THE CI SHALL let that run finish.

- GIVEN a CI run for the main branch in progress WHEN a commit is pushed to the main branch THEN the run in progress is not cancelled
- GIVEN the tag job of a CI run for the main branch in progress WHEN a commit is pushed to the main branch THEN the tag job finishes and its tags are pushed

### VTG-B24 A new commit on a pull request cancels its run in progress

WHEN a pull request receives a new commit while a CI run for that pull request is in progress THE CI SHALL cancel that run.

- GIVEN a CI run in progress for a pull request WHEN the pull request receives a new commit THEN the run in progress is cancelled
- GIVEN a CI run in progress for one pull request WHEN another pull request receives a new commit THEN the first run is not cancelled

### VTG-B25 Tag jobs run one at a time

WHEN the tag job of a CI run is in progress and the tag job of another run is queued THE CI SHALL let the one in progress finish before the other starts.

- GIVEN a tag job in progress WHEN the tag job of another run is queued THEN the queued job waits and the one in progress is not cancelled

### VTG-B26 The tag job may start workflow runs

WHEN the tag job runs THE CI SHALL give it the right to start a run of another workflow of the repository.

- GIVEN the tag job WHEN it starts a run of another workflow THEN the start is not refused for lack of access

## Acceptance criteria

- VTG-AC1 (VTG-B1): In a scratch repository with a bare remote, a plugin whose version has no tag gets on the remote an annotated tag named from its manifest's `name` and version that points to the head commit
- VTG-AC2 (VTG-B1): A run for a head that raises two plugins creates two tags that point to the same commit
- VTG-AC3 (VTG-B2): A run changes the refs of the remote only by the tags it created, and the script's source holds no forced push, no tag deletion and no push of a deletion
- VTG-AC4 (VTG-B3, VTG-B10, VTG-B12): A second run for the same head leaves the remote's refs the same, prints that nothing was created and exits with status 0
- VTG-AC5 (VTG-B3): In a scratch repository with three plugins, a plugin whose version did not change and whose tag, annotated or not, is on an earlier commit gets no tag and does not fail, while the two plugins that were raised get theirs
- VTG-AC6 (VTG-B4, VTG-B11): A tag on a commit outside the head's history fails that plugin with a line that names the tag, that commit and the head commit, the exit status is 1 and the remote's tag still points to its first commit
- VTG-AC7 (VTG-B5): The run of VTG-AC6 made from a clone that has fetched no tag fails the plugin in the same way, and a remote tag on the head commit that the clone lacks is left alone
- VTG-AC8 (VTG-B6): The tag message of the engine plugin and that of another plugin each begin with a line that holds the name and the version and go on, in the order of the notes file that VER-B21 names, with the `id` and `subject` of each entry on a line of its own
- VTG-AC9 (VTG-B7, VTG-B8): A plugin whose change notes are missing, not valid JSON or without an entry fails with a line that names the notes file and gets no tag
- VTG-AC10 (VTG-B9): With three plugins of which one fails, the tags of the other two are on the remote
- VTG-AC11 (VTG-B13, VTG-B14): A run with `--dry-run` prints each tag it would create with its commit, and afterwards neither the local repository nor the remote holds a new tag
- VTG-AC12 (VTG-B15): A head revision the repository does not hold, and a remote that git cannot reach, each end the run with exit status 2 and name the revision or the remote
- VTG-AC13 (VTG-B16, VTG-B17): The CI workflow file holds a job `tags` that runs only for a `push` event whose ref is `refs/heads/main`, declares `needs: versions` and is reached by no `pull_request` path
- VTG-AC14 (VTG-B18, VTG-B19): The job `tags` checks out the pushed commit with full history and runs the script with `--head "$GITHUB_SHA"`
- VTG-AC15 (VTG-B20, VTG-B21): The job `tags` alone has `permissions: contents: write`, and the file's default is `contents: read`
- VTG-AC16 (VTG-B22): The job `tags` pushes, creates releases and starts workflow runs with the workflow's built-in token, and the file names no other secret
- VTG-AC17 (VTG-B23, VTG-B24): The file's concurrency setting cancels runs in progress for pull requests and cancels none for pushes to the main branch
- VTG-AC18 (VTG-B25): The job `tags` has a concurrency group of its own with `cancel-in-progress: false`
- VTG-AC19 (VTG-B26): The job `tags` has `permissions: actions: write`, and no other job of the file sets that permission
