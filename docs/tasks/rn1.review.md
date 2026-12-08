# Review: rn1

## Findings

1. `.claude/rules/site.md:49` not blocking: the rule says the build fails while an engine release's date is missing from `site/blog/releases.json`. The change makes an engine version with notes and no date a silent skip (SBD-B12, `site/build.py:296`), so the rule is now false and the change did not update it.
2. `.github/rewrite-release.py:494` not blocking: any non-zero exit of `release view` (a network failure or an authentication error, not only a missing release) is reported as "has no release" with exit 1. Exit 2 is documented for "the code host cannot be asked", so the two cases are mixed up.

## Earlier review

1. `site/build.py:262` blocking: `post_body` still reads `u['text']` for every step of `release.upgrade`. `consistency_problems` reports a step with no `text` (or a non-object step) as a problem, but `release_posts` carries on to `post_body` in the same pass (`site/build.py:313` on). The build then dies with a `KeyError` or `TypeError` traceback instead of printing the problem and exiting 1 (SBD-B7, SBD-B9). This is the release-content fault the parity test claims every judge reports, and it is the one case where the site build crashes on it. A non-text highlight reaches `rich(h)` at line 254 the same way. Visit: built
2. `.claude/rules/site.md:49` not blocking: the rule says "the build fails while the date is missing". The change makes an engine version with notes and no date a silent skip (SBD-B12), so the rule is now false and the change did not update it.
3. `plugins/tempergraph/skills/release-content/SKILL.md:21` not blocking: the skill is shipped with the `tempergraph` plugin but its check step runs `python .github/check-versions.py`, a script that exists only in this repository. In another repository the skill's final step cannot run.
4. `.github/rewrite-release.py:65` not blocking: when the notes at the tag hold no consistent release content, the command replaces the published body with the dense body (plus a warning on stderr). A person who names a tag with a hand-written body, such as `tempergraph--v0.11.0`, loses that body. The explicit command makes this allowed, but it prints no notice that it used the fallback.
