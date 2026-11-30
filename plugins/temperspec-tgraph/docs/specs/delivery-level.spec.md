# Delivery level

## Purpose

How far the workflow's last stage takes a run's work. The workflow has a delivery setting with four levels. `pull_request`, the default, pushes the run's branch and opens a draft pull request, or reuses the branch's open one. `push` pushes the branch and opens nothing, for a repository where runs land on one shared branch or whose code host refuses to open a pull request. `commit` commits what the workspace still holds uncommitted and pushes nothing. `none` writes nothing: the work stays on the run's branch as the steps left it. At every level the steps commit their own files as they finish, the run finishes with exit code 0, and the level's outcome is the run's reason. A person sets the level for one run with `--delivery <level>` or `--set settings.delivery=<level>`, or for a repository in the engine's settings files, as for any setting a workflow declares ([RST-B7](../../../tempergraph/docs/specs/run-settings-and-overrides.spec.md)). The operator who starts runs and the owner who looks for the work afterwards depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `../../../tempergraph/docs/specs/finalizer-contract.spec.md`: what a last stage receives (FIN-B6) and returns (FIN-B8); the outcome as the run's reason (FIN-B13)
- `../../../tempergraph/docs/specs/run-options.spec.md`: the option `--delivery` (ROP-B16)
- `../../../tempergraph/docs/specs/run-settings-and-overrides.spec.md`: a setting the workflow declares (RST-B7)
- `../../../tempergraph/docs/specs/friction-causes.spec.md`: the finding for a last stage that delivered nothing (FRC-B3)
- `outcome-gate.spec.md`: a push never decides the outcome check's result (OGT-B5)
- Outside: `git`; the `gh` command-line tool; a remote named `origin`

## Does not own

- What a last stage may do, what it returns and that it never fails a finished run: `../../../tempergraph/docs/specs/finalizer-contract.spec.md`
- The option `--delivery`, its refusals and its use on a resume: `../../../tempergraph/docs/specs/run-options.spec.md`
- What the draft pull request's description holds and how it reaches the pull request: `pull-request-description.spec.md`
- What the status row shows of the level and of the outcome: `../../../tempergraph/docs/specs/durability-and-resume.spec.md`
- The finding the loop makes for a last stage that delivered nothing: `../../../tempergraph/docs/specs/friction-causes.spec.md`

## Behaviours

### DLV-B1 A run has one delivery level

WHEN a run of the workflow starts THE workflow SHALL give the run the delivery level `pull_request`, `push`, `commit` or `none`: the value the start options or the repository's settings set, else `pull_request`.

- GIVEN a start that sets no delivery value WHEN the settings the run will use are shown THEN `delivery` is `pull_request`
- GIVEN a start with `--delivery push` and a start with `--set settings.delivery=push` WHEN the settings each run will use are shown THEN `delivery` is `push` from the `flag` layer in both ([ROP-B16](../../../tempergraph/docs/specs/run-options.spec.md))
- GIVEN a start with `--delivery publish` WHEN the start is validated THEN it is refused before anything is created or spent and the message lists `pull_request`, `push`, `commit` and `none`

### DLV-B2 Level `pull_request` opens or reuses a draft pull request

WHEN the last stage runs at level `pull_request` and the push of the run's branch succeeds THE last stage SHALL reuse the branch's open pull request or, when it has none, open a draft pull request, ending `reused` or `opened` with the pull request's url whenever the code host gives one.

- GIVEN a pushed branch with no open pull request WHEN the last stage runs THEN a draft pull request is opened and the outcome is `opened` with its url
- GIVEN a pushed branch whose pull request is open WHEN the last stage runs THEN no second pull request is opened and the outcome is `reused` with the open one's url

### DLV-B3 A pull request that cannot be opened ends `pushed` with a manual step

WHEN the last stage runs at level `pull_request`, the push of the branch succeeds and the code host gives no pull request url THE last stage SHALL end `pushed` with one manual step that says to open a draft pull request for the branch.

- GIVEN a pushed branch and a code host that gives no pull request url WHEN the last stage runs THEN the outcome is `pushed` and its one manual step says to open a draft pull request for the branch

### DLV-B4 A push that cannot be made ends `skipped` with a manual step

WHEN the last stage runs at level `pull_request` or `push` and the repository has no remote named `origin`, or the push of the branch fails, THE last stage SHALL end `skipped` with a manual step that names the push.

- GIVEN a repository with no remote named `origin` WHEN the last stage runs THEN the outcome is `skipped`, the reason names the branch and one manual step says to add a remote and push the branch
- GIVEN a remote that refuses the push WHEN the last stage runs THEN the outcome is `skipped`, the reason says that the push failed and one manual step is the push command

