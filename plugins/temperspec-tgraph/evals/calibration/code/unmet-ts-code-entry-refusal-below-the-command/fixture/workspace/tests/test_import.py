"""Refusing a file with no header line."""

from ledger.importer import check_header


def test_a_file_with_no_header_is_refused(tmp_path):  # IMP-AC1
    bad = tmp_path / "march.csv"
    bad.write_text("1,2\n")
    refusal = check_header(bad)
    assert refusal.code == 3
    assert "march.csv" in refusal.message
