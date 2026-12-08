# Code report: rn1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_repository_releases.py::test_a_package_with_release_content_in_its_notes_gets_the_readable_body` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_release_content.py::test_an_entry_whose_line_or_group_is_missing_or_long_fails_naming_the_file_and_the_id` |
| AC 3 | done | `site/tests/test_release_posts.py::test_content_with_no_title_or_no_intro_is_reported` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_release_content_skill.py::test_a_code_span_no_note_states_fails_the_check_and_one_whose_spans_all_occur_passes` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_release_rewrite.py::test_the_rewrite_changes_only_the_body_of_the_named_release_to_the_body_the_tag_job_makes` |

## Verification

Phases ran in earlier visits of the code step, each marking its own rows; this visit joined them. Phase test runs, as the phase notes report them:

- Phase 1: `tests/test_release_content.py` and `tests/test_repository_versions.py` passed.
- Phase 2: `tests/test_repository_tags.py` and `tests/test_repository_releases.py` passed.
- Phase 3: `tests/test_repository_releases.py` and `tests/test_release_rewrite.py` passed.
- Phase 4: `site/tests/test_release_posts.py`, `site/tests/test_stats_page_site.py` and `tests/test_release_content_parity.py` passed.
- Phase 5: `tests/test_release_content_skill.py`, `test_release_content.py`, `test_shell_skills.py`, `test_repository_versions.py`, `test_source_rules.py`, `test_engine_identity.py` and `test_repository_tags.py` passed. `tests/live/test_release_content_live.py` was skipped (it needs `TEMPERGRAPH_LIVE=1`) and was not run live.

The plan's seven verification commands were run once, after the report, through `tempergraph self-check`; the gate runs them itself and its result is the evidence.

## Deviations

- `SKILL.md` of `release-content` (row 5.3) points at `tempergraph help <verb>` in step 1. The plan says the skill needs no `tempergraph <verb>` call, but `tests/test_shell_skills.py` requires every skill to hold at least one.
- The notes of 0.13.0 (row 5.5) use the surface `cli` and the kinds `added` and `behaviour`, because the notes schema has no `skill` surface and no `fixed` kind.
- The live check of row 5.2 (`tests/live/test_release_content_live.py`) is marked `live` and was not run in this session; it needs a signed-in `claude` and `TEMPERGRAPH_LIVE=1`.
- The first preview found nine `ruff` F811 errors in `tests/test_release_rewrite.py` (fixtures imported from `test_repository_releases.py`); fixed with `# noqa: F811` on the lines that take `host` and `remote`, as other test files of the engine do.
- Not in the plan: the three `stamp.json` files (`plugins/doc-refresh-tgraph`, `plugins/release-notes-tgraph`, `plugins/temperspec-tgraph`) held `engine_version` `0.12.0` while row 5.6 raises the engine to `0.13.0`, so `tests/test_version_places.py::test_a_package_is_stamped_on_the_new_engine` failed for all three at the gate (it passes at the base commit). The plan has no row for them, and the regeneration `tempergraph.regenerations.json` declares writes the stamps only after the code step. This visit changed the one field `engine_version` to `0.13.0` in each of the three files and nothing else of them (digests, entries, `stamped_at` stay as the last regeneration wrote them); the regeneration after the session writes them again in full. `tests/test_version_places.py` passes after the edit.
- The fourth failure of the gate's earlier full-suite run was `tests/test_spec_form.py::test_every_spec_follows_the_spec_rule`: the first line of RLC-B4 in `plugins/tempergraph/docs/specs/release-content.spec.md` read `SHALL NOT read …`, which the form check refuses (the word after `SHALL` is lower case). The line now reads `THE repository check SHALL leave the `line`, the `group` and the `release` of its notes unread.` The meaning of RLC-B4, its scenarios and RLC-AC4 are unchanged. `tests/test_spec_form.py` and `tests/test_spec_budget.py` pass (8 tests).
- An earlier visit's third preview ran past its time limit and was killed with no result; it is not a pass. The full suite is left to the gate.
- Phases 1 to 4 were already built and marked when an earlier visit began; the join visit built no row and wrote only the plan's status and this report.
- Sent back by `independent_review` (blocking finding 1): in `.github/check-versions.py` `content_problems` iterated `release.highlights` before testing its type, so a `null`, number or boolean value raised `TypeError` and aborted the check with a traceback. A test came first, `plugins/tempergraph/engine/tests/test_release_content.py::test_a_highlights_value_that_is_not_a_list_fails_naming_the_file_and_no_traceback` (RLC-AC6, AC 2; five shapes: null, number, boolean, text, object); it failed on null, number and boolean with the `TypeError`. The line now reads `highlights` once and iterates it only when it is a list; the fault `release has no highlight` that `consistency_problems` prints then names the file. `tests/test_release_content.py` and `tests/test_repository_versions.py` pass after the change. No plan row changed; both files are named by rows of the plan.
- The non-blocking finding 2 (`SKILL.md` line 20) is not changed: step 1 is one of "the steps below", so the rule and the steps agree.
- Specs read beyond the plan's front matter: none, since the change only stops a crash in a check the specs already say reports a missing highlight.
- Sent back by `ts-code-order` ("phase 4: a source file of the phase was changed before its test file was first written"): the run's history shows `site/build.py` changed in the commits `c8685d219` and `151be05e1` of the phase visits, next to `site/tests/test_release_posts.py` and `test_release_content_parity.py`, so the order of those writes cannot be changed by a later visit. This visit changed no source and no test file: all rows were already built and marked, and the plan status is `completed`. The non-blocking review findings 2 (`.claude/rules/site.md`, a file no row may name; the hand-off names it as a person's change) and 3 (`site/build.py` `post_body` on a `highlights` list with non-text items) are not changed in this visit; finding 3 would need a test first and a plan row.
- Sent back by `independent_review` (blocking finding 1): an upgrade step with no `text` passed `consistency_problems` but made `site/build.py` `post_body` raise `KeyError` and left an empty item in the release body. All three copies (`.github/check-versions.py`, `.github/release-versions.py`, `site/build.py`) now report ``a step in `release.upgrade` has no `text` (ids: …)`` for a step whose `text` is missing, empty, blank or not a text. Tests came first in `plugins/tempergraph/engine/tests/test_release_content_parity.py`: the fixture "a step with no text naming a plain note" and `test_a_step_with_no_text_is_a_problem_not_an_error` (RLC-AC1, SBD-AC8, VRL-AC15, AC 2, AC 3; three step shapes, each of the three judges). That test file is already named by the plan's rows. After the change `tests/test_release_content.py`, `test_repository_versions.py`, `test_repository_releases.py`, `test_release_rewrite.py` and `test_release_content_parity.py` (engine folder) and `site/tests/test_release_posts.py` and `test_stats_page_site.py` pass. The fixture "an action note named by a step with no text" now reports one more problem in each copy, and the three agree. No plan row changed.
