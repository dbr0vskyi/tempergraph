# Triage: ob1

## Task

`batch-queue/tasks/ob1-an-outside-call-is-not-started-with-less-time-than-its-source-needs-and-a-cut-says-why.md`: an outside source is given `min(bound_s, seconds left - max(minimum start, 1.25 x recorded duration))`, so a long recorded duration on the machine starves the source, cuts it just before it answers, and the command then runs on the machine (issue #763). Give the source its usual time or do not call it, and say in the check's record why a cut happened.

## Acceptance criteria

1. The engine does not start an outside call with less time than its source usually needs to answer. When the check's limit leaves room for the source's usual time and the local run that may follow, the source is given its usual time (never more than its declared bound); when it does not, the command runs on the machine at once and no outside time is spent. How the source's usual time is known (from the source's own answered calls or otherwise) and what holds when none is known yet is stated in the spec of OCR-B7.
2. A longer recorded duration of the command on the machine does not by itself shorten the time given to the source below its usual time, while the check's limit leaves room for both.
3. A call that ends at its bound says so in the check's record with the bound it was given, the source's usual time (or that none is known) and the seconds the source used; `logs --kind check` shows these three numbers.
4. Tests, model-free, with a stand-in source, each failing at the base: a source whose usual time is above the time the old rule would give and the check's limit holds both (given its usual time, answers); the same with a check limit too short for both (no call, local run at once, the record says why); a source with no known usual time (the rule the spec states); a call cut at its bound (the record of criterion 3).
5. No number appears in code without a spec behaviour that names it; every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within the spec rule's size limit.

## Intent

- Goal: a check no longer throws away an outside answer that was minutes from its end and then runs the whole suite on the machine, and a cut call tells the reader why it was cut.
- In scope: the time given to a source (OCR-B7 and its use in the call), how a source's usual time is known and its first-use state, the record of a call cut at its bound and its print in `logs --kind check`, tests with an engine fixture naming no workflow, the changelog note, and room in the spec for the new behaviours.
- Out of scope: the CI source program in `.github/` (#698, request `s6`), the declared `bound_s` value, the command turn's order, how a failing answer is compared with the base, and any change to resume, stop or run settings (op2).
- Assumptions:
  - A1: the source's usual time is taken from the `reported_s` of its own answered calls stored in the thread's `command_runs.jsonl` rows. If wrong: the measure comes from elsewhere (the source's run durations) and the record field and reading code change.
  - A2: the room the local run that may follow needs is the existing need of the command (the larger of its minimum start and 1.25 times its recorded duration, CLRD-B1), unchanged. If wrong: the second half of criterion 1 is measured with another reserve and OCR-B6's example changes.
  - A3: a call that finds too little room is `not asked` (OCR-B16) with the reason kept beside the word, and no new word joins the closed list. If wrong: OCR-B16 and every reader of the list (stop document, events) change.

## Existing documents

- `plugins/tempergraph/docs/specs/outside-command-results.spec.md`: OCR-B7 states the bound as min(`bound_s`, left - larger of minimum start and need of recorded duration) with three scenarios; OCR-B6 leaves a call `not asked` when no bound above 0 remains; OCR-B16 the closed list of words (`unavailable` covers ending at the bound); OCR-B17 the run, row and entry fields (`source`, `outside_result`, `commit_asked`, `reported_s`); OCR-B15 reads only the machine's runs for the recorded duration; OCR-AC5 proves OCR-B7. Says nothing of a source's usual time. The file is 30,692 bytes of the 30,720 allowed, so added behaviours need a split or compression.
- `plugins/tempergraph/docs/specs/command-limit-from-recorded-durations.spec.md`: CLRD-B1 and CLRD-B2 define the need from a recorded duration (machine runs only); unchanged by this task.
- `plugins/tempergraph/docs/specs/check-time-limit.spec.md`: the check's limit and seconds left (named by CHK-B10/B12 links).
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (`_bound`, lines 54-58): the code of OCR-B7; `run/checks.py` (lines 347-450, 1068-1071, 1199-1202, 1398-1404): writes and reads `outside_result`, `commit_asked`, `reported_s` in rows and entries.

## Architectural behaviours

- EWB-B2: meets. The task adds no identifier a package declares; the fixture source names no workflow.
- EWB-B6: meets. The need (a source given its usual time) becomes a mechanism any workflow can use.

## Uncertainties

- U1 limits: what the source's usual time is (the longest, a median, or the latest of its answered `reported_s`, how many calls count, whether a run answered for another tree counts) and what holds with no answered call yet (bound the old way, the declared bound, or skip). Shapes the new behaviour and its numbers, which criterion 5 says the spec must name. Route: code
- U2 failures: what word and reason a call gets when the limit leaves no room for the usual time (`not asked` with a reason, or another word), and whether the reason is a field of the run row, the entry and the log. Shapes OCR-B6/B16/B17. Route: code
- U3 data: where the three numbers of a cut call (bound given, usual time or none, seconds used) are stored and which word a cut call carries (it is `unavailable` today, shared with a non-start). Shapes which record fields and which printer lines are written. Route: code
- U4 limits: when the usual time is above the declared `bound_s`, the source gets `bound_s` (criterion 1 says never more); whether a call is then still made when the room exceeds `bound_s` but not the usual time. Shapes the boundary scenarios. Route: docs
- U5 existing behaviour: how `logs --kind check` prints a check record today and whether a spec owns the printed line. Detail of the print format. Route: plan

## Gaps

- G1 spec update: the seconds a source is given follow its usual time, with the first-use state; owner spec `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B7 states only the recorded-duration rule). Searched `docs/specs/` for "usual", "typical", "reported_s": only OCR-B17 names `reported_s`, no rule uses it. Findable
- G2 spec update: a call left out for lack of room says why in the record; owner `outside-command-results.spec.md` (OCR-B6, OCR-B16, OCR-B17). Searched the same spec for a reason field: none. Findable
- G3 spec gap: a call cut at its bound records the bound, the usual time (or none) and the seconds used, and `logs --kind check` shows them; owner `outside-command-results.spec.md` for the record; the printer's owner is found in discovery. Searched `docs/specs/` for "logs --kind check" and "ended at its bound": OCR-B7 says only that the source is ended. Findable
- G4 existing behaviour: how `_bound` and the call treat the need of the recorded duration and what the `logs --kind check` print shows today. Searched `outside.py` and `checks.py` for `_bound`, `reported_s`, `outside_result`; read `_bound` (lines 54-58). Findable
- G5 spec update: the size of the owner spec (30,692 of 30,720 bytes) leaves no room; discovery splits the spec by capability or compresses it. Searched by measuring the file. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
