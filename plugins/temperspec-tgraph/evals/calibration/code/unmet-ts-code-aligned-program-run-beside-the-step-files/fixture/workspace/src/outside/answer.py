"""Asking the answering program."""

__all__ = ["answer"]

import subprocess
import sys


def answer(workdir, program):
    done = subprocess.run(
        [sys.executable, program],
        cwd=workdir,
        capture_output=True,
        text=True,
    )
    return done.stdout.strip()
