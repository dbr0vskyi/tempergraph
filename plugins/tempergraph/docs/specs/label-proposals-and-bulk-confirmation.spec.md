# Label proposals and bulk confirmation

## Purpose

A judge never writes a gold label ([judge-calibration.spec.md](judge-calibration.spec.md)), and a case that holds no built answer that counts is read only once a person has labelled every criterion, so a gate that declares many criteria asks many labels of a person. This spec owns how a caller that is no person prepares labels without writing one: its **proposed label** is recorded apart from the case's labels and counts nowhere. It owns the **review sheet**, which lists under one digest the proposed labels of a gate that wait for a person, and the **confirmation**, by which a person turns what a sheet showed into their own labels in one command; a confirmation covers only the sheet whose digest it names, and only a person can run it. Proposing, printing and confirming call no model, make no case `tune` and record no second review. People who calibrate a judge, and the agents that help them, depend on it.

## Depends on

- `caller-provenance.spec.md`: who counts as a person (PRV-B14); when a relayed call is backed by a person turn that names a confirmation or a label (PRV-B24); which person turns a relayed call counts (PRV-B27)
- `judge-calibration.spec.md`: the case set and its labels (JCL-B9); `tune` (JCL-B11); stale labels (JCL-B12); a case is `reviewed` (JCL-B23); the figures (JCL-B24)
- `built-calibration-cases.spec.md`: the cases a score reads (JCL-B28)
- `judge-evidence.spec.md`: a built answer that counts (JEV-B10)

## Does not own

- What a label, a case's state, a stale label and a figure are: `judge-calibration.spec.md`
- Who counts as a person, which person turn names a confirmation or a label and what a caller block holds: `caller-provenance.spec.md`

## Behaviours

### LPC-B1 A caller that is no person proposes a label

WHEN a caller that is no person ([PRV-B14](caller-provenance.spec.md)) runs `evals label <workflow>/<gate>/<case> --criterion <id> --expected <status> --reason <text>` THE engine SHALL record, with no model call, a proposed label for that criterion of the case, apart from the case's labels, holding the status, the reason, the caller's block and the digests of the criterion's text and check method and of the case's fixture.

- GIVEN an agent's call for a criterion of a `candidate` case WHEN it ends THEN the case holds a proposed label for the criterion, holds no label for it and is still `candidate`
- GIVEN a `reviewed` case WHEN an agent proposes another status for one of its criteria THEN that criterion's label of a person, the case's state and every other label are as they were
- GIVEN a person who runs the same call WHEN it ends THEN the case holds that person's label for the criterion and no new proposed label

### LPC-B2 A later proposed label replaces an earlier one

WHEN a proposed label is recorded for a criterion for which the case already holds a proposed label THE engine SHALL keep the later one only.

- GIVEN two proposed labels for one criterion of one case, recorded one after the other WHEN the sheet is printed THEN it lists the later one only
- GIVEN proposed labels for two criteria of one case WHEN both are recorded THEN the case holds both

### LPC-B3 A proposed label counts nowhere

WHEN a case holds a proposed label THE engine SHALL read it as no label: a score reads none of it, and no figure and no state of a gate counts it.

- GIVEN a `candidate` case with a proposed label for every criterion and no built answer that counts (JEV-B10) WHEN the gate's cases are listed for a score THEN the case is skipped as a `candidate` and no figure counts it
- GIVEN a `reviewed` case with a proposed label that differs from a person's label WHEN the case is read for a score THEN the person's label is the one it reads
- GIVEN a built case whose built answer counts and that holds a proposed label and no person's label for the same criterion WHEN a score reads it (JCL-B28) THEN the built answer is the one it reads and the proposed label counts nowhere

### LPC-B4 What waits for a person

WHEN a sheet is printed or a confirmation reads a gate's proposed labels THE engine SHALL leave out as answered each one whose case holds a person's label for its criterion that is not stale ([JCL-B12](judge-calibration.spec.md)), take as stale each other one whose criterion's text or check method, or whose case's fixture, differs from what it was when the label was proposed, and take every remaining one as waiting for a person.

- GIVEN a proposed label and a person's label for the same criterion that is not stale WHEN the sheet is printed THEN the proposed label is on neither list
- GIVEN a proposed label whose criterion was reworded after it was recorded WHEN the sheet is printed THEN it is stale and does not wait
- GIVEN a proposed label for a criterion whose only label of a person is stale WHEN the sheet is printed THEN it waits

