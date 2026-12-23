# Counter

## Purpose

How `count_words` reads a text. Anyone who builds a report on the counts depends on its rules.

## Behaviours

### CTR-B1 Words are counted in lower case

WHEN `count_words` reads a text THE counter SHALL count each word in lower case.

- GIVEN the text "A a" WHEN it is counted THEN the result is `{"a": 2}`

### CTR-B2 Words are cut at white space

WHEN `count_words` reads a text THE counter SHALL cut it into words at white space.

- GIVEN the text "a  b" WHEN it is counted THEN the result has the words "a" and "b"

## Acceptance criteria

- CTR-AC1 (CTR-B1): "A a" counts as two of "a"
- CTR-AC2 (CTR-B2): Two spaces between words give two words
