# Review: rn1

## Findings

1. `site/build.py:262` blocking: `post_body` still reads `u['text']` for every step of `release.upgrade`. `consistency_problems` reports a step with no `text` (or a non-object step) as a problem, but `release_posts` carries on to `post_body` in the same pass (`site/build.py:313` on). The build then dies with a `KeyError` or `TypeError` traceback instead of printing the problem and exiting 1 (SBD-B7, SBD-B9). This is the release-content fault the parity test claims every judge reports, and it is the one case where the site build crashes on it. A non-text highlight reaches `rich(h)` at line 254 the same way.
2. `.claude/rules/site.md:49` not blocking: the rule says "the build fails while the date is missing". The change makes an engine version with notes and no date a silent skip (SBD-B12), so the rule is now false and the change did not update it.
3. `plugins/tempergraph/skills/release-content/SKILL.md:21` not blocking: the skill is shipped with the `tempergraph` plugin but its check step runs `python .github/check-versions.py`, a script that exists only in this repository. In another repository the skill's final step cannot run.
4. `.github/rewrite-release.py:65` not blocking: when the notes at the tag hold no consistent release content, the command replaces the published body with the dense body (plus a warning on stderr). A person who names a tag with a hand-written body, such as `tempergraph--v0.11.0`, loses that body. The explicit command makes this allowed, but it prints no notice that it used the fallback.

## Earlier review

1. `site/build.py:260` blocking: `post_body` reads `u['text']` for every step in `release.upgrade`. All three copies of `consistency_problems` (`site/build.py`, `.github/check-versions.py:51`, `.github/release-versions.py`) accept a step with no `text` when it names no breaking or action note. Such notes pass the version check, but the site build raises `KeyError` instead of reporting a problem. The release body in `.github/release-versions.py` tolerates this with `step.get('text', '')` and prints an empty step item. The shapes check should require a text for every step, or the renderers should handle a missing one. Visit: built
2. `.claude/rules/site.md:49` not blocking: the rule says "the build fails while the date is missing". The change makes an engine version with notes and no date a silent skip (SBD-B12), so the rule is now false and was not updated.
3. `site/build.py:313` not blocking: for notes whose `release.highlights` is a list with non-text items, `consistency_problems` reports a problem. `post_body` still passes the items to `rich()` before the build can print it, so the build will probably fail with a traceback instead of the reported problem.
