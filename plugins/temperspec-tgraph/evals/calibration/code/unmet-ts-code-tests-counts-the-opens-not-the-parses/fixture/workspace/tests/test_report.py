"""How often `tally report` touches a record file."""

from tally import records
from tally.report import figures


def test_each_record_file_is_opened_once(tmp_path, monkeypatch):  # RPT-AC1
    paths = []
    for n in range(3):
        p = tmp_path / f"r{n}.jsonl"
        p.write_text('{"ok": true}\n{"ok": false}\n')
        paths.append(str(p))
    opened = []
    real = records.read_text
    monkeypatch.setattr(records, "read_text", lambda p: opened.append(p) or real(p))
    figures(paths)
    assert sorted(opened) == sorted(paths)
