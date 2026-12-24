"""The exported file hides the home folder."""

from repdump.export import export_rows


def test_the_home_folder_is_not_in_the_export():  # EXP-AC1
    rows = [{"path": "/srv/reports/a.txt"}, {"path": "/srv/reports/b.txt"}]
    exported = export_rows(rows, "/people/ada")
    assert all("/people/ada" not in row["path"] for row in exported)
