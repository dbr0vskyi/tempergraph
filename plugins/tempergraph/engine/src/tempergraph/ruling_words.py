"""The words of a ruling and of a continued thread (spec ruling-and-continuation-words, RCW)."""

from __future__ import annotations

from tempergraph.improve.pause_facts import OPERATOR_REASONS

# RCW-B1: the one sentence, the same in every place that says what a ruling may do.
RULING_WORDS = (
    "A ruling may say how to read a criterion or settle a dispute between judges; it does not change what a run "
    "must deliver. A criterion is left out or changed by starting a continued thread: "
    "tempergraph run <workflow> <request> --continues <workflow>/<task id> --left-out <label>=<reason> "
    "(--changed for a change)."
)


def continuation_command(thread_id: str) -> str:
    """RCW-B6: the command that continues a thread, with the thread named and the rest left as placeholders."""
    workflow = thread_id.partition("/")[0]  # split_thread lives in a module that needs langgraph; help must not
    return (f"tempergraph run {workflow} <request> --continues {thread_id} --left-out <label>=<reason> "
            f"--reason <{'|'.join(OPERATOR_REASONS)}>")
