The artifact review runs for a run that delivered commits by any delivery level, not only for one with a recorded pull request (issue: #373)

Ready. Engine only (`plugins/tempergraph`); the engine names no workflow. Shares no file with the loop reporting requests: it may take a second slot beside any of them.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

On one machine, 2026-11-25 to 2026-12-02: 16 of 16 artifact review records are `artifact_review_skipped` with reason `no_commit`. On the trunk at `d65ac429`: the end commit is `pull_request.commit` of the thread's latest `run_segment` ledger row (`improve/pr_later.py:93-101`, used at `improve/artifact.py:312-317`); 0 of 180 `run_segment` rows hold a `pull_request`, because the runs deliver by pushing a branch; the start commit is present (`workspace` record, `base_commit`).

## Acceptance criteria

1. The artifact review runs at a final exit of a run that delivered commits by a pull request, by a pushed branch, or by commits on its branch with no push, when the other conditions of ALN-B1 hold: its diff is taken between the run's own base and the end of the run's branch (ALN-B27). A fixture run for each of the three proves a review record that is not `artifact_review_skipped`.
2. `no_commit` is recorded only when the run's own base or the end of its branch cannot be known (no commit beyond the base, an unreadable repository), and the record says which of the two is unknown. A fixture proves each.
3. The review still writes no finding and opens no code host; the read of a pull request's later reviews (SIL-B33) is unchanged and still needs a recorded pull request. At least one test reads state that a real run of the engine wrote with delivery by push, not hand-built ledger rows only.
4. The specs state the behaviour within their byte budgets (ALN-B1, ALN-B2, FIN-B11 where they would be false), each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_pr_later.py tests/test_artifact_lens.py tests/test_artifact_loop_child.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `artifact-lens.spec.md` (ALN-B1, ALN-B2, ALN-B15 to ALN-B19), `artifact-review-view.spec.md` (ALN-B27), `finalizer-contract.spec.md` (FIN-B11), `self-improvement.spec.md` (SIL-B33); decision record `the-engine-names-no-workflow` (accepted). Discovery may choose otherwise and says why.

- When no pull request is recorded, the end commit is the head of the run's branch as the finalizer left it; either read it from git at the loop child, or record it on the `run_segment` row at every delivery level (FIN-B11). The delivery level is a setting a package declares: the engine reads the outcome of its own finalizer, not a setting's name.
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

What the review does with what it finds (#124: it files nothing alone); reading landing reviews posted as issue comments; a count of review-unit send-backs as a product signal.

Likely files: `improve/pr_later.py`, `improve/artifact.py`, `run/finalize.py` only if the commit is recorded there, `artifact-lens.spec.md`, tests, the version files and one change note.

Must not run beside: a request that edits `improve/pr_later.py`, `improve/artifact.py` or `run/finalize.py` (`i124b` if it is launched again; `i295b` only if this run edits `run/finalize.py`). May run beside every loop reporting request (`f4a`, `i196c-0`, `f1a`, `f8`, `f-rule`, `f-body`, `f2a`, `f5`), `i134`, `i307b`, `d1`, `s1-overview-index`. Expected lane: quick (4 criteria, 2 code files).

Order: second slot beside the loop reporting sequence, from `f4a` on.
