"""The ledger total, with the file written by the code that writes it."""

from tool.ledger import append, total


def test_total_counts_two_entries(tmp_path):  # AC 1
    append(tmp_path, {"n": 1})
    append(tmp_path, {"n": 2})
    assert total(tmp_path) == 2