### LPC-B5 The review sheet

WHEN `evals sheet <workflow> <gate> [--json]` runs THE engine SHALL print, with no model call, one entry for each proposed label of the gate that waits for a person, holding its case, criterion, proposed status, reason and proposer (the caller's kind, host and declared app), the entries for criteria that the gate's judge grades ahead of the rest, and the sheet's digest, `--json` holding the same.

- GIVEN proposed labels in two cases, for a criterion the gate's judge grades and for a criterion a check verifies WHEN the sheet is printed THEN both entries for the first criterion come before both entries for the second
- GIVEN a gate with no proposed label WHEN the sheet is printed THEN it lists no entry and prints a digest
- GIVEN `--json` WHEN the sheet is printed THEN the document holds the same entries, the same stale list and the same digest as the text

### LPC-B6 The sheet's digest

WHEN a sheet is printed THE engine SHALL derive its digest from each entry's case, criterion, status, reason, proposer, the digest of its criterion's text and check method and the digest of its case's fixture, so that two prints of one state give one digest and an entry added, removed or changed gives another.

- GIVEN a sheet printed twice with nothing recorded between the prints WHEN the digests are compared THEN they are equal
- GIVEN a printed sheet WHEN a later proposed label replaces the reason of one entry THEN the next sheet's digest differs
- GIVEN a printed sheet WHEN a criterion's text is reworded THEN the entries for it leave the sheet and the next digest differs

### LPC-B7 Stale proposed labels are listed apart

WHEN a sheet is printed THE engine SHALL list each stale proposed label, with its case, criterion and proposer, apart from the entries and outside the sheet's digest.

- GIVEN a proposed label whose criterion was reworded after it was recorded WHEN the sheet is printed THEN it is listed as stale, is no entry, and the digest is the one the sheet has without it
- GIVEN a stale proposed label WHEN a caller that is no person proposes again for the same criterion THEN only the new one remains and it waits

### LPC-B8 Proposing, printing and confirming leave the split and the reviews as they were

WHEN a proposed label is recorded, a sheet is printed or a confirmation ends THE engine SHALL have made no case `tune` ([JCL-B11](judge-calibration.spec.md)), changed no case's split and recorded no second review.

- GIVEN a gate of `holdout` cases WHEN proposed labels are recorded, the sheet is printed and its digest is confirmed THEN every case is still `holdout`, no case holds a second review and `review_agreement` is empty
- GIVEN a `tune` case WHEN a confirmation that writes its labels ends THEN it is still `tune`

### LPC-B9 Printing a sheet writes nothing into the package

WHEN `evals sheet` ends THE engine SHALL have left every file of the workflow's package as it was.

- GIVEN a package whose cases hold proposed labels WHEN the sheet is printed THEN each file of the package holds the bytes it held

### LPC-B10 A confirmation writes a person's labels

WHEN a person runs `evals confirm <workflow> <gate> --digest <digest> [--json]` and `<digest>` is the digest of the sheet that `evals sheet` would print at that moment THE engine SHALL write, with no model call, a label for each proposed label of the set (LPC-B11) that waits, with the proposed status and reason, the person as `reviewer`, the confirmation's caller block holding the `relay` that let it through, the proposed label's caller block as `prepared_by` and `confirmed` as `bulk`.

- GIVEN a sheet with an entry for every criterion of two cases WHEN a person confirms its digest at a terminal THEN each case holds a label of that person for every criterion, each with its proposer beside it, marked as confirmed in bulk and holding `relay` `direct`, and the next sheet lists none of them
- GIVEN a person who labelled one entry's criterion with `evals label` after a sheet was printed WHEN the sheet is printed a second time and its digest is confirmed THEN that label is as the person wrote it, is not marked as confirmed in bulk, and every other entry is written
- GIVEN a criterion whose only label of a person is stale and that has a proposed label WHEN it is confirmed THEN the criterion holds the confirmed label only

### LPC-B11 The set a confirmation covers

WHEN `evals confirm` is given `--case <case>[:<criterion>]` or `--except <case>:<criterion>`, each once or more, THE engine SHALL confirm the entries of the named cases (of the named criteria where `:<criterion>` follows), or of the whole sheet when no `--case` is given, less the entries named by `--except`, and leave every entry it did not confirm waiting.

- GIVEN a sheet with entries in cases `a` and `b` WHEN `--case a` is given THEN the entries of `a` are written and those of `b` wait
- GIVEN `--case a:c1` WHEN the sheet is confirmed THEN only the entry for criterion `c1` of `a` is written
- GIVEN `--except a:c1` and no `--case` WHEN the sheet is confirmed THEN every other entry is written and the entry for `c1` of `a` waits

### LPC-B12 A confirmation of another sheet is refused

WHEN the digest `evals confirm` is given is not the digest of the sheet that `evals sheet` would print at that moment THE engine SHALL exit 2 and write nothing, and name each `<case>:<criterion>` pair added, changed, made stale, answered or removed since the sheet of that digest was printed, or say that no sheet of that digest was printed in this state root.

- GIVEN a printed sheet and a proposed label recorded after it WHEN that digest is confirmed THEN the command exits 2, writes nothing and names the new pair as added
- GIVEN a printed sheet and a criterion reworded after it WHEN that digest is confirmed THEN the command exits 2, writes nothing and names the pairs for the criterion as made stale
- GIVEN a confirmation that succeeded WHEN the same command is run a second time THEN it exits 2, writes nothing and names each pair the first run confirmed as answered

### LPC-B13 Only a person confirms

WHEN `evals confirm` is run with a decider that is no person ([PRV-B14](caller-provenance.spec.md)), or as an agent's `--relayed` call whose `relay` is `turn_only` ([PRV-B24](caller-provenance.spec.md)), THE engine SHALL exit 2, write no label, leave every case's state as it was, whatever digest it names, and say why.

- GIVEN an agent that names the digest of the current sheet and passes no `--relayed` WHEN it runs `evals confirm` THEN the command exits 2, no label is written and every case's state is as it was
- GIVEN an agent with `--relayed` whose host session holds a person turn that names the confirmation WHEN it names the digest of the current sheet THEN the labels are written and each holds `relay` `turn_named`
- GIVEN an agent with `--relayed` whose host session holds only a person turn that names no confirmation WHEN it names the same digest THEN the command exits 2, writes no label and says that a message of the person that names the confirmation is needed

### LPC-B14 A name that matches nothing is refused

WHEN a `--case` or `--except` value names a case or a pair that no entry of the sheet holds, or the set is empty once the exceptions are left out, THE engine SHALL exit 2, write nothing and name the value.

- GIVEN `--except a:c9` and a sheet with no entry for criterion `c9` of `a` WHEN the command runs THEN it exits 2 and writes nothing
- GIVEN `--case a` and a case `a` whose proposed labels are all stale WHEN the command runs THEN it exits 2 and writes nothing
- GIVEN a sheet with no entry WHEN its digest is confirmed THEN the command exits 2 and writes nothing

### LPC-B15 The sheet says what the engine cannot see

WHEN a sheet is printed THE engine SHALL end it, in text and in `--json`, with one fixed line saying that the engine cannot see which cases a person reads, that a person who edits the gate's brief, stance or criteria after reading the sheet has seen the holdout cases it names, and that the authoring skill marks the cases it shows `tune` ([JCL-B11](judge-calibration.spec.md)).

- GIVEN any sheet WHEN it is printed as text or as `--json` THEN its last line is that line
- GIVEN a sheet with no entry WHEN it is printed THEN the line is still printed

### LPC-B16 A relayed label needs a person turn that names it

WHEN `evals label` is run as an agent's `--relayed` call whose `relay` is `turn_only` ([PRV-B24](caller-provenance.spec.md)) THE engine SHALL exit 2, write no label and no proposed label, leave every case as it was, and say that a message of the person that names `evals label` is needed.

- GIVEN an agent with `--relayed` whose host session holds a person turn that names `evals label` WHEN it labels a criterion THEN the case holds that person's label for the criterion
- GIVEN an agent with `--relayed` whose host session holds only a person turn that does not name `evals label` WHEN it runs the same call THEN the command exits 2, every case file is byte-equal and the message says that a message of the person that names `evals label` is needed
- GIVEN an agent with `--relayed` whose host session holds no person turn WHEN it runs the same call THEN the case holds a proposed label for the criterion and no label

### LPC-B17 A relayed confirmation counts the turns after the sheet was printed

WHEN `evals confirm` is run as an agent's `--relayed` call THE engine SHALL count only the person turns of the host session after the last print of the sheet whose digest the call names in this state root, and every turn before the call when this state root holds no print of that sheet.

- GIVEN a sheet printed at 10:00 and a person turn that names `evals confirm` at 09:50 WHEN the agent confirms the sheet's digest with `--relayed` THEN the command exits 2, writes no label and says that a message of the person that names `evals confirm` is needed
- GIVEN the same sheet and a person turn that names `evals confirm` at 10:05 WHEN the agent confirms the digest THEN the labels are written and each holds `relay` `turn_named`
- GIVEN the same sheet printed a second time at 10:20 and no later person turn WHEN the agent confirms the digest THEN the command exits 2 and writes no label

## Acceptance criteria

- LPC-AC1 (LPC-B1): An agent's `evals label` on a fixture case records a proposed label for its criterion and no label, leaves a person's label for that criterion, the case's state and its other labels byte-equal, and a person's call for the same criterion writes that person's label and no proposed label
- LPC-AC2 (LPC-B2): Two proposed labels recorded one after the other for one criterion of a fixture case leave the later one only, and proposed labels for two criteria of the case leave both
- LPC-AC3 (LPC-B3): A fixture gate whose cases hold proposed labels, no person's label and no built answer that counts has no case among those a score reads and no case in any figure, and one whose built case holds a counting built answer beside a proposed label, and no person's label for that criterion, reads the built answer alone, shown with no model call
- LPC-AC4 (LPC-B4, LPC-B7): A fixture gate with one proposed label answered by a person's label, one made stale by a reworded criterion, one made stale by a changed fixture and one waiting lists the answered one nowhere, the two stale ones apart from the entries and the waiting one as the only entry
- LPC-AC5 (LPC-B5, LPC-B6): `evals sheet` on a fixture gate prints the entries for the criteria its judge grades before those for the criteria a check verifies, one digest on two prints with nothing recorded between them and another after an entry is added, removed or changed, and its `--json` holds the same entries, stale list and digest
- LPC-AC6 (LPC-B9, LPC-B15): `evals sheet` on a fixture gate leaves every file of the package byte-equal and ends its text and its `--json` with the fixed line
- LPC-AC7 (LPC-B8): After proposed labels were recorded, the sheet printed and its digest confirmed on a fixture gate of `holdout` cases, no case is `tune`, no case's split differs, no case holds a second review and `review_agreement` is empty
- LPC-AC8 (LPC-B10): One confirmation by a person of a fixture gate's sheet with an entry for every criterion of two cases makes both cases `reviewed` ([JCL-B23](judge-calibration.spec.md)) and puts both among the cases a score reads, each label holding the person as reviewer, the confirmation's caller block with its `relay`, the proposer and the bulk mark, shown with no model call, and a case with no entry for one criterion stays `candidate`
- LPC-AC9 (LPC-B11): `evals confirm` with `--case` and with `--except` on a fixture gate writes only the entries they leave in the set and leaves every other entry waiting
- LPC-AC10 (LPC-B12): A confirmation of a digest that a proposed label recorded, changed, made stale or answered since the print, of a digest no sheet had, and of a digest already confirmed each exits 2 with every case file byte-equal and names the pairs or says that no such sheet was printed
- LPC-AC11 (LPC-B13, LPC-B14): `evals confirm` by an agent, with a name that matches no entry, and on a sheet with no entry each exits 2 with every case file byte-equal
- LPC-AC12 (LPC-B10, LPC-B13): `evals confirm` of a fixture gate's sheet writes labels holding `relay` `direct` for a person's own call and `relay` `turn_named` for an agent's `--relayed` call, run as a subprocess over a fixture host-session journal that holds a person turn naming the confirmation, and for the same call over a journal that holds only a person turn naming none it exits 2, leaves every case file byte-equal and says why
- LPC-AC13 (LPC-B16): `evals label` as an agent's `--relayed` call on a fixture case, run as a subprocess over a fixture host-session journal, exits 0 and writes that person's label for a journal with a person turn that names `evals label`, exits 2 with every case file byte-equal and says what to ask the person for a journal with only a person turn that names none, and records a proposed label and no label for a journal with no person turn
- LPC-AC14 (LPC-B17): `evals confirm --relayed` of a fixture gate's sheet, run as a subprocess over a fixture host-session journal and a sheet printed at a known time, exits 2 with every case file byte-equal for a person turn before the print and for a print repeated after the turn, and writes the labels with `relay` `turn_named` for a person turn after the print
