# Which commit a CI run of each event tests

## Problem statement

The CI source ([ci-suite-results.spec.md](../specs/ci-suite-results.spec.md)) answers a suite command from a run of the repository's CI "on exactly the commit". A run lists a head commit, but the tree its jobs test depends on the event that started it, and the workflow file it follows depends on how it was started. This note answers which runs test the commit itself and what a manual run on another ref follows, for gap G1 (the contract of a repository's source that asks its CI: which runs it may read).

## Sources consulted

| Source | Type | Where |
|---|---|---|
| GitHub Docs, events that trigger workflows | docs | https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows |
| GitHub CLI manual, `gh workflow run` | docs | https://cli.github.com/manual/gh_workflow_run |
| The repository's CI workflow file | code | `.github/workflows/ci.yml` (the `on` and `concurrency` keys, and the checkout step of each job that has one) |

## Key findings

### F1 A pull request run tests the merge of the commit with its base, not the commit `supported`

The documentation says: "Note that `GITHUB_SHA` for this event is the last merge commit of the pull request merge branch", that `GITHUB_REF` is `refs/pull/PULL_REQUEST_NUMBER/merge`, and: "Because `actions/checkout` uses `GITHUB_REF` by default, it checks out the merge branch." The head commit of such a run is the pull request's head, so a run found by the head commit has tested another tree.

### F2 The repository's CI checks out with no explicit ref `confirmed`

Each `actions/checkout` step of `.github/workflows/ci.yml` (in the jobs `lint`, `suite`, `package`, `site`, `monitor`, `versions` and `tags`) is read: only the `versions` job and the `tags` job give it a `with:` block, and neither sets a `ref` for a pull request run; the `suite`, `package` and `site` jobs give none. The default of F1 therefore applies to the jobs that run the suites.

### F3 A push and a manual dispatch test the commit the ref names `supported`

The documentation lists `GITHUB_SHA` for `workflow_dispatch` as "Last commit on the `GITHUB_REF` branch or tag" and `GITHUB_REF` as "Branch or tag that received dispatch"; for `push` it lists `GITHUB_SHA` as "Tip commit pushed to the ref". Both run the checkout of F2 on that commit.

### F4 A manual dispatch needs the workflow file on the default branch `supported`

The documentation says: "This event will only trigger a workflow run if the workflow file exists on the default branch." The `on` key of `.github/workflows/ci.yml` lists `workflow_dispatch` and `push` for the main branch only, so a ref that is not the main branch starts no run by being pushed.

### F5 A run's concurrency group cancels the earlier run of the same ref `confirmed`

The `concurrency` key of `.github/workflows/ci.yml` sets the group `ci-${{ github.ref }}` and cancels a run in progress unless the ref is the main branch, so two manual runs on one ref cancel each other.

### F6 A manual run asked for on a ref follows the workflow file of that ref `supported`

The manual of `gh workflow run` describes `-r, --ref` as "Branch or tag name which contains the version of the workflow file you'd like to run". The events page of F1 gives the default-branch precondition (F4) and the ref's commit as `GITHUB_SHA`, and does not say which file a run follows. A commit that changed the workflow file therefore runs its own version of it when asked for on its own ref.

## Conclusions

1. A run is read for the commit only when its event is a push or a manual dispatch (F1, F3); a pull request run whose head is the commit is not read.
2. A commit with no such run gets a ref and a manual dispatch (F3, F4), and a second ask for the same ref can cancel the first (F5).
3. A run asked for on a ref follows that ref's workflow file (F6), so a commit whose workflow file is not the base layout's is left to the machine. The spec applies the same check before it reads any run, so that one rule holds for every run read.

## Open questions

- Which workflow file a run started by a push follows is not stated by the sources read; the check of the spec holds whichever it is.
- F6 rests on the tool's manual alone; no run against a live code host was made.
