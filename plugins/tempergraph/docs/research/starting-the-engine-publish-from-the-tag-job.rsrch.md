# How can the tag job start the engine publish and create releases with the built-in token?

## Problem statement

The tag job runs with the workflow's built-in token ([VTG-B22](../specs/version-tags.spec.md)). Two duties rest on what that token can do: a release for each version tag ([VRL](../specs/version-releases.spec.md)) and the start of the engine's PyPI publish for an engine tag the job creates ([EPP](../specs/engine-pypi-publication.spec.md)). The unknowns are whether an event the token causes starts another workflow, whether the publish may be a reusable workflow that the tag job calls, which permission each action needs, what the code host does with the Latest mark when a release is created, and how an upload of a version PyPI already holds is tolerated. They decide the permission rules and the start rule of those specs.

## Sources consulted

| Source | Type | Where |
|---|---|---|
| GitHub Docs, the `GITHUB_TOKEN` concept page | docs | https://docs.github.com/en/actions/concepts/security/github_token |
| GitHub Docs, workflow syntax, `permissions` | docs | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax |
| GitHub REST docs, create a workflow dispatch event | docs | https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event |
| GitHub REST docs, permissions of fine-grained tokens | docs | https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens |
| GitHub REST docs, create a release | docs | https://docs.github.com/en/rest/releases/releases#create-a-release |
| GitHub CLI manual, `gh release create` | docs | https://cli.github.com/manual/gh_release_create |
| GitHub Docs, managing environments for deployment | docs | https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments |
| PyPI Docs, trusted publishers, troubleshooting | docs | https://docs.pypi.org/trusted-publishers/troubleshooting/ |
| PyPI Docs, adding a trusted publisher | docs | https://docs.pypi.org/trusted-publishers/adding-a-publisher/ |
| README of the upload action `pypa/gh-action-pypi-publish` | docs | https://github.com/pypa/gh-action-pypi-publish |
| The publish workflow | code | `.github/workflows/publish-pypi.yml` |
| The tag job of the CI workflow | code | `.github/workflows/ci.yml` (lines 112-136) |
| The tag script | code | `.github/tag-versions.py` (lines 152-184) |

## Key findings

### F1 An event the built-in token causes starts no workflow run, except a dispatch `supported`

The `GITHUB_TOKEN` concept page says "events triggered by the `GITHUB_TOKEN` will not create a new workflow run" and "`workflow_dispatch` and `repository_dispatch` events always create workflow runs". A tag the tag job pushes therefore starts no workflow that listens for a push of a tag, and a release it creates starts none that listens for a release.

### F2 Trusted publishing cannot run from a reusable workflow `confirmed`

The action's README says "Trusted publishing cannot be used from within a reusable workflow at this time" and names, as the workaround, a workflow that is not reusable. PyPI's troubleshooting page says a reusable workflow "cannot currently be used as the workflow in a Trusted Publisher". The two agree. The publish workflow must therefore stay the top-level workflow of the runs that upload, so a call of it from the tag job as a reusable workflow is not a route.

### F3 A dispatch can name a tag as its ref `supported`

The REST page describes the `ref` of a dispatch as "a branch or tag name". A dispatched run of the publish workflow is the top-level run of that file, so the file name and the environment that PyPI lists for the trusted publisher still match (F2); the page that adds a publisher asks for the owner, the repository, the workflow file name and an optional environment, and mentions no ref.

### F4 A dispatch needs the Actions permission, which the built-in token holds as `actions: write` `inferred`

The table of fine-grained permissions lists "Actions" at write access for the dispatch endpoint. The workflow syntax page names `actions: write` as the permission to "work with GitHub Actions". No page states the dispatch for the built-in token itself, so the link between the two is a reading of them.

### F5 A release needs the Contents permission, so the built-in token suffices `confirmed`

The table of fine-grained permissions lists "Contents" at write access for the endpoint that creates a release, and the workflow syntax page says `contents: write` "allows the action to create a release". The tag job already holds `contents: write` (`.github/workflows/ci.yml`, lines 120-121), so no secret beyond the built-in token is needed.

### F6 A permission that a job does not state is none once the file states any `supported`

The workflow syntax page says: "If you specify the access for any of these permissions, all of those that are not specified are set to `none`." With the file's own `contents: read` (`.github/workflows/ci.yml`, lines 13-14; `.github/workflows/publish-pypi.yml`, lines 9-10), a job that states no permission has no `actions` and no `id-token` access.

### F7 The Latest mark can be stated on creation; the two defaults differ `confirmed`

The REST page lists `make_latest` with the values `true`, `false` and `legacy`, a default of `true` for a newly published release, `legacy` as the mark by creation date and higher semantic version, and no mark for a draft or a prerelease. The CLI manual says of `--latest` "default [automatic based on date and version]" and "`--latest=false` to explicitly NOT set as latest". The defaults differ between the two pages, so a job that states the mark itself, on or off, depends on neither. What the code host does with the current holder of the mark when a release is created with the mark off is not stated by either page.

### F8 The upload action can skip files PyPI holds, and its README advises against it for PyPI `supported`

The README lists `skip-existing` as disabled by default, as tolerating duplicate release files, and advises to "avoid enabling this setting where possible" and, when publishing to both PyPI and TestPyPI, to use it only for the latter so that PyPI "fails loudly on duplicates". The other route is a check of the index for the version before the upload job; no source forbids it.

### F9 An environment's protection rules gate the start of a job that names it `supported`

The environments page says a job that references an environment "must follow any protection rules for the environment before running" and that "only one of the required reviewers needs to approve the job for it to proceed". Every step of such a job therefore runs after the approval, and a job that holds no upload step before the environment holds nothing back from it. The page says nothing about a job that an `if` condition skips.

### F10 The repository has no release code and no start of the publish `confirmed`

`.github/workflows/publish-pypi.yml` has only the trigger `workflow_dispatch` (lines 7-8), a build job with no environment whose checkout names no ref (line 18), and an upload job in the environment `pypi` with `id-token: write` (lines 29-42) and no `skip-existing`. The tag job runs only the script (`.github/workflows/ci.yml`, line 136). The script leaves a tag the remote holds before it reads any notes (`.github/tag-versions.py`, lines 161-164), prints `tagged <tag> <head>` for a tag it creates (line 171) and writes no output file that a later step could read.

## Conclusions

1. From the tag job the publish can start only as a workflow dispatch (F1, F2), and the dispatched run is the top-level run of the publish workflow, so the trusted publisher PyPI holds for that file and environment still matches (F2, F3).
2. The tag job needs `actions: write` for the dispatch (F4) and `contents: write` for the releases (F5); no secret beyond the built-in token is needed, and every other job stays without either permission (F6).
3. A dispatch for the engine tag names the tag as its ref (F3), so the files are built from the tagged commit.
4. A release the job creates should state the Latest mark itself, on for the highest engine version and off for every other release (F7).
5. A version PyPI holds can be tolerated by the upload's `skip-existing`, which its maintainers advise against for PyPI (F8), or by a check of the index before the upload job; the result of both is that the run ends as passed.
6. The approval is the environment's protection rule, which is a repository setting that no file holds (F9).
7. The job cannot tell from the script's output files that it created the engine tag, since the script writes none (F10); a later step needs the script's printed line or the remote's tags before and after.

## Open questions

- Does a release created with the Latest mark off leave the current holder of the mark where it is? The pages imply it and none states it; the first run after the merge that creates an engine release shows it.
- Does a job that an `if` condition skips still wait for the environment's approval? The page is silent.
- Do the deployment rules of the environment `pypi` admit a run for a tag ref? That is an owner setting that no file holds.
