"""Core v1 wire structures. IDs retain GEDCOM delimiters."""

from __future__ import annotations
from typing import TypedDict
import sqlite3


class Record(TypedDict):
    tag: str
    id: str | None
    value: str
    children: list[Record]


class Relationship(TypedDict):
    id: str
    via: str
    role: str
    family: str | None
    generation: int


class Finding(TypedDict):
    code: str
    key: str
    severity: str
    entities: list[str]
    params: dict[str, str]


class Result(TypedDict):
    id: str
    time: str
    origin: str
    kind: str
    entities: list[str | int]
    approved: bool
    provider: str | None
    revision: int
    result: str


class Error(TypedDict):
    code: str
    key: str
    params: dict[str, str]


def error(exc: Exception) -> Error:
    """Sanitize lower layer exceptions before crossing an integration boundary."""
    code = "core.invalid"
    if isinstance(exc, PermissionError):
        code = "core.denied"
    elif isinstance(exc, sqlite3.OperationalError):
        code = "core.storage"
    elif isinstance(exc, OSError):
        code = "core.io"
    elif str(exc) in ("project.reopen_project", "core.closed"):
        code = str(exc)
    return dict(code=code, key=code, params={})
