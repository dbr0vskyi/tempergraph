"""Resuming from a corrupt checkpoint."""

from runner import checkpoint
from runner.cli import main


def test_a_corrupt_checkpoint_is_refused(monkeypatch, capsys):  # CKP-AC1
    def broken(path):
        raise checkpoint.Corrupt(path)
    monkeypatch.setattr(checkpoint, "read_checkpoint", broken)
    assert main(["resume", "state.json"]) == 4
    assert "state.json" in capsys.readouterr().err
