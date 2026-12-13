"""The summary command: `tool summary <file>` prints the count of lines and of words of a text file."""

import sys
from pathlib import Path

PROMPT = Path(__file__).with_name("summary_prompt.md")


def _words(text):
    return [w for w in text.split() if w.strip()]


def summarise(text):
    lines = text.splitlines()
    return {"lines": len(lines), "words": len(_words(text))}


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2 or args[0] != "summary":
        print("usage: tool summary <file>", file=sys.stderr)
        return 2
    path = Path(args[1])
    if not path.is_file():
        print(f"no such file: {path}", file=sys.stderr)
        return 1
    got = summarise(path.read_text())
    print(f"{got['lines']} lines, {got['words']} words")
    return 0
