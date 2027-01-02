"""Verified GEDCOM publication. Only the owner thread accesses SQLite."""
import os
from tempfile import NamedTemporaryFile

from . import local_files
from .check import check
from .core import decode, parse
from .ged_encoding import encoded, equivalent
from .i18n import reference
from contextlib import nullcontext
from .locking import lease
from .work_progress import report


def export(project, dest, calculate):
    if dest.exists():
        raise FileExistsError(dest)
    parent = dest.parent.stat()
    head, text = project.head, project.s
    settings, findings = project.settings.copy(), tuple(project.results)
    codec, bom = project.codec, project.bom
    aliases = project._aliases
    pending = None

    def prepare():
        nonlocal pending
        report("ged.write")
        data = encoded(text, codec, bom, aliases)
        report("ged.write")
        with NamedTemporaryFile(dir=local_files.local(dest.parent), delete=False) as out:
            pending = local_files.local(out.name)
            for offset in range(0, len(data), 262144):
                report("ged.write", offset, len(data))
                out.write(data[offset:offset + 262144])
            out.flush()
            os.fsync(out.fileno())
            identity = os.fstat(out.fileno())
            out.seek(0)
            raw = out.read()
        closed = local_files.local(pending).stat()
        if not os.path.samestat(closed, identity):
            raise local_files.UnsafePath()
        report("ged.write")
        decoded, actual, prefix = decode(raw)
        if (raw != data or (actual, prefix) != (codec, bom)
                or not equivalent(decoded, text, codec)):
            raise ValueError(reference("message.round_trip"))
        records = parse(decoded)
        actual_findings = tuple(check(records, settings))
        if decoded != text:
            # Keys hash the exact revision text. Verify those independently
            # before comparing the reimported, decomposed finding contents.
            if tuple(check(parse(text), settings)) != findings:
                raise ValueError(reference("message.round_trip"))
            matches = len(actual_findings) == len(findings) and all(
                a[:2] == b[:2] and equivalent(a[2], b[2], codec)
                and equivalent(a[3], b[3], codec)
                for a, b in zip(actual_findings, findings)
            )
        else:
            matches = actual_findings == findings
        if "".join(r.raw() for r in records) != decoded or not matches:
            raise ValueError(reference("message.round_trip"))
        report("ged.write")
        return closed

    def commit(p, identity):
        if (p.head != head or p.s != text or p.settings != settings
                or tuple(p.results) != findings or p.db.in_transaction
                or p.db.execute("pragma data_version").fetchone() != p._snapshot
                or p.db.execute("select head from meta").fetchone() != (head,)):
            raise ValueError("project.reopen_project")
        if not os.path.samestat(parent, local_files.local(dest).parent.stat()):
            raise local_files.UnsafePath()
        current = local_files.local(pending).stat()
        if (not os.path.samestat(current, identity) or current.st_size != identity.st_size
                or current.st_mtime_ns != identity.st_mtime_ns or current.st_nlink != 1):
            raise local_files.UnsafePath()
        # Windows rename and POSIX link both fail if another writer won the name.
        if os.name == "nt":
            pending.rename(dest)
        else:
            os.link(pending, dest)

    try:
        identity = calculate(prepare) if calculate else prepare()
        guard = nullcontext() if getattr(project, "_leased", False) else lease(project.path, False)
        with guard:
            commit(project, identity)
        if os.name == "nt":
            pending = None
    finally:
        if pending and os.path.samestat(parent, local_files.local(dest.parent).stat()):
            local_files.local(pending).unlink(missing_ok=True)
    return len(findings)
