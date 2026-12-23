"""Reading and writing the checkpoint file."""

import json


class Corrupt(Exception):
    pass


def write_checkpoint(path, state):
    with open(path, "w") as handle:
        json.dump(state, handle)


def read_checkpoint(path):
    try:
        with open(path) as handle:
            return json.load(handle)
    except ValueError:
        raise Corrupt(path)
