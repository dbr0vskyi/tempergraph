# Triage: cl1

## Task

Source: `batch-queue/tasks/cl1-the-loop-tries-its-own-proposed-change-on-the-real-runs-that-follow-and-keeps-or-reverts-it-by-itself.md`. Specify (documents only) how the loop tries its own proposed change of a step's prompt text or lessons on the real runs that follow, measures it against runs without it, and keeps or reverts it by itself. Ground, decided by the owner and not to be asked again: the loop may try a proposal on real runs, for prompts and lessons only, with automatic revert. Not decided by the owner: what "kept" means for the source, and the default of the switch.

The engine's documents are under `plugins/tempergraph/docs/`. The task names the verification commands: `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py` with any test file that reads the specs' or records' index, `cd plugins/tempergraph/engine && ruff check src tests`, and `python .github/check-versions.py --base origin/main --head HEAD`. It also asks for one change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (next free id at the run's base, in the form of the neighbouring specification-only entries, saying it is a specification and not yet built; no test pins a fixed note id).

## Acceptance criteria

1. What may be tried without a person, and nothing else. Only a change that the existing classifier, comparing by meaning, places wholly in the producer classes for a step's prompt text or for lessons. A change that touches a step's tools, limits, model, flow, a declared standard file, or anything on the grader side (a brief, a criterion, a check, a judge's model, the outcome file, a weakening) is never tried this way and keeps today's path. The specs say this as a refusal with a closed reason word, decided with no model call.
2. One word, defined once. The specs choose one word for "a change being tried on real runs" that no spec uses for another thing (`candidate` is taken by calibration cases and by contests, `trial` by the trial on kept cases), define it once and use it everywhere, with its states as a closed list.
3. Which runs carry it. Only real runs of the same workflow that start on the machine where the loop runs, after the change was proposed; never an eval, a trial, a scenario or a dry run. A stated share of them carries the change and the rest do not, by a rule that is recorded, that nothing the change or a step can influence decides, and that a test can replay. A run keeps the side it started with until it ends, resumes included. The specs say whether a run started by a pipeline or a schedule may carry one, and why.
4. The person starting a run is told and may refuse. `run --check`, the start of the run and the run's status say in one line that this run carries the change, which one, and how to start without it; one run option and one machine setting refuse it; a refusal is recorded with its reason and is not counted on either side.
5. Nothing of the source changes. Trying a change writes no file of the package's source, makes no commit in a person's repository, and changes nothing another machine reads. The specs say where the change is kept, how a run reads the workflow with it, how the run's records name it so that every count can be split by side, and that ending it leaves the package exactly as it was.
6. It ends by itself, in a closed set of ends, each by a stated rule with named parameters (name, default, one sentence of why, marked as a default with no data behind it): reverted at once when a guard is broken; ended with no difference shown after a stated number of runs; kept when the rule's evidence is met; stopped when its ground changes (criterion 8) or a person ends it. For "kept" the specs describe what a following run then gets and put the options before the owner in the decision record, each with what it gives up: the change stays in use on this machine for every run and is offered to the source as a pull request with the measured figures, until the source takes it or a person declines it; or the change stops being used and is only offered. No option merges anything.
7. What is compared, from records only. The side with the change against the side without it over the same period: the recurrence of the cause the change was proposed for, counted as the cause rates are counted today; and guards that must not get worse: cost per run, pauses and operator touches per run, the first-try pass of gates, the met share of outcomes, a defect recorded after a pass, a later check or outside result that contradicts a judged pass. A judged pass alone never counts as better: where the cause is graded by a judge, the specs say what further evidence the rule needs, and name the risk in plain words (a prompt can learn to satisfy a weak judge). The comparison makes no model call.
8. Both sides are graded by the same graders. A change of a check, brief, criterion, judge model or outcome file, an upgrade of the engine that changes a gate, or a new version of the package during a try ends it as stopped with the reason, or restarts its counts; the specs say which and why. At most one change is tried at a time where two would make an effect unattributable; the specs state the rule (per workflow or per unit) and the waiting order.
9. The switch. How trying on real runs is switched on is one level or one setting, shown where the autonomy is shown; a machine may lower it and never raise it; the loop's daily spend limit covers everything this adds. The default is the owner's to pick: the decision record names the options (off until switched on; on wherever the loop may propose) with what each gives up, and the specs are written so that either is one parameter.
10. Nothing is silent. Every proposal taken or refused for a try, every run's side, every comparison and every end is a record with a closed reason word; one reading verb lists the live and the ended ones with the counts per side, the figures of the rule and the end; the loop report's funnel shows tried, kept, reverted, no difference and stopped; a skipped step is counted by its reason.
11. A person can always undo. One verb ends a live one at once, one drops a kept one, one setting stops all trying on the machine; none needs a code host; each is recorded with who did it.
12. Honest limits, in numbers. With the run rate measured above and the default parameters, the specs give a worked example: for a cause that recurs in a stated share of runs, how many runs and about how many days a try needs before it can end as kept, what size of effect it cannot see, and how often the rule would keep a change that does nothing (stated from the rule itself, and to be checked by runs of two equal sides). The specs say that most tries will end with no difference shown and that this is a result, recorded, and not a failure.
13. Privacy and form. The text of a tried change passes the same literal rules as any proposal (PRP-B3, LSN-B7); its records hold ids, closed words, counts and digests only; nothing leaves the machine except through the existing pull request path and its rules (SEC-B9). Every behaviour has at least one acceptance criterion a test can decide; every parameter has a name, a default and one sentence of why; the specs pass the repository's spec-form checks; each spec stays within 30,720 bytes and 400 lines; every id is defined once.
14. Records. One new decision record, status `proposed`, states the decision with the owner's two sentences, the options considered (trials on kept cases only, as today; trying on the real runs that follow with automatic revert; the two meanings of "kept"; the two defaults) and what each gives up; each accepted record whose rule it narrows gains one pointer paragraph and nothing else.
15. What the build will need is listed, not done: the source places, the skill sentences, the tests, and an order of small slices in which the first slice is useful alone, as a short list in the run's report.

The measured figures that criterion 12 calls "above" (this machine, 2026-12-23): over 30 days the main workflow's loop made 7,741 findings, 331 clusters, 51 issues, 5 proposals (0 by the loop) and 0 trials; 2 whole-run cases and no runnable step case; 193 threads in 29 days, about 6 or 7 starts and 5 or 6 final exits a day; the five person-started proposals cost 7.70 USD of proposer sessions.

## Intent

- Goal: a workflow gets better just by being run, with nobody having to start, watch or end the try of a proposed change.
- In scope: one new behaviour spec (generic to the engine, naming no workflow, unit or criterion of a package); one new `proposed` decision record; one pointer paragraph in each accepted record it narrows; at most one cross-reference line each in `improvement-proposals.spec.md` and `self-improvement.spec.md`; the indexes; one change note; in the run's report, the build list of criterion 15 and every sentence to re-point when the three neighbouring runs land.
- Out of scope: any source file or skill text; building; trying a change of any class other than prompt text and lessons; the proposer's brief; trials on kept cases and their rules; what counts as evidence about a judge; merging by the loop; the behaviours of the three runs in flight (the loop proposing in every mode and by default with PRP-B23, PRP-B11's default and the daily limit; evidence about a judge counted by kind, a pass right only by survival; a defect found after a pass recorded against the run).
- Assumptions:
  - A1: the accepted records the design narrows (among them `improvement-closes-through-measured-proposals`, `paired-trial-on-a-fixed-case-set` and `lessons-are-versioned-workflow-content`, whose "changed only by a reviewed proposal" a lesson tried on this machine bends) are not a conflict to ask about: the task's start note says the owner has decided the loop may try prompts and lessons on real runs, and that each record gets a pointer paragraph beside a new record. If wrong: a record has to be replaced whole, with its standing parts restated, and the new record is rewritten.
  - A2: a change that is tried is one the loop's proposer or the loop itself recorded as a proposal; a person's own patch keeps today's path. If wrong: the eligibility behaviour and its refusal words change.
  - A3: ending or reverting a try changes only runs that start afterwards; a run already carrying it keeps it to its end, paused runs included (criterion 3). If wrong: a behaviour on resume is added.
  - A4: a design point that depends on one of the three runs in flight names the behaviour by its id at this base, or says "not yet specified at this base". If wrong: nothing but the re-pointing list changes.

