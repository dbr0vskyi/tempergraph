"""The ledger: one JSON line per entry, each with a checksum."""

import json


def append(path, entry):
    line = dict(entry, checksum=len(json.dumps(entry, sort_keys=True)))
    with open(path / "ledger.jsonl", "a") as fh:
        fh.write(json.dumps(line, sort_keys=True) + "\n")


def entries(path):
    out = []
    for raw in (path / "ledger.jsonl").read_text().splitlines():
        line = json.loads(raw)
        if "checksum" not in line:
            raise ValueError("a ledger line without a checksum")
        out.append(line)
    return out