### DLV-B5 Level `push` only pushes the branch

WHEN the last stage runs at level `push` THE last stage SHALL write nothing to the repository or to any remote beyond the push of the run's branch to `origin`, and run no `gh` command.

- GIVEN a local bare remote named `origin` WHEN the last stage runs at level `push` THEN the remote holds the run's branch at the run's end commit, no other ref of the remote changed and no `gh` command ran

### DLV-B6 Level `push` ends `pushed` with no manual step

WHEN the last stage at level `push` has pushed the branch THE last stage SHALL end `pushed` with no manual step and a reason that names the branch and the remote.

- GIVEN a branch pushed at level `push` WHEN the last stage ends THEN the outcome is `pushed`, it lists no manual step and its reason names the branch and `origin`
- GIVEN a branch pushed at level `pull_request` whose pull request cannot be opened WHEN the last stage ends THEN the outcome is `pushed` with one manual step (DLV-B3)

### DLV-B7 Level `commit` commits what remains

WHEN the last stage runs at level `commit` THE last stage SHALL commit every change the workspace still holds uncommitted outside the state folder `.tempergraph/`, and make no commit when it holds none.

- GIVEN a workspace with a modified file, a deleted file and a new file outside the state folder WHEN the last stage runs THEN one commit on the run's branch holds the three and the workspace holds no uncommitted change outside the state folder
- GIVEN a workspace whose steps committed everything WHEN the last stage runs THEN the run's branch holds no commit that the last stage made
- GIVEN a change only inside the state folder WHEN the last stage runs THEN no commit holds it

### DLV-B8 Levels `commit` and `none` leave every remote as it is

WHEN the last stage runs at level `commit` or `none` THE last stage SHALL run no push and no `gh` command, so that no ref of any remote changes.

- GIVEN a local bare remote WHEN the last stage runs at level `commit` or at level `none` THEN the remote's refs are the same before and after and no command that starts with `git push` or `gh` ran

### DLV-B9 Level `commit` ends `committed`

WHEN the last stage at level `commit` has made its commit, or found nothing to commit, THE last stage SHALL end `committed` with no manual step and a reason that names the branch and the end commit, the commit the branch holds when the stage ends, by its full hash.

- GIVEN uncommitted changes WHEN the last stage runs at level `commit` THEN the outcome is `committed`, it lists no manual step and its reason holds the branch name and the hash of the commit the branch now holds
- GIVEN nothing to commit WHEN the last stage runs at level `commit` THEN the outcome is `committed` and its reason holds the hash of the commit the branch held before the stage

### DLV-B10 A commit that cannot be made ends `skipped` with a manual step

WHEN the last stage runs at level `commit` and a commit it needs cannot be made THE last stage SHALL end `skipped` with a manual step that tells a person to commit the workspace's changes by hand.

- GIVEN a workspace whose commit is refused WHEN the last stage runs at level `commit` THEN the outcome is `skipped`, one manual step says to commit the changes by hand and the changes are still in the workspace

### DLV-B11 Level `none` leaves the branch as the steps left it

WHEN the last stage runs at level `none` THE last stage SHALL run no command that writes to the repository or to a remote, leaving the run's branch, the index and the files outside the state folder as the last step left them.

- GIVEN a workspace with an uncommitted change and a local bare remote WHEN the last stage runs at level `none` THEN the branch's head, the index, the files and the remote's refs are the same before and after
- GIVEN the same run WHEN the commands the last stage ran are listed THEN none starts with `git push`, `git add`, `git commit` or `gh`

### DLV-B12 Level `none` ends `left`

WHEN the last stage runs at level `none` THE last stage SHALL end `left` with no manual step and a reason that names the branch and the workspace mode, `worktree` or `in_place` ([FIN-B6](../../../tempergraph/docs/specs/finalizer-contract.spec.md)).

- GIVEN a run in a worktree WHEN the last stage ends at level `none` THEN the outcome is `left`, it lists no manual step and its reason holds the branch name and `worktree`
- GIVEN a run in place WHEN the last stage ends at level `none` THEN the outcome is `left` and its reason holds the branch name and `in_place`

### DLV-B13 The steps commit the same at every level

WHEN a step of a run ends at any level THE workflow SHALL commit the files the step left, outside the state folder, on the run's branch.

- GIVEN a run at level `none` whose steps wrote files WHEN its last stage ends THEN its branch holds one commit for each step that left files
- GIVEN a run at level `pull_request` with the same steps WHEN its last stage ends THEN each step's commit on its branch has the same message and the same files as that step's commit on the run at level `none`

