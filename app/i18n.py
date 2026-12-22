"""Data-only language packs and compatibility with persisted pre-0.8 identifiers."""

import json
from pathlib import Path
import re
from string import Formatter
import sys

BASE = Path(__file__).resolve().parent
ROOT = (
    Path(sys.executable).parent if getattr(sys, "frozen", False) else BASE.parent
) / "locales"


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate key " + k)
        result[k] = v
    return result


def read(path):
    if path.stat().st_size > 4_000_000:
        raise ValueError("oversized catalog")
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def fields(text):
    if not isinstance(text, str) or not text.strip() or "\0" in text:
        raise ValueError("invalid text")
    text.encode("utf8")
    fields = []
    for _, field, fmt, conv in Formatter().parse(text):
        if field is not None:
            if fmt or conv or not re.fullmatch(r"[a-zA-Z_]\w*|\d+", field):
                raise ValueError("invalid placeholder")
            fields.append(field)
    return sorted(fields)


def valid(value, ref):
    if isinstance(ref, dict):
        return (
            isinstance(value, dict)
            and set(value) == {"one", "other"}
            and all(valid(value[k], ref[k]) for k in ref)
        )
    return (
        fields(value) == fields(ref)
        and value.count("<") == ref.count("<")
        and re.findall(r"<[^>]*>", value) == re.findall(r"<[^>]*>", ref)
    )


def validate(path, reference):
    errors = []
    try:
        data = read(path)
        meta = data.get("_meta") if isinstance(data, dict) else None
        if not (
            isinstance(meta, dict)
            and meta.get("code") == path.stem
            and re.fullmatch(r"[a-z]{2,3}(?:-[a-z0-9]{2,8})*", path.stem)
            and isinstance(meta.get("name"), str)
            and meta["name"].strip()
            and len(meta["name"]) <= 70
            and meta["name"].isprintable()
            and "<" not in meta["name"]
        ):
            return {}, ["invalid metadata"]
        clean = {"_meta": meta}
        for k in sorted(reference.keys() - data.keys()):
            errors.append("missing " + k)
        for k in sorted(data.keys() - reference.keys()):
            errors.append("unused " + k)
        for k in (data.keys() & reference.keys()) - {"_meta"}:
            try:
                if valid(data[k], reference[k]):
                    clean[k] = data[k]
                    continue
            except (TypeError, ValueError):
                pass
            errors.append("invalid placeholders or text " + k)
        return clean, errors
    except (ValueError, OSError, RecursionError) as exc:
        return {}, [str(exc)]


def discover(root):
    result = {"en": EN}
    for path in sorted(root.glob("*.json")):
        data, _ = validate(path, EN)
        if data:
            result[path.stem] = data
    return result


def select(code):
    global current
    code = str(code).lower()
    current = code if code in catalogs else "en"
    return current == "nl"


def reference(key):
    return EN[key]


def legacy(key):
    return LEGACY[key]


def translate(key, code=None, count=None):
    key = aliases.get(key, key)
    value = catalogs.get(code or current, EN).get(key, EN.get(key, key))
    if isinstance(value, dict):
        return value["one" if count == 1 else "other"].format(count=count)
    return value


EN = (
    read(BASE / "reference.json")
    if (BASE / "reference.json").exists()
    else read(ROOT / "en.json")
)
LEGACY = read(BASE / "legacy.json")
aliases = {v: k for k, v in EN.items() if isinstance(v, str)}
aliases.update({v: k for k, v in LEGACY.items()})
aliases["Open"] = "message.open"
catalogs = discover(ROOT)
current = "en"
