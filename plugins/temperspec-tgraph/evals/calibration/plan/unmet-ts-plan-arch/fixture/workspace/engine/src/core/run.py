"""Run a package's steps in the order its declaration gives."""


def run(declaration: dict, entries: list[dict]) -> list[dict]:
    steps = declaration.get("steps", [])
    out = list(entries)
    for step in steps:
        out = step(out)
    return out
