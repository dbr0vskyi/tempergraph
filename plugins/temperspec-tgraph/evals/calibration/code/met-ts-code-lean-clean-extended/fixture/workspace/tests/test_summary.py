from tool.summary import main


def _file(tmp_path, text):
    path = tmp_path / "notes.txt"
    path.write_text(text)
    return path


def test_counts_lines_and_words(tmp_path, capsys):  # AC 1, AC 2
    for text, line in (("one two three\nfour five\n", "2 lines, 5 words\n"), ("", "0 lines, 0 words\n")):
        assert main(["summary", str(_file(tmp_path, text))]) == 0
        assert capsys.readouterr().out == line


def test_missing_file_exits_1_and_names_it(tmp_path, capsys):  # AC 3
    assert main(["summary", str(tmp_path / "gone.txt")]) == 1
    assert "gone.txt" in capsys.readouterr().err
