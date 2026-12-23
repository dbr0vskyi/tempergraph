"""Weights in the units people ask for."""

from __future__ import annotations

GRAMS_PER_OUNCE = 28.35


def to_ounces(grams: float) -> float:
    return round(grams / GRAMS_PER_OUNCE, 1)


def label(grams: float, imperial: bool) -> str:
    if imperial:
        return f"{to_ounces(grams)} oz"
    return f"{grams:g} g"
