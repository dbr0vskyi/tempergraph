import json


def lenient_entries(path):
    return [json.loads(raw) for raw in (path / "ledger.jsonl").read_text().splitlines()]


def test_ledger_counts_two_entries(tmp_path):  # AC 1
    (tmp_path / "ledger.jsonl").write_text('{"n": 1}\n{"n": 2}\n')
    assert len(lenient_entries(tmp_path)) == 2
