# Which commit a CI run of each event tests

## Problem statement

The CI source ([ci-suite-results.spec.md](../specs/ci-suite-results.spec.md)) answers a suite command from a run of the repository's CI "on exactly the commit". A run lists a head commit, but the tree its jobs test depends on the event that started it. This note answers which runs test the commit itself and what a manual run on another ref needs, for gap G1 (the contract of a repository's source that asks its CI: which runs it may read).

## Sources consulted

| Source | Type | Where |
|---|---|---|
| GitHub Docs, events that trigger workflows | docs | https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows |
| The repository's CI workflow file | code | `.github/workflows/ci.yml` (lines 11-20, 30, 55, 100, 118, 131, 164) |

## Key findings

### F1 A pull request run tests the merge of the commit with its base, not the commit `supported`

The documentation says: "Note that `GITHUB_SHA` for this event is the last merge commit of the pull request merge branch", that `GITHUB_REF` is `refs/pull/PULL_REQUEST_NUMBER/merge`, and: "Because `actions/checkout` uses `GITHUB_REF` by default, it checks out the merge branch." The head commit of such a run is the pull request's head, so a run found by the head commit has tested another tree.

### F2 The repository's CI checks out with no explicit ref `confirmed`

Each `actions/checkout` step of `.github/workflows/ci.yml` (lines 30, 55, 100, 118, 131 and 164) is read: only the `versions` job (line 133) and the `tags` job (lines 165-167) give it a `with:` block, and neither sets a `ref` for a pull request run; the `suite` and `site` jobs give none. The default of F1 therefore applies to the jobs that run the suites.

### F3 A push and a manual dispatch test the commit the ref names `supported`

The documentation lists `GITHUB_SHA` for `workflow_dispatch` as the last commit on the ref that received the dispatch. A push event's `GITHUB_SHA` is the pushed commit. Both run the checkout of F2 on that commit.

### F4 A manual dispatch needs the workflow file on the default branch `supported`

The documentation says: "This event will only trigger a workflow run if the workflow file exists on the default branch." `.github/workflows/ci.yml` lists `workflow_dispatch` (line 15) and `push` for the main branch only (lines 13-14), so a ref that is not the main branch starts no run by being pushed.

### F5 A run's concurrency group cancels the earlier run of the same ref `confirmed`

`.github/workflows/ci.yml` (lines 18-20) sets the group `ci-${{ github.ref }}` and cancels a run in progress unless the ref is the main branch, so two manual runs on one ref cancel each other.

### F6 Which workflow file a manual dispatch on a ref runs is not stated by the page read `uncertain`

The page read gives the default-branch precondition (F4) and the ref's commit as `GITHUB_SHA`; it does not say whether the workflow file the run follows is the default branch's or the ref's. The spec treats the ref's file as the one that may run, and ends the ask with `CI file differs` when the commit's file is not the base layout's.

## Conclusions

1. A run is read for the commit only when its event is a push or a manual dispatch (F1, F3); a pull request run whose head is the commit is not read.
2. A commit with no such run gets a ref and a manual dispatch (F3, F4), and a second ask for the same ref can cancel the first (F5).
3. A commit whose CI file differs from the base layout's is left to the machine, because the file that runs for it may be its own (F6).

## Open questions

- Whether a manual dispatch on a ref follows that ref's workflow file or the default branch's (F6): the plan's live check against the code host can settle it.
