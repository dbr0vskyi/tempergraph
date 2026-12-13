from tool.summary import main


def _file(tmp_path, text):
    path = tmp_path / "notes.txt"
    path.write_text(text)
    return path


def test_two_lines_and_five_words(tmp_path, capsys):  # AC 1
    assert main(["summary", str(_file(tmp_path, "one two three\nfour five\n"))]) == 0
    assert capsys.readouterr().out == "2 lines, 5 words\n"


def test_missing_file_exits_1_and_names_it(tmp_path, capsys):  # AC 3
    assert main(["summary", str(tmp_path / "gone.txt")]) == 1
    assert "gone.txt" in capsys.readouterr().err


def test_empty_file(tmp_path, capsys):  # AC 2
    assert main(["summary", str(_file(tmp_path, ""))]) == 0
    assert capsys.readouterr().out == "0 lines, 0 words\n"


def test_words_is_called_once(monkeypatch):
    import tool.summary as summary
    calls = []
    monkeypatch.setattr(summary, "_words", lambda text: calls.append(text) or text.split())
    summary.summarise("a b\n")
    assert len(calls) == 1
