"""Totals of a tally."""

from __future__ import annotations


def grand_total(amounts: list[int]) -> int:
    return sum(a for a in amounts if a > 0)
