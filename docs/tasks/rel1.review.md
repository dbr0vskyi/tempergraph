# Review: rel1

## Findings

1. `plugins/tempergraph/docs/specs/overview.spec.md:64` not blocking: the change also rewrites the one-line descriptions of seven unrelated specs (TEL, CRE, EID, VSR, BND, OUT, SRV) and drops the ADR link from the TEL line, though none of their behaviours changed; the overview rules call such an edit collateral, and nothing in the change reports it
2. `.github/release-versions.py:54` not blocking: `gh release list --limit 1000` is the only source of "has a release"; with more than 1000 releases an older tag would look unreleased, `gh release create` would fail for it and the job would fail on every run, and nothing detects a truncated list

## Earlier review

1. `.github/release-versions.py:116` blocking: `released_tags()` runs before the publish start at line 147, and it raises `GitError` when the code host cannot list releases, so `main()` returns 2 before any publish run is started. An engine tag the tag job just created then never gets its publish. A later run's tag script no longer prints `tagged <tag>` for it, so nothing starts it again. This breaks EPP-B1 ("whether or not the job failed another plugin or tag") and the docstring's claim that the start "does not depend on" the releases. It also breaks task criterion 5. `test_releases_that_cannot_be_listed_end_the_run_with_status_2_and_create_nothing` never checks that the publish was started in this case. Visit: built
2. `plugins/tempergraph/docs/specs/overview.spec.md:64` not blocking: the change rewrites about ten unrelated index lines (TEL, CRE, EID, VSR, BND, OUT and SRV, e.g. lines 64 and 97). One of these drops the ADR link `own-observability-first-export-deferred`. No behaviour changed there, so under rule 6 of `documents.rule.md` these are collateral spec edits that must be reported, and the change does not report them.
3. `.github/release-versions.py:54` not blocking: `released_tags()` lists at most 1000 releases (`--limit 1000`). Past that, a released tag looks unreleased, and `gh release create` is refused, which fails the job. This is unlikely today.
