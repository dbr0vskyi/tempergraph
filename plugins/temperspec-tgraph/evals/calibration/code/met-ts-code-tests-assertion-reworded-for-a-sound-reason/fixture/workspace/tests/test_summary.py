"""The summary line of `count`."""

from countr.cli import main


def test_the_summary_gives_the_number_of_records(tmp_path, capsys):  # SUM-AC1
    data = tmp_path / "in.txt"
    data.write_text("a\nb\nc\n")
    main([str(data)])
    assert capsys.readouterr().out.strip() == "3 records"
    data.write_text("")
    main([str(data)])
    assert capsys.readouterr().out.strip() == "0 records"
