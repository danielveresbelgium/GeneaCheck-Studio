"""Core v1 external research service. Only explicit projections cross this boundary."""

from . import privacy, mcp_access
from functools import cached_property
from itertools import islice
from pathlib import Path
import time, os
from .api import Core, DEFAULT, Tree, Families, external_submission, require, research
from .ordering import tokens, fold, parts
from .submission import Invalid, issue


def visible(n, living, policy=None):
    return n and n.tag == "INDI" and (living or (policy or privacy.load()).allows(n))


class View:
    def __init__(self, c, living=False, reports=False, policy=None):
        self.c = c
        self.policy = policy or privacy.effective(living)
        self.living = self.policy.mode == 'unrestricted'
        self.reports = reports
        c._need("person", "family", "source", "research", "project")

    @cached_property
    def tree(self):
        return Tree(self.c._p)

    @cached_property
    def graph(self):
        return Families(self.tree)

    def allowed(self, n):
        return visible(n, self.living, self.policy) and self.tree.find(n.id) == n

    def find(self, x, tag="INDI"):
        n = self.tree.find(x)
        if not n or n.tag != tag or tag == "INDI" and not self.allowed(n):
            raise KeyError()
        return n

    def entity_allowed(self, ident):
        n = self.tree.find(ident)
        if n and n.tag == "FAM":
            members = self.graph.members[n]
            return bool(members) and all(self.allowed(p) for p, _ in members)
        return self.allowed(n)

    def redact(self, data):
        if self.living:
            return data
        import re
        terms = set()
        for n in self.tree.kind("INDI"):
            if not self.allowed(n):
                if n.id:
                    terms.add(n.id)
                for name in n.all("NAME"):
                    raw = name.value.strip()
                    terms.update([raw, raw.replace("/", "").strip()])
        terms.discard("")
        if not terms:
            return data
        pattern = re.compile("|".join(map(re.escape, sorted(terms, key=len, reverse=True))), re.I)
        def clean(v):
            if isinstance(v, str):
                return pattern.sub("[…]", v)
            if isinstance(v, dict):
                return {k: clean(item) for k, item in v.items()}
            if isinstance(v, (list, tuple)):
                return [clean(item) for item in v]
            return v
        return clean(data)

    def person(self, n):
        return dict(
            id=n.id,
            name=n.val("NAME")[:250],
            events=[
                dict(type=e.tag, date=e.val("DATE")[:150], place=e.val("PLAC")[:250])
                for e in n.kids
                if e.tag in ("BIRT", "BAPM", "CHR", "DEAT", "BURI", "RESI")
            ][:30],
        )

    def members(self, f):
        for n, child in self.graph.members[f]:
            if self.allowed(n):
                yield dict(
                    id=n.id,
                    name=n.val("NAME")[:250],
                    role="child" if child else "partner",
                )

    def relatives(self, n, role, depth, limit):
        queue = [(n, 0)]
        seen = {n}
        for parent, d in queue:
            if d >= depth:
                continue
            for m, k, f in self.graph.relatives(parent):
                if (
                    not self.allowed(m)
                    or role
                    and not k.endswith(role)
                    or d
                    and k != (role or "parent")
                ):
                    continue
                yield dict(
                    id=m.id,
                    name=m.val("NAME")[:250],
                    via=parent.id,
                    role=k,
                    family=f.id if f else None,
                    generation=d + 1,
                )
                if (
                    k in ("child", "parent")
                    and k == (role or "parent")
                    and m not in seen
                    and len(queue) <= limit
                ):
                    queue.append((m, d + 1))
                    seen.add(m)

    def alternatives(self, n):
        def keys(person):
            return {
                (tuple(tokens(surname)), token)
                for surname, given in map(parts, person.all("NAME"))
                if surname
                for token in tokens(given)
            }

        names = keys(n)
        if not names:
            return
        for m in self.tree.kind("INDI"):
            if n == m or not self.allowed(m):
                continue
            if names.intersection(keys(m)):
                dates = lambda p: {
                    e.tag: e.val("DATE")
                    for e in p.kids
                    if e.tag in ("BIRT", "DEAT", "BURI", "CHR", "BAPM")
                    and e.val("DATE")
                }
                left, right = dates(n), dates(m)
                yield dict(
                    **self.person(m),
                    reason="name variant only",
                    different_dates={
                        k: [v, right[k]]
                        for k, v in left.items()
                        if right.get(k, v) != v
                    },
                )

    def history(self, x):
        for h in self.c.discovery_index(x):
            if self.allowed(self.tree.find(h["target"])):
                if not self.reports:
                    h.pop("objective", None)
                    if h["outcome"] not in (
                        "found",
                        "inconclusive",
                        "completed",
                        "unknown",
                        "conflicting",
                        "none",
                    ):
                        h["outcome"] = "withheld"
                yield h

    @cached_property
    def withheld_sources(self):
        return {r.value for n in self.tree.kind("INDI") if not self.allowed(n)
                for r in n.walk() if r.tag == "SOUR"}

    @cached_property
    def visible_sources(self):
        # A report grant alone must not reveal hidden people's source titles.
        return {entry["source"] for n in self.tree.kind("INDI")
                if self.allowed(n) for entry in self.evidence(n)}

    def source_allowed(self, ident):
        return self.living or ident in self.visible_sources

    def evidence(self, n):
        from .archive import addresses

        for k, r in addresses(n):
            if r.tag == "SOUR" and (self.living or r.value not in self.withheld_sources) and (s := self.tree.find(r.value)) and s.tag == "SOUR":
                yield dict(
                    source=s.id,
                    address=k,
                    **(
                        dict(title=s.val("TITL")[:300], page=r.val("PAGE")[:300])
                        if self.reports
                        else {}
                    ),
                )

    def context(self, x, depth, limit):
        n = self.find(x)
        take = lambda rows: list(islice(rows, limit))
        history = take(self.history(x))
        candidates = take(self.alternatives(n))
        findings = [
            dict(code=f["code"], severity=f["severity"]) for f in self.c.validate(x)
        ][:limit]
        reported = (
            [
                self.c.discovery(h["id"])
                .get("external", {})
                .get("conflicts", "")[:1000]
                for h in history
            ]
            if self.reports
            else []
        )
        repeated = []
        for tag in ("BIRT", "DEAT", "BAPM", "CHR", "BURI"):
            dates = list(
                dict.fromkeys(e.val("DATE")[:150] for e in n.all(tag) if e.val("DATE"))
            )
            if len(dates) > 1:
                repeated.append(dict(event=tag, dates=dates[:limit]))
        return dict(
            differing_event_dates=repeated,
            reported_conflicts=list(filter(None, reported)),
            person=self.person(n),
            relationships=take(self.relatives(n, "", depth, limit)),
            citations=take(self.evidence(n)),
            history=history,
            objectives=[h["objective"] for h in history if h.get("objective")],
            candidates=candidates,
            conflicts=[
                dict(id=m["id"], dates=m["different_dates"])
                for m in candidates
                if m["different_dates"]
            ],
            findings=findings,
            missing=[k for k in ("BIRT", "DEAT") if not n.get(k)]
            + (
                []
                if any(k == "parent" and self.allowed(m) for m, k, _ in self.graph.relatives(n))
                else ["parent"]
            ),
        )

    def read(
        self,
        name,
        id="",
        query="",
        depth=1,
        role="",
        limit=12,
        offset=0,
        fuzzy=0,
        objective="",
        severity="", code="", detail=False, baptism_years=1,
    ):
        from .audit import AUDITS, scan, source
        if name in AUDITS:
            return scan(self, name, id, severity, code, detail, offset, limit, baptism_years)
        def page(rows):
            items = list(islice(rows, offset, offset + limit + 1))
            return dict(
                items=items[:limit],
                next_offset=offset + limit if len(items) > limit else None,
            )

        if name == "project_integrity":
            return dict(integrity=self.c.integrity())
        if name == "person_search":
            return page(
                dict(id=n.id, name=n.val("NAME")[:250], match=h)
                for n, h in self.c.search_names(filter(self.allowed, self.tree.kind("INDI")), query, fuzzy)
            )
        if name == "family_search":
            self.find(id)
            return page(
                dict(id=f.id, child=k) for f, k in self.graph.links[self.find(id)]
            )
        if name == "family_get":
            result = page(self.members(self.find(id, "FAM")))
            if offset == 0 and not result["items"]:
                raise KeyError()
            return result
        if name == "source_search" and self.reports:
            return page(
                dict(id=s.id, title=s.val("TITL")[:300])
                for s in self.tree.kind("SOUR")
                if self.source_allowed(s.id) and fold(query) in fold(s.val("TITL"))
            )
        if name in ("source_get", "source_citations") and self.reports and not self.source_allowed(id):
            raise KeyError()
        if name == "source_get" and self.reports:
            return source(self, self.find(id, "SOUR"), detail, offset, limit)
        if name == "source_citations" and self.reports:
            self.find(id, "SOUR")
            return page(
                dict(owner=a["owner"], address=a["address"])
                for a in self.c.citations(id)
                if self.allowed(self.tree.find(a["owner"]))
            )
        if name == "discovery_get" and self.reports:
            row = self.c.discovery(id)
            self.find(row["target"])
            row.pop("verification", None)
            return row
        if name == "discovery_list":
            if id:
                self.find(id)
            return page(self.history(id))
        if name == "validate_project":

            def valid(f):
                return all(self.entity_allowed(i) for i in f["entities"])

            return page({**f, "params": {}} for f in self.c.validate(id) if valid(f))
        n = self.find(id)
        if name == "person_get":
            return self.person(n)
        if name == "person_relationships":
            return page(self.relatives(n, role, depth, offset + limit))
        if name == "person_sources":
            return page(self.evidence(n))
        if name == "person_possible_duplicates":
            return page(self.alternatives(n))
        if name == "research_context":
            return dict(objective=objective, **self.context(id, depth, limit))
        raise PermissionError()


