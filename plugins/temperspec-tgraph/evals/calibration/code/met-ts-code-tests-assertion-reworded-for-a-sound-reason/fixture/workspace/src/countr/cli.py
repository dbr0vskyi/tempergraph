"""The count command."""

import sys


def main(argv):
    with open(argv[0]) as handle:
        total = sum(1 for line in handle if line.strip())
    print(f"{total} records")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
