# Code report: dr1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_discovery_reading_order.py::test_dis_ac13_a_later_attempt_starts_from_its_reason_and_mends_in_place` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_discovery_reading_order.py::test_dis_ac10_the_prompt_writes_a_gap_once_it_is_read` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_discovery_limits.py::test_dis_ac18_each_number_a_prompt_states_equals_the_value_its_check_applies` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_discovery_finding.py::test_dis_ac15_the_prompt_finds_a_capability_by_search_and_reads_only_its_entry` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_discovery_reading_order.py::test_the_pinned_sentences_stay_and_the_new_sections_repeat_none` |
| AC 6 | done | `plugins/temperspec-tgraph/tests/test_discovery_reading_order.py::test_dis_ac11_the_prompt_reads_a_gap_with_the_gaps_it_depends_on` |
| AC 7 | done | `plugins/temperspec-tgraph/tests/test_discovery_limits.py::test_the_prompts_render_with_the_placeholders_they_had` |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest -n 0`: not run plainly; the phases' own runs of the test files the rows name (`test_discovery_reading_order.py`, `test_discovery_finding.py`, `test_discovery_limits.py`, plus the pin tests `test_discovery_reread.py` and `test_package_facts.py`) passed, 47 tests. The full command is run once through the check preview.
- `cd plugins/tempergraph/engine && python -m pytest -n 0 tests/test_spec_form.py tests/test_spec_budget.py tests/test_release_content.py tests/test_docs.py`: run once through the check preview.

## Deviations

- Row 3.3, list (3): the plan's text says the vague words apply to "a behaviour sentence or a criterion". As the plan directs, I read `checks.py` lines 1986-2015 first: `VAGUE` is applied to a behaviour sentence and to a scenario line starting `- GIVEN`, not to a criterion line. The prompt says so. The placeholder words apply to any added spec line, which the prompt also says. List (2) says "Any line you add to a spec", because the check applies the change words and the issue reference to every added line.
- The lists of the new section `## What the gate's check applies` in `discovery.md` are bullets, not numbered items: the existing pin tests find a step of the prompt by a line that starts with a number, so numbered items would be read as steps 1 to 5.
- The plan marks were written with one edit for each row (several edits a phase), after the phase's tests passed.
- Repair visit after the failed regeneration (`prompt-lint:lint-vague-word|discovery||prompts/discovery.md`): the prompt listed the words the check flags, and the prompt lint flags those words in a step prompt. DIS-B14 and DIS-AC17 allow the list in a rule file the prompt names, so the list moved into `plugins/temperspec-tgraph/rules/spec.rule.md` (one added bullet under Behaviours), the prompt points to it, and `tests/test_discovery_limits.py` (DIS-AC17) reads the list from that rule file. The installed copy `.claude/rules/temperspec/spec.rule.md` was not updated: the edit was denied as a sensitive file. Someone must run `python plugins/temperspec-tgraph/skills/setup/install_rules.py --update` to bring it in line; no stamp, authoring record or diagram was edited by hand.
- Specs outside the plan's front matter that I read for this change: `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` (PRL-B3, PRL-B11, PRL-B12). None is made false.
