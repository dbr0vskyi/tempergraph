# Triage: ss1

## Task

`batch-queue/tasks/ss1-aggregate-from-published-rows.md` (issue #459; related #460, #461, #462): a command that regenerates, from the published rows of the stats branch alone, one deterministic aggregate data file of run statistics, with the counting rules written down and the file committed where the site build reads it.

## Acceptance criteria

1. A reader runs one command on the rows of the stats branch (a rows file or a checkout) and gets one data file; a second run on the same rows writes the same bytes. The command reads no field outside the published ones, no run store and no network, and the file holds no clock time (the period and the point it was built from come from the rows). A test with the network and the run-store location made unreachable shows each.
2. The file holds, for the whole set, for each engine version, for each workflow version, and for the windows "all runs" and "last 20 runs": the number of machines, threads and run segments and the period; threads finished without operator stop; threads with no operator answer; answers per run, in total and by cause, decision and unit; friction per step and kind, with the number of runs that reached the step; cost and time per run. Each figure carries its count and its denominator. A fixture with rows of two machines, one task id on both (two threads, not one), a segment published twice (counted once), and a thread that changed version between segments gives expected numbers for every figure.
3. A row with a schema version the command does not know, or without a field it needs, is reported by its key (machine, thread id, segment) and the field, the command exits non-zero, and no file is written: nothing is guessed or filled in. A row with a field outside the published ones is read without it, and a sentinel value in that field never appears in the file.
4. Privacy self-check: every string in the file is an id or an enum seen in the rows or a fixed word of the format; no path, no user name, no free text; a test walks the whole file and refuses anything else. The file names its format and the rule set it was counted with.
5. The counting rules are written down in a document beside the command, and the file refers to them: a thread is one run; which segment decides the version of a thread and how a thread that spans versions is counted; whether the rate of a cause is counted per thread or per segment, with the rule chosen and the reason; that cumulative counters take the largest value of a thread; what "finished without operator stop", "no operator answer" and "friction" mean in the rows' fields; and the order of the pipeline stated above. The file built from the rows of the stats branch at the time of the landing is committed where the site build reads it, with the stats-branch commit and the row count it was built from stated inside.

## Intent

- Goal: anyone can check, from public data alone, how much babysitting the project's runs need and whether it falls, because the numbers are reproducible byte for byte from the published rows.
- In scope: a standard-library script that reads a rows file or checkout and writes one sorted, deterministic JSON file; its fixtures and test file; a short counting-rules document beside it; the committed `site/data/run-stats.json` built at landing, with its source commit and row count inside; strict refusal of unknown or incomplete rows.
- Out of scope: the page (`ss2`), the friction and version views (`ss3`), the engine verb (`ss4`); publishing rows (`publish-stats.sh`); any field the rows do not hold (hand fixes, lines changed, a person's share of answers); other contributors' rows in another format; changing the publisher's allow-list; any engine or workflow-package change; display rules (the 10-run threshold and intervals belong to the page; the file may hold both).
- Assumptions:
  - A1: the script and its document live outside the engine (a `site/` or `tools` folder), so no engine spec changes. If wrong: the engine's workflow-boundary and layout rules apply and the plan and `Specs` change.
  - A2: "run" in "per run" and "last 20 runs" means a thread (criterion 5: a thread is one run), not a segment. If wrong: every denominator and the window change (see U2).
  - A3: the owner decisions of 2026-12-05 (D44) stand: counts only under 10 runs, script before verb, thread ids public, non-improving figures shown equally. If wrong: the file's content rules (rates, thread ids) change.
  - A4: the committed file's byte-for-byte regeneration check after landing is an operator step, not a criterion of this run's tests. If wrong: a test over the real stats branch would need network and breaks criterion 1.

## Existing documents

- `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST): how rows reach sinks, row identity and privacy (CST-B9, CST-B11, CST-B14); it states the rows, not an aggregate file computed from the published branch.
- `plugins/tempergraph/docs/specs/supervision-metrics.spec.md` (SUP): touches, answers by decider, workflow aggregates (SUP-B9, SUP-B12); it defines figures inside the engine, not the public aggregate or its per-thread counting.
- `plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md` (CRV): a record counts under the version of its own segment (CRV-B2); a precedent for criterion 5's per-segment rate question.
- `plugins/tempergraph/docs/specs/friction-causes.spec.md`, `plugins/tempergraph/docs/specs/caller-provenance.spec.md`: the meaning of friction causes and caller kinds the rows carry.
- `.claude/rules/site.md`: rules for work under `site/`.
- `batch-queue/HANDOVER.md`: the pipeline order and decision D44 (context, not a spec).

## Architectural behaviours

None. The capability list marks no spec `Kind: architecture`, so this section is not required.

## Uncertainties

- U1 terms: what exactly are "finished without operator stop", "no operator answer" and "friction" in the rows' fields (for example `answered`, `caller_kind`, `touches_*`, check failures, retries, trips, escalations, killed commands)? Shapes which fields the command needs and which rows it refuses. Route: docs
- U2 terms: does "run" in "answers per run", "cost and time per run", "runs that reached the step" and the window "last 20 runs" mean a thread or a segment? The task says a thread is one run, and the proposed design says the last 20 threads by first start, but friction denominators ("runs that reached the step") could be per segment. Shapes every denominator. Route: docs
- U3 existing behaviour: is the rate of a cause counted per thread or per segment? Criterion 5 asks for the rule chosen with a reason; #395 (`m5`) counts per segment on the segment's own versions, while the prototype counted per thread under its first segment's versions. Shapes the per-version figures and the comparison with the prototype after landing. Route: code
- U4 data: which segment decides the version of a thread that spans versions (first, last, or each segment under its own version), and how a mixed thread is counted in a per-version cell. Shapes the per-version cells. Route: docs
- U5 data: how are two published copies of a segment told apart from two segments (the key is machine, thread id, segment), and which copy wins when they differ? Shapes the dedup rule and the failure rule of criterion 3. Route: code
- U6 data: what is the window "last 20 runs" for a version cell (the last 20 threads of the whole set, or of that version)? Shapes window figures. Route: docs
- U7 limits: how are rates rounded and what is the order and form of numbers (the file has no clock time; the "generated" point comes from the newest `ended_at`)? Detail of the format. Route: plan
- U8 names: the script's name and folder, the test file's path, the format name and rule-set identifier written into the file, and the document's name. Detail. Route: plan
- U9 failures: for a row with a field outside the published ones, the command reads the row without it; for a missing needed field it exits non-zero. Which exit code and message form, and does a null value (as `person_wait_s` is on every row) count as missing? Detail of the refusal. Route: plan
- U10 side effects: the file's `site/data/run-stats.json` is built at landing from the then-current stats branch. How is the stats-branch commit read without git being run by the command (a checkout's `HEAD`, or a flag)? Shapes criterion 1's no-network, no-clock rule against criterion 5's "commit stated inside". Route: code

## Gaps

- G1 spec gap: the public run-statistics aggregate: a deterministic data file computed from published rows, its figures, denominators, windows and the strict refusal of unknown or incomplete rows. Searched `plugins/tempergraph/docs/specs/` and the capability list for "aggregate", "published row", "stats branch", "run-stats": only `central-run-stats.spec.md` (row delivery) and `supervision-metrics.spec.md` (SUP-B12, engine-side aggregates) are near; the owning capability is central run stats (CST). Findable
- G2 spec gap: the counting rules of a thread across segments and versions (a thread is one run, the segment that decides the version, cumulative counters take the largest value, per-thread or per-segment cause rate). Searched for "cumulative", "touches_", "first segment", "per thread": `cause-rates-by-version.spec.md` CRV-B2 counts per segment for backlog clusters only; nothing states it for published rows. Owning capability: central run stats (CST), with supervision metrics (SUP) for the touch fields. Findable
- G3 existing behaviour: what a published row holds and its allow-listed types (enum, id, int, number, bool, time, version) and string shape. The publisher is the operator's script `publish-stats.sh`, outside the engine; searched the repository for `publish-stats` and found it only in the batch-queue notes and site pages, and CST-B9 and CST-B11 state rows and privacy for sinks only in part. Owning capability: central run stats (CST). Findable
- G4 spec gap: the privacy rule of the aggregate file (every string an id, an enum seen in the rows or a fixed word; no path, user name or free text) and the format/rule-set naming. Searched for "free text" and "no text": CST-B5 covers rows, not a derived file. Owning capability: central run stats (CST). Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
