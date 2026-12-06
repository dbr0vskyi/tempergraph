# How can a run find the specs whose code it touched but did not edit, and check that it broke none of them?

## Problem statement

An outside analysis of tempergraph and temperspec (Gemini, shared by the owner on 2026-11-29) suggested, and its validation kept, a check that the modules a run touched do not contradict specs the run did not edit. The owner asked how it fits, how it could be built, what it would look like and what it would bring. The engine-side suggestions from the same review are answered in the engine's [research `tempering-curve-check-graduation-pause-briefs-and-cost-bounds`](../../../tempergraph/docs/research/tempering-curve-check-graduation-pause-briefs-and-cost-bounds.rsrch.md); this one belongs to the package, since the engine knows no spec format.

The unknown: which specs today's code gate shows the judge, which it misses, and whether a deterministic map from changed files to specs exists that could close the gap without a model.

## Sources consulted

| # | Source | Type | Where |
|---|---|---|---|
| S1 | The outcome criterion `ts-spec-sync` and its decision record | docs | `outcome.json` (final criteria); [ADR `ts-spec-sync`](../adr/ts-spec-sync.adr.md) |
| S2 | The code gate criteria `ts-code-aligned` and `ts-code-related` | docs | `outcome.json` (intermediate outcome of `code`); [code spec](../specs/code.spec.md) |
| S3 | What the code check lists as related specs | code | `workflow/temperspec/checks.py` (`_related`, line 497; evidence lines 647 to 654) |
| S4 | The code judge's reading rule | docs | `judges/code.md` |
| S5 | Tests carry criterion ids | docs, code | spec rule, `Acceptance criteria` ("A test that proves a criterion carries the criterion's id"); `checks.py` (`_links`, line 670, `ts-code-proof`) |
| S6 | Import reach of criterion-tagged tests in this repository's engine | measured | `ast` walk of `plugins/tempergraph/engine/tests/test_*.py` against `src/tempergraph/**/*.py` at `main` 472d1d43 |
| S7 | Code map with test reach, proposed for discovery | docs | [research `code-graph-tools-for-discovery`](code-graph-tools-for-discovery.rsrch.md); [research `spec-decision-and-discovery-formats`](spec-decision-and-discovery-formats.rsrch.md) |
| S8 | Judge blockers in the November loop logs | data | `/mnt/project-files/loop-assessment/*.txt` (project files, outside the repository): `judge_blocked:ts-code-related` on 2 runs |
| S9 | Test impact analysis: map each test to the source files it exercises, run the tests of changed files | other | Microsoft DevOps blog, https://devblogs.microsoft.com/devops/accelerated-continuous-testing-with-test-impact-analysis-part-3/ ; M. Fowler, "The Rise of Test Impact Analysis", https://martinfowler.com/articles/rise-test-impact-analysis.html ; Datadog, https://docs.datadoghq.com/tests/test_impact_analysis/how_it_works/ |
| S10 | Per-test coverage contexts | docs | coverage.py, "Measurement contexts" (`--cov-context=test` with pytest-cov), https://coverage.readthedocs.io/en/latest/contexts.html |

## Key findings

### F1 `ts-spec-sync` and `ts-code-related` already cover specs linked from edited specs and specs the plan names `confirmed`

`ts-spec-sync` (outcome gate, judged) compares each edited spec with the specs it links by id (S1). `ts-code-related` (code gate, judged) reads "related specs" against the changed code; the check lists them (S2). `_related` builds that list from two sources only: specs that an edited spec links by an id it does not define, and the specs the plan references (S3, line 497).

### F2 A spec whose code changed but which no edited spec links and no plan names is never shown `confirmed`

When the run edited no spec and has a plan, the list is the plan's specs; when there is no plan either, the evidence has no `Related specs` line at all (S3, lines 647 to 652). The quick lane plans nothing and edits no spec, so its code gate judges `ts-code-related` with an empty list; the judge can only find a broken spec by searching on its own, inside a reading budget (S4). A standard run that edits spec A and changes a module that spec B's behaviours describe also misses B unless A links B or the plan names it. That is the gap the suggestion names.

### F3 The repository already holds a deterministic map from tests to specs `confirmed`

Every test that proves a criterion carries the criterion's id, and the check `ts-code-proof` already reads those ids (S5). An id names exactly one spec. So "which specs does this test prove" is a lookup, with no model.

### F4 Direct imports of criterion-tagged tests reach most source modules, with a long tail of hub modules `supported`

