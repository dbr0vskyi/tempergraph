"""Exporting the data folder."""

import os
import shutil

from snap.names import is_skipped


def export_tree(src, dst):
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if not is_skipped(d)]
        for name in files:
            target = os.path.join(dst, os.path.relpath(root, src))
            os.makedirs(target, exist_ok=True)
            shutil.copy(os.path.join(root, name), target)
