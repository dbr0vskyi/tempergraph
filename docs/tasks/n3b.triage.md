# Triage: n3b

## Task

`batch-queue/tasks/n3b-analysis-and-agent-patch-reach-no-case.md` (issue #590, follow-up of n3): the cause-analysis session of the improvement loop reads the package's `evals/`, and `improve propose --patch` gives every caller the person's path.

## Acceptance criteria

1. The cause-analysis session is given no file under the package's `evals/`, and no case of the package is shown to it; the cases stay readable to every other reader while it runs and are byte-identical after it, in failure too. A fixture drives `improve analyse` with a stand-in session that lists and opens every file of the folder it is given, against a package whose reviewed `holdout` cases hold a marker string, and shows: it finds no file of `evals/`; neither the analysis record nor the cause file the proposer is then given holds the marker; every case is still `holdout`; during the session a second reader sees the live `evals/` (a trial or run reads it while the analysis runs). A session that fails, and one that changes the package (CAN-B6), leave `evals/` unchanged. MUST-FAIL: the session lists `evals/` on the base, so the new test fails there; the report says how that was shown (the run may run that one test file on the base commit).
2. A call of `improve propose <workflow> <cluster> --patch` gets the person's path only when the engine classifies it `person` (PRV-B13: S5 a terminal on standard input and output, no S2 host marker, no S6 declaration other than `person`). "An agent, as the engine identifies one today" is: S2 `CLAUDE_CODE_CHILD_SESSION=1` (PRV-B2), or S6 `--caller agent` or `--as-agent` (PRV-B10, PRV-B18). `pipeline` and `unknown` (PRV-B7, PRV-B8) never get it either. `improve propose` takes the caller options of PRV-B18. For a caller that is no person the patch meets the rules of the proposer: `evals_touched` (PCI-B1) and the other refusals of PRP-B16, weakening included; the run states in the PCI spec whether it is recorded under the author `proposer` or refused with exit 2 and says why; no new `author` value unless the spec of PRP-B13 can hold it. `--relayed` is not a way to the person's path here, because no phrase of PRV-B24 names this verb; the spec says so. A fixture drives the real command in a subprocess: a patch that edits a brief and a case label, from (a) a call with the S2 marker, (b) `--as-agent`, (c) no terminal and no marker, (d) a call with S2 that passes `--caller person` (exit 2 `caller_conflict`, nothing written, PRV-B5), (e) a terminal person (drafted, as on the base). MUST-FAIL: (a), (b), (c) are `drafted` on the base, so the test fails there; same report demand. A weakening patch from (a) is refused as for a proposer.
3. Everything else is as on the base: a person's patch from a terminal, the proposer's and the loop's drafting, the refusals of PRP-B16 and PCI-B1 to PCI-B4, the cause analysis of a package with no `evals/`, its records and its cap, proven by the existing tests unchanged. Existing tests that change are, by rule, only those that drive `improve propose --patch` or `improve analyse` with a caller that is not a person or with a session that reads `evals/`; each is listed in the report with its reason, and a change to any other existing assertion is a finding.

## Intent

- Goal: neither the cause analysis nor an agent can read or change the calibration cases a proposal is graded on, so the holdout cases cannot leak to the proposer or be edited by an agent through the person's path.
- In scope: the analysis session's working folder holds no `evals/` (the live `evals/` untouched); `improve propose --patch` reads the caller once before any write, takes the caller options, and gives the person's path only to a `person`; the new behaviours in `proposal-case-isolation.spec.md`; the wording of the specs that a new behaviour makes partly false (`caller-provenance.spec.md` PRV-B14 on `--relayed`, `improvement-proposals.spec.md` PRP-B4 on "a person's patch"), as pointer or one-line edits within the byte limits; tests with fixtures that name no workflow; a MUST-FAIL proof on the base commit for criteria 1 and 2; one change note in `0.12.0.json`.
- Out of scope: whether a person's patch may touch `evals/`; reads outside the tools; the grader trial's case set, its digest and the restore of `evals/` in `propose` (request `n3c`); issues #589, #596 to #600, #607, #612 to #618; version numbers and generated files.
- Assumptions:
  - A1: the criteria are stated for any workflow, so the engine and its fixtures name no workflow (EWB-B2). If wrong: the suite's boundary test fails and the fixtures are redone.
  - A2: the analysis session may run in a copy of the package without `evals/` (the task's non-binding design); any way that leaves the live `evals/` readable meanwhile and byte-identical is acceptable. If wrong: the mechanism of the new behaviour is rewritten.
  - A3: a refusal of the proposer's rules for a non-person caller is judged only by the outcome the criteria name (recorded `refused` under the author `proposer`, or exit 2), not by a new author value. If wrong: PRP-B13 needs a new value, which the task forbids unless it fits.
  - A4: the base commit can be checked out as a detached worktree to run the new test files against the base source, as the criteria permit ("the run may run that one test file on the base commit"). If wrong: the MUST-FAIL proof is stated with its limit, never as seen.

## Existing documents

- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`: PCI-B1 to PCI-B4 cover the proposer's and loop's refusal, session and trial. On this branch it already holds PCI-B5 and PCI-B6 (cause analysis session and `evals/`), PCI-B7 (patch from a caller that is no person is recorded under the author `proposer`, `--relayed` included) and PCI-B8 (caller read before any write), with PCI-AC5 to PCI-AC9. Its size is held to 30,720 bytes.
- `plugins/tempergraph/docs/specs/cause-analysis.spec.md`: CAN-B5 (read, search, list in the package folder), CAN-B6 (changed package refused, digest leaves `evals/` out), CAN-B30 (put back); has a pointer to PCI-B5.
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md`: PRV-B13 classification, PRV-B2, PRV-B5, PRV-B18 options, PRV-B24 (relay phrases name only `evals confirm` and `evals label`). PRV-B14 (line 112) says `--relayed` on a call that decides nothing is refused with exit 2 `relay_not_applicable`; PCI-B7 records `improve propose --patch --relayed` as `refused` under `proposer`. A reader could take the two ways.
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B13 authors, PRP-B2 weakening person-only, PRP-B16 refusals, PRP-B4 (line 83) "record a person's patch" with no word for a patch from a caller that is no person.
- `plugins/tempergraph/docs/adr/classify-callers-by-the-strongest-signal.adr.md` and `plugins/tempergraph/docs/adr/calibration-cases-split-tune-and-holdout.adr.md`: accepted; the criteria follow them (provenance picks the stricter side; holdout cases stay out of tuning), no conflict found.

## Architectural behaviours

- EWB-B2: meets. The criteria are stated and tested for any workflow with an engine fixture that names none.
- EWB-B6: meets. The need is written as a general engine mechanism (a caller that is no person, a session folder without cases), not as a workflow's.

## Uncertainties

- U1 failures: for a caller that is no person, is the patch recorded under the author `proposer` (and refused by PCI-B1 and PRP-B2), or refused with exit 2? Shapes which behaviours PCI-B7 states and their tests; the criterion makes the run choose and state it. Route: code
- U2 existing behaviour: how does the analysis session get its folder today, and what does the cause file offer from the record? Shapes how the new behaviour is worded (copy without `evals/`, record and cause file free of case text). Route: code
- U3 terms: "no case of the package is shown to it" and "the analysis record holds no marker" are read by a marker string in a stand-in session; a case text reaching the record by other ways is not measured. Detail of the fixture. Route: plan
- U4 existing behaviour: PRV-B14 refuses `--relayed` on a call that decides nothing with exit 2 `relay_not_applicable`, while PCI-B7 records `improve propose --patch --relayed` as `refused` with `evals_touched`; does `improve propose --patch` "decide something a person may be needed for", and which of the two outcomes holds for `--relayed`? Shapes the wording of PCI-B7 and PRV-B14 and the test that pins it (`tests/test_propose_caller_kind.py` relies on the recorded refusal). Route: code
- U5 terms: criteria 1 and 2 demand a MUST-FAIL proof on the base commit and "the report says how that was shown"; two readers could take "shown" as a test seen failing on base source or as a statement. Detail of the verification of both criteria and the report: each new test file must be run against the base source (a detached worktree of the base commit with the new test file copied in) and its failing result reported, or the report must say it was not run. Route: plan

## Gaps

- G1 spec gap: the cause-analysis session is given no file of the package's `evals/` while the live `evals/` stays readable and unchanged, in failure too. Owner `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (what a session of the improvement loop is given of `evals/`); searched the specs for "evals" with "analys" and "session": PCI-B2 states only the proposer's session, CAN-B5 only the tools; PCI-B5 and PCI-B6 are written on this branch and are to be checked against the code. Findable
- G2 spec gap: a patch of `improve propose --patch` from a caller the engine does not classify `person` meets the proposer's rules, with the caller options of PRV-B18 and `--relayed` no way to the person's path. Owner `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`; searched `caller-provenance.spec.md` and `improvement-proposals.spec.md` for "propose", "--patch", "person": PRV-B13 classifies, no spec said which kind gets the person's path of `improve propose`; PCI-B7 and PCI-B8 are written on this branch. Findable
- G3 spec update: `--relayed` on `improve propose --patch`. `plugins/tempergraph/docs/specs/caller-provenance.spec.md` PRV-B14 refuses `--relayed` only on a call that decides nothing, and PCI-B7 accepts it and records a refusal under `proposer`; the specs must say in one place which way holds, so that no reader takes the two as in conflict. Owner `plugins/tempergraph/docs/specs/caller-provenance.spec.md` (PRV-B14, a pointer line at most, within its byte limit). Findable
- G4 spec update: the wording of what `improve propose --patch` records. `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` PRP-B4 says "record a person's patch" and names no other route; owner the same spec (PRP-B4, at most a pointer to PCI-B7 within its 199 free bytes). Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
