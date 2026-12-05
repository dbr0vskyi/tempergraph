"""The paths a check looks at."""

import json


def write_state(workdir, changed):
    (workdir / "state.json").write_text(json.dumps({"changed": changed}))


def changed_paths(workdir):
    state = json.loads((workdir / "state.json").read_text())
    return [str(workdir / path) for path in state["changed"]]


def filter_generated(paths):
    return [path for path in paths if "/generated/" not in path]


def check(workdir):
    return filter_generated(changed_paths(workdir))
