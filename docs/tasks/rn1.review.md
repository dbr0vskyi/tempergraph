# Review: rn1

## Findings

1. `.github/check-versions.py:151` blocking: the comprehension `for h in release.get("highlights", []) if isinstance(...)` iterates the value before the `isinstance` test runs, so a raised version whose `release.highlights` is `null`, a number or a boolean (a shape the check itself reports at `consistency_problems`) raises `TypeError` and aborts the whole check with a traceback; the check then names no file and no fault, and the other plugins are not checked, against criterion 2 (a failing check names the file). No test in `test_release_content*.py` covers a non-list `highlights`.
2. `plugins/tempergraph/skills/release-content/SKILL.md:20` not blocking: "Run a command that is not in the steps below" is forbidden, yet step 1 allows `tempergraph help <verb>` and steps 5 to 7 use git and the check; the rule and the steps do not quite agree about which commands are allowed.
