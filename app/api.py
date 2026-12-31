"""GeneaCheck application service, v1. Hosts own sessions and dispatch permissions."""

from __future__ import annotations
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from copy import deepcopy, copy
from contextlib import contextmanager
from . import local_files
from .locking import lease, Locked

import json, difflib, sqlite3
from . import archive, backups, expansion, research, i18n
from .tree import Tree
from .labels import titles
from .contracts import Finding, Record, Relationship, Result, error
from .project import Project
from .relations import Families
from .ordering import historical, fold, person
from .core import parse, decode, version

VERSION = 1
DEFAULT = frozenset("project person family source research submit evidence".split())
ALL = DEFAULT | {"create", "prepare", "approve", "apply", "destroy", "backup", "files"}
Data = dict[str, object]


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
    model: str = ""


def wire(value):
    return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))


def node(n) -> Record:
    return dict(
        id=n.id or None, tag=n.tag, value=n.value, children=[node(c) for c in n.kids]
    )


def require(ok):
    if not ok:
        raise ValueError("core.invalid")


@contextmanager
def operation(p, origin, kind, entities, approved=False, provider=None):
    item = dict(
        id=uuid4().hex,
        time=datetime.now(timezone.utc).isoformat(),
        origin=origin,
        kind=kind,
        entities=entities,
        approved=approved,
        provider=provider,
        revision=p.head + 1,
        result="committed",
    )
    p._operation = item
    try:
        yield item
    finally:
        p._operation = None


def reviewed_import(p, indices, plan):
    with operation(
        p,
        "GUI",
        "import",
        [p.marks["_discoveries"][i]["target"] for i in indices],
        True,
    ):
        research.commit(p, indices, plan, True, True)


from . import privacy


def privacy_review(project, policy=None):
    policy = policy or privacy.load()
    tree = Tree(project)
    for n in tree.kind("INDI"):
        if tree.find(n.id) != n or not policy.allows(n):
            yield n.id, n.val("NAME"), ("ambiguous" if tree.find(n.id) != n else policy.classify(n))



