# Case isolation of improvement proposals

## Purpose

What the improvement loop can read and change of the cases a proposal is graded on: the workflow package's `evals/` folder, which holds its calibration cases and their labels. This spec states which patches of the proposer, of the loop and of a caller that is no person are refused for touching that folder, what the proposer's session and the cause analysis's session are given of it, whether a session makes a case `tune`, and which cases a grader trial scores both arms against. The cases a grader proposal is scored on stay outside the reach of the change that is scored and of every session that feeds it. A patch handed in by a caller that is no person is recorded under the proposer's author, not refused outright and not taken for a person's, so it meets the proposer's refusals and is kept when it breaks none.

## Depends on

- `improvement-proposals.spec.md`: the author of a proposal (PRP-B13), weakening (PRP-B2), the trial of a grader proposal (PRP-B5)
- `judge-calibration.spec.md`: the calibration cases of a gate (JCL-B9), `tune` and `holdout` (JCL-B11)
- `cause-analysis.spec.md`: the analysis and its session (CAN-B1), a changed package refused (CAN-B6)
- `caller-provenance.spec.md`: a declaration that cannot raise trust (PRV-B5), the read of the caller (PRV-B12), its classification (PRV-B13), the refusal of `--relayed` on a call that decides nothing (PRV-B14), the options (PRV-B18), the phrases of a relay (PRV-B24)
- `proposer-brief.spec.md`: the cause file the proposer is offered (PBR-B3)

## Does not own

- What the proposal judge opens in the proposer's worktree: `proposal-judge.spec.md`
- The files the proposer is offered to read and what its prompt says: `proposer-brief.spec.md`
- The case set a producer trial reads and the refusal of a trial that has none: `improvement-proposals.spec.md`
- When a case becomes `tune` and the bar computed on `holdout` cases: `judge-calibration.spec.md`
- The analysis session's tools, its refusals and the record it writes: `cause-analysis.spec.md`
- How a call is classified, which signals and options count, and what a relayed decision needs: `caller-provenance.spec.md`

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

### PCI-B5 The cause analysis's session is given nothing of `evals/`

WHEN a session of `improve analyse` starts ([CAN-B1](cause-analysis.spec.md)) THE engine SHALL give it nothing of the workflow package's `evals/`: its working folder holds every file of the package except those under `evals/`, and its prompt holds no text taken from such a file.

- GIVEN a package whose files are a template and reviewed cases that hold a marker string under `evals/` WHEN the session lists and opens every file of its working folder THEN it finds the template and no file under `evals/`, and neither those files nor its prompt hold the marker
- GIVEN the same package and a session whose reply repeats what it opened WHEN the analysis ends THEN neither its record nor the cause file that the proposer is then offered ([PBR-B3](proposer-brief.spec.md)) holds the marker
- GIVEN a gate whose reviewed cases are `holdout` WHEN the analysis ends in any state THEN every case is `holdout` ([JCL-B11](judge-calibration.spec.md))
- GIVEN a package folder named `Evals` or `EVALS`, or a link to a file in one, WHEN the session starts THEN its working folder holds neither (a folder that folds letter case reads them as `evals/`)

### PCI-B6 The cause analysis leaves `evals/` as it is

WHEN `improve analyse` runs THE engine SHALL keep every file under the workflow package's `evals/` in its place and byte for byte as it was, from before its session starts until after the verb ends, whatever state its record holds.

- GIVEN a session that is running WHEN another reader opens every file under `evals/` THEN it finds each file with the bytes it had before the analysis started
- GIVEN a session that fails WHEN the verb ends THEN every file under `evals/` has the path and the bytes it had before
- GIVEN a session that rewrites a package file WHEN the verb ends THEN the analysis is `refused` with `changed_package` ([CAN-B6](cause-analysis.spec.md)) and every file under `evals/` has the path and the bytes it had before

### PCI-B7 A patch from a caller that is no person is recorded as the proposer's

WHEN `improve propose <workflow> <cluster> --patch <file>` is called, with `--relayed` or without it, THE engine SHALL record the patch under the author `person` when the caller's kind is `person` ([PRV-B13](caller-provenance.spec.md)) and under the author `proposer` for every other kind, so that PCI-B1 and [PRP-B2](improvement-proposals.spec.md) refuse it as they refuse a proposer's patch.

