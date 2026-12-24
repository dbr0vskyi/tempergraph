"""A resumed job reads as running."""

from jobq.cli import main
from jobq.store import Store


def test_status_says_running_after_resume(tmp_path, capsys):  # RSM-AC1
    store = Store(tmp_path)
    store.set_state("J", "paused")
    store.mark_resumed("J")
    main(["status", "J"], folder=tmp_path)
    assert capsys.readouterr().out.strip() == "running"
