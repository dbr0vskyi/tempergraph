"""The ledger command line."""

import pathlib
import sys

from ledger.importer import check_header, read_rows


def main(argv):
    if argv[:1] == ["import"]:
        path = pathlib.Path(argv[1])
        refusal = check_header(path)
        if refusal:
            print(refusal.message, file=sys.stderr)
            return refusal.code
        print(f"{len(read_rows(path))} rows")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
