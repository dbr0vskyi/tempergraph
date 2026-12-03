# Code report: flens

## Verification

- Phase 1 (plain run of `tests/test_artifact_lens.py` and `tests/test_pr_later.py`): the new tests failed first (`readable_commit` missing, an empty end for a branch with no recorded commit), then passed after rows 1.3 and 1.4.
- Phase 2 (plain run of `tests/test_artifact_loop_child.py` and `tests/test_artifact_branch_end.py`): the `no_commit` case failed first for the missing `unknown` field, then passed after rows 2.3 and 2.4; the three real-run tests of the new file pass.
- The plan's three verification commands were run once, through `tempergraph self-check`, after the plan was marked completed and this report written; the gate runs them again:
  - `cd plugins/tempergraph/engine && python -m pytest tests/test_pr_later.py tests/test_artifact_lens.py tests/test_artifact_loop_child.py tests/test_artifact_branch_end.py tests/test_spec_budget.py`
  - `cd plugins/tempergraph/engine && ruff check src tests`
  - `cd plugins/tempergraph/engine && mypy`

Specs read for step 7 beyond the plan's front matter: a search of `plugins/` for `no_commit`, `artifact review skipped` and `end commit of` found only `artifact-lens.spec.md` (in the plan) and an earlier plan; no other spec is made false.

## Deviations

- `World` in `tests/test_artifact_loop_child.py` also puts the run on its own branch `tg/demo/<task>` (checked out, as the repository's HEAD) and writes `path` of a removed worktree into the `workspace` record, so the `push`, `branch` and worktree-removed cases need no other helper; the existing tests keep their meaning.
- `tests/test_artifact_branch_end.py` reads the run log's `workspace` records the way `improve/pr_later.py` does (first record's base commit, latest record's branch), because a real run writes several.
- None otherwise; every row is marked.
