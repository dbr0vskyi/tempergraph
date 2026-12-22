# Triage: le1

## Task

`batch-queue/tasks/le1-a-defect-found-after-a-run-passed-is-recorded-against-the-run-and-reaches-the-loop.md`: a defect that a later review finds in a run that passed all its gates is recorded against that run, and the improvement loop reads such records as findings, counts and clusters them.

## Acceptance criteria

1. A record of a defect found after a run passed can be written against a finished thread by one verb, with no model call: the thread; the unit and, when known, the criterion that should have caught it (the id must be one the thread's workflow version declares, else the verb refuses with exit 2; "none" is a legal value and means no criterion covers it); a kind from a closed set of words the spec lists (it covers at least: a defect of the built thing, a hole in a trust boundary, a test that does not prove its criterion, a weakened existing assertion, a gap or contradiction between documents, a check of the repository the run did not run, a stray file, a fault of the task's own text); a severity from a closed set (blocked the merge, fixed before the merge, noted); whether a program could have decided it (yes, partly, no); and optionally the commit that fixed it. Records are append-only; one can be withdrawn by a second record, never edited.
2. Who wrote it is recorded by the engine from the caller's provenance, not from an argument. A person's and an agent's record are both kept and both counted, and every figure and listing shows the two counts apart.
3. Privacy: the record holds ids, closed words, numbers and commit hashes only. A free-text note may be given; it is kept under the state root, shown only by the local reading verb, and reaches no finding, issue text, pull request text, report sent upstream or cluster name. A canary test proves it.
4. Many records can be given at once from a file (one record per line in the form the spec states), all checked before any is written: one bad line refuses the whole file with exit 2 naming the line, and nothing is written. A second import of the same file adds nothing.
5. The loop reads the records as findings with no model call: one fault finding per record, with a cause word that names the kind and the criterion (or "none"), a fingerprint that is the same for the same workflow, kind and criterion across threads and different otherwise, and the thread as its sighting. The existing escape path from a pull request keeps working and the two are told apart in every listing.
6. The findings reach the cluster backlog as any fault finding does and can be given to the existing cause analysis. Whether they are FILED as issues: findings from a person's records follow the existing filing rules; findings from an agent's records are reported and clustered and, by default, not filed (one named parameter, default off, with its reason: the owner decides whether an agent's review may file).
7. Counted for a person to read, with no model call and in under a few seconds on a store of this size: per workflow, records per finished run over a stated window; and per criterion, how many records name it, split by severity and by "a program could have decided it". The loop report shows the per-run figure beside its existing figures; a reading verb lists the per-criterion table, largest first, and the records of one thread.
8. A fix recorded with the existing fix verb for such a fingerprint is followed as for any fingerprint (runs since, sightings since).
9. Every behaviour has a spec behaviour with an acceptance criterion a test can decide and a test that fails at the base; no test starts a live model session, calls a code host or pins a fixed change note id. The skills that tell an operator or a reviewer what to do after a run (operate, and the package-neutral review guidance if one exists) say in two sentences when and how to record such a defect.

## Intent

- Goal: what operators' reviews keep finding after a run passed becomes counted, clustered input for improving criteria, judges, prompts and checks, on machines where no pull request carries the review.
- In scope: a record store and its write, import and read verbs; the caller kind taken from provenance; a lens mapping records to fault findings; reaching the backlog, cause analysis and fix follow-up; a filing switch for agent records; the per-run and per-criterion figures and the loop report line; specs, tests, skill text for operating, the command reference and one change note of kind `added` in the 0.13.0 changelog.
- Out of scope: reading a code host for reviews (exists); any workflow's criteria, checks, briefs or prompts; proposing or trying a change from these findings; judge measures from ordinary runs; changing the existing escape path, labels or harvest.
- Assumptions:
  - A1: the new record is a new store beside the fix record and changes no existing label, escape or harvest behaviour. If wrong: existing specs (FBK, LIF, IMD) must be reworded, and the start note says the run stops.
  - A2: "a person" and "an agent" are the caller kinds of the provenance spec (PRV-B11). If wrong: the split of counts and the filing default name other kinds.
  - A3: the change stays generic, with no workflow named (EWB-B2, EWB-B6). If wrong: part of it belongs in a package.
  - A4: "a store of this size" means the measured one (hundreds of run rows, hundreds of records). If wrong: the speed bound in a spec criterion is set too loose or too tight.

## Existing documents

- `plugins/tempergraph/docs/specs/improvement-data.spec.md`: what the loop reads from the run store, the loop report figures (IMD-B28, IMD-B29), append-only (IMD-B13), what may leave the machine (IMD-B20); says nothing of post-pass defect records.
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: clusters and the ranked backlog (PRP-B12); takes every fault finding.
- `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md`: an escape is a harvest candidate (LIF-B17), a trip back (LIF-B23), a harvest candidate is no label (LIF-B24).
- `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md`: labels and their kinds (FBK-B8 to FBK-B17); the nearest verb, with its limits.
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md`: caller kinds and classification (PRV-B11, PRV-B13).
- `plugins/tempergraph/docs/specs/security.spec.md`: SEC-B9, as the task names it, on what leaves the machine.
- `plugins/tempergraph/docs/specs/pull-request-read.spec.md` and `plugins/tempergraph/docs/specs/run-outcome.spec.md`: escapes read from a pull request.
- `plugins/tempergraph/docs/specs/cause-analysis.spec.md`: cause analysis of a cluster.
- `plugins/tempergraph/docs/specs/loop-held-findings.spec.md` and `plugins/tempergraph/docs/specs/loop-issues.spec.md`: filing rules and held findings.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: the engine names no workflow.

## Architectural behaviours

- EWB-B2: meets. The new verbs, lens and tests take the workflow, unit and criterion ids from the thread's declared version and name no package identifier.
- EWB-B6: meets. The need (a defect found after a pass) is built as a mechanism any workflow can use.

## Uncertainties

- U1 terms: the closed sets of kind, severity and "a program could have decided it" words, and the line form of an import file, are left to the spec. Shapes the vocabulary of every behaviour. Route: docs
- U2 limits: "a stated window" for records per finished run and "under a few seconds" have no number. Shapes the figure and its test. Route: code
- U3 existing behaviour: whether the existing filing rules (thresholds, caps, held findings) file a single-sighting fault finding with this cause word as they stand. Shapes the filing behaviour of criterion 6. Route: code
- U4 life cycle: what a withdrawn record, or a record naming a thread later removed, does to figures, findings and fingerprints. Shapes behaviours of criteria 1 and 5. Route: code
- U5 data: where the record lives (the state root and the improvement data folder) and how a second import is detected (a key of the line). Shapes the store and import behaviours. Route: code
- U6 failures: what the verb does for an unfinished thread, an unknown unit, or an unknown thread. Detail of the refusals beyond exit 2. Route: plan
- U7 names: the verb names and flags. Detail the command reference and the plan settle. Route: plan
- U8 actors: how a record from a caller with no signal (PRV-B8) is counted, as a person or an agent. Shapes the split of counts. Route: docs

## Gaps

- G1 spec gap: post-pass defect record (write, withdraw, closed vocabularies, import, provenance of the writer). Owner spec: `plugins/tempergraph/docs/specs/improvement-data.spec.md`. Searched `plugins/tempergraph/docs/specs/` for "after a run passed", "defect record", "post-pass": nothing. Findable
- G2 spec gap: free-text note kept local and reaching no finding, issue, report or cluster name. Owner spec: `plugins/tempergraph/docs/specs/improvement-data.spec.md`. Searched `plugins/tempergraph/docs/specs/` for "free-text note" and "canary": no behaviour for this record. Findable
- G3 spec gap: a lens that maps each record to a fault finding, with its cause word and fingerprint, told apart from the escape path. Owner spec: `plugins/tempergraph/docs/specs/self-improvement.spec.md`. Searched the specs for "lens", "fingerprint" and "escape": the escape path exists and no spec states this lens. Findable
- G4 existing behaviour: clusters take every fault finding with no threshold, so a finding of this kind reaches the backlog. Owner spec: `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B12). The code in `improve/proposals.py` does it and no spec states the no-threshold rule. Findable
- G5 spec gap: filing of findings by caller kind, with a parameter that defaults to off for an agent's records. Owner spec: `plugins/tempergraph/docs/specs/loop-issues.spec.md`. Searched for "agent's records" and "may file": nothing. Findable
- G6 spec gap: per-run and per-criterion counts, split by caller kind, with a listing verb and the loop report line. Owner spec: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B28). Searched for "records per finished run": nothing. Findable
- G7 existing behaviour: a fix recorded with the existing fix verb is followed for any fingerprint (runs since, sightings since). Owner spec: `plugins/tempergraph/docs/specs/filed-finding-recurrence.spec.md`. The code in `improve/fixes.py` does it. Findable
- G8 spec update: the operate skill says when and how to record such a defect. Owner spec: `plugins/tempergraph/docs/specs/lifecycle-skills.spec.md`. Searched the skill specs for "record a defect": nothing. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
