# Wire contract v1

Public methods return detached JSON values or None. Inputs use Python Paths and the dataclasses below. Data means a JSON object. Preserve Unicode, GEDCOM pointers including @ delimiters, ordered nested children and raw DATE text (ABT, BET … AND, FROM … TO). Search normalization never replaces original values. Absent children are missing, empty strings represent supplied empty fields and null identifies no pointer or unknown confidence. Only original bytes and GEDCOM export preserve line layout. Record represents people, families, events, sources and citations by tag. Task and assessment maps retain project keys. Discovery index is revision-local. External submissions have a persistent operation UUID.

Preview has id, kind, revision, entities, warnings and diff. Keep it unchanged. An approval token is opaque. Result revision is the committed head. Resolve Finding.key via the language catalog and display params separately. Some historical details remain literal. Catch validation ValueError, invalid ID KeyError, PermissionError, OSError or sqlite3.Error. Use app.api.error(exc) before returning failures to an adapter. Avoid logging raw exceptions, claims, diffs or access URLs.

Additive optional fields can appear within v1. Ignore unknown output fields. Changes to required fields, authorization semantics or ID interpretation require a new version. Internal revision marks and GUI classes are outside this compatibility promise.

```python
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


@dataclass(frozen=True)
class Evidence:
    name: str
    reference: str
    text: str
    classification: str
    access: str
    url: str = ""
    status: str = "unverified"
    origin: str = "suggestion"


@dataclass(frozen=True)
class Submission:
    target: str
    objective: str
    provider: str
    date: str
    evidence: Evidence
    claim: dict[str, str]
    summary: str = ""
    outcome: str = ""
    confidence: float | None = None
    uncertainties: str = ""
    conflicts: str = ""
    next_steps: str = ""
    consulted: tuple[Evidence, ...] = ()



```
