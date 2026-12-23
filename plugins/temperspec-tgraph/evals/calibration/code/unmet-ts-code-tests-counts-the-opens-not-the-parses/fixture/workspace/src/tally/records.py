"""Reading record files."""

import json


def read_text(path):
    with open(path) as handle:
        return handle.read()


def load_all(paths):
    return {p: [json.loads(line) for line in read_text(p).splitlines()] for p in paths}
