from .i18n import reference
from .locking import serialized
import csv
import io
import json
import os
import sqlite3
from pathlib import Path

from .check import check, limits, span
from .core import decode, parse, version


def measurable(item, rs):
    """Do not close chronology conflicts when the evidence simply disappears."""
    _, i, msg, detail, _ = item
    r = rs[i]

    def dated(record, tag):
        values = list(record.dates(tag))
        return len(values) == 1 and bool(span(values[0]))

    kind = msg.split("|")[0]
    local = {
        "Born after death": ("BIRT", "DEAT"),
        "High age": ("BIRT", "DEAT"),
        "Burial before death": ("BURI", "DEAT"),
        "Divorce before marriage": ("MARR", "DIV"),
    }
    if kind in local:
        return all(dated(r, k) for k in local[kind])
    if kind == "Conflicting dates":
        return bool(list(r.dates(detail))) and all(span(v) for v in r.dates(detail))
    if kind in (
        "Marriage before birth",
        "Marriage after death",
        "Young spouse",
        "Parent born later",
        "Young parent",
        "Maternal age",
        "Birth after parental death",
    ):
        ids = detail.split(" → ")
        if not all(x in r.all("HUSB") + r.all("WIFE") + r.all("CHIL") for x in ids):
            return True
        people = [next((p for p in rs if p[0].id == x), None) for x in ids]
        if not all(people):
            return False
        return dated(
            people[0],
            "DEAT"
            if kind in ("Marriage after death", "Birth after parental death")
            else "BIRT",
        ) and (dated(people[1], "BIRT") if len(people) > 1 else dated(r, "MARR"))
    return True


