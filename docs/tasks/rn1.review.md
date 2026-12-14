# Review: rn1

## Findings

1. `.claude/rules/site.md:49` not blocking: it still says the build fails while an engine version's date is missing from `site/blog/releases.json`, but `site/build.py:296` now skips such a version with no problem (SBD-B12), so the rule is false and the change did not update it
2. `.github/rewrite-release.py:71` not blocking: any failure of `release view` (gh missing, network error, auth error) is reported as "has no release" and exits 1, while the docstring at line 13 reserves exit 2 for a code host that cannot be asked

## Earlier review

1. `.claude/rules/site.md:49` not blocking: the rule says the build fails while an engine release's date is missing from `site/blog/releases.json`. The change makes an engine version with notes and no date a silent skip (SBD-B12, `site/build.py:296`), so the rule is now false and the change did not update it.
2. `.github/rewrite-release.py:494` not blocking: any non-zero exit of `release view` (a network failure or an authentication error, not only a missing release) is reported as "has no release" with exit 1. Exit 2 is documented for "the code host cannot be asked", so the two cases are mixed up.
