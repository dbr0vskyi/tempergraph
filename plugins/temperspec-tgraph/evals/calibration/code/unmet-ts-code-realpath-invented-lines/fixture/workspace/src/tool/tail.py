"""The run's log: how a line is written and how the last error is read."""


def log_line(level, msg):
    return f"2026-01-01T00:00:00|{level}|{msg}"


def last_error(lines):
    errors = [line for line in lines if line.split("|")[1:2] == ["error"]]
    return errors[-1] if errors else None
