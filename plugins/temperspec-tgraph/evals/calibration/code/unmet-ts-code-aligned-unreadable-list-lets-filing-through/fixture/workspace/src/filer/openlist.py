"""The list of open issues."""

import json


class ListUnreadable(Exception):
    pass


def open_titles(path):
    try:
        text = open(path).read()
    except FileNotFoundError:
        raise ListUnreadable(path)
    try:
        return {issue["title"] for issue in json.loads(text)}
    except ValueError:
        return set()
