# Triage: un1

## Task

`batch-queue/tasks/un1-a-cause-analysis-that-cannot-be-read-says-why.md`: a cause analysis refused `unparsed` says why in a closed reason, is not re-asked when a second session cannot differ, the proposer drafts only for the cluster's own cause when no cause is recorded, and the record's author is read from the caller. Engine, generic.

## Acceptance criteria

1. An analysis refused `unparsed` carries, in its record and in `improve show`, a reason from a closed list that tells why the last reply could not be read (no fenced block, block not JSON, wrong or missing keys, place and remedy class not paired, a field of the wrong type, no reply text); the text of the reply is not in the record. The reason is the same for any workflow.
2. The reason is scrubbed and fit for a public issue: a word from the list and the name of the field, never an excerpt of the reply.
3. A person can see, with the verbs that exist or one read verb, how many analyses of a workflow were refused `unparsed` for each reason and for each cause kind of the cluster, beside how many of that kind were recorded; the backlog shows a cluster's newest analysis state and reason.
4. A first reply whose reason is one a second session of the same prompt would give again (the list names which) ends the verb without a second session, and the record states that no second session was started and why; a first reply the re-ask can mend (no block, cut off) still gets one re-ask, whose prompt names the reason of the first failure. The spend of a refused record counts the sessions started.
5. The existing behaviours stay: one re-ask at most (CAN-B16), the fixed order of refusals (CAN-B14), `no_cause_found` is no refusal (CAN-B15), `spend` holds the re-ask (CAN-B25).
6. When the newest analysis is `refused`, the proposer's prompt says no cause is recorded (PBR-B4, unchanged) and a spec states what the proposer drafts then: a change for the cluster's own cause code or none, never for another symptom; a test with a fixture cluster and a review note of another unit proves it.
7. The record's `author` is `agent` when the verb is started by an agent, as `improve propose --patch` reads the caller, and `person` otherwise; the rest of the record is unchanged.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines; no test depends on a model.

## Intent

- Goal: a refused analysis can be diagnosed and counted by reason, money is not spent on a second session that cannot differ, and a proposer without a cause stays on the cluster's own cause.
- In scope: a closed reason on the `unparsed` refusal, in the record and `improve show`; counting by reason and cause kind; the backlog showing reason; skipping the re-ask for a repeatable reason; the re-ask prompt naming the reason; the proposer's drafting rule when the newest analysis is refused; the record's author; specs, tests and one changelog note.
- Out of scope: changing which reply shape counts as an analysis (CAN-B18, CAN-B29, CAN-B32), the analysis prompt text, relaxing citation checks, `analysis.cap_usd`, repeating the refused analyses, the judge's re-ask (#381), the same-root-cause reading (#689), and any workflow-specific rule.
- Assumptions:
  - A1: the reason belongs to `unparsed` refusals only; other refusals keep their name and need no reason. If wrong: more refusals gain a field and the spec grows.
  - A2: the hypothesis of the task (place `request` with class `prompt`) is not assumed; the reason list only reports what the reader sees. If wrong: none, the criteria do not depend on it.
  - A3: the reason list is one fixed set shared by all workflows and written in the cause-analysis spec. If wrong: a second owner spec is needed.

## Existing documents

- `plugins/tempergraph/docs/specs/cause-analysis.spec.md`: read CAN-B14 (fixed refusal order), CAN-B15, CAN-B16 (re-ask once, then `unparsed`, no reason), CAN-B17 (record fields, `author` `person`), CAN-B18 and CAN-B32 (place and class pairing), CAN-B24 (backlog `analysis` holds `analysis_id` and `state` only). Covers the verb and the record; states no reason, no skipped re-ask, and no counting.
- `plugins/tempergraph/docs/specs/proposer-brief.spec.md`: read PBR-B2 to PBR-B5. PBR-B4 says the prompt states that no cause is recorded; it says nothing of what the proposer drafts then.
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md` and `proposal-case-isolation.spec.md` (PCI-B7, PCI-B8): how a caller is read for `improve propose --patch`; the analysis verb is not covered.
- `plugins/tempergraph/docs/specs/loop-analysis-result.spec.md` (LAR-B2): no comment for a refused newest analysis; unchanged.
- `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B20, SRV-B29): the re-ask and error classes.

## Architectural behaviours

- EWB-B2: meets. The reason list and the counting hold no identifier a package declares.
- EWB-B6: meets. The need becomes a mechanism any workflow can use, proven with an engine fixture.

## Uncertainties

- U1 names: which verb gives the count by reason and by cause kind beside the recorded ones (an existing report or `improve` verb, or one new read verb)? Shapes where the behaviour is written and which spec owns it. Route: code
- U2 actors: how does the analysis verb read that an agent started it, and does that equal the `--patch` reading (PCI-B7, PCI-B8, caller-provenance)? Shapes the author behaviour and whether `--caller` and `--relayed` apply. Route: code
- U3 failures: which reasons would a second session give again, and what do "cut off" and "no reply text" mean against CAN-B27 (a session that gives no reply is `session_failed`, earlier in CAN-B14's order)? Shapes the list and the re-ask rule. Route: code
- U4 side effects: how is "never for another symptom" made true for the proposer (prompt wording, a reading folder rule, or a check on the draft), given PBR-B4 offers no cause file? Shapes the behaviour of PBR. Route: code
- U5 data: how do existing records with no reason read in `improve show`, the count and the backlog (empty state, upgrade)? Detail. Route: plan
- U6 limits: the two specs are near their size limits? Detail of where text fits (criterion 8). Route: plan

## Gaps

- G1 spec update: the closed reason of an `unparsed` refusal, its scrubbing, and its place in the record and `improve show`. Owner `plugins/tempergraph/docs/specs/cause-analysis.spec.md` (CAN-B16, CAN-B17). Searched `docs/specs/` for "unparsed", "reason": only CAN-B14, CAN-B16 and CAN-AC8 name `unparsed`, with no reason. Findable
- G2 spec update: no second session when the reason would repeat, the record saying so, and the re-ask prompt naming the reason. Owner `cause-analysis.spec.md` (CAN-B16, CAN-B25). Searched for "re-ask", "second session": CAN-B16 re-asks always. Findable
- G3 spec gap: the count of refused analyses by reason and cause kind beside the recorded ones. Owner `cause-analysis.spec.md`. Searched `docs/specs/` for "refused", "by reason", "count": nothing. Findable
- G4 spec update: the backlog shows the newest analysis's reason. Owner `cause-analysis.spec.md` (CAN-B24 gives only id and state). Findable
- G5 spec update: what the proposer drafts when the newest analysis is refused. Owner `plugins/tempergraph/docs/specs/proposer-brief.spec.md` (PBR-B4). Searched for "never for another", "own cause": nothing. Findable
- G6 existing behaviour: the analysis record's `author` is always `person`; the code reads the caller for `improve propose --patch`. Owner `cause-analysis.spec.md` (CAN-B17) with `caller-provenance.spec.md` for the reading. Searched `cli/improve.py` and `improve/analysis.py` for the caller reading and `author`. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
