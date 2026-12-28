# Code report: ag6

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_prompt_audit_name_sets.py::test_ac1_pra_ac10_the_audit_renders_each_name_once` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_prompt_audit_name_sets.py::test_ac2_pra_ac12_the_audit_shows_a_never_granted_tool_with_its_reason` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_prompt_audit_name_sets.py::test_ac1_pra_ac10_both_sets_of_names_are_known` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_prompt_audit_name_sets.py::test_ac4_pra_ac11_the_declaration_alone_decides` |
| AC 5 | done | No test starts at a public entry point: the criterion is about the text of a spec, which `plugins/tempergraph/engine/tests/test_prompt_audit_name_sets.py::test_ac5_spec_states_both_sets` reads. |
| AC 6 | done | No test starts at a public entry point: the criterion is about the tests themselves, which `test_ac6_tests_are_model_free` scans for a live mark, a process launch and a fixed note id. |
| AC 7 | done | No test starts at a public entry point: the criterion is about spec size and ids, which `test_ac7_specs_within_budget` reads from the spec files. |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_prompt_audit_name_sets.py`: the new file failed in 5 tests before the change to `model/prompt_lint.py` and passed in all 20 tests after it.
- `cd plugins/tempergraph/engine && python -m pytest tests/test_prompt_audit_name_sets.py tests/test_prompt_lint.py tests/test_audit.py tests/test_audit_surface.py tests/test_release_content.py`: one failure after the change note was first written (its `line` had more than 25 words), fixed, and `tests/test_release_content.py` then passed.
- The plan's full verification commands, `ruff check` and `mypy` are run once through the preview of the gate's check; their result is not stated here.

## Deviations

- Row 1.5 passes at the base, as the plan says (its Guard cell). The tests of rows 1.1 to 1.3 that fail at the base are the `antigravity` cases, the declaration test and the two never-granted tests.
- The spec test of row 1.4 reads every spec of the folder to check that each id is defined once; the plan said "in the specs folder", which is the same.
- Specs read for step 7 beyond the plan's list: none beyond the ones it names (`lifecycle-and-evals.spec.md` LIF-B12 and `executor-antigravity-tools.spec.md`); no behaviour is made false.
- Review finding 1 (blocking): PRA-B15, PRA-B16 and PRA-AC10 to PRA-AC13 said the audit renders `tool-name-unknown`, which `audit/host.py` skips and the audit never emits; it shows prompt lint's finding as `prompt-lint:lint-tool-name-foreign`, as `test_prompt_audit_name_sets.py` asserts. The plan lists no spec row, so this is a deviation: I reworded `plugins/tempergraph/docs/specs/prompt-audit.spec.md` to name the rule the audit shows (PRA-B15, PRA-B16, PRA-AC10 to PRA-AC13, and the clause of PRA-B8 and its two scenarios that discovery had written). I also changed the same words in the scenario of PRA-B3 (`use Grep` on `antigravity`), which named the same finding as `tool-name-unknown` and was false the same way. No id, behaviour or code changed; the audit still emits no `tool-name-unknown`.
- Review finding `ts-code-entry`: no test audited a never-granted name. I added `test_ac2_pra_ac12_the_audit_shows_a_never_granted_tool_with_its_reason` to `test_prompt_audit_name_sets.py` (row 1.3's file): `audit(...)` over an `antigravity` step naming `run_workflow` twice and `browser_open` shows `prompt-lint:lint-tool-name-foreign` once for each, with the declared reasons, and shows none on a `claude` step. The test passes at once, since the code already did this; no source file changed. The audit-level cases are now AC 1 and AC 2.
- Review findings 2 to 4 are marked not blocking and are left as the plan has them.
- Row 1.7: the next free id was `E0.14.0-10`; the note's `line` was shortened to meet the 25-word limit.
