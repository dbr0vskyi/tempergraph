"""A failed message in the outbox."""

import json

from outbox.cli import main


def broken_for(address):
    def transport(to):
        if to == address:
            raise OSError("down")
    return transport


def test_a_failed_message_is_marked_failed(tmp_path):  # SND-AC1
    queue = tmp_path / "queue.json"
    queue.write_text(json.dumps([{"to": "a@x"}, {"to": "b@x"}]))
    main(["send", str(queue)], broken_for("b@x"))
    states = [m["state"] for m in json.loads(queue.read_text())]
    assert states == ["sent", "failed"]
