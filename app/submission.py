"""Shared external contract. Keep historical in-process Submission callers compatible."""

from datetime import date
from urllib.parse import urlsplit
import re
from . import research


class Invalid(ValueError):
    def __init__(self, issues):
        self.issues = issues
        super().__init__("invalid_submission")


def obj(fields, required=()):
    return dict(
        type="object",
        properties=fields,
        required=list(required),
        additionalProperties=False,
    )


TEXT = dict(type="string", maxLength=65536)


def texts(names):
    return dict.fromkeys(names.split(), TEXT)


SOURCE = obj(
    {
        **texts("name reference text classification access url status origin"),
        "classification": dict(enum=list(research.classes)),
        "status": dict(enum="accessed unverified inaccessible not_accessed".split()),
        "origin": dict(enum="record user ai project hypothesis suggestion".split()),
    },
    "name reference text classification access".split(),
)
SCHEMA = obj(
    {
        **texts(
            "target objective provider date summary outcome uncertainties conflicts next_steps model"
        ),
        "claim": obj(
            {
                **dict.fromkeys(research.fields, dict(type="string", maxLength=3000)),
                "kind": dict(enum=research.kinds),
            },
            ["kind"],
        ),
        "evidence": SOURCE,
        "consulted": dict(type="array", items=SOURCE, maxItems=100),
        "confidence": dict(type=["number", "null"], minimum=0, maximum=1),
    },
    "target objective provider date claim evidence".split(),
)


def safe_url(url):
    try:
        u = urlsplit(url)
        return bool(
            u.scheme in ("https", "http")
            and u.hostname
            and not u.username
            and not u.password
            and not u.query
            and not u.fragment
            and not re.search(r"[\s\\@?#\x00-\x1f]", url)
            and (u.port is None or u.port > 0)
        )
    except ValueError:
        return False


def issue(path, code, expected):
    return dict(
        field=path.split(".")[-1],
        path=path,
        code=code,
        reason={
            "required": "Required field absent",
            "blank": "Blank text",
            "unknown": "Unexpected property",
            "choice": "Unsupported choice",
            "date": "Invalid calendar date",
            "unsafe_url": "Unsafe or malformed source address",
            "excerpt": "Quotation missing from source text",
            "text": "Wrong type, excessive length or control character",
            "format": "Invalid character or length",
            "link": "Link in claim text",
            "range": "Number outside allowed range",
            "unavailable": "Person missing or inaccessible",
        }.get(code, "Input violates " + code),
        expected=expected,
        recoverable=True,
    )


def validate(data):
    errors = []

    def check(v, s, p):
        def bad(code, expected):
            errors.append(issue(p, code, expected))

        if "enum" in s:
            if v not in s["enum"]:
                bad("choice", s["enum"])
        elif s["type"] == "object":
            if type(v) != dict:
                return bad("type", "object")
            for k in s["required"]:
                if k not in v:
                    errors.append(issue(p + "." + k, "required", s["properties"][k]))
            for k, x in v.items():
                if k not in s["properties"]:
                    errors.append(issue(p + "." + k, "unknown", list(s["properties"])))
                else:
                    check(x, s["properties"][k], p + "." + k)
        elif s["type"] == "array":
            if type(v) != list or len(v) > 100:
                return bad("size", "array of up to 100 sources")
            for i, x in enumerate(v):
                check(x, s["items"], f"{p}[{i}]")
        elif s["type"] == "string":
            if (
                type(v) != str
                or len(v) > s["maxLength"]
                or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]", v)
            ):
                return bad("text", s)
            key = p.split(".")[-1]
            if key in ("target", "objective", "provider", "name") and not v.strip():
                bad("blank", "non-empty text")
            if p == "$.date" or key == "access" and parent_accessed(p):
                try:
                    date.fromisoformat(v)
                except ValueError:
                    bad("date", "YYYY-MM-DD")
            if key == "url" and v and not safe_url(v):
                bad(
                    "unsafe_url",
                    "HTTP(S) without credentials, query, fragment or whitespace",
                )
            if p in ("$.conflicts", "$.uncertainties") and re.search(
                r"(?i)https?:|www\.|://", v
            ):
                bad("link", "put URLs in evidence.url")
            if p.startswith("$.claim."):
                if re.search(r"(?i)https?:|www\.|://", v):
                    bad("link", "put URLs in evidence.url")
                if key in ("value", "date", "place") and (
                    len(v) > 200 or re.search(r"[\x00-\x1f@]", v)
                ):
                    bad("format", "up to 200 characters without controls or @")
                if (
                    key == "quote"
                    and isinstance(data.get("evidence"), dict)
                    and v not in str(data["evidence"].get("text", ""))
                ):
                    bad("excerpt", "verbatim substring of evidence.text")
        elif v is not None and (type(v) not in (int, float) or not 0 <= v <= 1):
            bad("range", "0 to 1 or null")

    def parent_accessed(p):
        src = (
            data["evidence"]
            if p.startswith("$.evidence")
            else data["consulted"][int(p.split("[")[1].split("]")[0])]
        )
        return src.get("status") == "accessed"

    check(data, SCHEMA, "$")
    if errors:
        raise Invalid(errors[:32])