Measured on this repository's engine (S6): 253 of 270 test files carry at least one criterion id. Their direct imports (`import tempergraph.x` and `from tempergraph.x import y`) reach 181 of 218 source modules (83%). A reached module is tested by criterion-tagged tests of a median of 4 spec prefixes, at the 90th percentile 20. Examples: `run/reserve.py` is reached only by tests of `BUD`; `observe/rows.py` by `CLI`, `CST`, `OBS` and `TCK`; `improve/proposals.py` by 13 prefixes; the hubs `run/runner.py` and `cli/main.py` by 50 and 35. The map is precise for leaf modules and too wide for hubs, so it needs ranking and a cap.

### F5 Per-test coverage gives the exact map, at the cost of a coverage run `supported`

Test impact analysis records, per test, the source files it executed and selects the tests of changed files (S9). For Python, coverage.py records the test as a dynamic context (`--cov-context=test`), so one covered run yields "file → tests that executed it" (S10). This removes the hub problem (a hub executed by every test is ranked by what the changed lines reached) but needs a coverage run per base commit and is language-specific; the import map works from source alone and is cheap.

### F6 The judge is the only line of defence today, and it has fired on this criterion `supported`

`ts-code-related` blocked the code gate on 2 of the November runs (S8), so the judge does find such breaks when it is shown the spec. Since F2 shows that in the quick lane it is shown none, the misses are by construction invisible in the logs.

## Conclusions

1. Extend the related-spec list with **specs of the touched code**: for each changed source file, the criterion-tagged tests that import it (or, where a coverage map exists, that executed it), the criterion ids those tests carry, and the specs that define them (F3, F4, F5). Mark each added spec with its reason, so the judge and a reader see why it is there. Rank by specificity (a spec reached through a leaf module before one reached only through a hub) and keep the list's existing cap of 40.

2. Add a deterministic check beside the judge: **the criterion tests of the specs of the touched code pass**. The code gate already runs the proof-table commands; the new check runs the tests found in conclusion 1 with the repository's declared test command (repository commands, `tempergraph.commands.json`) and fails naming each failing test with the criterion id it carries. This is graduation in the sense of the engine note: the mechanical part (a criterion's test now fails) becomes a check, and `ts-code-related` keeps the reading part (a behaviour the tests do not pin). A failing test serves `ts-code-related` and `ts-spec-sync`, so a failure goes back to the code step, as `ts-code-related` does today (ADR `ts-spec-sync`).

3. Use the import map first and coverage second. The import map needs only the parser the code map of [research `code-graph-tools-for-discovery`](code-graph-tools-for-discovery.rsrch.md) already proposes ("test reach"), so both can share one generated file. Coverage can come later as an option for repositories that declare a coverage command.

4. What it looks like. The code check's evidence gains reasons on the existing line:

   ```
   Edited specs: plugins/tempergraph/docs/specs/central-run-stats.spec.md
   Related specs: plugins/tempergraph/docs/specs/run-events.spec.md (linked by EVT-B15),
     plugins/tempergraph/docs/specs/observability-and-cost.spec.md (touched code: engine/src/tempergraph/observe/rows.py,
       tests/test_reports.py carries OBS-AC3, OBS-AC5),
     plugins/tempergraph/docs/specs/schedule-ticks-and-unattended-fires.spec.md (touched code: observe/rows.py,
       tests/test_schedule_run_records.py carries TCK-AC4)
   Criterion tests of touched code: 4 files, all passed
   ```

   and a failing run reads, at the code gate:

   ```
   FAIL ts-code-touched  tests/test_schedule_run_records.py (carries TCK-AC4)
        fix: the change to observe/rows.py drops schedule_id from the run row, which TCK-AC4's behaviour states
   ```

   (illustrative: the files, ids and the import map are real at `main` 472d1d43; the run and the failure are made up.)

5. Benefits: the quick lane gains a check where it now has none (F2); a contradiction with an unlinked spec is caught by a test the repository already has, at no model cost, before the judge reads anything; the judge is shown the specs that matter with their reasons, so its reading budget goes to them (S4); and a run that breaks an unlinked spec is sent back to the code step instead of reaching the pull request.

6. Proposed issue, `area: temperspec`: "Code gate: specs of the touched code, by criterion tests that import or execute the changed files, listed for `ts-code-related` and checked by running those tests". It depends on no engine change: the code check already runs commands and reads tests.

## Open questions

- Whether `ts-code-touched` should be a blocker or a warning in its first release: a test that already failed at the run's base would block every run in a repository with a red suite. Until answered: a warning, with a base run to tell new failures from old ones, as the engine's `environmental` flag does for checks.
- How far to follow imports: direct only (measured here), or one level of re-export through package `__init__` files. Direct imports already reach 83% of modules; deeper levels widen the hub tail.
- Repositories in other languages: the import map needs a parser per language; until one exists, such a repository gets only the coverage route or the judge.
