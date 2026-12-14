"""The package's tests run against the engine source of this repository when it sits next to the package, as the
engine's own suite does, and not against another copy of the engine installed in the environment (a checkout or a
worktree whose environment was installed from another one has an older engine)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_ENGINE_SRC = Path(__file__).resolve().parents[2] / "tempergraph" / "engine" / "src"
if (_ENGINE_SRC / "tempergraph").is_dir() and sys.path[:1] != [str(_ENGINE_SRC)]:
    sys.path.insert(0, str(_ENGINE_SRC))
if (_ENGINE_SRC / "tempergraph").is_dir():
    # The engine starts a check as a worker process (`python -m tempergraph.run.check_worker`), which imports the
    # installed engine unless the same source comes first on its path: a run through `start` then asks the worker
    # for what the engine of this repository gives (the notes a command run leaves out, `leave_out`).
    _held = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p and p != str(_ENGINE_SRC)]
    os.environ["PYTHONPATH"] = os.pathsep.join([str(_ENGINE_SRC), *_held])
