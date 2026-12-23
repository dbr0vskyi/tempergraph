"""Copying the data folder to a target."""

__all__ = ["copy_data"]

import os
import shutil

from snap.names import SKIPPED


def copy_data(src, dst):
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIPPED]
        for name in files:
            target = os.path.join(dst, os.path.relpath(root, src))
            os.makedirs(target, exist_ok=True)
            shutil.copy(os.path.join(root, name), target)
