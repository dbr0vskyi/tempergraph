"""The vault command line."""

import os
import sys
import time

from vault.sweep import is_stale


def main(argv):
    folder = argv[1]
    if argv[0] == "sweep":
        now = time.time()
        for name in os.listdir(folder):
            age = (now - os.path.getmtime(os.path.join(folder, name))) / 86400
            if is_stale(age):
                os.remove(os.path.join(folder, name))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
