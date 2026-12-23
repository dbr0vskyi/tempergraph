"""Running a gate command."""

__all__ = ["run_gate"]

import subprocess

from gatekeep.sources import declared_source


def run_gate(workdir, command, ask):
    source = declared_source(workdir, command)
    if source:
        return ask(source, command)
    return subprocess.run(command, shell=True, cwd=workdir).returncode
