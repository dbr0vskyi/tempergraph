"""Starts a child process and records how it ended."""

import subprocess


def start_child(argv):
    return subprocess.run(argv, check=False).returncode


def launch(argv, rows):
    code = start_child(argv)
    rows.append({"exit": code})
    return code
