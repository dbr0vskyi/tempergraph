from tool.scope import filter_generated


def test_generated_paths_are_ignored():  # AC 1
    paths = ["src/a.py", "/generated/b.py"]
    assert filter_generated(paths) == ["src/a.py"]
