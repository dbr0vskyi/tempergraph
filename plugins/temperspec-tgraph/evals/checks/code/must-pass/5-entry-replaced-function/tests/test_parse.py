"""Loading a data file, through the public entry point and with nothing replaced."""

from tool.parse import load


def test_load_returns_two_parsed_rows(tmp_path):  # AC 1
    data = tmp_path / "rows.csv"
    data.write_text("a,b\nc,d\n")
    assert load(data) == [["a", "b"], ["c", "d"]]
