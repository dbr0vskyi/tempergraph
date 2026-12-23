# Triage: ev1

## Task

`batch-queue/tasks/ev1-evidence-about-a-judge-counts-by-kind-and-a-person-is-optional-when-real-runs-exist.md`: the specs say how evidence about a judge counts by its kind, so a judge can be measured and accepted from real runs and from built cases, and a person's label is welcome but never required when real runs exist. Docs only (specs and decision records), engine-generic.

## Acceptance criteria

1. Kinds of evidence. The specs name a closed set of kinds of evidence about one judgement, each with who or what decided it: a fact a program decided (a later check or command that contradicts a judged pass, a second judge on another executor, a grade that flips at a re-read or at the next attempt with no file of its places changed, an outside result for the judged commit); an outcome an agent decided; an outcome a person decided; a recorded defect found after the run passed, by whoever recorded it; and construction (a case built with a known answer). Every label row carries its kind and its decider; none is discarded on reading; every figure and listing shows the counts per kind side by side and never one sum alone.
2. What confirms and what contradicts, from records only. The specs define, with no model call, when a judged pass counts as confirmed by a real run (it survived: no later send-back for work that gate covered, no defect recorded after the pass within a stated window, and, where the repository declares one, its outside result passed) and when as contradicted; and when a judged block counts as confirmed (the next attempt changed a file the blocker named and then passed) and when as contradicted (it was overridden, or it flipped with no such change). Evidence that says a judge was RIGHT never rests on an agent's say-so alone: it needs survival as defined here.
3. A person is optional. A judge's reliability on real runs, and the state that `stable` readiness and the promotion check read, can be reached with no person's label when the evidence from real runs meets stated minimums: the numbers are named parameters with defaults and one sentence of why each, marked as defaults with no data behind them. A person's label or decision counts whenever it exists, is shown apart, and is required nowhere. The specs say in words what the owner decided and quote the decision in the new record.
4. Cases built with a known answer count by construction. Such a case counts for scoring without a person's label when stated model-free conditions hold (its fixture and its criterion are unchanged since the answer was set; the reason names a place that exists in the fixture; the split rule of tune and holdout is kept). A judge measured only on such cases is "measured on built cases, not on real runs": the specs keep or rename the existing word for that state and say that it does not satisfy `stable` by itself. The limit that at most half of the known-bad findings may be built cases is kept or restated with its reason.
5. What an agent may not do stays said. An agent still writes no label as a person, confirms no sheet, and cannot make a judge look right by approving its passes (criterion 2). The specs name the remaining risk in plain words: a miss that nothing ever catches is invisible to every kind of evidence, so every miss rate from real runs is a lower bound and is printed as one; and they name the independent evidence that lowers it (a second judge of another model family, checks that execute, a review after the pass), as things the figures count, not as new machinery.
6. Words a person reads. For each judged gate the bar and the grades listing say, in plain words and in this order: measured on built cases (how many), measured on real runs (how many, by kind), confirmed by a person (how many), and the state. No text says a person "must" label; the queue is offered as optional reading. The texts of every refusal or finding that today says "write reviewed cases" or "no accepted judge binding" are restated for the new rule, each with the one next act that helps.
7. Existing data. From the day the rule is built, the rows already in a ledger count by their kind without any stored row being rewritten; existing labels of a person keep counting; labels confirmed in bulk stay marked as such. The specs state how a row written before the change, which lacks a field, is read.
8. Privacy and form. A label still holds ids, closed words, verdicts, counts and digests only (SEC-B9). Every changed or new behaviour has at least one acceptance criterion a test can decide; every parameter has a name, a default and one sentence of why; the specs pass the repository's spec-form checks; each spec stays within 30,720 bytes and 400 lines; every id is defined once; the two behaviours named in the start note as another branch's are not touched.
9. Records. One new decision record, status `proposed`, states the decision with the owner's sentence, the options considered (a person required as today; a person optional when real runs exist; no measurement at all) and what was given up; each accepted record whose rule it changes gains one pointer paragraph and nothing else.
10. What the build will need is listed, not done: the source places, the skill sentences that today say only a person labels (the engine's evals and author skills), and the tests, as a short list in the run's report.

## Intent

- Goal: a judge can be measured, and reach the states that `stable` readiness and the promotion check read, from what real runs show and from cases built with a known answer, so the engine's gates are not stuck at "unmeasured" while an operating agent answers every pause. A person's label stays welcome and is never required.
- In scope: behaviours and criteria in the specs the task lists (feedback and judge reliability, judge calibration, label proposals, lifecycle and evals, promotion check, eval suites); one new `proposed` decision record; one pointer paragraph in each accepted record whose rule changes; the specs' and records' indexes if generated files are held; one change note in the 0.13.0 changelog data saying the change is a specification and not yet built; the build list in the run's report.
- Out of scope: any source file or skill text; building; changing the acceptance-bar numbers other than adding the new minimums; trials of proposals; telemetry; the staleness rule (JCL-B17, JCL-B3) and the wording about judge effort, which another branch changes; a whole-suite run, a live model session or a code host.
- Assumptions:
  - A1: the owner's sentence in the task ("Allow, person is optional in case we have real runs") settles the conflict with FBK-B2, JCL-B23 and the records that state the old rule, so no conflict decision is asked. If wrong: the new behaviours contradict an accepted rule and the run must stop for a changed request.
  - A2: of the records the task lists, `judges-accepted-on-labelled-error-rates`, `eval-graders-in-a-fixed-order-of-trust`, `judge-graded-rates-carry-the-judges-error` and `cross-executor-judging` are `proposed` on this branch and `overrides-never-change-what-verifies-the-work` is `accepted`; the others are not read yet. If wrong: a pointer paragraph is put in a proposed record, or a proposed record is left stale.
  - A3: the specs are written without naming any workflow, unit or criterion of a package (EWB-B2, EWB-B6). If wrong: the suite's boundary check fails.
  - A4: the "record of a defect found after the run passed" and "per-criterion count of unread places and flips" that the task says are being built elsewhere are named only as kinds of evidence, with no behaviour of how they are recorded. If wrong: the specs would define records another branch owns.
  - A5: the changed specs are written in the existing layout of each spec and may need a split or a compression to keep the 30,720-byte and 400-line limits. If wrong: a spec over the limit fails the budget check.

## Existing documents

- `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md`: FBK-B8 label record (source `person`, `agent`, `fact`), FBK-B9 label kinds, FBK-B11 figures from `person` and `fact` only, FBK-B2 agent labels excluded from every figure, FBK-B12 grade rule, FBK-B3, FBK-B13 queue, FBK-B16 and FBK-B17 (decided fields and old rows); says nothing of a kind-and-decider field, survival, a confirmed or contradicted pass or block, or minimums for a person-free grade.
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: JCL-B9 gold case set, JCL-B11 tune and holdout, JCL-B16 acceptance bar, JCL-B17 acceptance state, JCL-B7 production contradicts, JCL-B18 verbs, JCL-B23 a case is reviewed only when a person labelled every criterion, JCL-B24 bulk-confirmed counts. JCL-B3 and JCL-B17 staleness is another branch's.
- `plugins/tempergraph/docs/specs/label-proposals-and-bulk-confirmation.spec.md`: proposed labels and bulk confirmation (LPC-B1, LPC-B10).
- `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md`: LIF-B6 a `stable` workflow needs every judged gate ready; LIF-B14 and LIF-B22 harvest.
- `plugins/tempergraph/docs/specs/promotion-check.spec.md`: the criterion that every judged gate is accepted.
- `plugins/tempergraph/docs/specs/eval-suites.spec.md`: EVS-B16 who grades a trial, EVS-B4 unaccepted judge defers to a person, EVS-B15 judge-graded rates carry the judge's error.
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md`: PRV, who decided an answer (a person, an agent, a relay).
- `plugins/tempergraph/docs/specs/security.spec.md`: SEC-B9 no text in a label.
- `plugins/tempergraph/docs/adr/judges-accepted-on-labelled-error-rates.adr.md`, `eval-graders-in-a-fixed-order-of-trust.adr.md`, `judge-graded-rates-carry-the-judges-error.adr.md`, `cross-executor-judging.adr.md` (all `proposed`); `overrides-never-change-what-verifies-the-work.adr.md` (`accepted`); `a-decision-given-through-an-interface-made-for-people-is-a-persons.adr.md` (status not yet read).
- `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py`, `improve/calibration.py`, `observe/labels.py`: the code that exists; read only to find what no spec states.

## Architectural behaviours

- EWB-B2: meets. The new specs name no workflow or identifier a package declares.
- EWB-B6: meets. The need is written as a general mechanism for any judge of any workflow.

## Uncertainties

- U1 terms: the closed set of evidence kinds and what each is called (the task describes five kinds and says "kind" and "decider" are fields). Shapes which behaviours are written in FBK-B8 and the figures. Route: docs
- U2 existing behaviour: how today's `source` (`person`, `agent`, `fact`), `label_kind` (`approval`, `rerun`, `pushback`, `audit`, `override`, `explicit`) and `origin` map onto the new kind and decider, and what a pre-change row without the new field is read as. Shapes FBK-B8, FBK-B9 and the reading rule of criterion 7. Route: code
- U3 limits: the window for "no defect recorded after the pass" and the minimums of real-run evidence for a person-free grade. Shapes the parameters of criteria 2 and 3; the task asks for defaults with no data behind them. Route: docs
- U4 existing behaviour: how the code and JCL-B16, JCL-B17 name the states today and where the "at most half of known-bad findings may be built cases" limit is stated. Shapes whether the state word is kept or renamed (criterion 4). Route: code
- U5 data: how "a file of its places" and "the file a blocker named" are read from the run's records with no model call (what a gate judgement record holds today). Shapes the definitions of confirmed and contradicted. Route: code
- U6 dependencies: the outside result "where the repository declares one" and the defect record being built on another branch; whether any spec already defines either. Shapes whether criterion 2 can cite a behaviour or must state them as inputs. Route: docs
- U7 limits: whether the six specs stay under 30,720 bytes and 400 lines with the new behaviours. Shapes whether a spec is split or a new spec is written, with a new capability name. Route: code
- U8 life cycle: the effect on bindings that already hold a state (`accepted`, `provisional`, `contradicted`) when the new rule is built. Detail of rollout, kept inside criterion 7. Route: plan
- U9 failures: which refusal and finding texts say "write reviewed cases" or "no accepted judge binding", and where they are held. Shapes the list for criterion 6. Route: code

## Gaps

- G1 spec update: a kind and a decider on every label row, and counts per kind in every figure and listing. Owner spec `plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md` (FBK-B8, FBK-B9, FBK-B11, FBK-B13 state `source` only and leave out agent labels from figures). Findable
- G2 spec gap: confirmed and contradicted by a real run, for a pass and for a block, from records only. Searched `plugins/tempergraph/docs/specs/` for "survive", "survival", "confirmed by", "contradict": only JCL-B7 (production contradicts an offline grade) and no spec defines survival. Owner spec `feedback-and-judge-reliability.spec.md`. Findable
- G3 spec update: reliability and the `reliable` grade without a person's label, with named minimums. FBK-B12 and FBK-B2 exclude agent-sourced labels and need person or fact labels. Owner spec `feedback-and-judge-reliability.spec.md`. Findable
- G4 spec update: the state that `stable` readiness and the promotion check read. LIF-B6 and the promotion criterion read "accepted" with person-reviewed cases (JCL-B23). Owner specs `judge-calibration.spec.md`, `lifecycle-and-evals.spec.md`, `promotion-check.spec.md`. Findable
- G5 spec update: a built case counts by construction under model-free conditions, and a judge measured only on such cases has its own state that does not satisfy `stable`. JCL-B23 requires a person's label for every criterion. Owner spec `judge-calibration.spec.md`. Findable
- G6 existing behaviour: the code derives labels from ordinary use and leaves agent-sourced labels out of figures, and builds case state from reviewed labels. Searched `improve/reliability.py`, `improve/calibration.py` and `observe/labels.py`; FBK-B2, FBK-B9 and JCL-B23 state part of it. Owner specs `feedback-and-judge-reliability.spec.md` and `judge-calibration.spec.md`. Findable
- G7 spec gap: miss rates from real runs are lower bounds and are printed as such, and the independent evidence that lowers the bound. Searched the specs for "lower bound", "invisible": nothing in a spec. Owner spec `feedback-and-judge-reliability.spec.md`. Findable
- G8 spec update: plain words in the bar and the grades listing, in order (built cases, real runs by kind, confirmed by a person, state), the queue as optional reading, and the refusal and finding texts. Owner specs `judge-calibration.spec.md` (JCL-B18, JCL-B24) and `feedback-and-judge-reliability.spec.md` (FBK-B13). Findable
- G9 spec update: how an existing ledger row or a bulk-confirmed label counts after the change, and how a row without the new field is read. FBK-B17 covers rows without the decided fields only, not a kind. Owner spec `feedback-and-judge-reliability.spec.md`. Findable
- G10 decision needed: the new decision record (status `proposed`) with the owner's sentence and the options; the four proposed records that state the old rule are corrected or replaced by the repository's own rule, and the accepted one gets one pointer paragraph. Not an owner decision: the task says the owner has decided. Findable

## Owner decisions

None

## Route

- Deliver: docs
- Route: discovery-only
