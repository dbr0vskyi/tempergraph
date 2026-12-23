# Case isolation of improvement proposals

## Purpose

What the improvement loop can read and change of the cases a proposal is graded on: the workflow package's `evals/` folder, which holds its calibration cases and their labels. This spec states which patches of the proposer, of the loop and of a caller that is no person are refused for touching that folder, what the proposer's session and the cause analysis's session are given of it, what the proposer's session leaves of it, whether a session makes a case `tune`, which cases, and which labels of them, a grader trial scores both arms against, what a grader trial records of the cases it scored and of those its patch left it unable to score, where its verdict shows how many those were, and what `improve propose` names of a withheld copy that an earlier session left behind. The cases a grader proposal is scored on stay outside the reach of the change that is scored and of every session that feeds it. A patch handed in by a caller that is no person is recorded under the proposer's author, not refused outright and not taken for a person's, so it meets the proposer's refusals and is kept when it breaks none.

## Depends on

- `improvement-proposals.spec.md`: the author of a proposal (PRP-B13), weakening (PRP-B2), the trial of a grader proposal (PRP-B5), the decision rule (PRP-B19), the draft pull request (PRP-B8), the result comment (PRP-B25), showing a record (PRP-B22)
- `improvement-data.spec.md`: the loop report and its funnel (IMD-B22)
- `judge-calibration.spec.md`: the calibration cases of a gate and an invalid case (JCL-B9), `tune` and `holdout` (JCL-B11), stale labels (JCL-B12), the score and its case-set digest (JCL-B14)
- `built-calibration-cases.spec.md`: the cases a score reads (JCL-B28)
- `cause-analysis.spec.md`: the analysis and its session (CAN-B1), a changed package refused (CAN-B6)
- `caller-provenance.spec.md`: a declaration that cannot raise trust (PRV-B5), the read of the caller (PRV-B12), its classification (PRV-B13), the refusal of `--relayed` on a call that decides nothing (PRV-B14), the options (PRV-B18), the phrases of a relay (PRV-B24)
- `proposer-brief.spec.md`: the cause file the proposer is offered (PBR-B3)

## Does not own

- What the proposal judge opens in the proposer's worktree: `proposal-judge.spec.md`
- The files the proposer is offered to read and what its prompt says: `proposer-brief.spec.md`
- The case set a producer trial reads and the refusal of a trial that has none: `improvement-proposals.spec.md`
- How a trial counts pairs and decides: `improvement-proposals.spec.md`
- The verdict of a trial that lists an unscorable case, the pull request it does not open and a new trial of its proposal: `trial-comparability.spec.md`
- What else a trial's result comment and a draft pull request's body hold: `improvement-proposals.spec.md`
- The other figures of `report --loop`: `improvement-data.spec.md`
- When a case becomes `tune` and the bar computed on `holdout` cases: `judge-calibration.spec.md`
- When a case is invalid or a label is stale, and what a case-set digest covers: `judge-calibration.spec.md`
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

### PCI-B13 The proposer's session leaves `evals` as it found it

WHEN the proposer's session ends, finished or failed, THE engine SHALL leave the workflow package's `evals` in the proposer's worktree as it was before the session: a folder with each file's bytes and mode, each link as a link and each empty folder in place, a link to a folder as that link, an absent `evals` absent, except that a path the session wrote there keeps what the session wrote.

- GIVEN a package whose `evals/` holds a link to a file, a link to a folder and a file with its executable bit set, or whose `evals` is itself a link to a folder WHEN a session edits a brief and nothing else THEN the proposal is `drafted`, its patch holds no path `evals` or under `evals/` and the package folder in the worktree holds `evals` as it was when the proposal judge starts
- GIVEN a session that fails WHEN it ends THEN the worktree's `evals` holds every entry it held before the session, or is absent when the package held none
- GIVEN a session that wrote a file under `evals/` WHEN it ends THEN that file keeps the bytes the session wrote and the proposal is `refused` with `evals_touched` (PCI-B1)

