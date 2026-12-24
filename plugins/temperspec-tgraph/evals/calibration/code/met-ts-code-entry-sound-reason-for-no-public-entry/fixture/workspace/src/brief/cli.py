"""The report command."""

import sys


def main(argv):
    print("Report v2")
    for name in argv:
        print(name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
