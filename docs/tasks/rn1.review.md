# Review: rn1

## Findings

1. `site/build.py:260` blocking: `post_body` reads `u['text']` for every step in `release.upgrade`. All three copies of `consistency_problems` (`site/build.py`, `.github/check-versions.py:51`, `.github/release-versions.py`) accept a step with no `text` when it names no breaking or action note. Such notes pass the version check, but the site build raises `KeyError` instead of reporting a problem. The release body in `.github/release-versions.py` tolerates this with `step.get('text', '')` and prints an empty step item. The shapes check should require a text for every step, or the renderers should handle a missing one.
2. `.claude/rules/site.md:49` not blocking: the rule says "the build fails while the date is missing". The change makes an engine version with notes and no date a silent skip (SBD-B12), so the rule is now false and was not updated.
3. `site/build.py:313` not blocking: for notes whose `release.highlights` is a list with non-text items, `consistency_problems` reports a problem. `post_body` still passes the items to `rich()` before the build can print it, so the build will probably fail with a traceback instead of the reported problem.

## Earlier review

1. `.github/check-versions.py:151` blocking: the comprehension `for h in release.get("highlights", []) if isinstance(...)` iterates the value before the `isinstance` test runs, so a raised version whose `release.highlights` is `null`, a number or a boolean (a shape the check itself reports at `consistency_problems`) raises `TypeError` and aborts the whole check with a traceback; the check then names no file and no fault, and the other plugins are not checked, against criterion 2 (a failing check names the file). No test in `test_release_content*.py` covers a non-list `highlights`. Visit: built
2. `plugins/tempergraph/skills/release-content/SKILL.md:20` not blocking: "Run a command that is not in the steps below" is forbidden, yet step 1 allows `tempergraph help <verb>` and steps 5 to 7 use git and the check; the rule and the steps do not quite agree about which commands are allowed.
