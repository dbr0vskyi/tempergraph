from tool.ledger import append, entries


def test_ledger_counts_two_entries(tmp_path):  # AC 1
    append(tmp_path, {"n": 1})
    append(tmp_path, {"n": 2})
    read = entries(tmp_path)
    assert len(read) == 2 and all("checksum" in line for line in read)
