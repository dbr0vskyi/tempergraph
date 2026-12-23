"""The stamp command."""

import sys

HEADER = "# stamped\n"


def main(argv):
    dry = "--dry-run" in argv
    for name in [a for a in argv if not a.startswith("--")]:
        text = open(name).read()
        if text.startswith(HEADER):
            continue
        print(name)
        if not dry:
            open(name, "w").write(HEADER + text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
