# Review: wt1

## Findings

1. `plugins/temperspec-tgraph/rules/task-notes.rule.md:65` not blocking: the merged-row rule says what the row keeps for its questions and impact, but not for its single `Covered by` mark, its `Findable` or `Owner decision` sort, its kind or its route; merging a covered row with an uncovered one, or an owner-decision row into a `Findable` one, can leave a question read as answered or never put to the owner
2. `plugins/temperspec-tgraph/changes/0.10.0.json:118` not blocking: "no longer stops the run" says more than the change does: rows that cannot be merged to the limit now stop the run at the triage gate, and a note with more than 20 rows that are all `Covered by`, which took the short visit without reaching the reading step, is now refused (the specs intend this; the release line and note do not say it)

## Examined


1. `plugins/temperspec-tgraph/workflow/temperspec/checks.py:1040` the triage check counts with `routing.gap_item_texts`, which `gap_items` (the map's extractor) also uses; above the limit it adds a `ts-tri-form` failure whose message holds both numbers and whose fix names merging, the covered mark and keeping open questions
2. `plugins/temperspec-tgraph/workflow/temperspec/checks.py:1013` the limit is read from the declared `max_items` of `read_gap`'s map, which declares none and so takes the engine default; the test at `tests/test_reading_limit.py:71` changes it to 3 on a fixture workflow and sees the check follow
3. `plugins/temperspec-tgraph/tests/test_reading_limit.py:85` the preview and the gate run of the triage check are compared on a note one row over the limit and give the same message and fix
4. `plugins/temperspec-tgraph/prompts/triage.md:51` one sentence states 20 rows and how to merge without dropping an open question; the test at `tests/test_reading_limit.py:106` compares the number with the check's and finds the sentence in the triage brief
5. `plugins/temperspec-tgraph/workflow/temperspec/checks.py:1041` a finding is added only when the count is over the limit; `routing.gap_items`, `gap_item_texts` and the readers' `MAX_ITEMS` declaration are not in the change
6. `plugins/temperspec-tgraph/tests/test_reading_limit.py:49` tests for one row over, exactly the limit, the declared-number fixture, the preview and the prompt are present, on stand-ins only; no test pins a change note id (read, not run: that each fails at the base follows from their use of `reading_limit`, the new finding or the new sentence)
7. `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md:130` PRL-B16 to PRL-B20 each have acceptance criteria (PRL-AC16 to PRL-AC24); the spec has 197 lines and a search finds it no longer than 30,720 bytes; `triage.spec.md` states which criterion holds the refusal and why
