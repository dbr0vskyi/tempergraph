"""The entries command line."""

import json
import sys

from entries.order import ordered


def main(argv):
    for entry in ordered(json.load(open(argv[1]))):
        print(entry["title"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
