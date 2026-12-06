"""Reads the rows of a data file."""


def parse_row(line):
    return line.split(",")


def load(path):
    return [parse_row(line) for line in path.read_text().splitlines()]
