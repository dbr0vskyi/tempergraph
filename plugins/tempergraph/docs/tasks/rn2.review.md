# Review: rn2

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json:56` not blocking: the file goes from E0.12.0-2 straight to E0.12.0-4, because trunk's E0.12.0-3 is not in this tree. Criterion 4 asks that `check-versions.py` pass on trunk merged with the branch, and the notes of E0.12.0-1 to E0.12.0-3 are to get their `line` and `group`. After a merge, trunk's E0.12.0-3 will have neither, unless trunk already gives it them, and the release content cannot name it. I could not check this from the files in the tree. A test that merges trunk would show whether the check passes.
2. `site/build.py:236` not blocking: SBD-B13 says an upgrade item that is not an object gives a problem "that names the version and the item". The message here, "an upgrade item is not an object", names only the version. The same goes for `site/build.py:281`, "a step in `release.upgrade` holds no list of `ids`", for a step that is not an object. The tests check only the version and a keyword, so they do not show this.
