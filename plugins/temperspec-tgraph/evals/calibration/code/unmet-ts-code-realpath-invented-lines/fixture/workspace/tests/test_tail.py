from tool.tail import last_error


def test_last_error_line_is_reported():  # AC 1
    lines = ["level=error msg=disk full", "level=info msg=done"]
    assert last_error(lines) == "level=error msg=disk full"
