# Triage: flens

## Task

`batch-queue/tasks/f-lens-end-commit.md` (issue #373): the artifact review runs for a run that delivered commits by any delivery level, not only for one with a recorded pull request. Engine only; the engine names no workflow.

## Acceptance criteria

1. The artifact review runs at a final exit of a run that delivered commits by a pull request, by a pushed branch, or by commits on its branch with no push, when the other conditions of ALN-B1 hold: its diff is taken between the run's own base and the end of the run's branch (ALN-B27). A fixture run for each of the three proves a review record that is not `artifact_review_skipped`.
2. `no_commit` is recorded only when the run's own base or the end of its branch cannot be known (no commit beyond the base, an unreadable repository), and the record says which of the two is unknown. A fixture proves each.
3. The review still writes no finding and opens no code host; the read of a pull request's later reviews (SIL-B33) is unchanged and still needs a recorded pull request. At least one test reads state that a real run of the engine wrote with delivery by push, not hand-built ledger rows only.
4. The specs state the behaviour within their byte budgets (ALN-B1, ALN-B2, FIN-B11 where they would be false), each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

## Intent

- Goal: the self-improvement loop's artifact review actually runs for the runs that exist (which deliver by pushing a branch), instead of skipping every one of them as `no_commit`.
- In scope: how the end commit of a run's branch is known at the loop child when no pull request is recorded; the `no_commit` skip record naming which of base or end is unknown; the specs that would be false (ALN-B1, ALN-B2, FIN-B11); tests.
- Out of scope: what the review does with what it finds (it files nothing alone, #124); reading landing reviews posted as issue comments; a count of review-unit send-backs as a product signal; changing the read of a pull request's later reviews (SIL-B33, which still needs a recorded pull request); any change to an accepted decision record; generated files (stamps, `authoring.json`, diagram, version numbers, change-note ids).
- Assumptions:
  - A1: the "proposed design" of the task is not binding, so reading the head from git at the loop child and recording the commit on the `run_segment` row are both open to discovery. If wrong: the spec changes in FIN-B11 or only in ALN-B1/B2 are chosen against the owner's wish.
  - A2: the `no_change` reason stays as ALN-B2 defines it for "base and end are the same commit"; the "no commit beyond the base" of criterion 2 is read as a `no_commit` case only when the end cannot be told apart from the base. If wrong: the boundary between `no_commit` and `no_change` is drawn differently and ALN-AC1 is rewritten.
  - A3: the loop child can still read the repository of the state root when the review runs. If wrong: a gone workspace or branch makes the end unknowable and only recording at the finalizer works.
  - A4: no accepted decision record is contradicted by any criterion (the task says none moves). If wrong: an owner decision is needed before the spec is written.

## Existing documents

- `plugins/tempergraph/docs/specs/artifact-lens.spec.md`: ALN-B1 (runs when base and "the commit recorded as its end" are known), ALN-B2 (`no_commit`: "own base or an end commit unknown", one reason, no word on which), ALN-AC1 (a run with no recorded end commit gives `no_commit`).
- `plugins/tempergraph/docs/specs/artifact-review-view.spec.md`: ALN-B27 (the diff starts at the run's own base, measured with the end commit as head; "the commit recorded as the end of its branch"), ALN-AC17.
- `plugins/tempergraph/docs/specs/finalizer-contract.spec.md`: FIN-B11 records the end commit only together with a pull request the finalizer returns; FIN-AC5.
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: SIL-B33 (escape findings), unchanged.
- `plugins/tempergraph/docs/specs/pull-request-read.spec.md`: reads a recorded pull request and takes the follow-up commits after the recorded end commit; unchanged.
- Decision record `the-engine-names-no-workflow` (accepted): the engine reads its own finalizer's outcome, not a package setting's name.
- Code read: `improve/pr_later.py:78-101` (`start_commit` from the `workspace` record; `end_commit` only from `pull_request.commit` of the latest `run_segment` row), `improve/artifact.py:308-319` (any empty base or end, or an unreadable diff, gives `no_commit`), `run/finalize.py:75-90` (`recorded_pull_request` writes the commit only with a pull request). `end_commit` has no other caller in `src`.

## Uncertainties

- U1 data: is the end commit of a run without a recorded pull request read from git at the loop child, or recorded on the `run_segment` row at every delivery level? Shapes whether FIN-B11 changes (a new recorded field) or only ALN-B1, ALN-B27 and the code in `artifact.py`. Route: code
- U2 existing behaviour: how is the end of the run's branch found when the run pushed a branch, or only committed, and what in the run's own records or the finalizer's result names the branch and its head, without the engine naming a package's delivery setting? Shapes the behaviour that states what "the end of the branch" is for each of the three deliveries. Route: code
- U3 failures: when the workspace or branch is gone by the time the loop child runs, or the repository is unreadable, is the end unknown and `no_commit` recorded? Shapes ALN-B2 and the fixtures of criterion 2. Route: code
- U4 names: what field or word of the `artifact_review_skipped` record says which of the two is unknown (a new `reason`, or a second field beside `no_commit`)? Shapes ALN-B2, ALN-B20 (`improve review show` lists the record) and ALN-AC1; names others read. Route: docs
- U5 terms: criterion 2 gives "no commit beyond the base" as a case where the end cannot be known, yet ALN-B2 gives `no_change` for equal commits; two readers could draw the line differently. Shapes ALN-B2's reasons. Route: docs
- U6 life cycle: a thread whose runs delivered before the change has `run_segment` rows with no recorded end; does the review treat it by the same rule as a new run (read from git) or skip it? Detail of old state. Route: plan
- U7 dependencies: does criterion 3's real-run test with push delivery need a fixture package and a local bare remote the suite already has, or a new helper? Detail of the test. Route: plan

## Gaps

- G1 spec update: the end of a run's branch when no pull request is recorded. ALN-B1, ALN-B27 and FIN-B11 say the end is "the commit recorded" and FIN-B11 records it only with a pull request. Owning spec: `plugins/tempergraph/docs/specs/finalizer-contract.spec.md` (or `artifact-review-view.spec.md` if read from git; discovery decides, U1). Searched specs for "end of its branch", "end commit", "pushed": only those. Findable
- G2 spec update: `no_commit` says which of base and end is unknown. ALN-B2 gives one reason with no word on which. Owning spec: `plugins/tempergraph/docs/specs/artifact-lens.spec.md`. Searched specs for `no_commit`: ALN-B2 and ALN-AC1 only. Findable
- G3 existing behaviour: any empty base or end, or a diff that cannot be read, is `no_commit` today (`improve/artifact.py:312-317`); no spec states the unreadable-repository case. Owning spec: `plugins/tempergraph/docs/specs/artifact-lens.spec.md`. Searched specs for "unreadable" near the review: nothing. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
