## What changes

<!-- One or two sentences. -->

Closes #

## Why

<!-- The issue says why; add only what the issue does not. -->

## Specs and docs

- [ ] The specs this change makes true are updated in this PR (truth ranking: acceptance criteria, specs and decision records, plans, code)
- [ ] The engine names no workflow (ADR `the-engine-names-no-workflow`)
- [ ] New artifact files use their type suffix (`*.spec.md`, `*.adr.md`, `*.rsrch.md`, `*.plan.md`)
- [ ] Each test that proves an acceptance criterion carries the criterion's id
- [ ] No test hand-writes a record in a shape the system never emits

## Verification

<!-- Commands run from plugins/tempergraph/engine/ and their result. CI runs these three on every pull request; tick them when its checks pass. A fourth check, the version check, runs on pull requests into main; run it locally with the command in CONTRIBUTING.md section 3. -->

- [ ] `python -m pytest`
- [ ] `ruff check src tests`
- [ ] `mypy`
- [ ] Live checks run (row ids), or "none needed"

## Judge states

<!-- Needed when this pull request raises a released version, or changes `prompts/`, `judges/` or `outcome.json` of a workflow package; otherwise write "not applicable". Not a CI check: no job reads it and none fails for an unscored judge. -->

- [ ] Pasted: the lines of `tempergraph evals bar <workflow>` (free, no model call; with no workflow it prints every registered one) for each shipped package (a release) or for each gate this change touches, run from a checkout of the head commit
- [ ] Each gate that is `unscored`, `stale` or `below_bar` is named with one sentence on what is planned for it, or "accepted as is for this release"

## Left out

<!-- Anything the issue asked for that this PR does not do, each with the follow-up issue number. -->
