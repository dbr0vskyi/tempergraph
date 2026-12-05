# A decision record stands beside an accepted one or replaces it whole

## Context

A new decision record that changes part of an accepted record's decision leaves two records, or a record and a spec, that each hold a reading of one decision. The owner decided on 2026-12-04 that a record never overrides another in part: it stands beside an accepted record, or it replaces that record whole (`batch-queue/tasks/d3-records-never-override-in-part.md`). Runs had stopped to ask the owner how a new record stands beside an old one, and the gates read "replaced" from any word that starts with `replac` anywhere in a joined `Context`. This record gives the reasons and the options set aside; the behaviours are in the specs.

## Current state

- `plugins/temperspec-tgraph/rules/decision.rule.md` (lines 85-88) says an accepted body is not edited, that a spec which takes over a record's rules gives it one pointer line, that a changed decision gets a new record that replaces the old one, and that a record is accepted when the base branch holds it and no other record there says in its `Context` that it replaces it; it states no relation in which a record stands beside another and none for a change in part.
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 1077 and 1082-1113) reads a record as replaced when another base record's `Context`, joined into one line, holds its file name and any word that starts with `replac` or `supersed`, so a record that says it does not replace a record, or that replaces one and names a second, counts as replacing both.
- The same file (lines 1116-1141) passes an accepted record that gained one pointer line directly under its title and changed in no other way, and no test in `plugins/temperspec-tgraph/tests/test_decision_accepted.py` adds a pointer line to a record whose base copy already holds one.
- ABH-B11 as the base branch holds it lets a decision closed on following a criterion change "the behaviour in its spec, or the accepted record by a record that replaces it", and no behaviour asks that the specs which name a replaced record change in the same run (`plugins/temperspec-tgraph/docs/specs/architectural-behaviours.spec.md`).
- The criteria `ts-dis-adrform`, `ts-dis-adrbody`, `ts-dis-adrpointer` and `ts-dis-adrlead` each read one record at a time and only the records a run changed (`plugins/temperspec-tgraph/docs/specs/discovery.spec.md`, lines 25-28).
- The package's own records write a replacement as `This record replaces` followed by a link (`plugins/temperspec-tgraph/docs/adr/`), and the fixtures write `replaces` and `supersedes` followed by a code span (`plugins/temperspec-tgraph/tests/test_decision_accepted.py`, lines 307-326).

## Forces

- C1 (constraint): The body of an accepted record is not edited beyond a pointer line. Source: `plugins/temperspec-tgraph/rules/decision.rule.md` (line 85) and `ts-dis-adrbody`
- C2 (constraint): A record is accepted from the records the base branch holds, with no status text read. Source: `plugins/temperspec-tgraph/rules/decision.rule.md` (line 88) and ABH-B9
- C3 (constraint): The change is the package's own and names no record, spec or folder of a repository the workflow runs on. Source: PNT-B1 in `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md`
- F1: No two accepted records, and no record and spec, hold conflicting readings of one decision
- F2: A gate reads a relation from the place and shape of a line or a link, never from the meaning of a sentence
- F3: A run needs no pause to ask the owner how a new record stands beside an accepted one
- F4: A record is read alone: what it decides is in it
- F5: Records and fixtures that exist keep their reading

## Options considered

### A: Two relations, read from structure

How it works: a new record stands beside an accepted one, each of the two carrying a pointer line that names the other, or replaces it whole, with `replaces` before a link in its `Context` and the parts that still hold restated; the gates read those two forms and no other words; the specs that name a replaced record change in the same run; records that name each other under neither relation are listed as an advisory lead.
For: F1, F2, F3, F4. Against: F5 in part, because a `Context` that puts words between `replaces` and its link is no longer read as replacing.

### B: A third relation, an amendment

How it works: a new record amends named parts of an accepted record, which stays accepted for the rest, and the two are read together.
For: shorter new records. Against: breaks C1, because the accepted record needs a note to say which parts stand; and F1, F2 and F4, because the decision is split across two records and which part is amended is a meaning to read.

