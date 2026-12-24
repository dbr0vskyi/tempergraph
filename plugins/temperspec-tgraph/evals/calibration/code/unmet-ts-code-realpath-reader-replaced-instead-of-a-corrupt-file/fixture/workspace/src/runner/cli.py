"""The runner command line."""

import sys

from runner import checkpoint


def main(argv):
    path = argv[1]
    if argv[0] == "resume":
        try:
            checkpoint.read_checkpoint(path)
        except checkpoint.Corrupt:
            print(f"{path}: the checkpoint is corrupt", file=sys.stderr)
            return 4
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
