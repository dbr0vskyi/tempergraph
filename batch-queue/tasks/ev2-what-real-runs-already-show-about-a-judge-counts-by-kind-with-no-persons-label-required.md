What real runs already show about a judge counts, by kind of evidence and with no person's label required: the engine reads it from the records a machine already holds and from every later run (first build slice of the evidence rules; owner's decision of 2026-12-23; issues: none filed)

Ready (2026-12-24), large, one run, target 45 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-24). The design is on trunk and is this build's specification: `judge-evidence.spec.md` (JEV), the changed behaviours of `feedback-and-judge-reliability.spec.md` (FBK), JCL-B15, B16, B17, `caller-provenance.spec.md` (PRV-B22), `lifecycle-and-evals.spec.md`, the proposed record `evidence-about-a-judge-counts-by-kind-and-a-person-is-optional`, and the hand-off `docs/tasks/ev1.handoff.md` ("Left to the plan", with its build list and its suspected defects). The owner's words: "Allow, person is optional in case we have real runs". This slice builds everything that reads REAL RUNS. Cases with a known answer (JCL-B28 to B31, `evals answer`) are the next slice: until then the share of built cases reads as the specs say for cases without an answer, and nothing of that slice is half-built here. Where the design cannot be built as written, change the spec in the same change and say so; stop and ask only if that would change what the owner decided.

Known to bear on it: the specs above, the code `improve/reliability.py`, `observe/labels.py`, `improve/calibration.py` (`state`, the bar, the `needed` text), `improve/params.py`, `package/readiness.py`, `improve/trials.py`, `cli/improve.py`, the defect records and the per-criterion judge counts that two runs landed before this one, the skill sentences and tests the hand-off lists.

## Measured (the operator's machine, 2026-12-23)

- After 184 runs the ledger holds 78 derived labels, all from an agent's answers and all discarded on reading; every judged gate reads "unmeasured (n 0 < 20)"; 5,988 judgements wait in a queue for a person.
- No stored record says what one attempt alone changed, which two behaviours need (JEV-B6, JEV-B7); the hand-off names the places.

## Acceptance criteria

1. Every behaviour of JEV except those that speak only of built answers, and the changed FBK, PRV, LIF and JCL-B15 to B17 behaviours, are built, each proved by the acceptance criterion the specs give it. The report lists each behaviour with its test, and each one left to the next slice.
2. Existing records count from the first day. Rows and run records written before this change are read by the rules of JEV-B16 with nothing rewritten; for a fact an old record cannot give, the evidence is absent and never guessed, and one reading verb says how many judgements were left out for which missing fact.
3. What one attempt changed is recorded from now on, as digests and paths and no text, for every attempt of a step, so that a confirmed and a contradicted block can be told apart (JEV-B6, B7).
4. The direction that matters is closed and tested: an agent's approval, override, repeated answer, audit agreement or bulk confirmation never raises a judge's figures. And the opposite lever is bounded: an agent's send-back after a pass counts as evidence against the judge only when the sent-back unit's work then changed; one that led to no change of that work counts nowhere and is shown as a count of its own. The specs gain that rule (it closes a path the design's landing review left open).
5. The figures and words a person sees follow JEV-B9, B12 to B15 and B17: counts by kind and decider beside each other, a miss rate from runs printed as a lower bound, the state, and one next act that helps; no text asks a person to label.
6. Reading is fast and writes nothing: the grades and the bar of a workflow with 200 stored threads and 11,000 sessions are printed within a stated number of seconds, measured on a store the test builds.
7. The suspected defects the hand-off names are each checked against the code: fixed with a test when real and in the files of this slice, else listed in the report with why not.
8. Tests, generic and model-free, each failing at the base, among them a machine whose rows were all written before the change; a gate that reaches `accepted` figures from real runs with no person's label as far as this slice allows; a judge that only an agent praised (no figure moves); needless send-backs (no figure moves). No test starts a live model session, calls a code host or pins a fixed change note id.
9. The skills and guides that say only a person's label counts are restated; the report prints what the operator's own command will show, as a description and not as figures of a real store.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: engine 0.13.0 is unreleased; one note of kind `added` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id at the run's base, for a user: how well each judge does is now measured from your own runs, with nobody having to label anything; `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: a run that edits `improve/reliability.py`, `improve/calibration.py`, `improve/params.py` or `run/nodes.py`. It starts after the runs on defect records and on judge behaviour counts have landed.
