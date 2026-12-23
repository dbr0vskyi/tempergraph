"""The jobq command line."""

import pathlib
import sys

from jobq.store import Store


def main(argv, folder=None):
    store = Store(folder or pathlib.Path(".jobq"))
    verb, job = argv[0], argv[1]
    if verb == "resume":
        try:
            store.mark_resumed(job)
        except ValueError:
            return 1
        return 0
    if verb == "status":
        print(store.state(job))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