- GIVEN a patch that edits a brief and the label of a reviewed case WHEN a call from a terminal with no host marker runs it THEN the proposal is `drafted` under the author `person`
- GIVEN the same patch WHEN a call with a host marker, a call with `--as-agent`, a call from a CI job with no terminal or a call with no terminal and no host marker runs it THEN the proposal is `refused` with `evals_touched` under the author `proposer` and every case file is as it was
- GIVEN the same patch WHEN a call with a host marker passes `--relayed` after a person's message that asks for the patch THEN the call is not refused `relay_not_applicable` ([PRV-B14](caller-provenance.spec.md)) and the proposal is `refused` with `evals_touched` under the author `proposer`: the phrases of a relay ([PRV-B24](caller-provenance.spec.md)) name no patch of this verb

### PCI-B8 A call is read for its caller before it writes

WHEN `improve propose <workflow> <cluster> --patch <file>` is called THE engine SHALL read the caller, as [PRV-B12](caller-provenance.spec.md) reads it and with the options of [PRV-B18](caller-provenance.spec.md), before it writes anything, so that a call the classification refuses writes no proposal.

- GIVEN a call with a host marker that passes `--caller person` WHEN it runs THEN it exits 2 with `caller_conflict` and writes no proposal ([PRV-B5](caller-provenance.spec.md))
- GIVEN a call that passes `--caller scheduler` WHEN it runs THEN it exits 2 with `caller_reserved` and writes no proposal ([PRV-B18](caller-provenance.spec.md))

## Acceptance criteria

- PCI-AC1 (PCI-B1): Against a fixture package with a reviewed case, a stand-in proposer session that edits a brief and that case's label in one patch, run by `improve propose` and by the loop, leaves a proposal `refused` with `evals_touched`, no case file differs and `improve trial` of it exits 2 with nothing spent; the same session editing only the brief leaves a `drafted` proposal, and a person's patch with both edits is `drafted`
- PCI-AC2 (PCI-B2): A stand-in session that lists and opens every file of the working folder it is given, against a fixture package with reviewed cases, finds every file of the package except those under `evals/`; a session that edits only a template leaves a `drafted` proposal whose patch holds no path under `evals/` and whose branch differs from the commit the session started from under no path of `evals/`
- PCI-AC3 (PCI-B3): Against a fixture package whose reviewed cases are `holdout`, every case is `holdout` after a session that ends with a drafted proposal, after one that ends with a refused proposal and after one that fails ([JCL-B11](judge-calibration.spec.md))
- PCI-AC4 (PCI-B4): Against a fixture grader proposal of a person's patch that edits a brief and relabels one case, the trial scores arm B against the label the case held before the patch; a patch that adds a reviewed case leaves it in no pair and a patch that removes a case leaves it in the pairs
- PCI-AC5 (PCI-B5): A stand-in session that lists and opens every file of the working folder it is given, run by `improve analyse` against a fixture package whose reviewed `holdout` cases hold a marker string, finds every file of the package except those under `evals/` and the marker in none of them and not in its prompt; neither the analysis record nor the cause file that the proposer is then offered holds the marker, and every case is still `holdout`
- PCI-AC6 (PCI-B6): Against the fixture of PCI-AC5, a second reader that opens every file under `evals/` while the session runs finds each file with the bytes it had before the analysis, and after an analysis that is recorded, after one whose session fails and after one whose session rewrites a package file and is `refused` with `changed_package`, every file under `evals/` has the path and the bytes it had before
- PCI-AC7 (PCI-B7): Against a fixture package with a reviewed case, `improve propose --patch` of a patch that edits a brief and that case's label leaves a proposal `drafted` under the author `person` when called from a terminal with no host marker, and leaves one `refused` with `evals_touched` under the author `proposer`, with every case file as it was, when called with a host marker, with `--as-agent`, from a CI job with no terminal, with no terminal and no host marker, or with a host marker and `--relayed`
- PCI-AC8 (PCI-B7): `improve propose --patch` of a patch that lowers a criterion from blocker to warning leaves a proposal `refused` with `weakening` under the author `proposer` when called with a host marker, and one `drafted` when called from a terminal with no host marker
- PCI-AC9 (PCI-B8): `improve propose --patch` called with a host marker and `--caller person` exits 2 with `caller_conflict`, and called with `--caller scheduler` exits 2 with `caller_reserved`; each writes no proposal and leaves every case file as it was
