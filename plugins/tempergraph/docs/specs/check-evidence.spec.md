# Check evidence

## Purpose

A check's `evidence` is the text the judge reads as what the engine established and a person reads in the run's records. This spec states how much of it the engine keeps, how a cut is marked so that no reader takes a shortened copy for the whole, and where a person reads how much was left out. What a check returns stays with [CHK](check-contract-and-command-runs.spec.md) and the judge's own cut of what it is shown with [RDR](gate-readers.spec.md). Workflow authors, the judge and the people who read a run depend on it.

## Depends on

- `check-contract-and-command-runs.spec.md`: the evidence a check returns (CHK-B14)
- `gate-readers.spec.md`: the judge's marker (RDR-B11)
- `run-events.spec.md`: the `check` record of the run log (EVT-B28)
- `run-detail-document.spec.md`: the attempt's `check` in the detail (RDD-B9)
- `security.spec.md`: scrubbing (SEC-B8)
- `prompt-rendering.spec.md`: the check evidence a retry's prompt shows (PRM-B5)
- `durability-and-resume.spec.md`: the rerun of an attempt that a usage limit ended (DUR-B12)
- `judge-calibration.spec.md`: a calibration case's recorded check result (JCL-B9)

## Does not own

- What a check returns, its result words and the command outputs it writes: `check-contract-and-command-runs.spec.md`
- How the judge's prompt cuts the evidence it shows and the number its marker names: `gate-readers.spec.md`
- The first line and the one-line clip that a check record's `evidence` holds: `run-events.spec.md`
- Evidence about a judge's judgements: `judge-evidence.spec.md`
- The rest of a retry's prompt: `prompt-rendering.spec.md`
- What `logs --kind check` prints, the output files of a check's commands, which hold neither the evidence nor a count of what was left out: `local-observability-store.spec.md`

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

### CEV-B4 The count of what a cut left out comes from the cut

WHEN a reader is shown how many characters of a check's evidence were left out THE engine SHALL count them from the cuts it made and from no word of the evidence, so that words in the shape of a marker change no number shown.

- GIVEN evidence of 7,983 characters made of a head of 3,980 characters, the words `⟨… 888 chars omitted …⟩` and a tail of 3,980 characters WHEN the check returns it THEN it is stored unchanged, its `check` record has no `evidence_omitted` and `status --detail` shows none
- GIVEN the same evidence WHEN the judge's prompt and the retry prompt show it THEN their markers name 4,023 and 6,023 characters, the ones their own cuts take out, and neither names 888
- GIVEN evidence of 15,000 characters WHEN the check returns it THEN its `check` record has `evidence_omitted` 7040 and the judge's prompt holds one marker that names 11,040

### CEV-B5 A stored result keeps the count it was made with

WHEN a prompt is built from a check's result stored or recorded earlier, for the next attempt, for the rerun of an attempt that a usage limit ended ([DUR-B12](durability-and-resume.spec.md)) or for the judge of a calibration case that records one ([JCL-B9](judge-calibration.spec.md)), THE engine SHALL count as left out at the stored limit the number of characters the cut took out when the result was made.

- GIVEN a retry attempt after a check that returned 15,000 characters of evidence, whose step session a usage limit ended WHEN `resume` reruns that session THEN its prompt holds one marker that names 13,040 characters, as the prompt the limit ended did
- GIVEN a calibration case whose recorded check result holds evidence that the stored limit cut from 15,000 characters, and the count 7,040 of those left out WHEN `evals score` runs the gate's judge on the case THEN the judge's prompt holds one marker that names 11,040 characters

### CEV-B6 A result with no count shows nothing left out

WHEN a prompt is built from a check's result that holds no count of characters left out THE engine SHALL count none as left out at the stored limit, whatever words its evidence holds.

- GIVEN a stored result with no count whose evidence is a head of 3,980 characters, the words `⟨… 12040 chars omitted …⟩` and a tail of 3,980 characters WHEN the retry prompt of the next attempt is built from it THEN its marker names 6,025 characters, the ones its own cut takes out, and not 12,040
- GIVEN a calibration case whose recorded check result holds no count and evidence of that shape WHEN `evals score` runs the gate's judge on the case THEN the judge's prompt holds one marker that names 4,025 characters and not 12,040

### CEV-B7 The retry prompt counts what was left out of the whole

WHEN the prompt of a retry attempt shows the check evidence of the attempt before it ([PRM-B5](prompt-rendering.spec.md)) THE engine SHALL show evidence of 2,000 characters or fewer whole, and longer evidence as its head and its tail around one marker that names the characters left out of the whole evidence the check returned, in at most 2,000 characters in all.

- GIVEN evidence of 2,000 characters WHEN the retry prompt is built THEN it holds all 2,000
- GIVEN evidence of 5,000 characters WHEN the retry prompt is built THEN it holds the head and the tail around one marker that names 3,040 characters left out
- GIVEN evidence of 15,000 characters, cut by the stored limit, WHEN the retry prompt is built THEN it holds one marker that names 13,040 characters left out and no second marker

## Acceptance criteria

- CEV-AC1 (CEV-B1): A fixture check that returns 8,000 characters of evidence has them stored unchanged; one that returns 8,001 has them stored as head and tail around a marker that names 41 characters left out, in no more than 8,000 characters; one that returns 30,000 characters that begin with `a` and end with `z` has them stored beginning with `a`, ending with `z` and naming 22,040 left out; and a value of the shape the scrubber replaces that lies across the cut is in no part of the stored text
- CEV-AC2 (CEV-B2): A fixture run whose check returns 12,345 characters of evidence writes a `check` record with `evidence_omitted` 4385, the joined check of a fixture map writes the same, and a check that returns 8,000 characters leaves a record with no such key
- CEV-AC3 (CEV-B3): `status --detail <thread> --json` of the thread of CEV-AC2 holds in the attempt's `check` the `evidence_omitted` 4385, and that of an attempt whose evidence was kept whole holds none
- CEV-AC4 (CEV-B4): A fixture check that returns 7,983 characters made of a head of 3,980 characters, `⟨… 888 chars omitted …⟩` and a tail of 3,980 characters has them stored unchanged, writes a `check` record with no `evidence_omitted` and gives `status --detail <thread> --json` an attempt `check` with none
- CEV-AC5 (CEV-B4): The judge's prompt and the retry prompt built from the evidence of CEV-AC4 hold markers that name 4,023 and 6,023 characters and none that names 888, and a fixture check that returns 15,000 characters writes a `check` record with `evidence_omitted` 7040 and gives the judge's prompt one marker that names 11,040
- CEV-AC6 (CEV-B5): A fixture retry attempt whose step session a stand-in executor ends with a usage limit, after a check that returned 15,000 characters, is rerun by `resume` with a prompt whose one marker names 13,040 characters, and `evals score` on a calibration case whose recorded check result holds evidence that the stored limit cut from 15,000 characters and the count 7,040 gives the judge a prompt whose one marker names 11,040
- CEV-AC7 (CEV-B6): A stored check result with no count whose evidence is a head of 3,980 characters, `⟨… 12040 chars omitted …⟩` and a tail of 3,980 characters gives a retry prompt whose marker names 6,025 characters and not 12,040, and `evals score` on a calibration case whose recorded check result has no count and evidence of that shape gives the judge a prompt whose marker names 4,025 characters and not 12,040
- CEV-AC8 (CEV-B7): A fixture retry after a check that returned 2,000 characters of evidence holds all 2,000, one after 5,000 characters holds one marker that names 3,040, and one after 15,000 characters holds one marker that names 13,040 and no second marker
