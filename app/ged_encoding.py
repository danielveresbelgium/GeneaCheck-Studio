"""Shared GEDCOM decoding, import verification and explicit header repair."""
import codecs
import re
import unicodedata

from . import ansel
from .i18n import translate

LABELS = {"ASCII": "ascii", "ANSI": "cp1252", "WINDOWS-1252": "cp1252",
          "CP1252": "cp1252", "ANSEL": ansel.NAME, "UTF-8": "utf8"}
BOMS = ((codecs.BOM_UTF8, "utf8"), (codecs.BOM_UTF16_LE, "utf-16-le"),
        (codecs.BOM_UTF16_BE, "utf-16-be"))
DECL = re.compile(r"(?i)(?:\A|(?<=[\r\n]))1 CHAR(?: ([^\r\n]*))?(?=[\r\n]|\Z)")
END = re.compile(r"(?<=[\r\n])0 ")


class EncodingChoice(ValueError):
    """Requires an explicit import decision."""


def header(text):
    end = END.search(text)
    return text[:end.start()] if end else text


def decode(data, choice=None):
    bom, codec = next(((b, c) for b, c in BOMS if data.startswith(b)), (b"", None))
    if bom:
        text = data[len(bom):].decode(codec)
        head = header(text)
    else:
        end = re.search(rb"(?<=[\r\n])0 ", data)
        head = data[:end.start() if end else None].decode("latin1")
    declarations = list(DECL.finditer(head))
    if len(declarations) > 1:
        raise ValueError(translate("encoding.conflict"))
    decl = declarations[0] if declarations else None
    label = (decl[1] or "").strip().upper() if decl else None
    if choice is not None and choice not in LABELS and not (bom and choice == "UNICODE"):
        raise ValueError(translate("encoding.conflict"))
    if bom:
        expected = "UTF-8" if codec == "utf8" else "UNICODE"
        if choice and choice != expected:
            raise ValueError(translate("encoding.conflict"))
        if decl and label not in (expected, codec.upper()) and not choice:
            raise EncodingChoice(translate("encoding.conflict"))
    else:
        codec = LABELS.get(choice or (label if decl else "UTF-8"))
        if not codec or b"\0" in data:
            raise EncodingChoice(translate("project.invalid_encoding").format(charset=label if label and re.fullmatch(r"[a-zA-Z0-9_-]{1,32}", label) else "?"))
        try:
            text = data.decode(codec)
        except UnicodeDecodeError as exc:
            raise EncodingChoice(translate("encoding.invalid").format(
                codec=codec, offset=exc.start)) from exc
    if choice:
        text = repair(text, choice)
    return text, codec, bom


def repair(text, choice):
    head = header(text)
    line = "1 CHAR " + choice
    if DECL.search(head):
        return DECL.sub(line, head) + text[len(head):]
    first = re.match(r"0 HEAD(\r\n|\n\r?|\r)", text)
    if not first:
        raise ValueError(translate("encoding.conflict"))
    return text[:first.end()] + line + first[1] + text[first.end():]


def imported(raw, choice=None):
    original, codec, bom = decode(raw, choice)
    if choice:
        before = raw[len(bom):].decode(codec)
    else:
        before = original
    canonical = raw
    if codec == ansel.NAME:
        canonical = raw.replace(b"\xcd", b"e").replace(b"\xce", b"o")
    if bom + before.encode(codec) != canonical:
        raise ValueError(translate("message.round_trip"))
    return original, codec, bom


def equivalent(left, right, codec):
    return left == right or (codec == ansel.NAME and
                             unicodedata.normalize("NFD", left) == unicodedata.normalize("NFD", right))


def preserve_aliases(raw, original):
    """Match unambiguous original lines only. Never guess which e/o was raised."""
    from collections import Counter
    if raw == original.replace(b"\xcd", b"e").replace(b"\xce", b"o"):
        return original
    replacements = {}
    counts = Counter()
    for line in original.splitlines(True):
        if b"\xcd" in line or b"\xce" in line:
            key = line.replace(b"\xcd", b"e").replace(b"\xce", b"o")
            if replacements.setdefault(key, line) != line:
                raise ValueError(translate("encoding.alias"))
            counts[key] += 1
    lines = raw.splitlines(True)
    if Counter(line for line in lines if line in replacements) != counts:
        raise ValueError(translate("encoding.alias"))
    return b"".join(replacements.get(line, line) for line in lines)


def encoded(text, codec, bom, aliases=None):
    try:
        raw = bom + text.encode(codec)
    except UnicodeEncodeError as exc:
        raise ValueError(translate("encoding.edit").format(codec=codec, offset=exc.start)) from exc
    if aliases:
        raw = preserve_aliases(raw, aliases)
    result, actual, prefix = decode(raw)
    if (actual, prefix) != (codec, bom) or not equivalent(result, text, codec):
        raise ValueError(translate("message.round_trip"))
    return raw
