# Check evidence

## Purpose

A check's `evidence` is the text the judge reads as what the engine established and a person reads in the run's records. This spec states how much of it the engine keeps, how a cut is marked so that no reader takes a shortened copy for the whole, and where a person reads how much was left out. What a check returns stays with [CHK](check-contract-and-command-runs.spec.md) and the judge's own cut of what it is shown with [RDR](gate-readers.spec.md). Workflow authors, the judge and the people who read a run depend on it.

## Depends on

- `check-contract-and-command-runs.spec.md`: the evidence a check returns (CHK-B14)
- `gate-readers.spec.md`: the judge's marker (RDR-B11)
- `run-events.spec.md`: the `check` record of the run log (EVT-B28)
- `run-detail-document.spec.md`: the attempt's `check` in the detail (RDD-B9)
- `security.spec.md`: scrubbing (SEC-B8)

## Does not own

- What a check returns, its result words and the command outputs it writes: `check-contract-and-command-runs.spec.md`
- How the judge's prompt cuts the evidence it shows and the number its marker names: `gate-readers.spec.md`
- The first line and the one-line clip that a check record's `evidence` holds: `run-events.spec.md`
- Evidence about a judge's judgements: `judge-evidence.spec.md`

## Behaviours

### CEV-B1 Evidence over the stored limit is cut once, at a mark

WHEN the scrubbed ([SEC-B8](security.spec.md)) evidence a check returns ([CHK-B14](check-contract-and-command-runs.spec.md)) is longer than 8,000 characters THE engine SHALL store its head and its tail around one marker, in the words of the judge's marker ([RDR-B11](gate-readers.spec.md)), that names the number of characters left out and holds no text of the evidence, in at most 8,000 characters in all.

- GIVEN evidence of 8,000 characters WHEN the check returns it THEN it is stored unchanged
- GIVEN evidence of 8,001 characters WHEN the check returns it THEN it is stored as its head and its tail around the marker `⟨… 41 chars omitted …⟩`, in no more than 8,000 characters
- GIVEN evidence of 30,000 characters whose first character is `a` and whose last is `z` WHEN the check returns it THEN the stored text begins with `a`, ends with `z` and holds one marker that names 22,040 characters left out

### CEV-B2 The check record says how much was left out

WHEN the engine writes the `check` record ([EVT-B28](run-events.spec.md)) of a check whose evidence it cut at the stored limit THE engine SHALL put in it `evidence_omitted`, the number of characters the marker names, as a number.

- GIVEN a check that returned 12,345 characters of evidence WHEN its record is written THEN `evidence_omitted` is 4385
- GIVEN a check that returned 8,000 characters of evidence WHEN its record is written THEN the record has no `evidence_omitted`

### CEV-B3 A person reads the cut in the run detail

WHEN `status --detail` builds the detail of an attempt whose `check` record holds `evidence_omitted` THE engine SHALL give the attempt's `check` ([RDD-B9](run-detail-document.spec.md)) that key with that number.

- GIVEN a thread whose check returned 12,345 characters of evidence WHEN `status --detail <thread> --json` runs THEN the attempt's `check` holds `evidence_omitted` 4385
- GIVEN a thread whose check returned 8,000 characters of evidence WHEN `status --detail <thread> --json` runs THEN the attempt's `check` has no `evidence_omitted`

## Acceptance criteria

- CEV-AC1 (CEV-B1): A fixture check that returns 8,000 characters of evidence has them stored unchanged; one that returns 8,001 has them stored as head and tail around a marker that names 41 characters left out, in no more than 8,000 characters; one that returns 30,000 characters that begin with `a` and end with `z` has them stored beginning with `a`, ending with `z` and naming 22,040 left out; and a value of the shape the scrubber replaces that lies across the cut is in no part of the stored text
- CEV-AC2 (CEV-B2): A fixture run whose check returns 12,345 characters of evidence writes a `check` record with `evidence_omitted` 4385, the joined check of a fixture map writes the same, and a check that returns 8,000 characters leaves a record with no such key
- CEV-AC3 (CEV-B3): `status --detail <thread> --json` of the thread of CEV-AC2 holds in the attempt's `check` the `evidence_omitted` 4385, and that of an attempt whose evidence was kept whole holds none
