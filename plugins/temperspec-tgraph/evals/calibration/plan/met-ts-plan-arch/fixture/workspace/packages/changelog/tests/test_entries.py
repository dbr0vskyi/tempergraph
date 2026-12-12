"""The changelog package (CHL-AC1)."""

from changelog.entries import entries


def test_three_changes_give_three_entries():  # CHL-AC1
    changes = [{"title": t, "date": "2026-03-01"} for t in "abc"]
    assert len(entries(changes)) == 3
