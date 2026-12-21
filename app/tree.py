"""Lossless editable projection of the current revision."""

from collections import defaultdict
import re
from .core import Line, parse
from .check import span


def date_input(s):
    s = s.strip()
    if not s:
        return ""
    normal = s.upper()
    for word, code in [
        ("ABOUT", "ABT"),
        ("BEFORE", "BEF"),
        ("AFTER", "AFT"),
        ("BETWEEN", "BET"),
        ("ESTIMATED", "EST"),
    ]:
        normal = re.sub("^" + word + " ", code + " ", normal)
    normal = re.sub(r"^(\d{3,4})\s*[-–]\s*(\d{3,4})$", r"BET \1 AND \2", normal)
    normal = re.sub(
        r"\b(JANUARY|FEBRUARY|MARCH|APRIL|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER)\b",
        lambda m: m[0][:3],
        normal,
    )
    return normal if span(normal) else s


class Node:
    def __init__(self, line):
        self.line = line
        self.tag = line.tag
        self.value = line.value
        self.id = line.id
        self.kids = []

    def all(self, k):
        return [n for n in self.kids if n.tag == k]

    def get(self, k):
        return next(iter(self.all(k)), None)

    def val(self, k):
        return self.get(k).value if self.get(k) else ""

    def add(self, k, v=""):
        n = Node(Line(f"{self.line.level + 1} {k}", 0))
        n.value = v
        self.kids.append(n)
        return n

    def put(self, k, v):
        n = self.get(k)
        if n and not v and not n.kids:
            self.kids.remove(n)
        elif n:
            n.value = v
        elif v:
            self.add(k, v)

    def walk(self):
        yield self
        for n in self.kids:
            yield from n.walk()

    def raw(self, end):
        for n in self.walk():
            l = n.line
            if n.value == l.value:
                body = l.body
            else:
                if "\r" in n.value or "\n" in n.value:
                    raise ValueError("Use a single line.")
                body = l.body[: len(l.body) - len(l.value)].rstrip() + (
                    " " + n.value if n.value else ""
                )
            yield body, l.end if l.n else end


class Tree:
    def __init__(self, p):
        self.p = p
        self.roots = []
        self.index = defaultdict(list)
        self.end = next((l.end for r in p.rs for l in r if l.end), "\r\n")
        for i, r in enumerate(p.rs):
            stack = []
            for l in r:
                node = Node(l)
                while len(stack) > 1 and stack[-1].line.level >= l.level:
                    stack.pop()
                if stack:
                    stack[-1].kids.append(node)
                else:
                    self.roots.append(node)
                    node.i = i
                    if node.id:
                        self.index[node.id].append(node)
                stack.append(node)

    def text(self):
        lines = [pair for r in self.roots for pair in r.raw(self.end)]
        s = "".join(
            v + (e or self.end if j < len(lines) - 1 else e)
            for j, (v, e) in enumerate(lines)
        )
        if len(parse(s)) != len(self.roots):
            raise ValueError("Record boundary")
        return s

    def find(self, x):
        hits = self.index.get(x, [])
        return hits[0] if len(hits) == 1 else None

    def kind(self, k):
        return [r for r in self.roots if r.tag == k]

    def family(self, f, links):
        """links = ordered (role, person reference, pedigree or None)."""
        if self.find(f.id) != f:
            raise ValueError(
                "The family needs a unique reference.|Het gezin heeft een unieke verwijzing nodig."
            )
        from .kinship import repeats

        if repeats(f) or any(
            x == f.id for p in self.kind("INDI") for _, x in repeats(p)
        ):
            raise ValueError(
                "Review repeated family links first.|Controleer eerst de dubbele gezinskoppelingen."
            )
        old = [n for n in f.kids if n.tag in ("HUSB", "WIFE", "CHIL")]
        new = [x for _, x, _ in links]
        if len(set(new)) != len(new) or any(
            sum(k == role for k, _, _ in links) > 1 for role in ["HUSB", "WIFE"]
        ):
            raise ValueError(
                "Choose distinct people for each role.|Kies verschillende personen per rol."
            )
        for x in new:
            if not self.find(x) or self.find(x).tag != "INDI":
                raise ValueError(
                    "Choose a person from the list.|Kies iemand uit de lijst."
                )
        before = self.edges()
        wanted = {(k, x) for k, x, _ in links}
        for n in old:
            if (n.tag, n.value) in wanted:
                wanted.remove((n.tag, n.value))
                continue
            self.unlink(f, n)
        for k, x, _ in links:
            if (k, x) in wanted:
                f.add(k, x)
        reverse = {(x, "FAMC" if k == "CHIL" else "FAMS"): ped for k, x, ped in links}
        previous = {(n.value, "FAMC" if n.tag == "CHIL" else "FAMS") for n in old}
        for person in self.kind("INDI"):
            for tag in ("FAMC", "FAMS"):
                refs = [n for n in person.all(tag) if n.value == f.id]
                key = (person.id, tag)
                if key not in reverse and key not in previous:
                    continue
                if refs and self.find(person.id) != person:
                    raise ValueError("Ambiguous family member.|Onduidelijk gezinslid.")
                if key not in reverse:
                    for n in refs:
                        self.unlink(person, n)
                else:
                    ref = refs[0] if refs else person.add(tag, f.id)
                    for n in refs[1:]:
                        self.unlink(person, n)
                    if tag == "FAMC" and reverse[key] is not None:
                        ref.put("PEDI", reverse[key])
        after = self.edges()
        for parent, child in after - before:
            stack = [child]
            seen = set()
            while stack:
                x = stack.pop()
                if x == parent:
                    raise ValueError(
                        "This would make someone their own ancestor.|Dit maakt iemand een eigen voorouder."
                    )
                if x not in seen:
                    seen.add(x)
                    stack.extend(y for a, y in after if a == x)

    def unlink(self, owner, n):
        if any(c.tag != "PEDI" or c.kids for c in n.kids):
            raise ValueError(
                "This link contains extra details. Review them in the advanced editor first.|Deze koppeling bevat extra gegevens. Bekijk de geavanceerde editor."
            )
        owner.kids.remove(n)

    def edges(self):
        return {
            (p.value, c.value)
            for f in self.kind("FAM")
            for p in f.all("HUSB") + f.all("WIFE")
            for c in f.all("CHIL")
        }