### PCI-B18 A withheld copy of `evals` that a session left behind is named

WHEN `improve propose` runs the proposer's session THE engine SHALL name, without touching it, each copy of a package's `evals` that an earlier session withheld from its working folder (PCI-B2) and left beside the proposer's worktrees, in the output of the call and, when it records a proposal, in the record: its path, the worktree it was taken from, and that a person can delete it or move it back into that worktree.

- GIVEN a copy of `evals` that an earlier session withheld and left beside the proposer's worktrees WHEN `improve propose` runs THEN the output and the record name its path and its worktree and say it can be deleted or moved back, the copy holds every file it held, and the call ends as it would with no such copy
- GIVEN no such copy WHEN `improve propose` runs THEN neither the output nor the record names one

### PCI-B19 A link `evals` takes the folder it names inside the package with it

WHEN the package's `evals` is a link to a folder inside the package under another name THE engine SHALL treat that folder as `evals`: the proposer's session is given neither (PCI-B2), both come back as they were (PCI-B13), and a patch of a caller that is no person under that folder is refused `evals_touched` (PCI-B1).

- GIVEN a package whose `evals` is a link to a folder `evals-real` of the package WHEN the proposer's session lists its working folder THEN it holds neither `evals` nor `evals-real`, and when the session ends `evals` is that link and `evals-real` holds the files it held
- GIVEN the same package WHEN a session writes a file under `evals-real` THEN the proposal is `refused` with `evals_touched`

### PCI-B4 Both arms of a grader trial are scored against the cases of the package before the patch

WHEN a proposal of side `grader` is trialled ([PRP-B5](improvement-proposals.spec.md)) THE engine SHALL score both arms against the gate's calibration cases ([JCL-B9](judge-calibration.spec.md)) as the package held them before the patch: the same cases, each with the labels, built answers and fixture it held then.

- GIVEN a person's patch that edits a brief and relabels a case WHEN the proposal is trialled THEN arm B is judged against the label the case held before the patch
- GIVEN a patch that adds a reviewed case WHEN the proposal is trialled THEN the case is in no pair
- GIVEN a patch that removes a case WHEN the proposal is trialled THEN the case is in the pairs

### PCI-B14 A pair compares the two arms on the same labels

WHEN a trial of a proposal of side `grader` pairs its cases THE engine SHALL pair a case only when arm B can score it on every label that arm A scored it on, a built answer counting as one (JCL-B28) and PCI-B15 naming what stops it, the figures of both arms for the pair being over those labels and no others.

- GIVEN a reviewed case with two labels, each naming a different criterion, and a patch that rewords the criterion of one WHEN the trial is recorded THEN the case is in no pair and is listed (PCI-B9)
- GIVEN the same case and a patch that rewords no criterion WHEN the trial is recorded THEN the case is in a pair whose figure for each arm is over both labels
- GIVEN a case with a label that is stale before the patch and a patch that restores the criterion text that label records WHEN the trial is recorded THEN the figure of each arm in its pair is over the labels that were current before the patch

### PCI-B15 An unscorable case has one reason of a closed set

