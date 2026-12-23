"""Matching discount codes."""

__all__ = ["percent_off"]

KNOWN = {"spring": 10, "autumn": 15}


def percent_off(code):
    return KNOWN.get(code.lower(), 0)
