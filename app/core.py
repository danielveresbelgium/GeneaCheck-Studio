from .i18n import reference
from .ged_encoding import decode as decode
import re
from dataclasses import dataclass


@dataclass
class Line:
    raw: str
    n: int

    def __post_init__(self):
        self.body = self.raw.rstrip("\r\n")
        self.end = self.raw[len(self.body) :]
        m = re.fullmatch(
            r"(\d{1,2}) (?:(@[^@\s]+@) )?([A-Za-z0-9_]+)(?: (.*))?", self.body
        )
        self.level, self.id, self.tag, self.value = (
            m.groups("") if m else (-1, "", "?", "")
        )
        self.level = int(self.level)


class Record(list):
    def all(self, tag):
        return [l.value for l in self if l.level == 1 and l.tag == tag]

    def get(self, tag):
        return next(iter(self.all(tag)), "")

    def dates(self, tag):
        active = False
        for l in self:
            if l.level == 1:
                active = l.tag == tag
            if active and l.level == 2 and l.tag == "DATE":
                yield l.value

    def date(self, tag):
        return next(self.dates(tag), "")

    def label(self):
        return (
            self.get("NAME").replace("/", "")
            or self.get("TITL")
            or " + ".join(filter(None, [self.get("HUSB"), self.get("WIFE")]))
        )

    def raw(self):
        return "".join(l.raw for l in self)


def parse(s):
    from .work_progress import report
    report("task.read")
    records = []
    for n, m in enumerate(re.finditer(r"[^\r\n]*(?:\r\n|\r|\n|$)", s), 1):
        if n % 2048 == 0:
            report("task.read", m.start(), len(s))
        if not m[0]:
            break
        line = Line(m[0], n)
        if not records or line.level == 0 or re.match(r"^0(?:\s|$)", line.body):
            records.append(Record())
        records[-1].append(line)
    if not records:
        raise ValueError(reference('core.empty'))
    return records


def version(s):
    return re.findall(r"(?m)^1 GEDC\r?\n2 VERS ([^\r\n]+)", s)


def replace(records, i, s):
    if len(parse(s)) != 1:
        raise ValueError(reference('message.1_record'))
    if i + 1 < len(records) and not s.endswith(("\n", "\r")):
        s += records[i][-1].end or "\r\n"
    return "".join(s if j == i else r.raw() for j, r in enumerate(records))
