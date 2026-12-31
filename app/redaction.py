"""Whole-token matching for the report and research privacy projections."""
from datetime import date
import re
import unicodedata


_TOKEN = re.compile(r"@[^@\s]+@|[\w\u0300-\u036f]+|\s+|.", re.S)


def tokens(text):
    for match in _TOKEN.finditer(text):
        value = match[0]
        key = " " if value.isspace() else unicodedata.normalize("NFC", value.casefold())
        yield key, match.start(), match.end()


class Redactor:
    """Index name variants once. Prefer the longest match at each position."""

    def __init__(self, names, ids=()):
        self.index = {}
        for ident in ids:
            if ident:
                self.add(ident)
        for raw in names:
            self.add(raw.strip())
            self.add(raw.replace("/", "").strip())
            self.add(" ".join(raw.replace("/", " ").split()))

    def add(self, text):
        if text:
            node = self.index
            for key, _, _ in tokens(text):
                node = node.setdefault(key, {})
            node[None] = True

    def sub(self, replacement, text):
        if not self.index or not text:
            return text
        parts = list(tokens(text))
        result = []
        cursor = 0
        for i, (key, start, _) in enumerate(parts):
            if start < cursor or key not in self.index:
                continue
            node = self.index
            end = start
            for j in range(i, len(parts)):
                token, _, stop = parts[j]
                node = node.get(token)
                if node is None:
                    break
                if None in node:
                    end = stop
            if end > start:
                result.extend((text[cursor:start], replacement))
                cursor = end
        result.append(text[cursor:])
        return "".join(result)


_CONTACT = re.compile(r"(?i)\S+@\S+|(?:https?://|www\.)\S+|\+?\d{2,4}(?:\.\d{2,4}){3,}|\+?\d[\d ()-]{6,}\d")


def _historical(value):
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            date.fromisoformat(value)
        except ValueError:
            return False
        return True
    if re.fullmatch(r"[0-9]{4} *- *[0-9]{4}", value):
        first, last = map(int, value.split("-"))
        return 1000 <= first <= last <= date.today().year
    return False


def _contact(match):
    value = match[0]
    # Exempt only entire date sequences outside explicit contact contexts.
    prefix = match.string[max(0, match.start() - 32):match.start()]
    if re.search(r"(?i)(?:\b(?:tel|telephone|telefoon|phone|mobile|mobiel|gsm|fax)|\+)[.: (]*$", prefix):
        return "[…]"
    if _historical(value) or all(_historical(part) for part in value.split()):
        return value
    return "[…]"


def without_contacts(text):
    return _CONTACT.sub(_contact, text)
