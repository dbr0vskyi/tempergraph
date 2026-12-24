"""The `notes show` command."""

import json
import sys


def main(argv):
    notes = json.load(open(f"changes/{argv[0]}.json"))
    for entry in notes["entries"]:
        print(entry["id"], entry["line"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
