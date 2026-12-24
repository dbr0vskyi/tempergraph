"""Writing rows to the exported file."""

__all__ = ["export_rows"]


def export_rows(rows, home):
    out = []
    for row in rows:
        path = row["path"]
        if path.startswith(home + "/"):
            path = "~" + path[len(home):]
        out.append({**row, "path": path})
    return out
