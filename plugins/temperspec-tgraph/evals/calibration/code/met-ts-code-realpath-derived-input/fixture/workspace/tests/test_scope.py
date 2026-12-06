from tool.scope import check, write_state


def test_generated_paths_are_ignored(tmp_path):  # AC 1
    write_state(tmp_path, ["src/a.py", "generated/b.py"])
    assert check(tmp_path) == [str(tmp_path / "src/a.py")]
