The two diagram-renewal tests of `author verify` pass on every shard of the pipeline, and when the generated-tests rung is skipped the verification's report says why in a field a person and a test can read (issue: #503; related #469, #380)

Ready (2026-12-07), small. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any package and proven with the engine's own tests; the engine names no workflow. This is a test-stability fault found in CI, and it may be a fault of the engine and not of the tests.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: the spec behaviours SCF-B16, SCF-B27, SCF-AC12 and SCF-AC13 (`author verify` renews the diagram at rung 10 and only there), and PKG-B15 to PKG-B17 (a load always reads the package's current source).

## Measured

- Two tests of `plugins/tempergraph/engine/tests/test_verify_renews_diagram.py` have failed once each on a CI shard and passed on a re-run: `test_only_the_diagram_is_stale_and_rung_four_passes` (CI run 47662410020, twice, shard "suite (3.11, 1/3)", job 146127388960: `assert 'skipped' == 'passed'` at line 141) and `test_a_shape_change_is_renewed_by_the_verification` (CI run 47657212066, shard "suite (3.11, 2/3)", job 146106308212). The `main` pipeline on commit 38c12ec26 had a failed job in one run and a green one on b9f55c073. Locally both pass.
- Both tests verify a package, swap the order of its two units in `workflow/<module>/__init__.py` (`['draft', 'polish']` to `['polish', 'draft']`, the same number of bytes) and in `blueprint.json`, and verify again in the same process.
- The rung is "skipped" by design when an earlier rung fails: `author/verify.py` sets every rung to `skipped` first and `run()` stops the ladder at the first failed rung, with the note "an earlier rung failed" (line 342). The test of 47662410020 prints no rungs, so its log does not say which rung failed.
- The log of 47657212066 does say. Its rung 2 `compare` failed with `blueprint-difference`: "the order differs: blueprint ['polish', 'draft'], workflow ['draft', 'polish']". Rungs 3 to 7 then read "skipped", "an earlier rung failed". So the second verification loaded the OLD declaration after the file had been rewritten.
- How shards are formed: `ci.yml` runs `python -m pytest --shard K/3 --durations=20` on Python 3.11 and 3.12; `conftest.py` (`pytest_collection_modifyitems`) keeps every third test in the order of the node ids, and `pytest-xdist` spreads the share over workers, each worker one long-lived process that runs many tests (`[gw1]` in both logs). What a shard sends to a worker before these tests differs from a local run.
- A package is loaded by `package/importer.py` (`import_entry`: purges `sys.modules`, `invalidate_caches()`, `sys.dont_write_bytecode` while importing). The test's folder is a fresh `tmp_path`, so no folder is shared between tests.

Hypothesis (not proven): the second load reads stale source or stale bytecode of the declaration, because the rewrite keeps the file's size and may fall within the same second as the first compile (Python's bytecode check compares the source's whole-second modification time and size), and something wrote a `__pycache__` beside the declaration after the first verification (the rung "generated_tests" runs the package's own fixtures, or a process outside `import_entry` imports it). This fits: only these two tests, which swap equal-length names; flaky; only under a fast machine; the loaded order is the old one. It would be disproved by a reproduction in which the second load reads the new text, or in which no `__pycache__` or cached module exists for the package at the second load; then the next suspects are a module left in `sys.modules` by a test that ran earlier on the same worker, and `_FINDER.roots` kept by another test.

## Acceptance criteria

1. The cause of the skipped rung on a shard is found and stated in the run's documents with evidence from a reproduction (a run of the shard's own order, or a fixture that forces the condition); the request does not say what the fix is.
2. Both tests pass on every shard of the pipeline's own distribution: the shard that failed, run in its order, 20 times in a row with no failure.
3. When the generated-tests rung is skipped, the verification's report (the `--json` document and the person's text) says why in a field of the rung that names the rung that stopped the ladder and its finding code, so a future skip is diagnosed from the log alone; a test reads that field.
4. No test is deleted, marked flaky, retried, loosened or made to sleep to get there, and no other test's result changes.

The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_verify_renews_diagram.py tests/test_scaffold.py tests/test_package_importer.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- Reproduce first: list the node ids of the failing shard (`python -m pytest --shard 1/3 --collect-only -q`), then run the same ids in the same order with `-p xdist -n 4 --dist load` (and `-n 0`) 20 times, `pytest-randomly` not used. If the run cannot start a shard in its allowed commands, run the two tests together with the tests that come before them in the shard's order, 20 times.
- Force the suspected condition in a fixture: rewrite the declaration in the same second with the same size after a first load and read what the second load returns.
- Whatever the cause, show the stopped rung in the report (criterion 3) so the next skip needs no reproduction. The tests' assertion messages print the rungs, as the sibling tests already do.

## Out of scope

The diagram's timestamps (#469); the other flaky test under load (#380); any change to how the CI shards are formed or how many run; a retry of failed shards.

Likely files: `plugins/tempergraph/engine/src/tempergraph/author/verify.py`, `package/importer.py`, `package/loader.py`, `package/selftest.py`, `tests/test_verify_renews_diagram.py`, the spec of `author verify` (SCF) if the report gains a field, engine tests; the version files and one change note.

Must not run beside: a request that edits `author/verify.py` or `package/importer.py`. May run beside a package-only run and a request that edits only the command runner. Cost class: light.

After it lands: the two tests are watched over the next 10 pipelines on trunk and stated on #503; #503 is closed when none of them fails.

Order: slot 1, first after `l1b`.
