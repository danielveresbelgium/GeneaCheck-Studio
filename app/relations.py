"""Read-only family resolution, including one-sided and dangling links."""

from collections import defaultdict


class Families:
    def __init__(self, tree):
        self.tree = tree
        self.links = defaultdict(dict)
        self.members = defaultdict(dict)
        self.parents = defaultdict(dict)
        self.broken = defaultdict(list)
        for f in tree.kind("FAM"):
            if tree.find(f.id) != f:
                continue
            for ref in f.kids:
                if ref.tag not in ("HUSB", "WIFE", "CHIL"):
                    continue
                n = tree.find(ref.value)
                if n and n.tag == "INDI":
                    self.link(n, f, ref.tag == "CHIL")
                else:
                    self.broken[f].append(ref.tag)
        for n in tree.kind("INDI"):
            for ref in n.all("FAMC") + n.all("FAMS"):
                f = tree.find(ref.value)
                if f and f.tag == "FAM":
                    self.link(n, f, ref.tag == "FAMC")
                else:
                    self.broken[n].append(ref.tag)

    def link(self, n, f, child):
        self.links[n][f, child] = True
        self.members[f][n, child] = True
        if child:
            self.parents[n][f] = True

    def siblings(self, n):
        found = {}
        for f in self.parents[n]:
            parents = {p for p, c in self.members[f] if not c}
            families = {f}
            for p in parents:
                families.update(g for g, c in self.links[p] if not c)
            for g in families:
                other = {p for p, c in self.members[g] if not c}
                for peer, c in self.members[g]:
                    if not c or peer == n:
                        continue
                    pedigrees = [
                        a.val("PEDI").upper()
                        for who, fam in ((n, f), (peer, g))
                        for a in who.all("FAMC")
                        if a.value == fam.id
                    ]
                    kind = "sibling"
                    if len(parents) == len(other) == 2 and all(
                        v in ("", "BIRTH") for v in pedigrees
                    ):
                        kind = "full sibling" if parents == other else "half sibling"
                    found.setdefault(peer, set()).add(kind)
        return {
            peer: next(iter(types)) if len(types) == 1 else "sibling"
            for peer, types in found.items()
        }

    def relatives(self, n):
        for f, child in self.links[n]:
            for m, kid in self.members[f]:
                if m != n and not (child and kid):
                    yield m, ("parent" if child else "child" if kid else "partner"), f
        for m, kind in self.siblings(n).items():
            yield m, kind, None
