# Hand-off: ss1

## Problem

The task asks for a command that rebuilds one deterministic file of run statistics from the rows published on the stats branch alone, with the counting rules written down and a strict refusal of rows it does not know. No spec stated a derived aggregate of published rows, how a thread is counted across segments and versions, what the aggregator reads from a published row, or what keeps a derived file free of text. Discovery wrote two specs and one decision record for them; the one fact it could not read is the field names of the published rows, because their publisher and allow-list are outside the repository.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md` (RSA-B1 to RSA-B3, RSA-B8, RSA-B9, RSA-B16 to RSA-B18) and `plugins/tempergraph/docs/specs/published-run-rows.spec.md` (PRR-B5 to PRR-B11, the strict refusal)
- G2: `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md` (RSA-B4 to RSA-B7, RSA-B10 to RSA-B14) and the decision record `plugins/tempergraph/docs/adr/a-run-is-a-thread-counted-under-the-versions-of-its-first-segment.adr.md`, which holds the rule chosen and the reason
- G3: `plugins/tempergraph/docs/specs/published-run-rows.spec.md` (PRR-B1 to PRR-B4, PRR-B6 to PRR-B9). It states what the aggregator reads and accepts, by meaning, and does not copy the publisher's allow-list: `publish-stats.sh` is in no file of the repository (searched for `publish-stats`, `runs.jsonl`, `answered`, `caller_kind`), so the field names are the plan's first row
- G4: `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md` (RSA-B15 to RSA-B17) and `plugins/tempergraph/docs/specs/published-run-rows.spec.md` (PRR-B3, PRR-B9)

## Uncertainties closed

- U1: Assumed: the three terms are defined on the facts a row gives, not on field names. Finished without an operator's stop is a last segment that ended with exit code 0 and no segment that ended with exit code 4 for the reason `person` or `stopped_by_request` (RSA-B10; read in `plugins/tempergraph/docs/specs/runs-without-a-final-exit.spec.md` SIL-B27, `plugins/tempergraph/docs/specs/run-control.spec.md` RCT-B7, `plugins/tempergraph/engine/src/tempergraph/run/runner.py` lines 329 and 650-661; the engine gives exit code 4 to other stop reasons too, lines 73 and 787-789, so the code alone names no operator). No operator answer is no row that records a decision at a pause that started its segment from a caller other than the engine (RSA-B11; `runner.py` lines 1518-1549, where an engine re-open or an applied deadline holds no `answered`; PRV-B11). Friction is the counters a row gives for the steps its segment reached (RSA-B13; the engine's counters are in `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` lines 681-693). If wrong: a fact PRR-B2 lists that the published rows do not give makes the figure that rests on it impossible from the rows alone (most at risk: the steps a segment reached, for the denominators of RSA-B13; the running time of RSA-B14; the exit reason of RSA-B10); the plan's first row finds out and the owner is asked whether the publisher's allow-list changes, which the task leaves out of scope
- U2: Answered: criterion 5 of the task says a thread is one run (`batch-queue/tasks/ss1-aggregate-from-published-rows.md` line 29), so every denominator counts threads (RSA-B4, RSA-B9); a run reached a step when one of its rows gives the step (RSA-B13)
- U3: Assumed: the engine counts a cause per segment on the segment's own version for its loop (`plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md` CRV-B2; `plugins/tempergraph/engine/src/tempergraph/improve/rates.py` lines 60-119), and that stays; the aggregate counts a cause per thread, as answers of the cause per run (RSA-B5, RSA-B12), chosen under criterion 5 with the reason in the decision record. If wrong: the aggregate counts per segment and RSA-B5, RSA-B12 and the record change; every per-version cell is rebuilt and no figure of the group of all runs moves
- U4: Assumed: the first segment, the one with the lowest number among a thread's rows, decides both versions, and a thread is in one group of each kind (RSA-B5; the record). If wrong: the last segment or each segment decides, RSA-B5 and RSA-AC3 change, and every per-version cell is rebuilt; the group of all runs does not change
- U5: Assumed: a segment is a machine, a thread id and a segment number; copies that agree in every fact read count once (PRR-B4) and copies that differ are refused (PRR-B5). The nearest rule keeps differing copies and lists them with no winner (`plugins/tempergraph/docs/specs/central-run-stats.spec.md` CST-B14, line 121), which would double count in a total. If wrong: a re-published segment with changed content stops the build until a winner rule (for example the latest end time) is written into PRR-B5
- U6: Assumed: the window of the last 20 runs is taken over all runs and never inside a version (RSA-B7); read as parallel groups in criterion 2 (`batch-queue/tasks/ss1-aggregate-from-published-rows.md` line 26) and as separate views in `batch-queue/tasks/ss3-site-friction-and-versions.md` line 22, though no document says it. A run's place is the end of its first segment, not its start, because the only time a row is known to give is its end (`ended_at`, task line 37). If wrong: a run at the edge of the window may differ from a start-time ordering, and RSA-B7 changes
- U10: Assumed: the commit id is an input the caller gives (RSA-B17, RSA-B18); the aggregator runs no git and reads no `.git` folder, so criterion 1's no-network and no-clock rule holds and criterion 5's stated commit is met by what the operator passes. If wrong: the id is read from the checkout and RSA-B17 changes; nothing else does

## Changed documents

- `plugins/tempergraph/docs/specs/published-run-rows.spec.md`: new
- `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md`: new
- `plugins/tempergraph/docs/adr/a-run-is-a-thread-counted-under-the-versions-of-its-first-segment.adr.md`: new
- `plugins/tempergraph/docs/specs/overview.spec.md`: two lines added to the Purpose's list of component specs, which the engine suite requires (`plugins/tempergraph/engine/tests/test_spec_form.py` lines 83-87). Collateral, reported: the spec stood 65 bytes under its 30,720-byte budget, so the descriptions of six other lines of that list (PBD, ICAP, the two ALN lines, LFS and the SRV line of review-repeats) were shortened by 219 bytes; no name, id, behaviour or criterion changed, and no test reads those words

## Decisions

- The triage note lists no owner decision, so none was asked and none took a default. The prompt held no conversation value and no owner answers; no `Blocks` row and no owner decision waited on either.
- The two specs and the record are in the engine's documents folders: the repository keeps every spec under a plugin's docs, the capability list reads them there, and the engine's suite checks them (three-letter prefix, named by the overview, size). Assumption A1 holds for code: no engine source, skill or test changes and no behaviour of an existing spec changes; the script and its counting-rules document stay outside the engine.
- A thread is one run, its versions are those of its first published segment, and a cause is counted per thread, not per segment (the decision record; criterion 5 asks for the rule and the reason).
- The "whole set" of criterion 2 is the group of all runs (RSA-B8) together with the source facts of RSA-B17; the windows are all runs and the last 20 runs, and a version is never windowed.
- The file holds each figure's count and denominator (RSA-B9). Rates and the 90% Wilson interval are not written into a behaviour: the task says the file may hold both and leaves the display rule to the page.
- The engine holds two row shapes and the published rows are neither: the stats row (`plugins/tempergraph/engine/src/tempergraph/observe/rows.py` lines 161-243) and the ledger's `run_segment` row (`runner.py` lines 524-533, whose `cost` comes from thread state and whose `supervision` is the thread's record so far). The published rows carry `answered` and `budgets[]`, which neither holds. So whether a published cost or running time is per segment or for the thread so far is not read; RSA-B6 states both rules and the format's own declaration decides which figure follows which.

## Inferred behaviours

- PRR-B5: not asked; the nearest rule is CST-B14 (`plugins/tempergraph/docs/specs/central-run-stats.spec.md` line 121), which keeps differing copies and lists them; a total cannot keep both
- PRR-B7, PRR-B8: criterion 3 asks for a refusal of a row without a field it needs; the null rule is read from `person_wait_s` being null on every row (`batch-queue/tasks/ss1-aggregate-from-published-rows.md` line 18) and from `plugins/tempergraph/engine/src/tempergraph/observe/rows.py` lines 237-239, where a figure with nothing measured is null
- PRR-B2, PRR-B7: the exit reason is a fact only for exit code 4, because an ordinary exit carries an empty reason (`plugins/tempergraph/engine/src/tempergraph/run/runner.py` lines 77-79) and only a stop needs it to be classed (RSA-B10)
- PRR-B9: the 80-character and character-set bounds are the publisher's, stated in `batch-queue/tasks/ss1-aggregate-from-published-rows.md` line 21; the refusal of a text that begins with a slash is added as a path guard
- RSA-B6: the sum for a figure of one segment is read in `plugins/tempergraph/engine/src/tempergraph/observe/rows.py` lines 161-243 (cost and running time of one segment); criterion 5 asks only for the largest value of a cumulative counter
- RSA-B7: the order by the end of a run's first segment and its tie-break by machine and thread id; the task's proposed design says first start (line 38) and rows are known to give an end time (line 37)
- RSA-B10: the reasons `person` and `stopped_by_request` are read in SIL-B27, RCT-B7 and `plugins/tempergraph/engine/src/tempergraph/run/runner.py` lines 329 and 650-661
- RSA-B11: the exclusion of the engine's own re-opens is read in `runner.py` lines 1527 and 1543 and in PRV-B11
- RSA-B14: a run with a null anywhere is unmeasured and its cost is the estimated cost, else the reported cost, as CST-B15 chooses for a run's cost (`plugins/tempergraph/docs/specs/central-run-stats.spec.md` line 128)
- RSA-B15: no machine's or thread's name in the file, from decision 3 of D44 (`batch-queue/HANDOVER.md` line 309: the aggregate itself carries none) and `batch-queue/tasks/ss2-site-run-statistics-page.md` line 34
- RSA-B18: the refusal of a commit id that is not hexadecimal keeps the one string that comes from outside the rows free of text; no document states it

## Open questions

- None

## Left to the plan

- First row of the plan: read a sample of `accumulated/runs.jsonl` of the stats branch (a local branch of this clone or a fetch made outside the command) and map each fact of PRR-B2 to a field, and each figure to "thread so far" or "segment alone" (RSA-B6). If the rows give no steps reached for each segment, no running time, no exit reason on a stopped segment or no caller kind, the figure that rests on it cannot be built from the rows and the task's premise fails: the plan ends blocked and asks the owner, because changing the publisher's allow-list is out of scope
- U7 (Detail): the form of numbers: decimal places (CRV-B5 rounds a rate to three places), the order of keys, indentation, the final newline and the encoding, so that RSA-B1 holds on every machine
- U8 (Detail): the script's name and folder, the test file's path, the name of the aggregate's format and of its rule set, and the name of the counting-rules document
- U9 (Detail): the exit code and the message form of a refusal (CON-B13 gives exit 2 to a refusal that creates nothing), and the name of the option that carries the commit id
- The counting-rules document beside the command: each rule as a short statement that names its RSA id, the mapping of facts to fields, the overlap of friction kinds (a total over kinds is a ranking, not an event count), what the rows do not hold (hand fixes, lines changed, a person's share of answers), the reason (the decision record), and the pipeline order (publish the stats branch, regenerate and commit with the landing, the stage merge deploys; `batch-queue/HANDOVER.md` lines 312 and 558-562)
- The decision of an answer: whether "by decision" uses the full word (for example `back:a`) or the word before the colon; the published rows decide
- Empty and first-time states with no behaviour written: an empty rows file, a checkout with no `accumulated/runs.jsonl`, a missing output folder, blank lines and lines that are not JSON objects (PRR-B10 reports a line)
- Writing the file atomically (a temporary name, then a rename), so a reader never sees half a file and PRR-B11 holds; two builds at once on one output path
- Comparing end times as instants (offsets), and a time with no offset
- A thread whose first segment was never published counts under its earliest published segment (the record's A1): a data-quality note in the document, not a behaviour
- Whether the file also holds rates and the 90% Wilson interval of the pooled windows (D44), and that the 10-run threshold is the page's; `batch-queue/tasks/ss2-site-run-statistics-page.md` lines 20-26 and `batch-queue/tasks/ss3-site-friction-and-versions.md` lines 20-26 read the file, so the fields they need must be in it and named in the document
- Where the script's tests run: `.github/workflows/ci.yml` lines 34-35 and 70 run ruff, mypy and pytest in the engine folder only, and `tempergraph.commands.json` allows `python -m pytest`, `ruff check`, `ruff format --check` and `mypy`; a test file outside the engine runs only if a job names it
- The engine suite's checks of the two new specs (`plugins/tempergraph/engine/tests/test_spec_form.py`, `test_spec_budget.py`) run in CI; the specs were written to pass them (three-letter prefixes, named by the overview, no workflow named)
- `.claude/rules/site.md`: a line that `site/data/run-stats.json` is written by the script and never edited by hand
- The index row of the decision record in `plugins/tempergraph/docs/adr/README.md` is the operator's landing step (`batch-queue/HANDOVER.md` line 36), not this run's
- After landing, the operator's comparison with the prototype (47 of 65, 15 of 65, 2.2 per run) explains each difference by a rule: no operator answer here is an answer record, the prototype's "no recorded touch" is a touch; the last 20 runs are placed by the end of their first segment

## Reach

- `plugins/tempergraph/engine/src/tempergraph/observe/rows.py` (lines 161-243, 269-280): the engine's stats row of one segment; per-segment cost, running time and repeats, and the supervision fields of the thread so far
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 524-533, 650-666, 1518-1585): the ledger's `run_segment` row, a person's stop (exit code 4, reason `person`, no segment of its own) and the decision row with its `answered` facts
- `plugins/tempergraph/engine/src/tempergraph/run/supervision.py` (lines 36-107): builds the thread's record so far from every segment's intervention rows, so its counters are cumulative
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 681-693): the counters per unit (retries, loops) that a friction figure per step and kind reads
- `plugins/tempergraph/engine/src/tempergraph/observe/sinks.py` (lines 36-49): the engine's own allow-list of sink fields; the nearest list the repository holds, and not the publisher's
- `plugins/tempergraph/engine/src/tempergraph/improve/rates.py` (lines 60-119, 140-149): the per-segment counting and the rate rounding of CRV-B2 and CRV-B5, which the aggregate does not follow for versions
- `site/build.py` (lines 69, 406-409, 532): reads the pages of `site/`, counts `plugins/*/docs/specs/*.spec.md` for a tile, copies `site/assets`; nothing reads `site/data/` yet

## Reading list

- `plugins/tempergraph/docs/specs/published-run-rows.spec.md` (PRR-B1 to PRR-B11): what the aggregator reads, tells apart and refuses
- `plugins/tempergraph/docs/specs/run-statistics-aggregate.spec.md` (RSA-B1 to RSA-B18): the counting rules, groups, figures and the file
- `plugins/tempergraph/docs/adr/a-run-is-a-thread-counted-under-the-versions-of-its-first-segment.adr.md` (Decision, Decision rationale, Risks, Assumptions): the reason for the counting rule, for the document beside the command
- `docs/tasks/ss1.triage.md` (A1 to A4, U7 to U9): the assumptions and the Detail rows the plan settles
- `batch-queue/tasks/ss1-aggregate-from-published-rows.md` (lines 13-21, 23-29, 35-40, 50-54): the measured facts of the published rows, the criteria and the landing steps
- `batch-queue/tasks/ss2-site-run-statistics-page.md` (lines 20-26): the figures the page reads from the file
- `batch-queue/tasks/ss3-site-friction-and-versions.md` (lines 20-26): the per-version and friction views that read the file
- `batch-queue/tasks/ss4-engine-verb-exports-run-aggregate.md` (lines 21-27): the verb that later replaces the script and must give the same figures
- `batch-queue/HANDOVER.md` (lines 301-312, 558-562): decision D44 and the pipeline order
- `plugins/tempergraph/engine/src/tempergraph/observe/rows.py` (lines 161-243, 269-280): which fields of a row are per segment and which are for the thread so far
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 524-533, 650-666, 1518-1585): the ledger row, the person's stop and the decision row
- `plugins/tempergraph/engine/src/tempergraph/run/supervision.py` (lines 36-107): the cumulative supervision record
- `plugins/tempergraph/engine/src/tempergraph/improve/rates.py` (lines 60-119, 140-149): the per-segment precedent and the three-place rounding
- `plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md` (CRV-B2, CRV-B5, CRV-B7): the precedent the record weighs
- `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST-B9, CST-B11, CST-B14, CST-B15): sink rows, their privacy and the engine's own reader
- `plugins/tempergraph/engine/tests/test_spec_form.py` (lines 15-88): the form checks the two new specs pass in CI
- `site/build.py` (lines 69, 406-409, 532): how the site build treats files under `site/`
- `.claude/rules/site.md` (lines 9-23, 53-56): the rules for work under `site/`
- `tempergraph.commands.json` (lines 3-11): the verification commands a plan may name
- `.github/workflows/ci.yml` (lines 34-35, 70): what CI runs over the engine folder
