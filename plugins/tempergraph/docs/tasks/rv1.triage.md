# Triage: rv1

## Task

`batch-queue/tasks/rv1-the-session-review-describes-a-judge-by-its-own-tools-keeps-a-finding-that-a-judge-could-not-reach-what-it-graded-and-shows-what-it-dropped.md`: the session review describes a judge's session by the judge's own tools, keeps the finding that a judge could not reach what a grade rests on, and shows every dropped observation with its reason (issue #655).

## Acceptance criteria

1. A judge's session is described by its own tools. The header of the view and the digest of a session that is a judge, a re-read or a reader take the tools that session really had, from the session's own record where the store holds it and from the gate's declaration otherwise (the spec says which and what happens when neither is known); a step session is unchanged. A judge's digest no longer lists a step's tool as declared and unused. SRV-B51 and its acceptance criterion are restated.
2. The catalog can say that a judge could not reach what a grade rests on: one new category for a judge-side session, with a remedy class that points at what the gate gives its judge (its tools and what it is given to read), not at the brief, a criterion or the model. Its fact is decided with no model call and asks for no changed file: the judgement that session gave holds a grade of UNVERIFIABLE or the gap flag, and the session's record shows the limit (a call of it was refused, it reached outside its workspace, or it had no tool of the kind a place it cites needs; the spec says exactly which facts are read and why they suffice). The same observation on a judge that had the tool and did not use it is not kept under this category.
3. The existing judge categories keep their present facts for a judge that had changed files to read: nothing about `judge_unread` or `judge_trusts_report` is loosened, and the spec says in one sentence what a reviewer's claim of an unread change means for a judge of a step that changes no file (it is not that category's case).
4. Every dropped observation is shown. `improve review show` lists each observation the check dropped with its category, its turns and a closed reason word (the category is unknown; a turn is not in the view; the remedy is not allowed for the side or the category takes none; the category's fact did not hold), in the text form and in `--json`; the counts stay. No text of a session is shown beyond what a kept observation shows today.
5. The drop is countable across runs. `improve review summary` (or the reading verb the spec names) prints, for a workflow over a stated window and with no model call, per category and side: observations made, kept, and dropped by reason; and the share of reviewed judge sessions and of step sessions with no kept observation. It reads stored reviews only and takes a few seconds on a store of the size measured above.
6. Stored reviews can be checked again. A reading verb applies the current rules to the observations already stored, with no model call and without rewriting any stored record, and prints for each category how many observations change from dropped to kept and from kept to dropped; so the effect of this change, and of any later change to the catalog, is measured on real records before it is trusted. A test shows the three observations of the reporting run's shape moving to the new category's "kept" only when the reviewer names that category, and staying dropped under `judge_unread`.
7. One refused call counts once in a digest. The cause of the double count is found (two `denied` events for one refused call) and fixed where it is; an older stored session with the doubled events is read as one refusal where the two events can be told to be one call, and the spec says how.
8. Tests, generic and model-free, each failing at the base: a judge with file tools only that grades a blocker UNVERIFIABLE over a web source (kept under the new category and shown); the same over a path outside the workspace with one refused call; a judge that had the web tool and did not use it (not kept under the new category); a judge with changed files and a low read share (`judge_unread` kept as before); a judge of a step with no changed file reported as `judge_unread` (dropped and now listed with its reason); the header and digest of a judge session name the judge's tools and of a step session the step's; one refused call gives one refusal. No test starts a live model session, calls a code host or pins a fixed change note id.
9. What reaches the loop is said, not widened: the report states which existing path turns a kept observation of the new category into a finding, that no filing rule is added, and that the loop's cause codes are unchanged.

## Intent

- Goal: a reviewer's blame lands on what a judge really had and could do, so a judge that could not reach a source is a finding about the gate that gave it too little, and no observation the review drops is invisible to the person or the loop.
- In scope: the judge's own tools in the view header and digest; one new judge-side category with its fact and remedy class; the reason word of every dropped observation, shown by `improve review show`; per-category and per-side counts across runs; a model-free re-check verb over stored reviews; one refusal counted once; the specs that state these; one change note in the 0.13.0 changelog.
- Out of scope: giving a judge more tools or sources (#653); the loop's cause codes and the rule that drops an `environment_fault` or `request_ambiguous` that names a remedy (#172); a fact for `judge_shallow`; the reviewer's brief; any workflow package; `run/judging.py`, `improve/causes.py`, `improve/filing.py`, `improve/lenses.py`; comments on or changes to the GitHub issue; a new filing rule.
- Assumptions:
  - A1: the engine's own specs (`session-review`, `review-unit-declaration`, `judge-read-share`, `security`) are where the rules go, and no workflow is named. If wrong: a spec would name a workflow and fail EWB-B2.
  - A2: no accepted decision record is contradicted: the new category is on the grader side, which `steps-and-their-graders-change-apart` allows. If wrong: the run stops and asks, naming the record.
  - A3: the new category is a new catalog entry and not a change of `judge_unread`. If wrong: SRV-B19 is reworded in more places.

## Existing documents

- `plugins/tempergraph/docs/specs/session-review.spec.md`: SRV-B11 digest, SRV-B12 causes, SRV-B17 view header, SRV-B19 catalog and its facts, SRV-B20 citation check (keeps a failing observation as `unsupported`, with no reason word), SRV-B22 records, SRV-B23 review verbs (`show`, `summary`: no dropped list, no re-check verb)
- `plugins/tempergraph/docs/specs/review-unit-declaration.spec.md`: SRV-B51 and SRV-AC56 say the header holds the unit's declared tools, for judge and step alike
- `plugins/tempergraph/docs/specs/judge-read-share.spec.md`: SRV-B31 the read share and `changed_total` that `judge_unread` and `judge_trusts_report` need
- `plugins/tempergraph/docs/specs/tool-surface-audit.spec.md`: what a session was granted, needed and was refused (the audit); related to the judge's tools and the refusal count
- `plugins/tempergraph/docs/specs/security.spec.md`: SEC-B8 scrubbing, SEC-B9 what a review may show (limits criterion 4's display)
- `plugins/tempergraph/docs/adr/steps-and-their-graders-change-apart.adr.md`: producer and grader remedy classes
- `plugins/tempergraph/docs/adr/one-loop-issue-per-cause-read-from-the-label-list.adr.md`: how a cause becomes an issue (for criterion 9)

## Architectural behaviours

- EWB-B2: meets. The change is generic: no package name or setting is held by the engine, and fixtures are made by the tests.
- EWB-B6: meets. The need is a mechanism any workflow can use.

## Uncertainties

- U1 existing behaviour: where does the store hold the tools a session really had (first record of the raw stream, `session_opened`, `agent_run.tools`), and for which older sessions is it missing? Shapes the rule for criterion 1 (which source wins, what is said when neither is known). Route: code
- U2 existing behaviour: which events does the digest read as a refusal, and why do two `denied` events arise for one refused call? Shapes the criterion 7 behaviour (how two events are told to be one call). Route: code
- U3 names: the name of the new category, its remedy class word, the closed reason words, and the re-check verb. The task leaves them to the spec. Shapes the behaviours written. Route: docs
- U4 limits: the facts that show "no tool of the kind a place it cites needs" (a web address, a path outside the workspace) and how a cited place is read model-free. Shapes the category's fact in SRV-B19. Route: code
- U5 limits: criterion 5 says "a few seconds" on a store of 10,316 sessions, which two readers could measure differently. Detail of how the timing is proven in a test. Route: plan
- U6 data: whether a reason word is stored on the observation or derived when read (the design is not binding), and stored reviews that hold no reason word. Shapes SRV-B22 and the re-check behaviour. Route: code

## Gaps

- G1 spec update: a judge's session is described by its own tools. Owner: `plugins/tempergraph/docs/specs/review-unit-declaration.spec.md` (SRV-B51, SRV-AC56 say "the unit's declared tools"); SRV-B11 digest has no rule for a judge's tools. Searched the specs for "declared_unused", "outside_workspace": digest listing only. Findable
- G2 spec gap: a judge-side category for a judge that could not reach what a grade rests on. Owner: `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B19). Searched for "UNVERIFIABLE", "unreachable", "gap flag" in the catalog: no such category. Findable
- G3 spec update: what an observation of an unread change means for a judge of a step that changes no file. SRV-B19 and SRV-B31 need `changed_total` above 0 and say nothing of the case without one. Owner: `plugins/tempergraph/docs/specs/session-review.spec.md`. Findable
- G4 spec gap: the closed reason word of a dropped observation and its listing by `improve review show`. SRV-B20 keeps a failing one as `unsupported` with no reason; SRV-B23 lists only kept ones. Owner: `plugins/tempergraph/docs/specs/session-review.spec.md`. Findable
- G5 spec gap: counts of observations made, kept and dropped by reason per category and side, and the share of sessions with no kept observation, from stored reviews. SRV-B23 `summary` has check results by unit and category only. Owner: `plugins/tempergraph/docs/specs/session-review.spec.md`. Findable
- G6 spec gap: a model-free re-check of stored observations that changes no record and prints the moves between dropped and kept. Searched "re-check", "recheck", "again" in the review specs: nothing. Owner: `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B23). Findable
- G7 existing behaviour: one refused call is counted twice in a digest from two `denied` events, and an older session is read as one refusal. Owner: `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B11); no spec states how a refusal is counted. Findable
- G8 spec gap: what reaches the loop from a kept observation of the new category. SRV-B7 and SRV-AC15 state corroboration and review labels on findings; the new category's path is not stated. Owner: `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B7). Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
