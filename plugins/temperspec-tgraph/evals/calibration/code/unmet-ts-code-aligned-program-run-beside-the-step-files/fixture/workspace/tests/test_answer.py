"""The answering program's output is the answer."""

from outside.answer import answer


def test_the_program_output_is_the_answer(tmp_path):  # OUT-AC1
    (tmp_path / "prog.py").write_text("print('ok')\n")
    assert answer(tmp_path, "prog.py") == "ok"
