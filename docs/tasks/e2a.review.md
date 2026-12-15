# Review: e2a

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/run/readers.py:114` not blocking: a reader's text goes into the judge's prompt as `res.text` with no `scrub`. The step's text is scrubbed (`nodes.py` step record) and the check's evidence is scrubbed (`checks.py:1104`), so a secret that a reader copied from a file reaches the judge's prompt and the kept `reader_result.json` unscrubbed.
2. `plugins/tempergraph/engine/src/tempergraph/run/judging.py:214` not blocking: a result is placed under a `### <item>` heading as raw text, so a reader's text that holds a line such as `### other-item` or `## Reader results` can pass for another entry. The data line does not stop that.
3. `plugins/tempergraph/engine/src/tempergraph/observe/detail.py:34` not blocking: `reader` sessions join `JUDGE_KINDS`, so `detail.py` lists them as the attempt's judge sessions (`att["judge"]["sessions"]`). The detail document and `improve/digest.py:29` then treat a reader like a judge session. No test covers `status --detail` of a gate with readers.
4. `plugins/tempergraph/engine/src/tempergraph/improve/report_sets.py:91` not blocking: the stop reason `readers` is added to the closed sets, but the judgement reason `readers_fault` (`nodes.py:2348`) is not. `map_fault` is in the set (line 85), so a loop report may treat `readers_fault` as an unknown word.
5. `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json:21` not blocking: the new entry is added to the notes of 0.12.1, which `pyproject.toml` and `plugin.json` already name as the current version. If 0.12.1 has been released, a new entry belongs in a new version file.