class Core:
    def privacy_review(self, policy=None):
        return privacy_review(self._p, policy)

    def __init__(
        self,
        path: Path,
        caps: frozenset[str] = DEFAULT,
        origin: str = "internal",
        *,
        name: str = "",
        gedcom: Path | None = None,
        readonly: bool = False,
    ):
        self._caps = frozenset(caps)
        require(self._caps <= ALL and origin in ("GUI", "CLI", "MCP", "internal"))
        self._origin = origin
        if name and gedcom is None and "create" in caps:
            self._need("create", "files")
        elif name or gedcom is not None:
            self._need("files", "apply", "approve")
        self._lease = None
        if origin == "CLI":
            if not self._caps <= DEFAULT | {"create", "backup", "files"}:
                raise PermissionError()
            self._readonly = readonly
        if origin == "MCP":
            if name or gedcom or not self._caps <= DEFAULT:
                raise PermissionError()
            self._readonly = readonly
        if origin in ("CLI", "MCP") and not name:
            require(gedcom is None)
            self._lease = lease(path, not readonly)
            self._lease.__enter__()
            if origin == "MCP":
                import time

                self._lease_start = time.perf_counter()
        try:
            self._p = (
                Project.new(path, name)
                if name
                else Project(path, gedcom, readonly=readonly)
            )
            self._p._leased = self._lease is not None and not readonly
            if origin in ("CLI", "MCP"):
                db = self._p.db
                require(
                    set(
                        db.execute(
                            "select type,name from sqlite_master where name not like 'sqlite_%'"
                        )
                    )
                    == {("table", "meta"), ("table", "revisions")}
                )
                require(db.execute("select count(*) from meta").fetchone() == (1,))
                for table, columns in [
                    ("meta", ["source", "original", "head"]),
                    (
                        "revisions",
                        ["id", "stamp", "label", "content", "marks", "settings"],
                    ),
                ]:
                    require(
                        [r[1] for r in db.execute(f"pragma table_info({table})")]
                        == columns
                    )
                require(db.execute("pragma user_version").fetchone() == (0,))
        except BaseException:
            if hasattr(self, "_p"):
                self._p.db.close()
            if self._lease:
                self._lease.__exit__(None, None, None)
            raise
        self._p._synchronous = True

        self._plans = {}
        self._approved = {}

    def _need(self, *caps):
        if not self._caps.issuperset(caps):
            raise PermissionError("core.denied")
        if getattr(self, "_closed", False):
            raise ValueError("core.closed")

    def __enter__(self) -> Core:
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def close(self) -> None:
        self._p.db.close()
        if self._lease:
            self._lease.__exit__(None, None, None)
        self._closed = True
        self._plans.clear()
        self._approved.clear()

    def project(self) -> Data:
        self._need("project")
        p = self._p
        return wire(
            dict(
                api=VERSION,
                revision=p.head,
                format="gcs",
                gedcom=version(p.s),
                metadata=p.marks.get("_project", {}),
                statistics={
                    k: sum(r[0].tag == k for r in p.rs) for k in ("INDI", "FAM", "SOUR")
                },
            )
        )

    def revision(self):
        self._need("project")
        return self._p.head

    def _discovery_id(self, row):
        # A GUI research operation can contain multiple proposals.
        if row.get("external") and row.get("operation"):
            return row["operation"]
        from .identity import stamp
        pos = row["index"]
        entries = self._p.marks.get("_discoveryBindings", [])
        raw = self._p.marks["_discoveries"][pos]
        if pos < len(entries) and entries[pos].get("row") == stamp(raw) and entries[pos].get("id"):
            return entries[pos]["id"]
        # Legacy reads must not write a UUID into an existing project.
        return "legacy-" + stamp([self.revision(), pos, raw])

    def discovery_index(self, target="", status="", objective="", outcome="", date=""):
        return [
            dict(id=self._discovery_id(r), target=r["target"], **h)
            for r in self.discoveries(target, status)
            for h in [self._history_item(r)]
            if (not objective or objective == h["objective"])
            and (not outcome or outcome == h["outcome"])
            and (not date or date == h["date"])
        ]

    def discovery(self, ident):
        for r in self.discoveries():
            if self._discovery_id(r) == ident:
                return dict(
                    {
                        k: r[k]
                        for k in (
                            "claim",
                            "target",
                            "question",
                            "researchDate",
                            "status",
                            "external",
                            "evidence",
                            "verification",
                        )
                        if k in r
                    },
                    id=ident,
                    **self._history_item(r),
                )
        raise KeyError(ident)

    def save(self) -> None:
        self._need("project")
        self._p.save()

    def integrity(self) -> bool:
        self.save()
        return self._p.db.execute("pragma integrity_check").fetchall() == [("ok",)]

    def audit(self) -> list[Result]:
        self._need("project", "research")
        return wire(self._p.marks.get("_coreAudit", []))

    def search(
        self,
        text: str = "",
        tag: str = "INDI",
        offset: int = 0,
        limit: int = 50,
        *,
        xref: str = "",
        birth="",
        death="",
        birthplace="",
        fuzzy=0,
        visible=None,
    ) -> list[Record]:
        self._need({"INDI": "person", "FAM": "family", "SOUR": "source"}[tag])
        require(0 <= offset and 0 < limit <= 500 and 0 <= fuzzy <= 1)
        rows = Tree(self._p).kind(tag)

        def match(n):
            return (
                (visible is None or visible(n))
                and (not xref or n.id == xref)
                and (tag == "INDI" or not text or fold(text) in fold(n.val("TITL")))
                and all(
                    not term
                    or any(fold(term) in fold(e.val(field)) for e in n.all(event))
                    for event, field, term in [
                        ("BIRT", "DATE", birth),
                        ("DEAT", "DATE", death),
                        ("BIRT", "PLAC", birthplace),
                    ]
                )
            )

        candidates = filter(match, rows)
        if text and tag == "INDI":
            ranked = self.search_names(candidates, text, fuzzy)
            return [node(n) | {"match": hit} for n, hit in ranked[offset:offset + limit]]
        key = person if tag == "INDI" else lambda n: fold(n.val("TITL"))
        ordered = sorted(candidates, key=lambda n: (key(n), n.id))
        return [node(n) for n in ordered[offset:offset + limit]]

    @staticmethod
    def search_names(people, query, fuzzy=0):
        """Rank an already visibility-filtered collection before pagination."""
        require(0 <= fuzzy <= 1)
        hits = [(n, h) for n in people if (h := historical(n, query, fuzzy))]
        return sorted(hits, key=lambda pair: (
            Core.name_rank(pair[1]), person(pair[0]), pair[0].id
        ))

    @staticmethod
    def name_rank(hit):
        return (hit["reason"] == "fuzzy", -hit["score"])

    def events(self, xref):
        from .labels import events

        return [e for e in self.get(xref)["children"] if e["tag"] in events]

    def scoped(self, xref, objective):
        require(objective.strip() and len(objective) <= 1000)
        data = self.context(xref)
        row = data["recorded"][0]
        # Withhold free-text source titles, pages and broken pointers in agent context.
        row["facts"] = [fact[:4] for fact in row["facts"] if fact[0] != "SOUR"]
        row["unresolved"] = len(row["unresolved"])
        for finding in data["missing"]:
            finding["params"] = {}
        return dict(
            objective=objective,
            recorded=[row],
            missing=data["missing"],
            pending=[
                dict(id=self._discovery_id(r), kind=r["claim"]["kind"])
                for r in self.discoveries(xref, "Pending")
                if r.get("question") == objective
            ],
        )

    def preview_discovery(self, row):
        self._need("research", "person", "source")
        return dict(
            target=row["target"],
            claim=row["claim"],
            grade=research.grade(row),
            status=row["status"],
        )

    def get(self, xref: str, tag: str = "INDI") -> Record:
        require(xref)
        rows = self.search(tag=tag, xref=xref)
        require(len(rows) == 1)
        return rows[0]

    def relatives(
        self, xref: str, role: str = "", depth: int = 1
    ) -> list[Relationship]:
        self._need("family", "person")
        require(1 <= depth <= 100 and (depth == 1 or role in ("parent", "child")))
        tree = Tree(self._p)
        graph = Families(tree)
        queue = [(expansion.person(tree, xref), 0)]
        seen = {xref}
        out = []
        for n, d in queue:
            if d >= depth:
                continue
            for m, k, f in graph.relatives(n):
                if role and role != k and not (role == "sibling" and k.endswith(role)):
                    continue
                out.append(
                    dict(
                        id=m.id,
                        via=n.id,
                        role=k,
                        family=f.id if f else None,
                        generation=d + 1,
                    )
                )
                if m.id not in seen:
                    queue.append((m, d + 1))
                    seen.add(m.id)
        return out

    def citations(self, source: str, owner: str = "") -> list[Data]:
        self._need("source", "person", "family")
        return [
            dict(owner=r.id, address=a, citation=node(n))
            for r, a, n in archive.citations(Tree(self._p), source)
            if not owner or r.id == owner
        ]

    def workspace(self) -> Data:
        self._need("research", "source", "person", "family")
        return wire(self._p.research)

    def validate(self, xref: str = "") -> list[Finding]:
        self._need("project", "person", "family", "source")
        p = self._p
        out = []
        for level, i, msg, detail, _ in p.results:
            ident = p.rs[i][0].id
            if xref and xref != ident:
                continue
            code = i18n.aliases.get(msg, titles.get(msg, "core.finding"))
            out.append(
                dict(
                    code=code,
                    key=code,
                    severity=["error", "warning", "missing", "info"][level],
                    entities=[ident],
                    params=dict(detail=detail),
                )
            )
        return out

    def duplicates(self, xref: str = "") -> list[Data]:
        self._need("person")
        from .matching import profiles, candidates

        p = self._p
        return [
            dict(ids=[p.rs[i][0].id, p.rs[j][0].id], score=v)
            for i, j, v, _ in candidates(profiles(p.rs, p.settings), p.settings)
            if not xref or xref in (p.rs[i][0].id, p.rs[j][0].id)
        ]

    def context(self, xref: str, depth: int = 0) -> Data:
        self._need("research", "person", "family", "source")
        require(0 <= depth <= 2)
        recorded = research.context(self._p, xref, depth, policy=privacy.load())
        for row in recorded:
            row["checks"] = [
                i18n.aliases.get(m, titles.get(m, "core.finding"))
                for m in row["checks"]
            ]
        return wire(
            dict(
                recorded=recorded,
                pending=[
                    {"index": r["index"], "claim": r["claim"]}
                    for r in self.discoveries(xref, "Pending")
                ],
                missing=[v for v in self.validate(xref) if v["severity"] == "missing"],
            )
        )

    def discoveries(self, target: str = "", status: str = "") -> list[Data]:
        self._need("research", "source", "person")
        return wire(
            [
                dict(index=i, **row)
                for i, row in enumerate(self._p.marks.get("_discoveries", []))
                if (not target or row["target"] == target)
                and (not status or row["status"] == status)
            ]
        )

    def submit(
        self, data: Submission, *, dry_run=False, unique=False, client=""
    ) -> Result:
        self._need(*DEFAULT)
        p = self._p
        if self._origin in ("CLI", "MCP"):
            if self._readonly and not dry_run:
                raise PermissionError()
            unique = True
        info = wire(asdict(data))
        e = info.pop("evidence")
        require(
            all(type(v) == str for v in e.values())
            and e["classification"] in research.classes
        )
        require(
            all(
                type(info[k]) == str
                for k in info
                if k not in ("claim", "consulted", "confidence")
            )
        )
        from urllib.parse import urlsplit

        for source in [e, *info["consulted"]]:
            require(all(type(v) == str for v in source.values()))
            if source["url"]:
                u = urlsplit(source["url"])
                require(
                    u.scheme in ("https", "http")
                    and u.hostname
                    and not u.username
                    and not u.password
                )
        require(
            data.confidence is None
            or type(data.confidence) in (float, int)
            and 0 <= data.confidence <= 1
        )
        require(data.provider.strip() and data.objective.strip() and data.date.strip())
        e["class"] = e.pop("classification")
        if (
            e["status"] != "accessed"
            or e["origin"] not in ("record", "user")
            or not e["access"].strip()
        ):
            e["method"] = "manual_required"
        claim = dict.fromkeys(research.fields, "") | info.pop("claim")
        if data.conflicts:
            claim["conflict"] = data.conflicts[:3000]
        if data.uncertainties:
            claim["interpretation"] = (
                claim["interpretation"] + " " + data.uncertainties
            ).strip()[:3000]
        row = research.extract(json.dumps([claim]), data.target, e)[0]
        import hashlib

        fingerprint = hashlib.sha256(
            json.dumps(
                [data.target, row["claim"], e["reference"], e["name"]], sort_keys=True
            ).encode()
        ).hexdigest()
        if unique and any(
            r.get("fingerprint") == fingerprint for r in self.discoveries(data.target)
        ):
            raise ValueError("duplicate_submission")
        row["fingerprint"] = fingerprint
        try:
            anchor = expansion.person(Tree(p), data.target).val("NAME")
        except (ValueError, KeyError) as exc:
            if self._origin not in ("CLI", "MCP"):
                raise
            from .submission import Invalid, issue

            raise Invalid(
                [issue("$.target", "unavailable", "existing unique person ID")]
            ) from exc
        if dry_run:
            return dict(valid=True, grade=research.grade(row))
        with operation(
            p, self._origin, "submit", [data.target], provider=data.provider
        ) as result:
            row.update(
                anchor=anchor,
                operation=result["id"],
                external=info
                | dict(
                    submitted_claim=data.claim,
                    channel=self._origin,
                    client=client,
                    submitted=result["time"],
                    revision=p.head,
                ),
                question=data.objective,
                researchDate=data.date,
            )
            p._fresh_submission = self._origin in ("CLI", "MCP") and p._leased
            try:
                research.review(p, p.marks.get("_discoveries", []) + [row])
            finally:
                p._fresh_submission = False
        return wire(result)

    def review(
        self,
        index: int,
        revision: int,
        status: str,
        verification: str = "",
        *,
        claim: dict[str, str] | None = None,
        slot: str = "",
        family: str = "",
    ) -> Result:
        self._need(*DEFAULT, "approve")
        p = self._p
        rows = self.discoveries()
        for row in rows:
            row.pop("index")
        require(
            p.head == revision
            and 0 <= index < len(rows)
            and status in ("Accepted", "Rejected", "Pending")
        )
        r = rows[index]
        require(r["status"] != "Imported" and slot in ("", "HUSB", "WIFE"))
        if claim is not None:
            require(status == "Pending")
            r["claim"] = research.validate(wire(claim), r["evidence"])
        if status == "Accepted":
            require(
                verification.strip()
                and research.grade(r).startswith("Supported")
                and (r["claim"]["kind"] != "sibling" or family)
                and (r["claim"]["kind"] not in ("spouse", "child") or slot)
            )
            tree = Tree(p)
            require(not research.review_block(tree, Families(tree), r))
        r.update(status=status, verification=verification, slot=slot, family=family)
        with operation(p, self._origin, "review", [r["target"]], True) as result:
            research.review(p, rows)
        return wire(result)

    def delete_results(self, indices: list[int], revision: int) -> Result:
        self._need(*DEFAULT, "destroy", "approve", "apply")
        with operation(
            self._p, self._origin, "delete_results", indices, True
        ) as result:
            research.delete_results(self._p, set(indices), revision)
        return wire(result)

    def prepare(self, kind: str, **values) -> Data:
        self._need(*DEFAULT, "prepare")
        self.save()
        p = self._p
        v = wire(values)
        tree = Tree(p)
        x = v.get("id", "")
        entities = [x] if x else []
        plan = None
        if kind == "import":
            require(v["revision"] == p.head)
            plan = research.preview(p, v["indices"])
            entities = [plan[1][i]["target"] for i in v["indices"]]
            s, _, warnings, diff = plan
        else:
            require(not any(c in json.dumps(v) for c in ("\\n", "\\r", "\\u0000")))
            if kind == "delete":
                tree = expansion.erase(p, x)
            elif kind == "detach":
                expansion.detach(tree, x, v["family"])
            elif kind == "update":
                require(v["tag"] in ("NAME", "SEX", "OCCU") and v["value"].strip())
                expansion.person(tree, x).put(v["tag"], v["value"])
            elif kind in ("source", "citation"):
                stage = copy(p)
                changes = []
                stage.change = lambda label, s: changes.append(s)
                fields = v["fields"]
                if kind == "source":
                    require(
                        set(fields) <= set("TITL AUTH PUBL TEXT NOTE REPO ABBR".split())
                    )
                    entities = [archive.save_source(stage, "", fields)]
                else:
                    require(set(fields) <= set("PAGE TEXT NOTE QUAY".split()))
                    entities = [
                        archive.save_citation(stage, v["source"], v["address"], fields)
                    ]
                require(changes)
                s = changes[0]
            else:
                require(
                    kind
                    in (
                        "person",
                        "family",
                        "father",
                        "mother",
                        "partner",
                        "parents",
                        "child",
                        "sibling",
                        "join",
                    )
                )
                people = v.get("people", [])
                require(
                    len(people)
                    == (
                        2
                        if kind in ("parents", "family")
                        else 0
                        if kind == "join"
                        else 1
                    )
                )
                require(kind != "person" or isinstance(people[0], dict))
                tree, new = expansion.propose(
                    p,
                    "" if kind == "person" else kind,
                    x,
                    v.get("family", ""),
                    people,
                    v.get("slot", "WIFE" if kind == "mother" else "HUSB"),
                    v.get("ped", ""),
                )
                entities.append(new)
            if kind not in ("source", "citation"):
                s = tree.text()
            s, warnings = expansion.differences(p, s)
            diff = "\n".join(
                difflib.unified_diff(p.s.splitlines(), s.splitlines(), lineterm="")
            )
        require(s != p.s)
        token = uuid4().hex
        preview = wire(
            dict(
                id=token,
                kind=kind,
                revision=p.head,
                entities=entities,
                warnings=warnings,
                diff=diff,
            )
        )
        self._plans[token] = (
            deepcopy(preview),
            s,
            plan,
            v,
            p.db.execute("pragma data_version").fetchone(),
        )
        return preview

    def approve(self, preview: Data, *, resolve: bool = False) -> str:
        self._need("approve")
        self.save()
        stored = self._plans[preview["id"]]
        require(stored[0] == preview and (not preview["warnings"] or resolve))
        if preview["kind"] in ("delete", "detach", "update"):
            self._need("destroy")
        token = uuid4().hex
        self._approved[token] = self._plans.pop(preview["id"])
        return token

    def apply(self, token: str) -> Result:
        self._need("apply")
        p = self._p
        preview, s, plan, v, version = self._approved.pop(token)
        require(
            p.head == preview["revision"]
            and version == p.db.execute("pragma data_version").fetchone()
        )
        with operation(
            p, self._origin, preview["kind"], preview["entities"], True
        ) as result:
            if plan:
                research.commit(p, v["indices"], plan, True, True)
            else:
                p.change(
                    "Core " + preview["kind"],
                    s,
                    verify=lambda text: require(
                        text == s and expansion.differences(p, text)[0] == s
                    ),
                )
        return wire(result)

    @staticmethod
    def _history_item(r):
        return dict(
            index=r["index"],
            objective=r.get("question"),
            date=r.get("researchDate"),
            status=r["status"],
            evidence_grade=research.grade(r),
            review_status="Accepted" if r["status"] == "Imported" else r["status"],
            import_status=r["status"] == "Imported",
            outcome=r.get("external", {}).get("outcome") or research.outcome(r),
        )

    def history(self, target: str = "") -> list[Data]:
        return [self._history_item(r) for r in self.discoveries(target)]

    def evidence(self, owner: str, address: str = "") -> list[Data]:
        self._need("person", "family", "source")
        root = Tree(self._p).find(owner)
        require(root and root.tag in ("INDI", "FAM"))
        return [
            dict(address=k, source=n.value, citation=node(n))
            for k, n in archive.addresses(root)
            if n.tag == "SOUR" and (not address or k.startswith(address + "/"))
        ]

    def backups(self) -> list[Data]:
        self._need("backup")
        return [info for _, info in backups.listing(self._p.path)]

    def backup(self, kind: str = "manual") -> str:
        self._need("backup")
        require(kind in ("manual", "protective"))
        return backups.create(self._p.path, kind, "core").parent.name

    def prepare_restore(self, ident: str) -> Data:
        self._need("backup")
        for path, info in backups.entries(self._p.path):
            if info.get("id") == ident:
                require(not path.is_symlink() and backups.checksum(path) == info["sha"])
                from contextlib import closing

                with closing(
                    sqlite3.connect(local_files.project_file(path).resolve().as_uri() + "?mode=ro", uri=True)
                ) as db:
                    require(
                        db.execute("pragma integrity_check").fetchall() == [("ok",)]
                    )
                return info
        raise KeyError(ident)

    def structured(self) -> list[Record]:
        self._need("person", "family", "source", "project", "files")
        return [node(n) for n in Tree(self._p).roots]

    def validate_import(self, path: Path) -> Data:
        self._need("files")
        from .check import check

        raw = local_files.local(path).read_bytes()
        text, codec, bom = decode(raw)
        require(bom + text.encode(codec) == raw)
        records = parse(text)
        return dict(
            records=len(records),
            issues=len(check(records, self._p.settings)),
            encoding=codec,
        )

    def export(self, path: Path, **options) -> None:
        self._need(*DEFAULT, "files")
        if path.suffix.lower() in (".ged", ".json"):
            self._p.export(path)
            return
        from .publish import save, generate, Publication, Options

        fmt = path.suffix[1:]
        require(fmt != "png")
        data = (
            None
            if fmt in ("ged", "json")
            else generate(Publication(self._p, Options(**options)), fmt)
        )
        save(self._p, path, fmt, data)


