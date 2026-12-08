# Review: rn2

## Findings

1. `.claude/rules/site.md:49` blocking: criterion 5 asks that the rule text of the site say a missing release date skips the version, but the change does not touch this file and the line still says "the build fails while the date is missing". `site/build.py:368-369` and SBD-B12 skip the version with no problem, so the rule text is false and criterion 5 is not met.
2. `site/build.py:187` not blocking: `written_problems` and `note_groups` (`site/build.py:309`) read `e["id"]` and `e["kind"]` straight from each note entry. An entry that is not an object, or that has no `id`, still raises a KeyError or TypeError and prints a traceback. `consistency_problems` skips non-object entries, and no test covers this shape.
