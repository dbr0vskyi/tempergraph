# Triage: lt1

## Task

`batch-queue/tasks/lt1-a-reading-finding-is-checked-for-what-a-program-can-decide-before-the-judge-and-the-step-is-told-so-on-its-first-attempt.md` (issue #382, loop track 1): the findings of a `read_gap` reading are checked by a program (files exist, cited ranges and ids are in them, no openable place is listed as not read, one-line hand-over) before the judge runs, and the reading step is told so on its first attempt.

## Acceptance criteria

1. Before a judge session starts for a reading finding of the unit `read_gap`, the gate's check decides what a program can: that each file the finding names exists in the workspace, that each line range it cites lies inside that file, and that each id it cites occurs in that file (and, where it cites an id with a line, on or beside that line). A finding that fails any of these fails the check, the finding names the file and the cited range or id, and no judge session starts for that attempt; the retry's brief names the same place. Proven by fixture runs of the package through its public run entry with a scripted step answer that cites a missing file, a range past the end of a file and an id the file does not hold, each in its own run: the check fails naming the place, the run holds no judge session for that attempt, and the scripted retry that cites a place that exists passes to the judge.
2. A finding that lists a place as not read, where that place is a file that exists in the workspace, fails the same check naming the place, with the fix "read it and answer from it, or say what stops you from reading it"; a finding that lists a place that does not exist, or says what it searched and found nothing, passes the check. The form in which a finding lists the places it did not read is the plan's to choose and is told to the step (criterion 4); a finding of an uncertainty row still opens `Answered:` or `Not answered:` (OWQ-B11). Proven by fixture runs with scripted findings: one that lists an existing file as not read fails, one that lists a file that does not exist passes, one that says what it searched passes, and one for an uncertainty row that opens `Not answered:` and lists no unread place passes the check and reaches the judge.
3. The judge brief of the unit says what the check has already settled (existence, ranges, ids, unread places that could be opened) and leaves the judge to decide whether the lines the finding cites say what the finding claims and whether the finding answers the gap; it keeps the rule that a judge which did not open a place it could open sets `unread` rather than grading UNMET. `ts-rdg-cited` is decided by the check where a program can decide it and `ts-rdg-answers` stays with the judge; where the outcome's records carry the criterion's `verified_by`, they say so. Proven by reading the brief the scripted judge session is given in a fixture run, and by a fixture run in which a finding that the check passes reaches the judge with the check's result in its input.
4. The reading step's brief tells the step, on its first attempt and not only on a retry, what the check refuses: a cited file that does not exist, a range past the end of its file, an id its file does not hold, an existing file listed as not read; and that its reply ends with the marker line at the start of a line, with no markup around it, and with the finding on that one line with no line break (the class in which the engine's output contract rejected the reply and a retry was spent before any judge ran, 4 items of 7). Proven by reading the step prompt of the first attempt of a fixture run of an item (not of a retry) and by a fixture run whose scripted first reply obeys it and passes on the first attempt.
5. Unchanged: a finding over 2,400 characters is kept whole with its `value_overflow` record (PRL-B15); a reading whose findings say what was searched when nothing was found still passes `ts-rdg-answers` on a judge's reading; the findings of the uncertainty rows keep reaching the owner questions step; the judge still decides whether a cited line says what is claimed (a wrong claim among correct ones, class W, stays a judge's block and one retry). Proven by the existing stand-in runs of `tests/test_parallel_reading.py` and `tests/test_owner_pause.py` that pass on the base and still pass, and by a fixture run in which a scripted judge blocks `ts-rdg-answers` for a wrong claim: the retry runs once and passes.

## Intent

