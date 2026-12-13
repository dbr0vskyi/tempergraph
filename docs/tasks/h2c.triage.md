# Triage: h2c

## Task

`batch-queue/tasks/h2c-a-continued-thread-starts-from-the-adjusted-request-and-lists-what-was-left-out.md` (issue #402, engine slice `h2c` of `h2a2`, owner decision D43): a new thread continues an earlier thread from the adjusted request on the earlier branch, names it and the adjustment, lists a left-out criterion as not met and counts it per run, and no resume, rerun or rewind accepts a changed task.

## Acceptance criteria

1. A caller starts a thread by naming a thread it continues and the adjustment: which criteria of the request changed or were left out, the reason, who gave it (the caller block) and through what. The new thread starts at the tip of the earlier thread's branch, with that branch as its base, and its `run_started`, `status` and detail name the earlier thread and the adjustment; the earlier thread is unchanged by it. The start is refused with exit 2 before spend and writes nothing when the named thread does not exist or is running, when an adjustment names no reason, and when the caller is an agent and gives no reason. Fixtures with a person's adjustment and an agent's.
2. A criterion left out is listed in the new thread's outcome record, with its reason, as not met and never as met, in a field a program reads, not prose: the verdict of a run whose every gate passed is not `met`, the ledger row and the run row carry the count of left-out criteria, and the stats count them per run. A fixture whose gates all pass proves each; a run with none left out gives the record, verdict and row of the base.
3. A resume, a rerun or a rewind of an existing thread that is given a changed task, by any option the verbs give, exits 2, says why and writes nothing, so that no adjustment is dropped silently and none takes effect without its record on a new thread. A fixture tries each of the three verbs, the options of criterion 1's start, `--input` where a verb has it, and a request file changed since the start, for a person and an agent.
4. Everything else is as on the base: `run`, `rerun` (RRN-B8, RRN-B17), `--worktree-base`, `--carry`, the five answers at a pause, rulings, the outcome verdicts, the stats rows and the aggregate, proven by the existing tests unchanged.

## Intent

- Goal: work continued on a new thread after a caller adjusted the task outside the run is linked to the earlier thread, and a criterion left out is never shown or counted as met, so that continuation by hand under a new task id becomes a recorded, countable act.
- In scope: a start option naming the continued thread and the adjustment with its refusals; the continuation in the start record, status, detail and lineage; the left-out list in the outcome record, a verdict that is not `met`, the count in the ledger row, run row and stats; refusal of a changed task by `resume`, `rerun` and rewind; the specs, a new decision record beside the accepted one, one changelog note, tests.
- Out of scope: the package half `h2p`; what a lasting ruling does (Q60); the cost of the new thread's early steps; #413; any change to `resume --ruling`; any engine reading of request text.
- Assumptions:
  - A1: the engine treats a criterion of the task as a label the caller gives with a reason and never reads the request text. If wrong: the adjustment's shape changes and every behaviour about it is rewritten.
  - A2: the adjustment is part of the request given at the start, so no part of a run writes it, and CRS-B1 to CRS-B4 and the accepted record still hold. If wrong: the criteria-stay-as-stated behaviours conflict and an owner decision is needed.
  - A3: the outcome-file revision rule (OUT-B5) concerns the outcome file, not a task, so it is not touched. If wrong: a person-only rule also applies to the left-out list.
  - A4: the verdict cap word is the plan's choice, as the task says. If wrong: the verdict vocabulary of the outcome spec changes later.

## Existing documents

- `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md`: no session, retry or person's answer changes a criterion; says an adjustment is made outside the run (CRS-B1 to CRS-B4)
- `plugins/tempergraph/docs/adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md`: accepted; its consequence says continuing an adjusted task as a new run is separate work it does not build
- `plugins/tempergraph/docs/specs/run-outcome.spec.md`: outcome record and verdicts (OUT-B18); says nothing of left-out criteria
- `plugins/tempergraph/docs/specs/reruns-and-feedback.spec.md`: rerun, `rerun_of`, rerun input (RRN-B8, RRN-B17); no continuation link
- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: verbs and options; CLI-B10 lists `--input` for `resume`
- `plugins/tempergraph/docs/specs/worktree-mode.spec.md`: `--worktree-base`, `--carry` (WTR-B17, WTR-B21, CAR-B1)
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md`: the caller block holds no request or reason text (PRV-B16, PRV-B17, PRV-B21)
- `plugins/tempergraph/docs/specs/published-run-rows.spec.md` and `plugins/tempergraph/docs/specs/central-run-stats.spec.md`: closed lists of row facts and the per-run figures
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md` and `plugins/tempergraph/docs/specs/local-observability-store.spec.md`: detail and lineage documents
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural; the engine names no workflow

## Architectural behaviours

- EWB-B2: meets. Every criterion is stated for any workflow and proven with a fixture that names no workflow.
- EWB-B6: meets. The need becomes a general mechanism any workflow can use.

## Uncertainties

- U1 existing behaviour: does a start that names an earlier thread and an adjustment fit CRS-B1 to CRS-B3 and the accepted record `a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it`, given that the adjustment is written before any gate and by no part of the run? Shapes whether the criteria spec changes and how the new record relates to the accepted one. Route: docs
- U2 names: what are the option names, the field names in `run_started`, status, detail and `lineage.json`, and the outcome field of left-out criteria? Shapes the CLI and record behaviours. Route: docs
- U3 data: which verdict does a run with a left-out criterion and all gates passed take (a new word or `met_with_open`)? Shapes the outcome behaviours; the task leaves the choice to the plan, but it changes which words other specs list. Route: docs
- U4 existing behaviour: `resume` has no `--input` in the parser although CLI-B10 lists it. Does criterion 3 settle it by removing the spec line or by adding a refusing option? Shapes the CLI behaviours. Route: code
- U5 goal: what does a "changed task" mean for a request file changed since the start: a comparison against what, and does a file request at the base ref count? Shapes the refusal behaviour. Route: code
- U6 failures: what does a rewind do when a "changed task" is given, and which options of the three verbs carry one? Shapes criterion 3's refusal list. Route: code
- U7 limits: is the left-out count per run a count of criteria labels only (no check that the labels name real criteria, since the engine does not read request text)? Shapes the validation behaviour. Route: docs
- U8 life cycle: what does a continuation do when the earlier thread is paused, ended in a spent budget or already continued by another thread? Shapes the start refusals. Route: docs

## Gaps

- G1 spec gap: a thread that continues another thread (naming it, the adjustment, the caller and its reason; refusals before spend). Owner `plugins/tempergraph/docs/specs/reruns-and-feedback.spec.md` for the link next to `rerun_of`, with the start option in `plugins/tempergraph/docs/specs/engine-cli.spec.md`. Searched `plugins/tempergraph/docs/specs/` for "continu", "adjust", "left out", "deferred": nothing for a start. Findable
- G2 spec gap: a left-out criterion listed as not met in the outcome record, capping the verdict. Owner `plugins/tempergraph/docs/specs/run-outcome.spec.md`. Searched for "left out", "deferred": nothing. Findable
- G3 spec gap: the count of left-out criteria in the ledger row, the run row and the per-run stats. Owners `plugins/tempergraph/docs/specs/published-run-rows.spec.md` and `plugins/tempergraph/docs/specs/central-run-stats.spec.md`. Searched for "deferred": nothing. Findable
- G4 spec update: `resume`, `rerun` and rewind refuse a changed task with exit 2 and write nothing. Owner `plugins/tempergraph/docs/specs/engine-cli.spec.md`; RRN-B8 and RRN-B17 state only that a rerun asks nothing, and CLI-B10 lists `--input` for `resume`, which the parser lacks. Findable
- G5 spec update: a start at a branch tip with that branch as pull request base, carried by a continuation. Owner `plugins/tempergraph/docs/specs/worktree-mode.spec.md` (WTR-B17, WTR-B21 state the base, no continuation). Findable
- G6 spec update: the continuation and adjustment shown in status and the detail document. Owner `plugins/tempergraph/docs/specs/run-detail-document.spec.md`. Findable
- G7 spec update: how the new behaviour stands with CRS-B1 to CRS-B4 and the accepted record: a new record beside the accepted one, a pointer line in each. Owner `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md`. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