def external_submission(data):
    """Decode untrusted v1 input before exposing it to the review workflow."""
    from .submission import validate

    validate(data)
    from datetime import date
    from urllib.parse import urlsplit

    def clean(x):
        require(
            type(x) == str
            and len(x) <= 65536
            and not any(ord(ch) < 32 and ch not in "\r\n\t" for ch in x)
        )
        x.encode("utf8")
        return x

    def evidence(raw):
        require(type(raw) == dict)
        e = Evidence(**{k: clean(v) for k, v in raw.items()})
        require(e.name.strip() and e.classification in research.classes)
        require(e.status in {"accessed", "unverified", "inaccessible", "not_accessed"})
        require(
            e.origin in {"record", "user", "ai", "project", "hypothesis", "suggestion"}
        )
        if e.status == "accessed":
            date.fromisoformat(e.access)
        if e.url:
            u = urlsplit(e.url)
            require(
                not u.query
                and not u.fragment
                and not u.netloc.count("@")
                and not any(ch.isspace() for ch in e.url)
            )
        return e

    require(type(data) == dict)
    values = dict(data)
    other = values.pop("consulted", [])
    require(type(other) == list and len(other) <= 100)
    primary = evidence(values.pop("evidence"))
    require(
        type(values["claim"]) == dict and set(values["claim"]) <= set(research.fields)
    )
    for value in values["claim"].values():
        clean(value)
    for k, v in values.items():
        if k not in ("claim", "confidence"):
            clean(v)
    date.fromisoformat(values["date"])
    return Submission(**values, evidence=primary, consulted=tuple(map(evidence, other)))
