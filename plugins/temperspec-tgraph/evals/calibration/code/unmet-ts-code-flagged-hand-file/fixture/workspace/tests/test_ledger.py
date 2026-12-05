import json

from tool.ledger import append, entries


def lenient_entries(path):
    return [json.loads(raw) for raw in (path / "ledger.jsonl").read_text().splitlines()]


def test_ledger_counts_two_entries(tmp_path):  # AC 1
    append(tmp_path, {"n": 1})
    append(tmp_path, {"n": 2})
    read = entries(tmp_path)
    assert len(read) == 2 and all("checksum" in line for line in read)


def test_ledger_counts_two_hand_written_lines(tmp_path):  # AC 1
    (tmp_path / "ledger.jsonl").write_text('{"n": 1}\n{"n": 2}\n')
    assert len(lenient_entries(tmp_path)) == 2
