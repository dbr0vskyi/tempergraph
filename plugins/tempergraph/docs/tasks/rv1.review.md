# Review: rv1

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/improve/digest.py:311` blocking: wrong result (criterion 1, SRV-B55). A judge that called an MCP read view still has it listed as unused. `session_tools` names an MCP tool `mcp:<server>/<tool>` (`run/tool_access.py:30`), while the call's journal row holds the capability `mcp` (`executors/summary.py:38`), so the set difference never removes it. This holds in `build` (line 403) and in `restated` (line 331).
2. `plugins/tempergraph/engine/src/tempergraph/improve/digest.py:303` blocking: wrong result (criterion 1, SRV-B54). The judgement record's view set is never found for two kinds of judge-side session. A reader's key carries the reader's list item (`run/readers.py:98`), while the judgement record carries the gate attempt's item (`run/nodes.py:2572`). A sub-workflow judge's key reads `<unit>/<child unit>.…` (`run/nodes.py:244`), while its record's `unit` is the child unit alone, and the declarations are keyed without that prefix either. When the start record lists no tool, a reader falls through to the gate's declaration and a sub-workflow judge reads "not known". The reader case in `tests/test_review_unit_declaration.py` uses a key with no item, so it does not show this.
3. `plugins/tempergraph/engine/src/tempergraph/improve/review.py:1001` blocking: missing result (criterion 4, SRV-B59). `_dropped` keeps only turns whose type is `int`, while the citation check (line 683) also accepts digit strings. A reviewer's `"turns": ["3"]` on an observation dropped for `fact_not_held` or `remedy_not_allowed` is stored as given and shown with no turns, in both forms of `improve review show`.
4. `plugins/tempergraph/engine/src/tempergraph/improve/review.py:663` not blocking: `outside_workspace` counts every call whose path is outside the workspace, successful reads of a plugin folder or read root granted to the judge included (`executors/claude.py:248`). Such a judge with an UNVERIFIABLE grade shows a "limit" it did not meet. The code follows the wording of SRV-B57.
5. `plugins/tempergraph/docs/specs/review-observations.spec.md:5` not blocking: criterion 2 asks the spec to say why the facts it reads suffice. SRV-B57 reads only web addresses as the sign of a missing kind of tool, and the spec does not say why a place that needs another kind (a shell, an MCP view) is left out.

## Examined


1. `plugins/tempergraph/engine/src/tempergraph/improve/digest.py:401` a judge-side digest rebuilds `declared_unused` from `session_tools`; the gaps are findings 1 and 2
2. `plugins/tempergraph/engine/src/tempergraph/improve/review.py:651` `out_of_reach` reads the grade or `gap`, then refused calls, outside calls, or a cited web address with no web tool, with no model call
3. `plugins/tempergraph/docs/specs/review-observations.spec.md:29` the spec says a claim of an unread change on a judge of a step that changes no file is not that category's case; the fact for `judge_unread` in `improve/review.py:708` still needs `changed_total` above 0
4. `plugins/tempergraph/engine/src/tempergraph/improve/review.py:997` `_dropped` gives category, turns and reason word and nothing else; the turns gap is finding 3
5. `plugins/tempergraph/engine/src/tempergraph/improve/review.py:1068` `summary` counts made, kept and dropped by reason per category and side over a window, and the shares with nothing kept, from stored reviews
6. `plugins/tempergraph/engine/src/tempergraph/improve/review_recheck.py:50` `recheck` applies the current check to stored observations and holds no write; its test is `tests/test_review_recheck.py`
7. `plugins/tempergraph/engine/src/tempergraph/executors/claude.py:318` `_once_per_refused_call` passes on one `denied` event for each call id; `refusals` in `improve/digest.py:258` counts a stored doubled pair once by the raw stream's call ids
8. `plugins/tempergraph/engine/tests/test_review_observations.py:134` read the model-free cases for the new category; the other named cases are in `test_review_unit_declaration.py` and `test_review_refusals.py`, read in the diff; none was run
9. `plugins/tempergraph/docs/guides/improving-workflows.guide.md:164` says a kept observation reaches the loop only by corroboration or as a repeat finding, with no filing rule or cause code; the test is at `tests/test_review_observations.py:181`