### DLV-B14 A branch name outside the safe set ends `skipped`

WHEN the run's branch name is empty, has more than 201 characters, starts with a character that is not a letter or a digit, or holds a character that is not a letter, a digit, `.`, `_`, `/` or `-` THE last stage SHALL run no command and end `skipped` at every level, with a reason that says the run has no branch name it can use.

- GIVEN a branch name that holds a space WHEN the last stage runs at level `none` THEN the outcome is `skipped` and no command ran
- GIVEN a branch name of letters, digits and `/` WHEN the last stage runs THEN the level decides what it does

### DLV-B15 The last stage ends with one of six outcomes

WHEN the last stage ends THE workflow SHALL end it with `opened`, `reused`, `pushed`, `skipped`, `committed` or `left`, each declared as a finalizer outcome ([FIN-B8](../../../tempergraph/docs/specs/finalizer-contract.spec.md)).

- GIVEN a run at each of the four levels WHEN its last stage ends THEN the engine records the outcome as returned and not as `invalid`
- GIVEN the workflow WHEN its declaration is read THEN its declared finalizer outcomes are those six and no other

## Acceptance criteria

- DLV-AC1 (DLV-B1): The workflow declares the setting `delivery` as a choice of `pull_request`, `push`, `commit` and `none` with the default `pull_request`; the settings shown for a start with no value give `pull_request`, those for `--delivery push` and for `--set settings.delivery=push` give `push` from the `flag` layer, and a start with `--delivery publish` is refused with exit 2 before anything is created or spent, the message listing the four levels ([RST-B7](../../../tempergraph/docs/specs/run-settings-and-overrides.spec.md))
- DLV-AC2 (DLV-B2, DLV-B3, DLV-B4): A fixture run at level `pull_request` against a local bare remote ends `opened` for a code host that opens a pull request, `reused` for one whose pull request is open, `pushed` with one manual step for one that opens none, and `skipped` with a manual step for a remote that refuses the push and for a repository with no remote named `origin`, and in every case the run's branch is the only ref of the remote that changed
- DLV-AC3 (DLV-B5, DLV-B6, DLV-B4): A fixture run at level `push` against a local bare remote ends `pushed` with no manual step and a reason that names the branch and `origin`, runs no `gh` command, and leaves the remote holding the run's branch at the run's end commit with no other ref changed; against a remote that refuses the push it ends `skipped` with a manual step
- DLV-AC4 (DLV-B7, DLV-B8, DLV-B9): A fixture run at level `commit` with uncommitted changes outside the state folder ends `committed` with one commit that holds them and a reason that names the branch and the full hash of that commit; one with nothing to commit makes no commit and names the head it had; a change inside the state folder is in no commit; and the remote's refs are the same before and after
- DLV-AC5 (DLV-B10): A fixture run at level `commit` whose commit is refused ends `skipped` with a manual step and leaves its changes in the workspace
- DLV-AC6 (DLV-B8, DLV-B11, DLV-B12): A fixture run at level `none` with an uncommitted change ends `left` with no manual step and a reason that names the branch and the workspace mode, runs no command that starts with `git push`, `git add`, `git commit` or `gh`, and leaves the branch's head, the index, the files and the remote's refs as they were
- DLV-AC7 (DLV-B13): Fixture runs of one workflow at the four levels hold, after their last step, a commit for each step that left files, each with the same message and the same files at every level
- DLV-AC8 (DLV-B14): At each of the four levels, a fixture run whose branch name holds a space, one whose name starts with `-` and one whose name has 202 characters each end `skipped` with no command run, and a run whose name is within the set takes the action of its level
- DLV-AC9 (DLV-B15): The workflow declares the finalizer outcomes `opened`, `reused`, `pushed`, `skipped`, `committed` and `left` and no other, and a fixture run at each level records its outcome as returned
- DLV-AC10 (DLV-B2, DLV-B6, DLV-B9, DLV-B12): A fixture run with the stand-in executor at each of the four levels passes the outcome gate ([OGT-B5](outcome-gate.spec.md)) and the independent review, ends with exit code 0, holds the level's outcome in its `finalized` record and as its exit reason ([FIN-B13](../../../tempergraph/docs/specs/finalizer-contract.spec.md)), and is handed to the loop
- DLV-AC11 (DLV-B3, DLV-B4, DLV-B6, DLV-B9, DLV-B12): The loop ([FRC-B3](../../../tempergraph/docs/specs/friction-causes.spec.md)) makes no `finalizer_undelivered` finding for `pushed` at level `push`, for `committed` and for `left`, and makes it for `pushed` with a manual step at level `pull_request` and for `skipped`
