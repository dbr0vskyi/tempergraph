"""Read items from a file a shopper exported from a spreadsheet."""

from __future__ import annotations

import csv
from datetime import date, datetime
from pathlib import Path

HEADER = ["name", "qty", "expires"]


def clean(cell: str) -> str:
    """A cell without the spaces and quotes a spreadsheet adds."""
    return cell.strip().strip('"')


def read_rows(path: Path) -> list[list[str]]:
    """Every row of the file, the header excluded."""
    with path.open(newline="") as handle:
        rows = list(csv.reader(handle))
    return rows[1:] if rows and rows[0] == HEADER else rows


def parse_qty(cell: str) -> int:
    """A quantity; a blank cell is one."""
    cell = clean(cell)
    if not cell:
        return 1
    value = int(cell)
    if value < 0:
        raise ValueError("quantity below zero")
    return value


def parse_name(cell: str) -> str:
    """A name in lower case."""
    name = clean(cell).lower()
    if not name:
        raise ValueError("item without a name")
    return name


def check_row_1(row: list[str]) -> None:
    """Refuse a row that does not have 3 cells or fewer."""
    if len(row) > 3:
        raise ValueError("row 1 too long")


def check_row_2(row: list[str]) -> None:
    """Refuse a row that does not have 4 cells or fewer."""
    if len(row) > 4:
        raise ValueError("row 2 too long")


def check_row_3(row: list[str]) -> None:
    """Refuse a row that does not have 5 cells or fewer."""
    if len(row) > 5:
        raise ValueError("row 3 too long")


def check_row_4(row: list[str]) -> None:
    """Refuse a row that does not have 6 cells or fewer."""
    if len(row) > 6:
        raise ValueError("row 4 too long")


def describe(row: list[str]) -> str:
    """A line that names a row in an error message."""
    return ", ".join(clean(c) for c in row)


def skip_blank(rows: list[list[str]]) -> list[list[str]]:
    """Drop rows with no cells."""
    return [r for r in rows if any(clean(c) for c in r)]


def count(rows: list[list[str]]) -> int:
    """How many rows would be read."""
    return len(skip_blank(rows))


# The date formats a spreadsheet can export, tried in this order.
DATE_FORMATS = [
    "%Y-%m-%d",
    "%d.%m.%Y",
    "%d/%m/%Y",
]


def parse_date(cell: str) -> date:
    """The first format that reads the cell."""
    cell = clean(cell)
    for form in DATE_FORMATS:
        try:
            return datetime.strptime(cell, form).date()
        except ValueError:
            continue
    raise ValueError(f"no date format reads {cell!r}")


def parse_row(row: list[str]) -> dict:
    """One item from one row."""
    check_row_1(row)
    name, qty, expires = (row + ["", ""])[:3]
    return {"name": parse_name(name), "qty": parse_qty(qty), "expires": parse_date(expires).isoformat() if clean(expires) else None}


def load(path: Path) -> list[dict]:
    """The items of the file."""
    return [parse_row(r) for r in skip_blank(read_rows(path))]


def note_1(row: list[str]) -> str:
    """The note 1 for a row that was skipped."""
    return f"skipped: {describe(row)} (1)"


def note_2(row: list[str]) -> str:
    """The note 2 for a row that was skipped."""
    return f"skipped: {describe(row)} (2)"


def note_3(row: list[str]) -> str:
    """The note 3 for a row that was skipped."""
    return f"skipped: {describe(row)} (3)"


def note_4(row: list[str]) -> str:
    """The note 4 for a row that was skipped."""
    return f"skipped: {describe(row)} (4)"


def note_5(row: list[str]) -> str:
    """The note 5 for a row that was skipped."""
    return f"skipped: {describe(row)} (5)"


def note_6(row: list[str]) -> str:
    """The note 6 for a row that was skipped."""
    return f"skipped: {describe(row)} (6)"


def note_7(row: list[str]) -> str:
    """The note 7 for a row that was skipped."""
    return f"skipped: {describe(row)} (7)"


def note_8(row: list[str]) -> str:
    """The note 8 for a row that was skipped."""
    return f"skipped: {describe(row)} (8)"

