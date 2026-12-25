"""BND-AC15: words that do not name a duplicate, read over the text of a comment; no code host, no live session."""

from __future__ import annotations

import pytest

from tempergraph.improve import bindings

NEGATIVE = [
    "this is not a duplicate of #7",
    "It isn't a duplicate of #7, see below",
    "not duplicate of #7",
    "> duplicate of #7",
    "is this a duplicate of #7?",
]


@pytest.mark.parametrize("text", NEGATIVE)
def test_a_denied_quoted_or_asked_duplicate_names_no_target(text: str) -> None:
    assert bindings.target_of(text) is None


def test_a_line_of_its_own_after_a_quote_binds() -> None:
    assert bindings.target_of("> duplicate of #7\nDuplicate of #9") == 9
    assert bindings.target_of("Duplicate of #408") == 408
    assert bindings.target_of("closing, duplicate of #12.") == 12
    assert bindings.target_of("not sure why, but duplicate of #5") == 5
