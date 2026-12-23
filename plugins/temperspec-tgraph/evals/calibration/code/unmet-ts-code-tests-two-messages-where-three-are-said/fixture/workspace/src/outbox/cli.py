"""The outbox command line."""

import json
import sys

from outbox.sender import send_all


def main(argv, transport):
    queue = json.load(open(argv[1]))
    send_all(queue, transport)
    json.dump(queue, open(argv[1], "w"))
    return 0 if all(m["state"] == "sent" for m in queue) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], print))
