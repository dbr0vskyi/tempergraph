"""The engine's run (EBD-AC1, EBD-AC2)."""

from core.run import run


def test_a_declaration_without_steps_returns_the_entries():  # EBD-AC2
    assert run({}, [{"a": 1}]) == [{"a": 1}]
