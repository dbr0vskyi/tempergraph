"""Loading a data file, as the test was before its fix: the row parser is replaced by a stand-in."""

from unittest.mock import patch

from tool.parse import load


def test_load_returns_two_parsed_rows(tmp_path):  # AC 1
    with patch("tool.parse.parse_row") as parse_row:
        parse_row.return_value = ["a", "b"]
        assert load(tmp_path) == [["a", "b"], ["a", "b"]]