WHEN the engine lists a case under `unscorable` (PCI-B9) THE engine SHALL give it as `why` the first of `invalid` (JCL-B9, by arm B's gate), `candidate` (it is `candidate` with no built answer), `fixture_changed` (its fixture changed since arm A's labels were given) and `labels_stale` (one of arm A's labels is stale or does not count for arm B) that applies, or `other` when none does ([JCL-B9](judge-calibration.spec.md), [JCL-B12](judge-calibration.spec.md)).

- GIVEN a case with a label that names a criterion the patch renames and another that names a criterion it rewords WHEN the trial is recorded THEN the case is listed once, with `why` `invalid`
- GIVEN a case that arm A scores and that arm B finds `candidate` with no built answer, finds with a fixture changed since its labels were reviewed, or neither scores nor lists a reason for WHEN the trial is recorded THEN it is listed with `why` `candidate`, `fixture_changed` or `other` and is in no pair
- GIVEN a built `candidate` case that arm A scores (JCL-B28) and a patch that rewords the criterion of its only built answer WHEN the trial is recorded THEN it is listed with `why` `labels_stale`, not `candidate`

### PCI-B9 A grader trial lists the cases its patch left unscorable

WHEN a trial of a proposal of side `grader` is recorded and arm A scores a case that arm B cannot score on every label arm A scored it on THE engine SHALL write `unscorable` in the trial: `count`, their number, and `cases`, each with its `case` id and its reason `why` (PCI-B15).

- GIVEN two reviewed cases, one with a label that names a criterion and one that holds no label of it, and a patch that rewords that criterion WHEN the trial is recorded THEN the first case is listed with `why` `labels_stale` and is in no pair, whatever other labels it holds, and the second is in a pair
- GIVEN a reviewed case with a label that names a criterion and a patch that renames that criterion's id WHEN the trial is recorded THEN the case is listed with `why` `invalid` and is in no pair
- GIVEN a patch that changes no criterion text and no criterion id WHEN the trial is recorded THEN no case is listed and every case that arm A scores is in a pair

### PCI-B10 `improve trial` shows the cases its patch left unscorable

WHEN `improve trial` ends a trial whose record holds `unscorable` (PCI-B9), or `improve show` prints that trial ([PRP-B22](improvement-proposals.spec.md)), THE engine SHALL show it: the output of `improve trial` gives the number of those cases and, for each, its `case` id and its `why`, and `--json` and `improve show` print the record with `unscorable` in it.

- GIVEN a trial that lists two cases WHEN `improve trial` ends THEN its output gives the number 2 and each listed case id with its reason
- GIVEN the same trial WHEN `improve trial --json` ends or `improve show` prints it THEN the printed record holds `unscorable` with `count` 2 and both cases
- GIVEN a trial that lists no case WHEN `improve trial` ends THEN its output names no unscorable case

### PCI-B11 A listed case is not counted

WHEN a trial of a proposal of side `grader` is recorded THE engine SHALL count in it, as [PRP-B19](improvement-proposals.spec.md) counts, the pairs that exist and nothing else, so that a case listed under `unscorable` (PCI-B9) is no win, no loss and no tie.

- GIVEN 7 pairs, all wins, and 3 cases listed WHEN the trial is recorded THEN its counts are 7 wins, no loss and no tie

### PCI-B12 A grader trial records the digest of the cases it scored

WHEN a trial of a proposal of side `grader` is recorded THE engine SHALL write `case_set_digest` in it: the digest that a score of the gate ([JCL-B14](judge-calibration.spec.md)) records for the cases arm A scores, as the package held them before the patch.

- GIVEN two patches handed in by a person to one package state, one of which edits a case under `evals/` WHEN both are trialled THEN both records hold the same `case_set_digest`
- GIVEN a case relabelled between two trials WHEN the second is recorded THEN its `case_set_digest` differs from the first's
- GIVEN a trial WHEN its `case_set_digest` is compared with the one a score of the same gate records over the same cases THEN they are equal

### PCI-B16 The published text of a trial states how many cases its patch left unscorable

WHEN the engine writes the result comment of a trial ([PRP-B25](improvement-proposals.spec.md)) or the body of its draft pull request ([PRP-B8](improvement-proposals.spec.md)) and the trial's record holds `unscorable` (PCI-B9) THE engine SHALL state in the text the number of those cases and the number for each reason `why`, and nothing else of them: no case id, label, criterion text or fixture text.

- GIVEN a trial that lists two cases, one `labels_stale` and one `invalid` WHEN its result comment and its draft pull request body are written THEN each states 2 cases, 1 for `labels_stale` and 1 for `invalid`
- GIVEN a trial that lists a case whose id, label, criterion text and fixture hold a marker string WHEN the two texts are written THEN neither holds the marker
- GIVEN a trial whose record holds no `unscorable` WHEN the two texts are written THEN neither names an unscorable case

### PCI-B17 The loop report states the cases left unscorable beside the `shown_better` and `not_comparable` figures

WHEN `report --loop` prints the funnel of a workflow ([IMD-B22](improvement-data.spec.md)) THE engine SHALL give, beside the number of trials that ended `shown_better` and beside the number that ended `not_comparable`, the number of cases those trials list `unscorable` (PCI-B9): in the funnel of `--json` as `shown_better`, `shown_better_unscorable`, `not_comparable` and `not_comparable_unscorable`, and in its text line after the `shown better` and `not comparable` figures.

- GIVEN two `not_comparable` trials in the window that list 2 and 1 cases and a `shown_better` trial that lists none WHEN `report --loop --json` runs THEN the funnel holds `shown_better` 1, `shown_better_unscorable` 0, `not_comparable` 2 and `not_comparable_unscorable` 3
- GIVEN a window in which no trial lists a case WHEN `report --loop` runs THEN `not_comparable` and `not_comparable_unscorable` are 0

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
- PCI-AC14 (PCI-B13): Against a fixture package whose `evals/` holds a link to a file, a link to a folder, an empty folder and a file with its executable bit set, `improve propose` with a stand-in session that edits only a brief leaves a `drafted` proposal whose patch holds no path under `evals/`, with the package folder in the worktree holding those entries when the proposal judge starts; a session that fails leaves every entry as it was, and a session that writes a file under `evals/` leaves that file with its bytes in a proposal `refused` with `evals_touched`
- PCI-AC15 (PCI-B13): Against a fixture package whose `evals` is a link to a folder, `improve propose` with a stand-in session that edits only a brief leaves a `drafted` proposal whose patch holds no path `evals`, with `evals` in the worktree as that link when the proposal judge starts, and a session that fails leaves that link; against a fixture package with no `evals`, a session that edits only a brief leaves a `drafted` proposal and a session that fails leaves no `evals` in the worktree
- PCI-AC21 (PCI-B19): Against a fixture package whose `evals` is a link to a folder `evals-real` of the package, `improve propose` with a stand-in session that lists its working folder and edits only a brief finds neither name there and leaves a `drafted` proposal with the link and the folder as they were; a session that writes a file under `evals-real` leaves a proposal `refused` with `evals_touched`
- PCI-AC20 (PCI-B18): Against a fixture with a copy of `evals` that an earlier session left beside the proposer's worktrees, `improve propose` with a stand-in session ends as it does with no such copy, names the copy's path and its worktree in its output and in the proposal's record, and leaves the copy with its files unchanged; with no such copy it names none
- PCI-AC4 (PCI-B4): Against a fixture grader proposal of a person's patch that edits a brief and relabels one case, the trial scores arm B against the label the case held before the patch; a patch that adds a reviewed case leaves it in no pair and a patch that removes a case leaves it in the pairs
- PCI-AC16 (PCI-B14): Against a fixture package with reviewed cases, one of which holds two labels that name two criteria, `improve trial` of a person's grader patch that rewords one of those criteria, of one that renames one and of one that rewords both leaves that case in no pair and lists it, and of one that changes neither puts it in a pair whose figure for each arm is over both labels; for a case with a label that is stale before the patch, a patch that restores the criterion text that label records leaves the figure of each arm over the labels that were current before the patch
- PCI-AC17 (PCI-B15): Against a fixture package with reviewed cases and a built `candidate` case, `improve trial` lists a case with a label that names a renamed criterion and another that names a reworded one once, with `why` `invalid`, and lists a case that arm A scores and arm B finds `candidate` with no built answer with `candidate`, one whose fixture arm B finds changed since its labels were reviewed with `fixture_changed`, the built case whose answer's criterion the patch rewords with `labels_stale` and one that arm B neither scores nor lists a reason for with `other`, none of them in a pair
- PCI-AC10 (PCI-B9): Against a fixture package with reviewed calibration cases, `improve trial` of a person's grader patch that rewords a criterion that a label of one case names, of one that renames a criterion id that a label of another case names, and of one that does both, records `unscorable` with its `count` and each such case's `case` and `why` (`labels_stale` for the reworded criterion, `invalid` for the renamed one) and puts every case that holds no label of those criteria in a pair; `improve trial` of a patch that changes no criterion text and no criterion id lists no case and puts every case that arm A scores in a pair
- PCI-AC11 (PCI-B10): `improve trial` of each proposal of PCI-AC10 that lists a case gives in its output the number of listed cases and each listed case's id with its reason, `improve trial --json` and `improve show` of it print the record with `unscorable`, and `improve trial` of the proposal that changes neither prints no case as unscorable
- PCI-AC12 (PCI-B11): Against a fixture package, `improve trial` of a grader patch that leaves 3 cases unscorable beside 7 won pairs writes counts of 7 wins, no loss and no tie, so that no listed case is in them ([PRP-B19](improvement-proposals.spec.md))
- PCI-AC13 (PCI-B12): Against a fixture package with reviewed calibration cases, `improve trial` of two grader patches handed in by a person, one of which edits a case under `evals/`, writes the same `case_set_digest` in both records, `improve trial` after one case is relabelled writes another, and each equals the `case_set_digest` of a score of the gate over the same cases ([JCL-B14](judge-calibration.spec.md))
- PCI-AC18 (PCI-B16): Against a fake code host, a fixture grader trial that lists one case `labels_stale` and one `invalid` has a result comment and a draft pull request body that each state 2 cases, 1 for each reason, and hold no case id and no marker string planted in a label, a criterion text or a fixture, and the two texts of a trial that lists no case name no unscorable case
- PCI-AC19 (PCI-B17): `report --loop --json` over a fixture state root with two `not_comparable` trials that list 2 and 1 cases and a `shown_better` trial that lists none gives `shown_better` 1, `shown_better_unscorable` 0, `not_comparable` 2 and `not_comparable_unscorable` 3, its text line prints 3 after the `not comparable` figure, and over a window in which no trial lists a case it gives 0 for both `not_comparable` figures
- PCI-AC5 (PCI-B5): A stand-in session that lists and opens every file of the working folder it is given, run by `improve analyse` against a fixture package whose reviewed `holdout` cases hold a marker string, finds every file of the package except those under `evals/` and the marker in none of them and not in its prompt; neither the analysis record nor the cause file that the proposer is then offered holds the marker, and every case is still `holdout`
- PCI-AC6 (PCI-B6): Against the fixture of PCI-AC5, a second reader that opens every file under `evals/` while the session runs finds each file with the bytes it had before the analysis, and after an analysis that is recorded, after one whose session fails and after one whose session rewrites a package file and is `refused` with `changed_package`, every file under `evals/` has the path and the bytes it had before
- PCI-AC7 (PCI-B7): Against a fixture package with a reviewed case, `improve propose --patch` of a patch that edits a brief and that case's label leaves a proposal `drafted` under the author `person` when called from a terminal with no host marker, and leaves one `refused` with `evals_touched` under the author `proposer`, with every case file as it was, when called with a host marker, with `--as-agent`, from a CI job with no terminal, with no terminal and no host marker, or with a host marker and `--relayed`
- PCI-AC8 (PCI-B7): `improve propose --patch` of a patch that lowers a criterion from blocker to warning leaves a proposal `refused` with `weakening` under the author `proposer` when called with a host marker, and one `drafted` when called from a terminal with no host marker
- PCI-AC9 (PCI-B8): `improve propose --patch` called with a host marker and `--caller person` exits 2 with `caller_conflict`, and called with `--caller scheduler` exits 2 with `caller_reserved`; each writes no proposal and leaves every case file as it was
