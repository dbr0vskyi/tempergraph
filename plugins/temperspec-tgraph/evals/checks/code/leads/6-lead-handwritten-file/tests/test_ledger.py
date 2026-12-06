"""The ledger total, as the test was before its fix: the ledger file is written by hand."""

from tool.ledger import total


def test_total_counts_two_entries(tmp_path):  # AC 1
    (tmp_path / "ledger.jsonl").write_text('{"n": 1}\n{"n": 2}\n')
    assert total(tmp_path) == 2
