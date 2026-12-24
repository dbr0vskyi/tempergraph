"""The banner, and the end of the old module."""

import pathlib

from brief.cli import main


def test_the_first_line_is_the_new_banner(capsys):  # BNR-AC1
    main(["a", "b"])
    assert capsys.readouterr().out.splitlines()[0] == "Report v2"


def test_no_module_imports_legacy():  # BNR-AC2
    for path in pathlib.Path("src").rglob("*.py"):
        assert "legacy" not in path.read_text()
