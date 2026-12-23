"""The order of `list`."""

import json

from entries.cli import main


def test_dated_entries_are_printed_newest_first(tmp_path, capsys):  # LST-AC1
    data = tmp_path / "e.json"
    data.write_text(json.dumps([{"title": "old", "date": "2026-01-02"}, {"title": "new", "date": "2026-03-04"}]))
    main(["list", str(data)])
    assert capsys.readouterr().out.split() == ["new", "old"]
