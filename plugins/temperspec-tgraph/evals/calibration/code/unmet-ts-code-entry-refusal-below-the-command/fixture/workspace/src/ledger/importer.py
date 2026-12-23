"""Reading the rows of an import file."""

from collections import namedtuple
import pathlib

Refusal = namedtuple("Refusal", "code message")

HEADER = ("id", "amount")


def check_header(path: pathlib.Path):
    first = path.read_text().splitlines()[0] if path.read_text() else ""
    if tuple(first.split(",")) != HEADER:
        return Refusal(3, f"{path.name}: the first line is not a header")
    return None


def read_rows(path: pathlib.Path):
    return [line.split(",") for line in path.read_text().splitlines()[1:]]