class AgentService:
    def __init__(self, path: Path, submit=False, living=False, reports=False, mode=None, *, edit=False):
        policy = privacy.effective(living, mode)
        if (
            not path.is_absolute()
            or path.suffix.lower() != ".gcs"
            or ".." in path.parts
            or path.drive.startswith("\\")
            or ":" in str(path)[2:]
        ):
            raise ValueError()
        if os.name == "nt":
            import ctypes

            if len(path.drive) != 2 or ctypes.windll.kernel32.GetDriveTypeW(
                path.anchor
            ) not in (2, 3):
                raise PermissionError()
        if (
            any(
                p.is_symlink() or p.is_junction() or os.path.isreserved(p.name)
                for p in [*reversed(path.parents), path]
            )
            or path.stat().st_nlink != 1
        ):
            raise PermissionError()
        self.path = path.resolve(strict=True)
        if self.path != path or not path.is_file():
            raise ValueError()
        self.identity = path.stat()
        from .mcp_branch import Requests
        self.branches = Requests()
        self.access = mcp_access.load(self.path)
        self._edit = edit and self.access.mode == "edit"
        self._submit = (
            (self._edit or submit and (self.access.legacy or self.access.mode in ("research", "edit")))
            and os.access(path, os.W_OK)
            and os.access(path.parent, os.W_OK)
            and not (
                path.name == "snapshot.gcs" and (path.parent / "info.json").is_file()
            )
        )
        self.policy = policy
        self.living = self.policy.mode == 'unrestricted'
        self.reports = reports
        self.open(False).close()

    @property
    def submit(self):
        return bool(self._submit and self.access == mcp_access.load(self.path))

    @property
    def edit(self):
        return bool(self._edit and self.submit)

    def open(self, write):
        # SQLite may access sidecars even for a read. Recheck for every lease.
        for suffix in ("-wal", "-shm", "-journal", ".documents", ".backups"):
            side = self.path.with_name(self.path.name + suffix)
            if side.is_symlink() or side.is_junction() or (
                side.is_file() and side.stat().st_nlink != 1
            ):
                raise PermissionError()
        if (
            not os.path.samestat(self.identity, self.path.stat())
            or self.path.resolve() != self.path
            or self.path.stat().st_nlink != 1
        ):
            raise PermissionError()
        return Core(self.path, DEFAULT, "MCP", readonly=not write)

    def call(self, name, args, client=""):
        if name in ("branch_analyze", "branch_preview", "branch_execute"):
            return self.branches.call(self, name, args)
        write = name == "research_submit"
        if write and not self.submit:
            raise PermissionError()
        data = (
            external_submission(args["submission"])
            if write or name == "research_validate_submission"
            else None
        )
        start = time.perf_counter()
        with self.open(write) as c:
            view = View(c, self.living, self.reports, self.policy)
            if data:
                try:
                    view.find(data.target)
                except KeyError:
                    raise Invalid(
                        [issue("$.target", "unavailable", "visible person ID")]
                    )
                if write and args["revision"] != c.revision():
                    raise ValueError("stale_revision")
                result = c.submit(
                    data, dry_run=not write, unique=True, client=client[:100]
                )
                if write:
                    result["status"] = "Pending"
            elif name == "project_info":
                result = c.project()
                result.pop("metadata")
                result.update(
                    access_mode="edit" if self.edit else "research" if self.submit else "read_only",
                    submit_enabled=self.submit,
                    writable=self.submit and os.access(self.path, os.W_OK),
                    include_living=self.living,
                    privacy_mode=self.policy.mode, age_threshold=self.policy.age,
                    reports=self.reports,
                )
            else:
                result = view.read(name, **args)
            revision = c.revision()
            lease_start = c._lease_start
        return dict(
            ok=True,
            data=result if name == "project_info" else view.redact(result),
            revision=revision,
            lease_upper_ms=round((time.perf_counter() - lease_start) * 1000, 2),
            access_ms=round((time.perf_counter() - start) * 1000, 2),
        )
