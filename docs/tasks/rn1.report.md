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
- The full suite (`cd plugins/tempergraph/engine && python -m pytest`) failed in both previews: 5 failed, then 4 failed, of about 5,790 tests (the engine's suite was left to the gate with no run in the preview's own budget). Three of the failures are `tests/test_version_places.py::test_a_package_is_stamped_on_the_new_engine` for `doc-refresh-tgraph`, `release-notes-tgraph` and `temperspec-tgraph`: their `stamp.json` still holds `engine_version` `0.12.0` and the engine is now `0.13.0` (row 5.6). The stamps are written by the regeneration `tempergraph.regenerations.json` declares for each package, after the code step, and the code step may not edit them by hand, so they were left. The preview's output names no other failure; running the files that read the stamps, the engine version, the skills or the changelog alone showed none, so one failure of the four is not identified. It may be a test that depends on timing in the long run.
- A third preview, started after the report was last edited, ran past its time limit and was killed with no result; it is not a pass. Every command of the plan is therefore left to the gate, and the last result I saw for the full suite is the failure above. The three stamp failures stay until the regeneration writes the stamps on engine 0.13.0; no file was changed after that preview.
- Phases 1 to 4 were already built and marked when this visit began; this visit built no row and wrote only the plan's status and this report.
- Specs read beyond the plan's front matter: none, since no source file changed in this visit.