## Existing documents

- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: autonomy levels (PRP-B11), change classes (PRP-B14, PRP-B1, PRP-B2, PRP-B3), proposal record and states (PRP-B13), the loop's own proposals (PRP-B23), draft pull request (PRP-B8, PRP-B26 to PRP-B28), comparison after a merge (PRP-B9). No behaviour tries a change on real runs. It is near its size limit.
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: the loop child, its daily cap (SIL-B20), the version comparison with no model (SIL-B5), final exits (SIL-B9).
- `plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md`: how a cause is counted per version over real runs (CRV-B1 to CRV-B4), and the minimum of runs before a rate is stated (CRV-B7). Nothing splits runs of one version into two groups.
- `plugins/tempergraph/docs/specs/promotion-check.spec.md`: real runs (PRO-B12), stage of a run (PRO-B7), the version window (PRO-B8).
- `plugins/tempergraph/docs/specs/thread-package-content.spec.md`: a thread takes the package content registered when it starts and keeps it (TPC-B1, TPC-B2).
- `plugins/tempergraph/docs/specs/workflow-lessons.spec.md`: lessons file, its literal rule, allowed changes, the lessons digest (LSN-B6 to LSN-B9, LSN-B5).
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md`: run keys and the setting a machine may lower and never raise (RST-B20), layers, snapshot at resume.
- `plugins/tempergraph/docs/specs/run-outcome.spec.md`: outcome record and escape (OUT-B18, OUT-B26).
- `plugins/tempergraph/docs/specs/supervision-metrics.spec.md`: operator touches (SUP-B9, SUP-B10).
- `plugins/tempergraph/docs/specs/security.spec.md`: publish boundary (SEC-B9).
- `plugins/tempergraph/docs/specs/measured-switches.spec.md`, `route-arm-share.spec.md`: "arm" and "shadow" are used for switches; neither tries a change of a package.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: what the engine may know of a package (marked architecture).
- `plugins/tempergraph/docs/adr/improvement-closes-through-measured-proposals.adr.md`: proposal, trial on a fixed set, draft pull request, no level merges, `file` by default.
- `plugins/tempergraph/docs/adr/paired-trial-on-a-fixed-case-set.adr.md`: fixed cases, because comparing on arriving runs measures the issue mix.
- `plugins/tempergraph/docs/adr/lessons-are-versioned-workflow-content.adr.md`: same version, same prompt; lessons change only by a reviewed proposal.

## Architectural behaviours

- EWB-B1: meets. The design reads prompts and lessons only from what a package declares.
- EWB-B2: meets. The task asks that the specs name no workflow, unit or criterion of a package.
- EWB-B6: meets. Trying a change works for a workflow created later with no work by its author.

## Uncertainties

- U1 scope: which runs count as "real runs of the same workflow" (a sub-workflow child, a rerun, a rewind, a run of another repository or state root on the same machine)? Shapes which runs carry and are counted. Route: docs
- U2 actors: may a run started by a pipeline or a schedule carry a change? Shapes the eligibility behaviour; the task asks the specs to decide and give the reason. Route: docs
- U3 data: at what scope is the change kept "on this machine" (one repository's state root or the home folder), and does a tried proposal gain a proposal state of PRP-B13 or a state list of its own, with the loop's "one live proposal per cluster" (PRP-B23) still holding? Shapes the state behaviours. Route: docs
- U4 existing behaviour: the classifier compares template text, tools, limits, model, flow, check, brief, criteria, outcome and declared files; which other changes (a step's effort or escalation, a declared setting, a script's code, an undeclared file) would pass unnoticed beside a prompt change, so that "wholly in the producer classes" is not enforced? Shapes the eligibility refusal. Route: code
- U5 existing behaviour: what version does a run that carries a change record, and do cause rates (CRV-B2), the promotion window (PRO-B8), the comparison after a merge (PRP-B9) and the other baselines then count it, split it or lose it? Shapes how sides are recorded and compared. Route: code
- U6 life cycle: what happens to a kept change when the package gets a new version, a grader changes, the engine is upgraded or the source takes it; and how is "an engine upgrade that changes a gate" seen? Shapes the ends and the kept state. Route: code
- U7 failures: what breaks a guard (which margin on which figure, after how few runs), and what does a carried change that cannot be applied or does not validate do to the run being started? Shapes the revert rule and the start behaviour. Route: docs
- U8 limits: "cost per run", "pauses", "met share" must "not get worse" and the cause must be "lower": by what margin and over how many runs, so that two readers measure the same? Shapes the decision rule and the worked example of criterion 12. Route: docs
- U9 dependencies: what evidence, beyond a judged pass, exists at this base for a cause graded by a judge (outcome escape, a person's label, a later check or outside result, a defect after a pass)? Shapes when a change may be kept. Route: docs
- U10 limits: what does "the loop's daily spend limit covers everything this adds" count (proposer sessions only, or also the extra run cost of the carrying side), when the comparison makes no model call? Shapes the limit behaviour. Route: docs
- U11 goal: what does a following run get once a change is "kept": the change on this machine for every run and also a pull request, or only a pull request? Shapes the kept state. Route: owner
- U12 goal: is trying on real runs off until switched on, or on wherever the loop may propose? Shapes the default of the switch. Route: owner
- U13 names: the word for a change being tried, and the names of the run option, the machine setting, the verbs and the reason words (`side` and `arm` are already used for other things). Detail of the spec's wording. Route: plan
- U14 limits: the share of runs that carry a change and whether one change at a time holds per workflow or per unit. Detail: each is a named parameter or rule of the new spec that criteria 3 and 8 require. Route: plan

## Gaps

- G1 spec gap: the capability of trying a proposed change on real runs, its one word and closed states; no spec owns it yet (new spec). Searched `plugins/tempergraph/docs/specs/` for "being tried", "tryout", "on real runs", "canary", "probation": nothing that tries a change. Findable
- G2 spec gap: which proposals may be tried without a person, with a closed refusal word and no model call; owner: the new spec, using the classes of `improvement-proposals.spec.md`. PRP-B14 classes a change and refuses none for this use. Findable
- G3 spec gap: assigning a replayable share of real runs to carry the change, fixed for the run's life; owner: the new spec. Searched the specs for "share of runs", "assign": only route arm shares, which report and assign nothing. Findable
- G4 spec gap: telling the person at `run --check`, start and status, refusing by one run option and one machine setting, and recording the refusal; owner: the new spec, with the option and setting mechanisms of `run-settings-and-overrides.spec.md` and `run-options.spec.md`. Searched them for "tried", "autonomy", "improve/": no such refusal. Findable
- G5 spec gap: keeping the change in machine state, loading the workflow with it without writing the source, and naming it in the run's records; owner: the new spec. `thread-package-content.spec.md` states only registered content. Findable
- G6 decision needed: TPC-B1 and TPC-B2 (`thread-package-content.spec.md`) say a thread takes and reads the registered package content, which criteria 3 and 5 cannot hold to for a run that carries a change; the task does not name TPC as bearing on it and says to stop and ask, naming the behaviour. Owner decision
- G7 spec gap: ends of a try by rule with named parameters (reverted, no difference, kept, stopped), comparing the two groups of runs from records with guards and the judged-pass limit, and the worked example of what it can and cannot see; owner: the new spec, counting causes as `cause-rates-by-version.spec.md` does. `improvement-proposals.spec.md` decides only trials on fixed cases (PRP-B19) and a before and after comparison (PRP-B9). Findable
- G8 spec gap: ending or restarting a try when a grader, the engine or the package changes, and one change at a time with a waiting order; owner: the new spec. `trial-comparability.spec.md` covers trial arms only (TCO-B4). Findable
- G9 spec gap: the switch, its place beside the autonomy, a machine lowering and never raising it, and the daily spend limit over what it adds; owner: the new spec. PRP-B11 and SIL-B20 cover autonomy and the cap, and no try. Findable
- G10 spec gap: records of every take, refusal, side, comparison and end, the reading verb, and the loop report's funnel of tried, kept, reverted, no difference and stopped; owner: the new spec. Searched the specs for "funnel", "tried": no such record. Findable
- G11 spec gap: ending a live change, dropping a kept one and stopping all trying by verbs and a setting that need no code host, each recorded with who did it; owner: the new spec. Searched the specs for "undo", "drop", "tried": nothing for this. Findable
- G12 spec gap: offering a kept change to the source as a pull request with the measured figures, until taken or declined; owner: the new spec, using the pull request mechanism of `improvement-proposals.spec.md`. PRP-B8 opens one only on `improve open` or a `shown_better` trial. Findable
- G13 spec update: no literals in the text of a tried change. `improvement-proposals.spec.md` states it for every proposal. Covered by PRP-B3 and PRP-AC14
- G14 spec update: the loop merges nothing. `improvement-proposals.spec.md` states it. Covered by PRP-B8 and PRP-AC2

## Owner decisions

- G6: May a run that carries a tried change read it over the registered package content, as a stated exception to TPC-B1 and TPC-B2?
  - Options: a) yes: the new spec states the exception and this run rewords TPC-B1 and TPC-B2 to name it; b) keep TPC-B1 and TPC-B2 as they are and stop for a changed request
  - Default: b
  - If wrong: the run stops although a short rewording of one spec would have served, and it is started again
- U11: When a tried change ends as kept, what does a following run on this machine get?
  - Options: a) the change, on every run, and it is offered to the source as a pull request until the source takes it or a person declines it; b) the package without the change, which is only offered to the source as a pull request
  - Default: b
  - If wrong: a change shown to help is not used until a person merges it, so the workflow does not get better just by being run
- U12: What is the default of the switch for trying on real runs?
  - Options: a) off until switched on; b) on wherever the loop may propose
  - Default: a
  - If wrong: no workflow tries anything until someone switches it on, so the goal is not met by default

## Route

- Deliver: docs
- Route: discovery-only
