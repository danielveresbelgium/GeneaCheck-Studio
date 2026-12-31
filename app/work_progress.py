"""Cooperative progress for pure calculations. No Qt dependency in Core."""
from contextvars import ContextVar

observer = ContextVar("observer", default=None)


def report(stage, done=0, total=0):
    callback = observer.get()
    if callback:
        callback(stage, done, total)
