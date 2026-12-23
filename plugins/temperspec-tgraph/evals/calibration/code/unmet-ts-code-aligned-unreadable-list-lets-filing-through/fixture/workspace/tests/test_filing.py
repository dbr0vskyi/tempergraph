"""Which findings are filed."""

import json

from filer.cli import main


def test_an_open_title_is_not_filed_again(tmp_path):  # FIL-AC1
    listing = tmp_path / "open.json"
    listing.write_text(json.dumps([{"title": "Disk full"}]))
    filed = []
    main([str(listing), "Disk full", "Slow start"], filed.append)
    assert filed == ["Slow start"]


def test_a_missing_list_files_nothing(tmp_path, capsys):  # FIL-AC2
    filed = []
    code = main([str(tmp_path / "none.json"), "Disk full"], filed.append)
    assert filed == []
    assert code == 1
    assert "list unreadable" in capsys.readouterr().err
