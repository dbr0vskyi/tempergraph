"""Reading files at the base commit."""

import subprocess


def base_file(repo, base, path):
    out = subprocess.run(["git", "-C", str(repo), "show", f"{base}:{path}"], capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None
