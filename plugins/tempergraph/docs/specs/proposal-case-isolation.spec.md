# Case isolation of improvement proposals

## Purpose

What a proposal of the improvement loop can read and change of the cases it is graded on: the workflow package's `evals/` folder, which holds its calibration cases and their labels. This spec states which patches of the proposer and of the loop are refused for touching that folder, what the proposer's session is given of it, whether the session makes a case `tune`, and which cases a grader trial scores both arms against. The cases a grader proposal is scored on stay outside the reach of the change that is scored.

## Depends on

- `improvement-proposals.spec.md`: the author of a proposal (PRP-B13), the trial of a grader proposal (PRP-B5)
- `judge-calibration.spec.md`: the calibration cases of a gate (JCL-B9), `tune` and `holdout` (JCL-B11)

## Does not own

- What the proposal judge opens in the proposer's worktree: `proposal-judge.spec.md`
- The files the proposer is offered to read and what its prompt says: `proposer-brief.spec.md`
- The case set a producer trial reads and the refusal of a trial that has none: `improvement-proposals.spec.md`
- When a case becomes `tune` and the bar computed on `holdout` cases: `judge-calibration.spec.md`

## Behaviours

### PCI-B1 A patch of the proposer or the loop that touches `evals/` is refused

WHEN a proposal of author `proposer` or `loop` ([PRP-B13](improvement-proposals.spec.md)) carries a patch that changes, adds or removes a path under the workflow package's `evals/` folder THE engine SHALL record it `refused` with the code `evals_touched`.

- GIVEN a proposer's patch that edits a brief and the label of a reviewed case WHEN the proposal is recorded THEN it is `refused` with `evals_touched`, every case file of the package is unchanged and `improve trial` of it exits 2 with nothing spent
- GIVEN the same patch without its change under `evals/` WHEN the proposal is recorded THEN it is `drafted`
- GIVEN a person's patch that edits a brief and the label of a reviewed case WHEN the proposal is recorded THEN it is `drafted`
- GIVEN a patch whose path begins `Evals/`, `EVALS/` or a quoted `evals/` name, or a rename into or out of `evals/` WHEN the proposal is recorded THEN it is `refused` with `evals_touched`

### PCI-B2 The proposer's session is given no file of `evals/`

WHEN the proposer's session starts THE engine SHALL give it, as its working folder, the workflow's package folder in the proposer's worktree with every file of the package except those under `evals/`.

- GIVEN a package whose files are a template and the cases under `evals/` WHEN the session lists and opens every file of its working folder THEN it finds the template and no file under `evals/`
- GIVEN a session that edits a template and nothing else WHEN its proposal is recorded THEN the proposal is `drafted` and its patch holds no path under `evals/`
- GIVEN a drafted proposal WHEN its branch is compared with the commit the session started from THEN no path under `evals/` differs

### PCI-B3 The proposer's session makes no case `tune`

WHEN the proposer's session ends, with a drafted proposal, with a refused one or in failure, THE engine SHALL make no calibration case `tune` because of it ([JCL-B11](judge-calibration.spec.md)).

- GIVEN a gate whose reviewed cases are `holdout` WHEN a session ends with a drafted proposal THEN every case is `holdout`
- GIVEN the same gate WHEN a session ends with a refused proposal or fails THEN every case is `holdout`

### PCI-B4 Both arms of a grader trial are scored against the cases of the package before the patch

WHEN a proposal of side `grader` is trialled ([PRP-B5](improvement-proposals.spec.md)) THE engine SHALL score both arms against the gate's calibration cases ([JCL-B9](judge-calibration.spec.md)) as the package held them before the patch: the same cases, each with the labels and the fixture it held then.

- GIVEN a person's patch that edits a brief and relabels a case WHEN the proposal is trialled THEN arm B is judged against the label the case held before the patch
- GIVEN a patch that adds a reviewed case WHEN the proposal is trialled THEN the case is in no pair
- GIVEN a patch that removes a case WHEN the proposal is trialled THEN the case is in the pairs

## Acceptance criteria

- PCI-AC1 (PCI-B1): Against a fixture package with a reviewed case, a stand-in proposer session that edits a brief and that case's label in one patch, run by `improve propose` and by the loop, leaves a proposal `refused` with `evals_touched`, no case file differs and `improve trial` of it exits 2 with nothing spent; the same session editing only the brief leaves a `drafted` proposal, and a person's patch with both edits is `drafted`
- PCI-AC2 (PCI-B2): A stand-in session that lists and opens every file of the working folder it is given, against a fixture package with reviewed cases, finds every file of the package except those under `evals/`; a session that edits only a template leaves a `drafted` proposal whose patch holds no path under `evals/` and whose branch differs from the commit the session started from under no path of `evals/`
- PCI-AC3 (PCI-B3): Against a fixture package whose reviewed cases are `holdout`, every case is `holdout` after a session that ends with a drafted proposal, after one that ends with a refused proposal and after one that fails ([JCL-B11](judge-calibration.spec.md))
- PCI-AC4 (PCI-B4): Against a fixture grader proposal of a person's patch that edits a brief and relabels one case, the trial scores arm B against the label the case held before the patch; a patch that adds a reviewed case leaves it in no pair and a patch that removes a case leaves it in the pairs