class Project:
    @classmethod
    def new(cls, path, name, author="", description=""):
        path = Path(path)
        if not name.strip() or path.suffix.lower() != ".gcs" or path.with_name(path.name + ".documents").exists():
            raise ValueError(reference('message.choose_a_new_gcs_project_name'))
        if path.with_name(path.name + ".backups").exists():
            raise FileExistsError(path)
        meta = dict(name=name.strip(), author=author.strip(), description=description.strip())
        return cls(path, metadata=meta)

    def __init__(self, path, source=None, *, metadata=None, readonly=False):
        self.path = Path(path)
        if metadata:
            s = "0 HEAD\n1 GEDC\n2 VERS 7.0\n1 SOUR GeneaCheck\n0 TRLR\n"
            data = s.encode()
            self.path.touch(exist_ok=False)
        elif source:
            data = Path(source).read_bytes()
            s, codec, bom = decode(data)
            parse(s)
            if bom + s.encode(codec) != data:
                raise ValueError(reference('message.round_trip'))
            self.path.touch(exist_ok=False)
        elif not self.path.is_file():
            raise FileNotFoundError(path)
        self.db = db = sqlite3.connect(self.path.as_uri()+"?mode=ro", uri=True) if readonly else sqlite3.connect(path)
        db.execute("pragma trusted_schema=off")
        if source or metadata:
            db.executescript("""create table meta(source,original,head);
            create table revisions(id integer primary key,stamp,label,content,marks,settings);""")
            db.execute(
                "insert into meta values(?,?,1)", (str(Path(source).resolve()) if source else "", data)
            )
            db.execute(
                "insert into revisions values(1,datetime('now','localtime'),'Import',?,'{}',?)",
                (s, json.dumps(limits)),
            )
            if metadata:
                db.execute("update revisions set label=?,marks=?", ("New Project", json.dumps({"_project": metadata})))
            db.commit()
        self._snapshot = db.execute("pragma data_version").fetchone()
        self.source, data, self.head = db.execute("select * from meta").fetchone()
        _, self.codec, self.bom = decode(data)
        self.load()

    def load(self, *, reuse=None):

        self.head = self.db.execute("select head from meta").fetchone()[0]
        self.s, m, c = self.db.execute(
            "select content,marks,settings from revisions where id=?", (self.head,)
        ).fetchone()
        self.marks = json.loads(m)
        from .archive import workspace

        self.research = workspace(self.marks)
        self.settings = limits | json.loads(c)
        self.saved_settings = c
        if reuse is None or reuse != (self.s,self.settings):
            self.rs = parse(self.s)
            self.results = check(self.rs, self.settings)

    def save(self):
        """Check committed state through an independent read-only connection."""
        from contextlib import closing

        if self.db.in_transaction:
            raise ValueError(reference('message.a_change_is_still_in_progress'))
        with closing(sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("pragma trusted_schema=off")
            row = db.execute(
                "select source, head, content, marks, settings from meta join revisions on id=head"
            ).fetchone()
            if (not row or row[:3] != (self.source, self.head, self.s)
                    or json.loads(row[3]) != self.marks or row[4] != self.saved_settings):
                raise ValueError(reference('message.project_changed_on_disk_reopen_it_before'))

    def save_as(self, path):
        from contextlib import closing
        from tempfile import TemporaryDirectory
        from shutil import copyfile
        from .archive import digest, document_path, workspace

        target = Path(path).absolute()
        folder = target.with_name(target.name + ".documents")
        if target.suffix.lower() != ".gcs" or target.resolve() == Path(self.source).absolute():
            raise ValueError(reference('message.choose_a_new_gcs_project_name'))
        if target.exists() or folder.exists() or target.is_symlink() or folder.is_symlink():
            raise FileExistsError(target)
        self.save()
        # Stage on the destination volume. Windows rename refuses existing names.
        with TemporaryDirectory(dir=target.parent) as tmp:
            snapshot = Path(tmp) / "copy.gcs"
            media = Path(tmp) / "media"
            media.mkdir()
            with closing(sqlite3.connect(snapshot)) as db:
                db.execute("pragma trusted_schema=off")
                self.db.backup(db)
                if db.execute("select head from meta").fetchone()[0] != self.head:
                    raise ValueError(reference('message.project_changed_reopen_it_before_copying'))
                copied = {}
                with db:
                    for revision, raw in db.execute("select id, marks from revisions").fetchall():
                        marks = json.loads(raw)
                        docs = workspace(marks)["documents"]
                        changed = False
                        for item in docs.values():
                            if not item.get("managed"):
                                continue
                            src = document_path(self, item)
                            if (len(Path(item["path"]).parts) != 2 or ":" in item["path"]
                                    or src.parent.name != self.path.name + ".documents"
                                    or src.resolve().parent.parent != self.path.resolve().parent
                                    or src.resolve().parent != src.parent.absolute()
                                    or src.is_symlink() or src.stat().st_nlink != 1):
                                raise ValueError(reference('message.invalid_managed_document_path'))
                            dest = media / src.name
                            if dest not in copied:
                                copyfile(src, dest)
                                copied[dest] = digest(dest)
                            if copied[dest] != item["sha"]:
                                from .i18n import translate as t
                                raise ValueError(t("project.doc_changed").format(file=src.name))
                            item["path"] = str(Path(folder.name) / src.name)
                            changed = True
                        if changed:
                            marks["_research"]["documents"] = docs
                            db.execute("update revisions set marks=? where id=?",
                                       (json.dumps(marks), revision))
                if db.execute("pragma integrity_check").fetchall() != [("ok",)]:
                    raise ValueError(reference('message.project_copy_failed_sqlite_verification'))
            if copied:
                media.rename(folder)
            try:
                snapshot.rename(target)
            except Exception:
                if copied:
                    folder.rename(media)
                raise
        return Project(target)


    def history(self):
        return self.db.execute(
            "select id,stamp,label from revisions order by id"
        ).fetchall()

    @serialized
    def change(self, label="", s=None, marks=None, settings=None, step=0, verify=None, critical=None):
        if self.path.name=="snapshot.gcs" and (self.path.parent/"info.json").is_file():
            raise ValueError("project.protected")
        s = self.s if s is None else s
        if (
            version(self.s) != version(s)
            or decode(self.bom + s.encode(self.codec))[0] != s
        ):
            raise ValueError(
                reference('project.conversion_blocked_tags_dates_and_links_may')
            )
        s.encode(self.codec)
        # Only the single-call external submission host owns this fresh snapshot.
        # No GEDCOM changes, mutation callbacks, history jumps or settings edits.
        reuse = getattr(self, "_fresh_submission", False) and s == self.s and not (
            step or verify or critical or settings is not None
        )
        records = self.rs if reuse else parse(s)
        if s != self.s:
            removed = {r[0].id for r in self.rs if r[0].tag == "SOUR" and r[0].id} - {
                r[0].id for r in records if r[0].tag == "SOUR"
            }
            if removed and (
                any(l.value in removed for r in records for l in r)
                or any(x in str(self.research) for x in removed)
            ):
                raise ValueError(
                    reference('project.a_source_is_still_linked_keep_its')
                )
        current = self.results if reuse else check(records, settings or self.settings)
        if not step:
            marks = dict(self.marks if marks is None else marks)
            if "_project" in self.marks:
                marks["_project"] = self.marks["_project"]
            if "_research" in self.marks and "_research" not in marks:
                marks["_research"] = self.marks["_research"]
            resolved = dict(marks.get("_resolved", {}))

            if audit := getattr(self, "_operation", None):
                marks["_coreAudit"] = self.marks.get("_coreAudit", []) + [audit]

            def identity(item):
                source = records if isinstance(item, list) else self.rs
                owner = source[item[1]][0].id or str(item[1])
                _, i, msg, detail, _ = item
                return json.dumps(
                    [
                        owner,
                        msg,
                        detail
                        if msg.startswith(
                            (
                                "Parent born",
                                "Young parent",
                                "Maternal",
                                "Birth after",
                                "Possible duplicate",
                                "Marriage ",
                                "Young spouse",
                                "Conflicting dates",
                            )
                        )
                        else "",
                    ]
                )

            from collections import Counter

            active = {identity(list(r)): r for r in current}
            counts = Counter(identity(list(r)) for r in current)
            previous = Counter(map(identity, self.results))
            for item in self.results:
                token = identity(item)
                if token not in active:
                    if len(records) != len(self.rs) or measurable(item, records):
                        resolved[token] = [
                            self.head,
                            list(item),
                            marks.get("note:" + item[-1], ""),
                        ]
                else:
                    key = active[token][-1]
                    for prefix in ("", "note:", "pair:"):
                        old = prefix + item[-1]
                        if old in marks and previous[token] == counts[token] == 1:
                            marks[prefix + key] = marks[old]
            for token in list(resolved):
                if token in active or (
                    len(records) == len(self.rs)
                    and resolved[token][1][1] < len(records)
                    and not measurable(resolved[token][1], records)
                ):
                    resolved.pop(token, None)
            if resolved or "_resolved" in marks:
                marks["_resolved"] = resolved
        target = self.head + (step or 1)
        if step and target not in [r[0] for r in self.history()]:
            return
        if not step and s != self.s and not critical:
            before = {r[0].id: r.raw() for r in self.rs if r[0].id}
            after = {r[0].id: r.raw() for r in records if r[0].id}
            if before.keys() - after.keys():
                critical = "delete"
            elif sum(before.get(k) != v for k,v in after.items()) >= 20:
                critical = "batch"
        if critical:
            from . import backups
            if getattr(self, "_synchronous", False):
                self.save()
                backups.create(self.path, "protective", critical)
            elif critical in ("migration", "restore") or backups.read_options()[2]:
                self.save()
                backups.run_task(lambda: backups.create(self.path, "protective", critical))
        with self.db as db:
            db.execute("begin immediate")
            if hasattr(self, "_snapshot") and db.execute("pragma data_version").fetchone()!=self._snapshot:
                raise ValueError("project.reopen_project")
            if db.execute(
                "select content,marks,settings from revisions join meta on head=id where id=?",
                (self.head,),
            ).fetchone() != (
                self.s,
                json.dumps(self.marks) if self.marks else "{}",
                self.saved_settings,
            ):
                raise ValueError('project.reopen_project')
            if not step:
                db.execute("delete from revisions where id>?", (self.head,))
                db.execute(
                    "insert into revisions values(?,datetime('now','localtime'),?,?,?,?)",
                    (
                        target,
                        label,
                        s,
                        json.dumps(self.marks if marks is None else marks),
                        json.dumps(settings or self.settings),
                    ),
                )
            db.execute("update meta set head=?", (target,))
            if verify:
                verify(
                    db.execute(
                        "select content from revisions where id=?", (target,)
                    ).fetchone()[0]
                )
        self.load(reuse=(s,self.settings) if reuse else None)

    def export(self, path, lang=0):
        p = Path(path)
        ext = p.suffix.lower()
        if ":" in p.name or p.resolve() == Path(self.source).absolute():
            raise ValueError('project.protected')
        from .report import translate
        tr = lambda s: translate(s, lang)
        rows = [
            [
                i + 1,
                self.rs[i][0].id,
                level,
                tr(msg),
                detail,
                self.marks.get(key, 0),
                self.marks.get("note:" + key, ""),
            ]
            for level, i, msg, detail, key in self.results
        ]
        header = tr(
            'project.record_id_severity_finding_detail_status_note'
        ).split()
        if ext == ".ged":
            data = self.bom + self.s.encode(self.codec)

            def verify(raw):
                s = decode(raw)[0]
                rs = parse(s)
                if (
                    raw != data
                    or "".join(r.raw() for r in rs) != self.s
                    or check(rs, self.settings) != self.results
                ):
                    raise ValueError(reference('message.round_trip'))

            verify(data)
        elif ext == ".json":
            data = json.dumps(
                dict(
                    records=[r.raw() for r in self.rs],
                    findings=[dict(zip(header, r)) for r in rows],
                    settings=self.settings,
                ),
                ensure_ascii=False,
                indent=2,
            ).encode()
        elif ext == ".csv":
            buf = io.StringIO()
            csv.writer(buf).writerows(
                [
                    [
                        (
                            "'" + v
                            if isinstance(v, str)
                            and v.lstrip().startswith(("=", "+", "-", "@"))
                            else v
                        )
                        for v in row
                    ]
                    for row in [header] + rows
                ]
            )
            data = buf.getvalue().encode("utf-8-sig")
        elif ext == ".md":
            import html

            data = (
                "# GeneaCheck Studio\n\n"
                + "\n".join(
                    "| "
                    + " | ".join(
                        html.escape(str(x)).replace("|", "&#124;") for x in row
                    )
                    + " |"
                    for row in [header, ["---"] * 6] + rows
                )
            ).encode()
        else:
            raise ValueError(ext)
        with p.open("xb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if ext == ".ged":
            verify(p.read_bytes())
        elif p.read_bytes() != data:
            raise ValueError(reference('message.write_verification'))
        return len(rows)
