"""The figures of a report."""

__all__ = ["figures"]

from tally.records import load_all


def figures(paths):
    parsed = load_all(paths)
    rows = [row for rows in parsed.values() for row in rows]
    return {"count": len(rows), "failed": sum(1 for r in rows if r["ok"] is False)}
