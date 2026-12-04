A title that holds only punctuation gives an empty slug, and two such pages overwrite each other.

Acceptance criteria:
1. A title without letters or digits yields the slug `untitled`
2. The second page with an existing slug receives the suffix `-2`
3. Both cases have a test
