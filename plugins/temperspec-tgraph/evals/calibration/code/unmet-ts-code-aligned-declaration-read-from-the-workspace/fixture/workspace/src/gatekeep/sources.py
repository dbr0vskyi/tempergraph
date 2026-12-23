"""Which commands have a declared source."""

import json
import pathlib


def declared_source(workdir, command):
    declaration = pathlib.Path(workdir) / "sources.json"
    if not declaration.exists():
        return None
    return json.loads(declaration.read_text()).get(command)
