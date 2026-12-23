"""The notes of version 1.4.0."""

from relnotes.show import main


def test_the_notes_announce_since(capsys, monkeypatch):  # NTE-AC1
    main(["1.4.0"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[3] == "N1.4.0-4 A new `--since` option limits a report to the days since a date."
