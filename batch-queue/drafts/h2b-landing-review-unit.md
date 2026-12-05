DRAFT. temperspec: before a run's outcome, a review exercises the change through the public entry points, and a defect goes back to the code step with its reproduction (issues: #322, #124, #206)

DRAFT (2026-12-04): not launched. Slice (b) of `tasks/h2-landing-as-a-unit.md`. It waits on the open questions below and on `h2a` (the way to say "fix at landing").

## Measured

`HAND-CHANGES.md`: 26 of 89 hand changes are defects that every gate and the independent review of the run passed and that the landing review found, by doing what the run's reader cannot: running the change. Examples by fix commit: `bd6124f3` (a hand-written ticket), `6df0340c` (a secret written in two parts), `59726727` (standard error of the JSON form), `284714ea` (a path with a space), `e1ed851f` (the path through a concurrent map item), `daaf70a2` (a record that is gone), `0ec9b3bb` and `b66ef9c0` (a write that fails). The run's reader has no shell and is given the change and the criteria only (IRV-B3 to IRV-B7); the loop's artifact review of `f1b` kept 3 findings and none of the 5 the landing fixed.

## Acceptance criteria (need form; to be settled with the questions)

1. Before the outcome gate, the change is exercised through the entry points a user runs (the verbs and the start and resume the change touches), on cases the run's own tests did not try: a failing write, a missing or removed input, an odd value (a space, a split write, a value of the wrong type), the second caller of a changed function.
2. Each defect found is a finding with a reproduction another session can run: the command or the test, and the result seen against the result the criterion states.
3. A finding goes back to the code step once, with its reproduction; the fix comes with a test that fails without it. A finding the run should not chase is recorded "fix at landing" with the fix described (`h2a`), and is listed as open in the run's result.
4. The reviewer knows nothing of the run's reasoning (as IRV-B5), and what it ran and what that cost is on the run's records.
5. Held as recorded cases: of the 26 ledger defects, the ones a run of the public entry points shows (to be listed) are found on fixture changes that carry them.

## Open questions

1. One unit or two: a new unit after the independent review, or the reader given a shell and the commands the repository declares (`repository-commands.spec.md`)? The record `review-independence-is-held-by-inputs-and-the-session-record` (accepted) holds independence by inputs and a read-only tool set; a reviewer that runs code needs a record of its own.
2. What may it run: the declared commands only, or also the engine's verbs on a fixture workspace? A live check spends on a model (#348) and is out.
3. Cost bound: a review visit cost 3 to 6 USD in `f1b`; the unit needs a cap and a rule for when it is skipped (the quick lane takes no review today: `a-quick-lane-run-takes-no-review`).
4. How it sits with the artifact lens (#124, P0): the lens reads what a run delivered after the exit; this unit acts before the outcome. One reader with two times, or two?

## Proposed design (not binding)

Checked: `independent-review.spec.md` (IRV-B1 to IRV-B27), `review-findings.spec.md`, `outcome-gate.spec.md`, `artifact-lens.spec.md`, `repository-commands.spec.md` (RCM-B4, RCM-B5); records `review-independence-is-held-by-inputs-and-the-session-record`, `a-quick-lane-run-takes-no-review`, `a-run-is-measured-at-a-final-outcome-gate`. Not designed until the questions are answered.

Must not run beside: `h1`, `h2a`, `i206b`, `i307b` (the review's files). Expected lane: standard; likely two runs.
