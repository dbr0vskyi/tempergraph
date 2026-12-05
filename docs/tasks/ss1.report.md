# Code report: ss1

## Verification

- Phase 1 (`python -m pytest site/tests/test_run_stats.py`): passed, 23 tests (rows 1.1, 1.2).
- Phase 2 (same file): passed, 40 tests (rows 2.1, 2.2).
- Phase 3 (same file, with `test_ac5_committed_file_names_its_source_and_its_document` deselected): passed, 48 tests (rows 3.1, 3.2, 3.3). The deselected test fails until row 3.4 is done, because `site/data/run-stats.json` does not exist yet.
- `python -m pytest site/tests/test_run_stats.py`, `ruff check site/tools/run_stats.py site/tests/test_run_stats.py` and `mypy site/tools/run_stats.py`: run once through the check preview, see the end of this report for what it showed. The gate runs them itself.

The field mapping the plan asks for in row 1.1 comes from a sample of `accumulated/runs.jsonl` on `origin/dbr0vskyi/stats` (269 rows, read with read-only git). Every fact of PRR-B2 is there: `machine`, `thread_id`, `segment`, `engine_version`, `workflow_version`, `ended_at`, `exit_code`, `reason`, `answered{caller_kind,cause,decision,unit}`, `budgets[{unit,counter,used}]`, `by_unit`, `estimated_cost_usd`, `reported_cost_usd` and `wall_s`. So the plan's stop condition (a missing fact) did not occur. The table is at the top of `site/tools/run_stats.py` and in `site/tools/run-stats-counting-rules.md`.

## Deviations

- Row 3.4 is not done and stays unmarked: the plan is `in-progress`, not `completed`. The row says to run `python site/tools/run_stats.py <rows file> --commit <stats-branch tip> --out site/data/run-stats.json`. In this session the shell refuses that command (it runs only the declared test, lint and type commands and read-only git), and a redirection to copy the rows is refused too. I did not write `site/data/run-stats.json` by hand, as the row forbids. A person must run, from the repository root:
  1. `git show origin/dbr0vskyi/stats:accumulated/runs.jsonl > /tmp/stats-rows.jsonl` (the tip of that branch in this clone is `1c2ea043d665818144014d2420ef3f7eba8910b3`; the local branch `dbr0vskyi/stats` holds another layout and no `accumulated/runs.jsonl`),
  2. `python site/tools/run_stats.py /tmp/stats-rows.jsonl --commit <the tip id of the stats branch at landing> --out site/data/run-stats.json`.
  I could not run the script on the real rows, so I have not seen whether they all pass its refusals. A search showed every one of the 269 rows has `wall_s` and both cost keys.
- A second visit tried `python site/tools/run_stats.py --help` and the shell denied it (no approval surface), so row 3.4 was still not built, the plan stays `in-progress` and no row was marked that is not built. Writing the JSON by hand, or running the script through a test, would go around both the row ("never by hand") and the denial, so neither was done. No verification command was run through the preview on this visit: it stops at the row check while row 3.4 is open.
- Because of row 3.4, `test_ac5_committed_file_names_its_source_and_its_document` (AC 5, the committed file and its document) fails now. It is not skipped and not weakened. The command `python -m pytest site/tests/test_run_stats.py` therefore fails at the gate until the file is committed.
- Row 3.1 is marked: the tests of the row are in the file. One of them (above) cannot pass before row 3.4.
- Row 1.1, PRR-AC2: the plan asks that "the same bytes" are shown in phase 1. Phase 1 shows it on the rows read (the segments are equal and the marker is in none of them); the bytes of the written file are shown in phase 3 (`test_prr_ac2_marker_in_an_unread_field_gives_the_same_bytes`), because the file is written by phase 3's code.
- The script's `main` in phase 1 called `build` and `write_output` before they existed (phase 1 tests ran only the refusal paths); they were added in phases 2 and 3.
- Facts the plan left to the sample, settled as follows. The step a counter belongs to is `budgets[].unit`; a kind of counter is `budgets[].counter` (its `cause` is not read). Steps reached are the keys of `by_unit` and the units of `budgets`. A row that gives one step and one kind twice takes the larger value. A row without `by_unit` or `budgets` reaches no step (the real rows leave them out when nothing ran). The exit reason is the row's `reason`, read only for exit code 4. The key of each cost and `wall_s` must be present (null is unmeasured).
- Not done, outside the plan's rows and left to a person as the plan says: the line in `.claude/rules/site.md`, the index row in `plugins/tempergraph/docs/adr/README.md`, a CI job for `site/tests`, and the comparison with the prototype.

Specs read for step 7: none beyond the two specs in the plan. The script is new, outside the engine, and no engine source, test or spec changed, so no spec outside the plan's front matter is made false.
