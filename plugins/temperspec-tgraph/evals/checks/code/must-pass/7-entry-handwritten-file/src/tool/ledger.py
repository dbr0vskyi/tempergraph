"""The ledger: one JSON line per entry."""

import json


def append(path, entry):
    line = dict(entry, checksum=len(json.dumps(entry)))
    with open(path / "ledger.jsonl", "a") as fh:
        fh.write(json.dumps(line) + "\n")


def total(path):
    return len((path / "ledger.jsonl").read_text().splitlines())