- Goal: a reading finding that a program can show wrong (missing file, bad range, absent id, an openable place left unread, a broken hand-over) never costs a judge session or a retry spent blind; the step is told the rules up front, and the judge spends its reading on whether the cited lines hold the claim.
- In scope: a check on the `read_gap` gate; the reading prompt and judge brief of the unit; the `read-gap` spec's behaviours and criteria; `verified_by` of `ts-rdg-cited`; fixtures and tests; the 0.9.1 change notes.
- Out of scope: the engine (marker reading, retry budget, retry limit); class W wrong claims; the size of the finding and PRL-B15; `read_component` and other reading units; cost or model of the reading step; judging owner questions; the recurrence measurement over ten runs.
- Assumptions:
  - A1: v1b has landed on the base this run starts from (the task says it starts after v1b). If wrong: edits of `checks.py`, `__init__.py` and `outcome.json` collide with v1b and the run must stop.
  - A2: `read-gap.spec.md` is in the earlier layout with criteria only (`ts-rdg-*`); new behaviours get an unused prefix and ids, and the old criteria stay. If wrong: ids clash or the layout is rewritten.
  - A3: the change is package-only, so no engine spec changes. If wrong: a need is stated workflow-neutrally and the run stops for an engine change.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md`: owns the unit; two criteria (`ts-rdg-answers`, `ts-rdg-cited`), no behaviour ids, says nothing of a check
- `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md`: PRL-B9 (one line of at most 2,400 characters naming files with ranges or ids), PRL-B13 (judge of its own unless the gate's check fails the finding first), PRL-B14, PRL-B15 (kept whole), PRL-AC9, PRL-AC13 to PRL-AC15
- `plugins/temperspec-tgraph/docs/specs/owner-questions.spec.md`: OWQ-B11 and OWQ-AC11 (`Answered`/`Not answered` decides whether the owner is asked)
- `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md`: JRD-B9 and JRD-AC10 (judge marks `unread` with path and lines as the fix); the briefs of the judges
- `plugins/temperspec-tgraph/docs/specs/discovery-short.spec.md`: `ts-dsh-cited`, the precedent of a citation criterion decided by a check
- `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md`: PNT-B1 (no other repository's names in prompts, briefs, checks, fixtures)
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: EWB-B6, EWB-B7 (a need becomes a general mechanism, or stays in the package)

## Architectural behaviours

- PNT-B1: meets. The new check, brief and prompt wording and fixtures name no other repository's documents.
- EWB-B7: meets. The need stays in the package; the task asks nothing of the engine.

## Uncertainties

- U1 terms: how an id and a line range are recognised in a finding's free text (which forms count as a citation, and what "on or beside that line" allows). Shapes which behaviours state what the check refuses. Route: code
- U2 data: the form in which a finding lists the places it did not read (the task leaves it to the plan, but the spec must state it and the prompt must tell it). Shapes the behaviour of criterion 2 and the pinned words of OWQ-B11. Route: docs
- U3 existing behaviour: how a check failure reaches the retry's brief today for a map item, so that "the retry's brief names the same place" is met. Shapes the retry behaviour. Route: code
- U4 dependencies: whether v1b has landed on the base. Detail of start order. Route: plan
- U5 life cycle: `ts-rdg-cited` changes `verified_by` from judge to check where a program can decide it; whether calibration cases under `evals/calibration/read_gap/` must change. Detail of the files touched. Route: plan

## Gaps

- G1 spec gap: a citation check of a reading finding before its judge (files exist, ranges inside, ids present, no failing finding reaches the judge). Owner spec `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md`. Searched the specs for "exists", "range", "cited", "check" near `read_gap`: only `ts-rdg-cited` as a judged criterion and PRL-B13's "unless the check fails them first". Findable
- G2 spec gap: a finding that lists an openable place as not read fails the check; a nonexistent place or a stated search passes. Owner spec `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md`. Searched for "not read", "unread": only the judge's JRD-B4 and JRD-B9, which state the judge's side. Findable
- G3 spec update: the reading step's brief states on the first attempt what the check refuses and the marker-line and one-line form. Owner spec `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md`; PRL-B9 states the one line and size but not the refusals or the marker form. Findable
- G4 spec update: the judge brief of the unit says what the check has settled and the check's result reaches the judge. Owner spec `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md`; JRD-B9 states only the `unread` rule. Findable
- G5 existing behaviour: the `read_gap` gate has a judge and no check, and a marker not at the start of a line or a finding broken over lines is rejected by the engine's output contract, with a retry spent. Owner spec `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md`; the task's measurements read it in the code, and no spec states it. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
