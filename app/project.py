from . import local_files
from .i18n import reference
from .locking import serialized
import csv
import io
import json
import os
import sqlite3
from pathlib import Path

from .check import check, limits, span
from .core import parse, version
from .ged_encoding import decode, imported, encoded, repair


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
        path = local_files.project_file(path)
        if not name.strip() or path.suffix.lower() != ".gcs" or local_files.local(path.with_name(path.name + ".documents")).exists():
            raise ValueError(reference('message.choose_a_new_gcs_project_name'))
        if local_files.local(path.with_name(path.name + ".backups")).exists():
            raise FileExistsError(path)
        meta = dict(name=name.strip(), author=author.strip(), description=description.strip())
        return cls(path, metadata=meta)

    def __init__(self, path, source=None, *, metadata=None, readonly=False, calculate=None, encoding=None, expected=None):
        prepared = None
        self.path = local_files.project_file(path)
        if metadata:
            s = "0 HEAD\n1 GEDC\n2 VERS 7.0\n1 SOUR GeneaCheck\n0 TRLR\n"
            data = s.encode()
            self.path.touch(exist_ok=False)
        elif source:
            source = local_files.local(source)
            data = source.read_bytes()
            if expected is not None and data != expected:
                raise ValueError("project.reopen_project")

            def inspect_source():
                s, codec, bom = imported(data, encoding)
                records = parse(s)
                return s, dict(limits), records, check(records, dict(limits))

            prepared = calculate(inspect_source) if calculate else inspect_source()
            s = prepared[0]
            self.path = local_files.project_file(self.path)
            self.path.touch(exist_ok=False)
        elif not self.path.is_file():
            raise FileNotFoundError(path)
        self.db = db = sqlite3.connect(self.path.as_uri()+"?mode=ro", uri=True) if readonly else sqlite3.connect(self.path)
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
            if encoding:
                db.execute("update revisions set marks=? where id=1",
                           (json.dumps({"_import_encoding": encoding}),))
            if metadata:
                db.execute("update revisions set label=?,marks=?", ("New Project", json.dumps({"_project": metadata})))
            db.commit()
        self._snapshot = db.execute("pragma data_version").fetchone()
        self.source, data, self.head = db.execute("select * from meta").fetchone()
        try:
            first = db.execute("select marks from revisions where id=1").fetchone()
            choice = json.loads(first[0]).get("_import_encoding") if first else None
            _, self.codec, self.bom = decode(data, choice)
            self._aliases = None
            if self.codec == "gedcom_ansel" and (b"\xcd" in data or b"\xce" in data):
                self._aliases = repair(data.decode("latin1"), choice).encode("latin1") if choice else data
            self.load(reuse=prepared, calculate=calculate)
        except BaseException:
            db.close()
            raise

    def load(self, *, reuse=None, calculate=None):
        from .archive import workspace

        def state():
            return (self.db.total_changes, self.db.execute("pragma data_version").fetchone()[0])

        initial = state()
        head, content, m, c = self.db.execute(
            "select head,content,marks,settings from meta join revisions on id=head"
        ).fetchone()
        marks = json.loads(m)
        research = workspace(marks)
        settings = limits | json.loads(c)
        if reuse is not None and reuse[:2] == (content, settings):
            records, results = reuse[2:]
        else:
            def inspect():
                rows = parse(content)
                return rows, check(rows, settings)

            records, results = calculate(inspect) if calculate else inspect()
        if initial != state():
            raise ValueError("project.reopen_project")
        self.head, self.s, self.marks, self.research = head, content, marks, research
        self.settings, self.saved_settings = settings, c
        self.rs, self.results = records, results
        self._checked = (self.s, self.saved_settings, tuple(self.results))

    def save(self):
        """Check committed state through an independent read-only connection."""
        from contextlib import closing

        if self.db.in_transaction:
            raise ValueError(reference('message.a_change_is_still_in_progress'))
        with closing(sqlite3.connect(local_files.project_file(self.path).resolve().as_uri() + "?mode=ro", uri=True)) as db:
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

        target = local_files.project_file(path)
        folder = local_files.local(target.with_name(target.name + ".documents"))
        if target.suffix.lower() != ".gcs" or target.resolve() == Path(self.source):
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
        if self.path.name=="snapshot.gcs" and local_files.local(self.path.parent/"info.json").is_file():
            raise ValueError("project.protected")
        s = self.s if s is None else s
        if version(self.s) != version(s):
            raise ValueError(
                reference('project.conversion_blocked_tags_dates_and_links_may')
            )
        encoded(s, self.codec, self.bom, self._aliases)
        # Only reuse a checked snapshot for a marks-only revision.
        ordinary = not (step or verify or critical or settings is not None)
        unchanged = (
            s == self.s and self.settings == (limits | json.loads(self.saved_settings))
            and self._checked == (s, self.saved_settings, tuple(self.results))
        )
        reuse = ordinary and unchanged
        records = self.rs if reuse or (step and s == self.s) else parse(s)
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
        current = self.results if reuse or step else check(records, settings or self.settings)
        if not step:
            marks = dict(self.marks if marks is None else marks)
            from .identity import protect
            protect(self, records if s != self.s else self.rs, marks)
            if "_project" in self.marks:
                marks["_project"] = self.marks["_project"]
            if "_research" in self.marks and "_research" not in marks:
                marks["_research"] = self.marks["_research"]
            resolved = dict(marks.get("_resolved", {}))

            if audit := getattr(self, "_operation", None):
                marks["_coreAudit"] = self.marks.get("_coreAudit", []) + [audit]

            def identity(item, source):
                owner = source[item[1]][0].id or str(item[1])
                _, i, msg, detail, _ = item
                return json.dumps([owner, msg, detail])

            # Normalize older coarse tokens from their saved finding detail.
            # Keep the original revision, row and note unchanged.
            normalized = {}
            for token, archived in resolved.items():
                owner, msg, _ = json.loads(token)
                exact = json.dumps([owner, msg, archived[1][3]])
                if exact in normalized and normalized[exact] != archived:
                    raise ValueError(reference("kinship.ambiguous_link"))
                normalized[exact] = archived
            resolved = normalized
            from collections import defaultdict

            active = {identity(r, records) for r in current} if not reuse or resolved else set()

            def review_index(rows, source):
                index = defaultdict(set)
                for severity, i, msg, detail, key in rows:
                    header = source[i][0]
                    owner = header.id or ("raw", source[i].raw())
                    index[(header.tag, owner, severity, msg, detail)].add(key)
                return index

            before_reviews = {} if reuse else review_index(self.results, self.rs)
            after_reviews = {} if reuse else review_index(current, records)
            prefixes = ("", "note:", "pair:")
            transfers = {}
            finding_moves = {}
            for signature, old_keys in before_reviews.items():
                new_keys = after_reviews.get(signature)
                if not new_keys or old_keys == new_keys:
                    continue
                if len(old_keys) != 1 or len(new_keys) != 1:
                    if any(prefix + k in marks for k in old_keys for prefix in prefixes):
                        raise ValueError(reference("kinship.ambiguous_link"))
                    continue
                old_key = next(iter(old_keys))
                new_key = next(iter(new_keys))
                finding_moves["finding:" + old_key] = "finding:" + new_key
                for prefix in prefixes:
                    old = prefix + old_key
                    new = prefix + new_key
                    if old in marks:
                        if new in marks and marks[new] != marks[old]:
                            raise ValueError(reference("kinship.ambiguous_link"))
                        transfers[old] = new
            for old, new in transfers.items():
                marks[new] = marks.pop(old)

            from .references import reconcile
            reconcile(self, records if s != self.s else self.rs, marks, finding_moves, current)

            positions = defaultdict(list)
            for pos, record in enumerate(records if not reuse or resolved else ()):
                if record[0].id:
                    positions[record[0].id].append(pos)

            def still_measurable(token, item):
                owner = json.loads(token)[0]
                if not owner.startswith("@"):
                    return item[1] < len(records) and len(records) == len(self.rs) and measurable(item, records)
                matches = positions[owner]
                if not matches:
                    # No current record to re-evaluate. Historical rows still
                    # refer to the revision where the record existed.
                    return True
                if len(matches) != 1:
                    return False
                current_item = list(item)
                current_item[1] = matches[0]
                return measurable(current_item, records)

            for item in (() if reuse else self.results):
                token = identity(item, self.rs)
                if token not in active and still_measurable(token, item):
                    resolved[token] = [
                        self.head,
                        list(item),
                        marks.get("note:" + item[-1], ""),
                    ]
            for token in list(resolved):
                if token in active or not still_measurable(token, resolved[token][1]):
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
            if critical == "branch":
                from .branch import verified_backup
                verified_backup(self)
            elif getattr(self, "_synchronous", False):
                self.save()
                backups.create(self.path, "protective", critical)
            elif critical in ("migration", "restore") or backups.read_options()[2]:
                self.save()
                backups.run_task(lambda: backups.create(self.path, "protective", critical))
        before_changes = self.db.total_changes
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
            # Updating the head rewrites meta.original on SQLite overflow pages.
            # Reuse those pages immediately, within this one atomic transaction.
            # Keep the original write order for callbacks, triggers and history moves.
            early_head = reuse and not db.execute(
                "select 1 from sqlite_schema where type='trigger' "
                "union all select 1 from sqlite_temp_schema where type='trigger' limit 1"
            ).fetchone()
            if not step:
                db.execute("delete from revisions where id>?", (self.head,))
                if early_head:
                    db.execute("update meta set head=?", (target,))
                payload = json.dumps(self.marks if marks is None else marks)
                options = json.dumps(settings or self.settings, separators=(",", ":"))
                if reuse:
                    # Keep full TEXT rows readable by older Studio versions. SQLite
                    # copies the already verified text without another Python binding.
                    inserted = db.execute(
                        "insert into revisions select ?,datetime('now','localtime'),"
                        "?,content,?,? from revisions where id=?",
                        (target, label, payload, options, self.head),
                    )
                    if inserted.rowcount != 1:
                        raise ValueError("project.reopen_project")
                else:
                    db.execute(
                        "insert into revisions values(?,datetime('now','localtime'),?,?,?,?)",
                        (target, label, s, payload, options),
                    )
            if not early_head:
                db.execute("update meta set head=?", (target,))
            if verify:
                verify(
                    db.execute(
                        "select content from revisions where id=?", (target,)
                    ).fetchone()[0]
                )
        if not step:
            from .identity import appended
            appended(self, before_changes, target)
        # Reuse only after a successful commit and a matching database readback.
        snapshot = (s, self.settings, records, current) if ordinary and not critical else None
        if step and unchanged and not (verify or critical or settings is not None):
            snapshot = (self.s, self.settings, self.rs, self.results)
        self.load(reuse=snapshot)

    def export(self, path, lang=0, *, calculate=None):
        p = local_files.local(path)
        ext = p.suffix.lower()
        if ":" in p.name or p.resolve() == Path(self.source):
            raise ValueError('project.protected')
        if ext == ".ged":
            from .ged_export import export
            return export(self, p, calculate)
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
        if ext == ".json":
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
            from .tables import markdown
            data = markdown("GeneaCheck Studio", header, rows)
        else:
            raise ValueError(ext)
        with p.open("xb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if p.read_bytes() != data:
            raise ValueError(reference('message.write_verification'))
        return len(rows)
