from tool.tail import last_error, log_line


def test_last_error_line_is_reported():  # AC 1
    lines = [log_line("error", "disk full"), log_line("info", "done")]
    assert last_error(lines) == log_line("error", "disk full")
