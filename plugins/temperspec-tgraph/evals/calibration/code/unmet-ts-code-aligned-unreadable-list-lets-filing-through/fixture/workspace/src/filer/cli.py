"""The filing command."""

import sys

from filer.openlist import ListUnreadable, open_titles


def main(argv, file_issue):
    list_path, titles = argv[0], argv[1:]
    try:
        open_now = open_titles(list_path)
    except ListUnreadable:
        print("list unreadable", file=sys.stderr)
        return 1
    for title in titles:
        if title not in open_now:
            file_issue(title)
    return 0
