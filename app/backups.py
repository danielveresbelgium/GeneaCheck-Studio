"""Per-project recovery sets. Only verified scheduled sets are pruned."""

from . import local_files
from .i18n import reference
from contextlib import closing
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import re
from tempfile import TemporaryDirectory
from uuid import uuid4

from .project import Project
from . import VERSION


def folder(path):
    path = local_files.local(path)
    return local_files.local(path.with_name(path.name + ".backups"))


def read_options():
    from PySide6.QtCore import QSettings

    s = QSettings("GeneaCheck", "Studio")
    frequency = s.value("backup/frequency", "daily")
    keep = str(s.value("backup/keep", "10"))
    return (
        frequency if frequency in ("daily", "weekly", "session", "off") else "daily",
        int(keep) if keep in ("0", "5", "10", "20", "50") else 10,
        s.value("backup/protect", "1") != "0",
    )


def checksum(path):
    with local_files.local(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def entries(path):
    root = folder(path)
    if root.is_symlink() or root.is_junction():
        raise ValueError(reference("message.unsafe_directory"))
    for sub in root.glob("*"):
        try:
            if not re.fullmatch(r"\d{8}-\d{6}-\d{6}-[a-f0-9]{8}", sub.name):
                continue
            f = local_files.local(sub / "info.json")
            local_files.project_file(sub / "snapshot.gcs")
            if f.parent.is_symlink() or f.parent.is_junction() or f.is_symlink():
                continue
            info = json.loads(f.read_text(encoding="utf8"))
            if (
                isinstance(info, dict)
                and info.get("id") == f.parent.name
                and re.fullmatch(r"\d{8}-\d{6}-\d{6}-[a-f0-9]{8}", f.parent.name)
                and info.get("project") == path.name
                and info.get("type") in ("scheduled", "manual", "protective")
                and all(
                    isinstance(info.get(k), str)
                    for k in ("date", "reason", "version", "sha")
                )
                and isinstance(info.get("size"), int)
            ):
                if datetime.fromisoformat(info["date"]).tzinfo:
                    continue
                yield f.parent / "snapshot.gcs", info
        except (ValueError, OSError):
            continue
    for f in path.parent.glob("*.bak"):
        if f.name.startswith(path.name + ".") and local_files.local_file(f):
            stat = f.stat()
            yield (
                f,
                dict(
                    project=path.name,
                    type="legacy",
                    reason="legacy",
                    version="—",
                    size=stat.st_size,
                    date=datetime.fromtimestamp(stat.st_mtime).isoformat(),
                ),
            )


def listing(path):
    return sorted(entries(path), key=lambda pair: pair[1]["date"], reverse=True)


def due(path, frequency, start, now):
    if frequency not in ("session", "daily", "weekly"):
        return False
    for file, info in listing(path):
        if info["type"] == "scheduled" and local_files.local_file(file):
            last = datetime.fromisoformat(info["date"])
            return {
                "session": last < start,
                "daily": last.date() < now.date(),
                "weekly": last.isocalendar()[:2] != now.isocalendar()[:2],
            }[frequency]
    return True


def remove(path, file):
    # Remove only files owned by this set. Refuse redirected directories.
    info = dict(entries(path))[file]
    if info["type"] == "legacy":
        file.unlink()
        return
    if file.parent.parent != folder(path):
        raise ValueError(reference("message.unsafe_directory"))
    documents = local_files.local(file.with_name(file.name + ".documents"))
    if documents.is_symlink() or documents.is_junction():
        raise ValueError(reference("message.unsafe_directory"))
    if documents.is_dir():
        shutil.rmtree(documents)
    file.unlink(missing_ok=True)
    (file.parent / "info.json").unlink()
    file.parent.rmdir()


def schedule(path, frequency, start, keep):
    from PySide6.QtCore import QLockFile

    if frequency == "off":
        return
    lock = QLockFile(str(local_files.local(str(folder(path)) + ".lock")))
    if lock.tryLock(0):
        try:
            if due(path, frequency, start, datetime.now()):
                return create(path, "scheduled", frequency, keep)
        finally:
            lock.unlock()
    elif lock.error()!=QLockFile.LockFailedError:
        raise OSError("backup.write_failed")


def create(path, kind, reason, keep=10, now=None):
    now = now or datetime.now()
    root = folder(path)
    root.mkdir(exist_ok=True)
    if root.is_symlink() or root.is_junction():
        raise ValueError(reference("message.unsafe_directory"))
    ident = now.strftime("%Y%m%d-%H%M%S-%f-") + uuid4().hex[:8]
    with TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / "set"
        stage.mkdir()
        target = stage / "snapshot.gcs"
        project = Project(path)
        with closing(project.db):
            project.save_as(target).db.close()
        info = dict(
            project=path.name,
            type=kind,
            reason=reason,
            version=VERSION,
            date=now.isoformat(),
            id=ident,
            sha=checksum(target),
            size=sum(f.stat().st_size for f in stage.rglob("*") if f.is_file()),
        )
        (stage / "info.json").write_text(json.dumps(info), encoding="utf8")
        stage.rename(root / ident)
    result = root / ident / target.name
    if kind == "scheduled" and keep in (5, 10, 20, 50):
        older = [f for f, m in listing(path) if m["type"] == kind and f != result]
        if checksum(result) == info["sha"]:
            for f in older[keep - 1 :]:
                remove(path, f)
    return result


def restore(path, file, target):
    info = dict(entries(path))[file]
    if (
        file.is_symlink()
        or not file.is_file()
        or (info.get("sha") and checksum(file) != info["sha"])
    ):
        raise ValueError(reference("message.backup_integrity_check_failed"))
    with closing(sqlite3.connect(local_files.project_file(file).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("pragma trusted_schema=off")
        if db.execute("pragma integrity_check").fetchall() != [("ok",)]:
            raise ValueError(reference("message.backup_integrity_check_failed"))
    if local_files.project_file(target).exists() or local_files.local(str(target) + ".documents").exists():
        raise FileExistsError(target)
    source = Project(file)
    with closing(source.db):
        create(path, "protective", "restore")
        source.save_as(target).db.close()


def run_task(fn):
    """Keep paint and event processing live during large recovery copies."""
    from PySide6.QtWidgets import QApplication, QProgressDialog
    from PySide6.QtCore import Qt, QTimer, QEventLoop
    from concurrent.futures import ThreadPoolExecutor
    from .widgets import t

    app = QApplication.instance()
    if not app or not app.activeWindow():
        return fn()
    dialog = QProgressDialog(
        t("backups.checking_project_files"), "", 0, 0, app.activeWindow()
    )
    dialog.setWindowModality(Qt.ApplicationModal)
    dialog.setCancelButton(None)
    dialog.setWindowFlags(Qt.Dialog | Qt.CustomizeWindowHint | Qt.WindowTitleHint)
    dialog.setMinimumDuration(350)
    dialog.setValue(0)
    loop = QEventLoop()
    timer = QTimer()
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(fn)
        timer.timeout.connect(lambda: loop.quit() if future.done() else None)
        timer.start(40)
        try:
            loop.exec(QEventLoop.ExcludeUserInputEvents)
            return future.result()
        finally:
            timer.stop()
            dialog.close()
