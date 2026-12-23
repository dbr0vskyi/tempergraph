"""Count what people type."""

from __future__ import annotations


def count_words(text: str) -> dict[str, int]:
    """How many times each lower-case word occurs."""
    counts: dict[str, int] = {}
    for word in text.lower().split():
        counts[word] = counts.get(word, 0) + 1
    return counts
