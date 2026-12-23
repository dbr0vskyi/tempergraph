# Code report: pa1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py::test_lop_ac1_a_dev_run_with_no_level_proposes_once_a_day` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py::test_prp_ac17_record_and_file_switch_proposing_off` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py::test_lop_ac2_a_day_without_room_starts_no_proposer` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py::test_lop_ac8_attention_lists_the_loops_waiting_proposals` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py::test_imd_ac11_the_report_counts_why_the_loop_proposed_nothing` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py::test_lop_ac4_a_trial_with_no_reviewed_case_is_refused_and_opens_nothing` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py::test_lop_ac1_a_dev_run_with_no_level_proposes_once_a_day` |
| AC 8 | done | The criterion is about the spec files, which no command that a user or a caller runs reads, so no test through a public entry point exists. |

## Verification

The phases and this visit ran the test files their rows name; the whole suites and the full verification commands are left to the final run.

- `cd plugins/tempergraph/engine && python -m pytest`: not run whole by a phase. Phase 1 ran `test_loop_own_proposals.py`, `test_autonomy.py`, `test_loop_filing_state.py`, `test_pr_later.py`, `test_pr_state.py`, `test_loop_hold_failure.py`, `test_proposals.py` and `test_grader_trial_case_set.py`, all passed (the last two before a final import-order and test-comment edit). Phase 2 ran `test_loop_own_proposals.py` and `test_proposals.py`, 73 passed. Phase 3 ran `test_loop_own_proposals.py` and `test_loop_report_reads.py`, passed. This visit ran `test_loop_own_proposals.py`, 34 passed.
- `cd plugins/temperspec-tgraph && python -m pytest`: not run whole by a phase. Phase 1 ran `tests/test_loop_filing.py` and `tests/test_delivery_runs.py`, 18 passed in 952 s (not timed at the base).
- `cd plugins/tempergraph/engine && ruff check src tests`: clean in this visit.
- `cd plugins/tempergraph/engine && mypy`: phase 2 saw it fail in `trials.py` after the phase 1 cap arithmetic and added a type annotation.
- `python .github/check-versions.py --base origin/main --head HEAD`: not run by a phase. The preview of this visit saw it exit 1, as at the run's base commit.

## Deviations

- `check-versions.py` already exits 1 at the run's base commit. The preview compared exit codes only, so its messages were not read and whether the change adds one is not known from the run.
- Phase 1: the completed marks were written as several small edits after the tests passed, not as one edit.
- Phase 1: the refused trial case of LOP-AC5 is asserted in the LOP-AC4 test with no reviewed case, not in the parametrized LOP-AC5 fixture.
- Phase 1: `autonomy.pick` now returns `(cluster, reason)`.
- Phase 2: each `proposals` entry of `attention` also holds `state`, which the text form of D8 prints and the field list of row 2.7 omits.
- Phase 2: the exit code test of LOP-AC7 adds a finding's fingerprint to the ticket before the drain, since a clean run has nothing to propose from.
- Phase 2: the cases with no `issue_repository` and with no git checkout use a stand-in `propose` that returns a drafted record, because validation and the proposer need both.
- Phase 2: a type annotation was added to `scored` in `trial_grader` (`trials.py`), where mypy failed.
- Join, `plugins/tempergraph/docs/adr/README.md` (row 3.6's file): the row of the replaced record `improvement-closes-through-measured-proposals` now says `replaced by` the new record, not `proposed`. Row 3.6 asked only for the new row.
- Join, `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (row 3.7's file): the release summary no longer says that no behaviour changes, and `release.upgrade` holds a step for `E0.13.0-10`. Row 3.7 asked only for the entry; `.github/check-versions.py` asks a step with a text for each breaking note of a raised version.
- Join, `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` (row 1.3's file): the LOP-AC2 test and the LOP-AC4 test of the refused trial now go through the hand-off and the drain of the loop child, not through `autonomy.act` with a hand-built ticket, so that AC 3 and AC 6 each have a test that starts where a caller does. `finished_run` takes the improvement mode.
- Specs outside the plan's front matter, searched for the commands, fields and messages of the changed files: `engine-cli.spec.md` (CLI-B6, CLI-B20), `loop-held-findings.spec.md` (HLF-B16), `loop-summary-and-review-retries.spec.md` (SIL-B62), `lost-runner-hand-over.spec.md` (LRH-B5), `pull-request-read.spec.md` (OUT-B31), `review-repeats.spec.md` (SRV-AC18), `loop-filing-state.spec.md` (LFS-AC4) and `proposal-case-isolation.spec.md` (PCI-B1, PCI-B7). None was found false.
