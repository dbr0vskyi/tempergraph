# An outside call is not started with less time than its source needs, and a call cut at its bound says why

Ready (2027-01-01), stream A (engine, confirmed), ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names none. Small to medium size, one run, target 20 USD.

Start note (operator, written by an agent; no decision of the owner is quoted except: on 2026-12-31 the owner asked that the engine issues observed and confirmed be fixed). Issue #763 and its comment of 2027-01-01. Evidence: the engine gives an outside source `min(bound_s, seconds left - max(minimum start, 1.25 x the command's recorded duration on the machine))` (`run/outside.py` `_bound`, OCR-B7). When the machine's recorded duration is long, the source is given less time than it usually needs, the call is cut just before it answers, the source's CI run is cancelled, and the same command then runs on the machine, which is slower still and makes the recorded duration longer. On 2027-01-01 three calls of the declared source `ci-suite` (declared `bound_s` 5400) were cut at 2,135 to 2,137 seconds: thread `temperspec/op2` 09:30Z (CI run 53119662397, cancelled), `temperspec/rd1` 14:08Z (53149552379, cancelled), `temperspec/op2` 15:23Z (53158296777, cancelled). Finished runs of the same source took 27 to 48 minutes. Each cut put a whole engine suite on the machine (one took 1 h 30 min), and the machine's one command turn made two other runs wait behind it for up to 2 h.

Known to bear on it, read before the plan: #763 with its comments, #698, #535, #751; the spec that holds OCR-B7 to OCR-B18 (`outside-command-results`) and the spec of outside sources (`outside-source-origin`, OSO); the command turn's spec (the turn a local run waits for); `run/outside.py` (`_bound`, the call and its record), where the command's recorded duration comes from, and the check record that `logs --kind check` prints.

## Acceptance criteria

1. The engine does not start an outside call with less time than its source usually needs to answer. When the check's limit leaves room for the source's usual time and the local run that may follow, the source is given its usual time (never more than its declared bound); when it does not, the command runs on the machine at once and no outside time is spent. How the source's usual time is known (from the source's own answered calls or otherwise) and what holds when none is known yet is stated in the spec of OCR-B7.
2. A longer recorded duration of the command on the machine does not by itself shorten the time given to the source below its usual time, while the check's limit leaves room for both.
3. A call that ends at its bound says so in the check's record with the bound it was given, the source's usual time (or that none is known) and the seconds the source used; `logs --kind check` shows these three numbers.
4. Tests, model-free, with a stand-in source, each failing at the base: a source whose usual time is above the time the old rule would give and the check's limit holds both (given its usual time, answers); the same with a check limit too short for both (no call, local run at once, the record says why); a source with no known usual time (the rule the spec states); a call cut at its bound (the record of criterion 3).
5. No number appears in code without a spec behaviour that names it; every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within the spec rule's size limit.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user: a check no longer throws away an outside answer that was minutes from its end and then runs the whole suite on the machine; the line stays within the limit the release-content rule sets.

Verify: the repository's declared commands for the engine, each whole-suite command written exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; `ruff check src tests`; `mypy` on the changed source files.

## Out of scope

The CI source program in `.github/` (naming failing tests and answering when its own jobs end is #698, request `s6`), the declared `bound_s` value, the command turn's order, how a failing answer is compared with the base.

Must not run beside: `s6` (it changes the CI source's answer, which this run reads). op2 (live) changes resume, stop and run settings; if this run must change the same files, it says so in the plan.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/run/outside.py`, the check record and its printer for `logs --kind check`, their tests, `../docs/specs/outside-command-results.spec.md`, the changelog file.