### C: Whole replacement only

How it works: keep the rule as it is, so that a record changes only by a new record that replaces it, and a boundary that changes no decision also replaces the record it touches, or the run asks the owner.
For: F5, since nothing new is read. Against: F3, because the owner is still asked how a boundary record stands; and F1, because a record restated for a boundary that changes nothing makes every spec that names it change.

## Decision

We will give a decision record exactly one of two relations to an accepted record: it stands beside it, each of the two carrying a pointer line that names the other, or it replaces it whole, with `replaces` before a link in its `Context` and the parts that still hold restated. No record overrides another in part. The gates read the two relations from those lines and that form, not from the meaning of a sentence. A replacement changes the specs that name the replaced record in the same run. A deterministic check gives a run, as an advisory lead, each pair of records in which one names the other under neither relation, when the run wrote one of the two or a spec it wrote names one; it reports no pair among records the run left alone. The behaviours are ABH-B17 to ABH-B22 in `plugins/temperspec-tgraph/docs/specs/architectural-behaviours.spec.md`, and the checks are in `plugins/temperspec-tgraph/docs/specs/discovery.spec.md`.

## Decision rationale

- C1 is met: an accepted record gains one pointer line when a record stands beside it or replaces it, and nothing else in its body changes.
- C2 is met: both relations are read from the records the base branch holds, and no status text is read.
- C3 is met: the forms are stated for any repository's records and name none of its documents.
- F1 is met: a record is whole or beside, so no accepted record holds half of a decision, and the specs that name a replaced record change in the same run.
- F2 is met: a pointer line in each record, and `replaces` before a link, are places and shapes a program reads; a sentence that says a record does not replace another is not read.
- F3 is met: a writer asks one question, whether the new decision changes any part of the accepted record's decision, and the answer picks the relation.
- F4 is met: a replacing record restates what still holds, so it is read without the replaced one.
- F5 is given up in part: a replacement written with words between `replaces` and its link stops counting, which makes a replaced record read as accepted until the pair check lists it. The three forms the package holds are read as before.

## Consequences

A run no longer pauses to ask how a boundary record stands beside an accepted one, and a spec never keeps the reading of a replaced record. A record that changes one rule of a long decision restates the whole decision, and a run that replaces a record changes every spec that names it.

## Risks

- A writer reads "only draws a boundary" wrongly and writes a record beside an accepted one whose decision it changes. Limited by: the discovery judge reads both records, and the pair check lists a record that names another with neither relation. Noticed by: a judge finding or a pair lead naming both paths
- A replacement written with words between `replaces` and its link is read as no replacement, so the replaced record counts as accepted. Limited by: the decision rule gives the form, and the pair check lists the two records in the run that writes the replacing record. Noticed by: a pair lead that names the replacing record and the replaced one
- A repository whose records cite each other in `Current state` holds many pairs, and a judge that is given all of them at every run reads little else. Limited by: a run is given only the pairs that hold a record it wrote or a record that a spec it wrote names, and the lead fails no gate, spends no retry and pauses no run. Noticed by: the count of pair leads in a run's discovery check

## Assumptions

- A1: a writer can tell a boundary that changes no decision from a change to part of one. Check: read the records of the next 10 runs that write one against the relation each took. If wrong: a record stands beside an accepted record whose decision it changes, and only the discovery judge and the pair lead can show it
- A2: the records already written say a replacement as `replaces` or `supersedes` followed directly by a link or a code span. Check: read the `Context` of the records in `plugins/temperspec-tgraph/docs/adr/`. If wrong: a replaced record counts as accepted until a new record states the replacement in the form the rule gives

## Revisit when

- More than 1 of 10 consecutive runs that write a decision record pauses to ask the owner how the new record stands to an accepted one
- The pair check gives one run more than 20 pair leads
