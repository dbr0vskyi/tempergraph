"""Pristine copies of the base commit."""

import shutil
import subprocess
import tempfile


def base_copy(repo, base):
    target = tempfile.mkdtemp()
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "--detach", target, base], check=True)
    return target


def drop_copy(repo, target):
    subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", target], check=True)
    shutil.rmtree(target, ignore_errors=True)
