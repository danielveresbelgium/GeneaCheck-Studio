"""Strict whole-text codec for GEDCOM ANSEL (5.5.1 Appendix C and 5.3).
Spacing and modifier tables use the Unicode mappings documented in
https://chronoplexsoftware.com/gedcomvalidator/gedcom/GEDCOM%20ANSEL.pdf
"""
import codecs
import re
import unicodedata

from .work_progress import report

NAME = "gedcom_ansel"
BASE = {i: chr(i) for i in range(128)}
for start, chars in (
    (0xA1, "ŁØĐÞÆŒʹ·♭®±ƠƯʼ"),
    (0xB0, "ʻłøđþæœʺı£ð"),
    (0xBC, "ơư□■°ℓ℗©♯¿¡"),
    (0xCF, "ß"),
):
    BASE.update(enumerate(chars, start))
SPACING = {c: i for i, c in BASE.items()}
# Two obsolete mid-line forms share Unicode letters with ASCII.
BASE.update({0xCD: "e", 0xCE: "o"})
MARK = dict(enumerate(map(chr, (
    0x309, 0x300, 0x301, 0x302, 0x303, 0x304, 0x306, 0x307,
    0x308, 0x30C, 0x30A, 0xFE20, 0xFE21, 0x315, 0x30B, 0x310,
    0x327, 0x328, 0x323, 0x324, 0x325, 0x333, 0x332, 0x326,
    0x31C, 0x32E, 0xFE22, 0xFE23, 0x338,
)), 0xE0))
MARK[0xFE] = "\u0313"
PREFIX = {c: i for i, c in MARK.items()}


def unpack(raw, errors="strict"):
    data = bytes(raw)
    if errors != "strict":
        raise ValueError(errors)
    parts = []
    pos = 0
    for index, match in enumerate(re.finditer(rb"[\xe0-\xfc\xfe]+[\x00-\xff]?|[\x80-\xff]", data)):
        a, b = match.span()
        if index % 4096 == 0:
            report("task.read", a, len(data))
        base = data[b-1]
        if base not in BASE or (b-a > 1 and (base <= 32 or base == 127)):
            raise UnicodeDecodeError(NAME, data, a, b, "invalid byte or missing base character")
        parts.append(data[pos:a].decode("ascii"))
        parts.append(BASE[base] + "".join(MARK[v] for v in data[a:b-1][::-1]))
        pos = b
    parts.append(data[pos:].decode("ascii"))
    return "".join(parts), len(data)


def pack(text, errors="strict"):
    if errors != "strict":
        raise ValueError(errors)
    out = bytearray()
    pos = 0
    for index, match in enumerate(re.finditer(r"[^\x00-\x7f]+", text)):
        a, b = match.span()
        if index % 4096 == 0:
            report("task.read", a, len(text))
        out.extend(text[pos:a].encode("ascii"))
        marks = bytearray()

        def flush():
            if marks:
                base = out.pop()
                out.extend(reversed(marks))
                out.append(base)
                marks.clear()

        for i in range(a, b):
            char = text[i]
            units = char if char in SPACING else unicodedata.normalize("NFD", char)
            for unit in units:
                if unit in PREFIX and out and out[-1] > 32 and out[-1] != 127:
                    marks.append(PREFIX[unit])
                elif unit == "\u031b" and out and out[-1] in b"OoUu":
                    out[-1] = SPACING[unicodedata.normalize("NFC", chr(out[-1]) + unit)]
                elif unit in SPACING:
                    flush()
                    out.append(SPACING[unit])
                else:
                    raise UnicodeEncodeError(NAME, text, i, i+1, "unsupported or orphan mark")
        flush()
        pos = b
    out.extend(text[pos:].encode("ascii"))
    return bytes(out), len(text)


def lookup(name):
    if name == NAME:
        return codecs.CodecInfo(name=NAME, encode=pack, decode=unpack)


codecs.register(lookup)
