A gate or a review that blocks again on a criterion the run cannot meet as written ends the loop by asking, with the criterion and what the visits cost; a recorded decision on the criterion (amended, or fixed at landing) holds for every gate that grades after it (issue: #402)

Ready (2026-12-04). Slice (a) of `h2-landing-as-a-unit.md` (#322). Operator's order under the owner's hand-change rule of 2026-12-04, the owner may overrule (`OWNER-QUESTIONS.md`, Q30): slot 1, first after the live `g1`. Areas: the engine (`plugins/tempergraph`, stated for any workflow, with an engine fixture) and the package `plugins/temperspec-tgraph` (its review and outcome gates use it). The engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: `overrides-never-change-what-verifies-the-work` and `pauses-stay-with-the-person-failures-follow-node-policy` (both accepted).

## Measured

- Thread `temperspec/f1b` (#367 part): criterion 3 asked that a final exit's output name each report sent at that exit; in the default mode the loop files after the exit, so no step could meet it. 7 independent-review visits, 3 discovery visits, 38.52 USD; stopped by the operator at the seventh review visit; 7 fixes by hand at the landing, one of them the amended criterion (`65a90951`).
- Thread `temperspec/m4b` (#396): the review kept sending the run back; stopped at its fourth review visit, 40.13 USD; 4 fixes by hand (`8b9f266d`, `2431a677`, `34cf67cb`, `4e9c129b`), each smaller than one more visit.
- `HAND-CHANGES.md`: these 11 rows of 89 are the fourth largest group, and the two runs are the two most expensive of the four days.
- At each pause the decisions were `proceed`, `retry`, `back:<unit>` and `stop` (HUM-B12). None changes the criterion, so the next gate graded it as first written. The review sends a run back once by itself (IRV-B12) and then pauses (IRV-B13); every further visit came from a person's `retry` or `back`, which was the only way to try a fix. `proceed` past the review left the outcome gate to fail the same criterion (OUT-B16).
- A ruling (RRN-B15, RRN-B1) reaches later attempts and their judges as text. It does not change a criterion's text or its grade, and it does not reach the gate that grades the next attempt in every case (#360); an owner's answer that defers criteria does not reach the independent review (#359).
- The outcome gate already pauses, and sends the run to no step, on two facts no step can change (OGT-B13: a stale spec, an environmental command). A criterion that cannot be met as written is a third such fact, and today nothing can say so.

## Acceptance criteria

1. When a gate or a review blocks on a criterion that an earlier visit of the same thread already blocked on, the run is not sent back for it again without a person: it pauses once, and the pause says that it is a repeat, names the criterion, the visits that blocked on it and what they cost.
2. A judge or a reviewer can say of a criterion that it cannot be met as written, with the fact that prevents it. That statement pauses the run with the question to a person; it is never a pass and never a trip back.
3. At such a pause a person can record one decision on the criterion: amended, with the new text, or fixed at landing, with a reason. `retry`, `proceed`, `back` and `stop` stay as they are.
4. Every gate of the thread that grades after the decision (the step's gate, the independent review, the outcome gate) is given it: an amended criterion is graded as amended and not as first written; a criterion fixed at landing does not block and is listed as not met, never as met, in the run's hand-off, its pull request text and the outcome record.
5. A fixture thread with a criterion no step can meet ends after one decision of each kind, with no further trip back for that criterion; the decision is on the run's records with its caller facts (who, through what, with what reason), and an agent's decision carries its reason.

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives a fixture run through `start` and `resume` with a scripted judge (never a gate record written by hand), nothing in the engine names a workflow, a unit or a criterion of a package, and the engine suite files named below, the package's, `ruff` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_gate_back.py tests/test_rerun.py tests/test_judging.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`; `cd plugins/temperspec-tgraph && python -m pytest tests/test_independent_review.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `gate-and-human.spec.md` (HUM-B7, HUM-B12, HUM-B13, HUM-B15 to HUM-B19), `reruns-and-feedback.spec.md` (RRN-B14, RRN-B15, RRN-B1), `run-outcome.spec.md` (OUT-B16, OUT-B18), `judge-and-verdict.spec.md` (JDG-B13), `caller-provenance.spec.md` (PRV-B16, PRV-B17), `budgets-and-failures.spec.md`; package `independent-review.spec.md` (IRV-B8 to IRV-B14), `outcome-gate.spec.md` (OGT-B9 to OGT-B15), `owner-questions.spec.md`, `ask-owner.spec.md`, `architectural-behaviours.spec.md` (ABH-B5: a criterion stands as the task states it); decision records `overrides-never-change-what-verifies-the-work`, `pauses-stay-with-the-person-failures-follow-node-policy`, `feedback-can-be-a-lasting-ruling`, `a-decision-by-the-caller-that-started-a-run-is-designed`, `a-run-is-measured-at-a-final-outcome-gate`, `independent-judge-engine-verdict`. Discovery may choose otherwise and says why.

- The record to read first is `overrides-never-change-what-verifies-the-work`. Its subject is settings and overrides; discovery says whether a person's recorded decision on a task criterion at a pause is inside it. If it is, that is a conflict: stop and ask, with the analysis (the record's reason is that a run must not loosen its own grading; here a person, not the run, decides, and the criterion is listed as amended or not met). A new record is likely owed either way; the accepted one is not edited.
- One shape: the decision is a kind of ruling tied to a criterion id (RRN-B15 has the store, the reach to later judges and the caller facts), with two forms, `amend` and `defer`; the gate's derivation reads it before it grades the criterion. Another: a decision word of its own at the pause. Either serves criteria 3 to 5.
- Criterion 1 needs a count of blocks per criterion over a thread's visits; the judgement records hold the failed ids. The cost of the visits is in the usage records.
- Criterion 2: the judge's answer has `defect_in`; a value that says "the criterion" (or a mark of its own) is what the verdict reads as "ask". The outcome gate's "a fact no step can change" (OGT-B13) is the neighbour in the package.
- The pieces of #359 and #360 that this needs (the decision reaches the review and the next gate) are inside criterion 4; their other parts stay on those issues.
- ABH-B5 says a criterion stands as the task states it until the owner decides; this request is how that decision is given during a run.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The review exercising the public entry points (`h2b`); the merge duties (`h2c`); routing an outcome failure to the step that can change the fact (#197); the judge's gap flag (`m7`, #412); a stopped thread that cannot be re-opened (#413).

Likely files: `run/gate.py`, `run/judging.py`, `run/rerun.py` (rulings), the resume verb, the stop document and `status` (the pause block), `gate-and-human.spec.md`, `reruns-and-feedback.spec.md`, `run-outcome.spec.md`, a new engine decision record and `docs/adr/README.md`; package `workflow/temperspec/checks.py`, `routing.py`, `judges/independent_review.md`, `independent-review.spec.md`, `outcome-gate.spec.md`, the pull request text; tests; the version files and one change note per plugin.

Must not run beside: a request that edits `run/gate.py` (`g1`, `m7`, `r3-suite-reuse`, `a2`, `i287`), `run/judging.py` or `judge-and-verdict.spec.md` (`m7`, `i303`, `i204b`), the stop document or `status` (`o1b`, `o1c`, `o2`, `i295b`), `gate-and-human.spec.md` (`a1`, `a2`, `i211a`), `run/rerun.py` (`i206b`); the package's `checks.py` or the review's files (`h1`, `i287`, `i307b`, `i206b`, `r1-discovery`, `m2`); a request that adds an engine decision record or edits `docs/adr/README.md` (`p1`, `m2` on its engine route). It starts when `g1` has landed. May run beside a loop reporting request that edits none of these (`f9`, `m5`, `m6`). Expected lane: standard. If triage finds it too large, split before launch (rule 16): `h2a1` engine (criteria 1 to 3 and 5 on an engine fixture), `h2a2` package (criterion 4 for the review and the outcome gate).

After it lands: threads stopped by the operator at a repeated review or outcome block, and their cost, are counted over the next 10 runs against the 2 of this week (78.65 USD), and stated on #402.

Order: slot 1, first after `g1`.
