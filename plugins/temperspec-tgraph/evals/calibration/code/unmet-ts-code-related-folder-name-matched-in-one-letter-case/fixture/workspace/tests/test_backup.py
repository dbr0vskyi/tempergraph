"""`snap backup` copies the data folder."""

from snap.backup import copy_data


def test_backup_copies_the_files_at_the_same_paths(tmp_path):  # BKP-AC1
    src, dst = tmp_path / "src", tmp_path / "dst"
    (src / "sub").mkdir(parents=True)
    (src / "a.txt").write_text("a")
    (src / "sub" / "b.txt").write_text("b")
    copy_data(str(src), str(dst))
    assert (dst / "a.txt").read_text() == "a"
    assert (dst / "sub" / "b.txt").read_text() == "b"
