# An outside source's usual time grows after a call cut at its bound, a source the check's limit can never hold is named before any spend, and a started source is never told it has no time

Ready (2027-01-02), stream B slot (engine, confirmed at the landing review of `ob1`; its reading steps run on `antigravity`), ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names none. Small, one run, target 15 USD.

Start note (operator, written by an agent; no decision of the owner is quoted except: on 2026-12-31 the owner asked that the engine issues observed and confirmed be fixed). Issue #787, filed from the landing review of `temperspec/ob1` (#763, landed at `9500cf239`). The rules ob1 wrote hold as written (`outside-source-seconds.spec.md`, OSS-B1 to OSS-B4, and OCR-B7 in the same file). Three gaps follow from them, each confirmed by reading `run/outside.py` and `run/recorded.py` at `9500cf239`. First, a call ended at its bound leaves no answered row, so the usual time, read only from answered rows, never grows. Second, with no usual time known the source is given its declared bound, and a check's limit below that bound leaves every call `not asked`, `no room`, so the source is never called and never learns its time: the repository's `ci-suite` declares `bound_s` 5400 and the default check limit is 1800 s. Third, the seconds told to a started source are the whole seconds of its bound, so a usual time under one second tells it `0`.

Known to bear on it, read before the plan: #787, #763 and its result comment; `outside-source-seconds.spec.md` (OSS) and `outside-command-results.spec.md` (OCR-B5 to OCR-B18); `outside-source-origin.spec.md` (OSO-B9, the base layout and its seconds); the check preview's spec (CHK-B17 and the spec that owns the preview's lines); `command-limit-from-recorded-durations.spec.md` (CLRD); `run/outside.py`, `run/recorded.py` (`usual_time`), `run/checks.py` (the preview and the call), and the check record that `logs --kind check` prints.

## Acceptance criteria

1. A call of a source ended at its bound counts toward that source's usual time for the same command, so that a later call of the same source and command is given more than the cut call was, never more than the declared bound. How much more, and how the cut call's seconds enter the usual time, is stated in the spec of OSS-B1.
2. When no usual time of a source is known and the check's limit cannot hold the seconds the source would be given, the check preview says so before any spend: it names the source and the command, says that the call will be left `not asked` under this limit, and names the limit that would let it be asked. The call's record carries the same reason it carries today.
3. A source that starts is never told it has fewer than one whole second, and never told more seconds than it is given.
4. Tests, model-free, with a stand-in source, each failing at the base: a call cut at its bound followed by a call of the same source and command that is given more; a source with a declared bound above the check's limit and no usual time, named by the preview; a usual time under one second.
5. No number appears in code without a spec behaviour that names it; every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within the spec rule's size limit.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user: an outside source that was once cut learns to wait longer, and the check preview tells you when a source can never be asked under your limit; the line stays within the limit the release-content rule sets.

Verify: the repository's declared commands for the engine, each whole-suite command written exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; `ruff check src tests`; `mypy` on the changed source files.

## Out of scope

The CI source program in `.github/` (request `s6`, landing), the declared `bound_s` value, the default check limit, the command turn's order, how a failing answer is compared with the base.

Must not run beside: a run that edits `run/outside.py`, `run/recorded.py` or the check preview in `run/checks.py`. It edits none of `run/runner.py`, `run/nodes.py`, `cli/main.py` or `improve/*.py`, so it may run beside `sg3` and `tw1`; if the plan finds it must edit one of them, it says so in the plan.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/run/outside.py`, `src/tempergraph/run/recorded.py`, `src/tempergraph/run/checks.py` (the preview), their tests, `../docs/specs/outside-source-seconds.spec.md`, the changelog file.
