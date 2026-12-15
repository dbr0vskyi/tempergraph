# Trial comparability

## Purpose

Whether a trial compared the two versions on the same cases, and what follows when it could not: a trial of a grader proposal whose patch left a case unscorable has no verdict of better or worse, whatever its remaining pairs show, so it leads to no draft pull request and its proposal can be trialled once the cases are relabelled. People who review trials and the loop depend on it.

## Depends on

- `improvement-proposals.spec.md`: the decision rule (PRP-B19), the draft pull request and `improve open` (PRP-B8)
- `proposal-case-isolation.spec.md`: the cases a patch left unscorable (PCI-B9), the cases both arms are scored against (PCI-B4)

## Does not own

- Which cases a grader trial lists as unscorable and why: `proposal-case-isolation.spec.md`
- How a trial that lists no unscorable case counts and decides: `improvement-proposals.spec.md`
- The loop report's count of trials that ended `not_comparable`: `proposal-case-isolation.spec.md`

## Behaviours

### TCO-B1 A trial that lists a case is not comparable

WHEN a trial of a proposal of side `grader` lists at least one case under `unscorable` ([PCI-B9](proposal-case-isolation.spec.md)) THE engine SHALL record it with the decision `not_comparable` and the reason `unscorable_cases`, whatever its pairs show, its pairs and counts being recorded as for any trial.

- GIVEN one listed case and pairs that [PRP-B19](improvement-proposals.spec.md) would decide `shown_better` WHEN the trial is recorded THEN it is `not_comparable` with `unscorable_cases` and its pairs and counts are in the record
- GIVEN no listed case WHEN the trial is recorded THEN its decision is the one PRP-B19 gives

### TCO-B2 A trial that is not comparable opens no pull request

WHEN a trial ends `not_comparable` (TCO-B1) THE engine SHALL open no draft pull request for its proposal: the loop opens none and `improve open` refuses the proposal with exit 2 ([PRP-B8](improvement-proposals.spec.md)).

- GIVEN a trial that ended `not_comparable` WHEN the loop at autonomy `trial` ends its step and `improve open` runs for the proposal THEN no pull request is opened and `improve open` exits 2

### TCO-B3 A proposal whose trial is not comparable can be trialled

WHEN `improve trial` is run for a proposal whose last trial ended `not_comparable` (TCO-B1) THE engine SHALL run it as it runs a drafted proposal.

- GIVEN a proposal whose trial ended `not_comparable` and cases that a person has relabelled WHEN `improve trial` runs for it THEN it records a trial that scores them with their new labels ([PCI-B4](proposal-case-isolation.spec.md))

## Acceptance criteria

- TCO-AC1 (TCO-B1): Against a fixture package with reviewed cases and a scripted judge that wins every pair, `improve propose` of a person's patch that rewords a criterion that a label names and `improve trial` of it end the trial `not_comparable` with `unscorable_cases`, its output, `--json` and `improve show` giving both words, its counts and its listed cases; a patch that rewords no such criterion ends as PRP-B19 decides
- TCO-AC2 (TCO-B2, TCO-B3): Against the fixture of TCO-AC1, the loop step at autonomy `trial` opens no pull request, `improve open` exits 2 and opens none, and `improve trial` of the proposal runs once the listed cases are relabelled
