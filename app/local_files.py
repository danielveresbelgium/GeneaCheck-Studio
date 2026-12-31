"""Local-only path policy. Classify before resolving, probing or opening."""
import ctypes
import os
from pathlib import Path, PureWindowsPath
import re
import stat
from .i18n import reference


class UnsafePath(PermissionError):
    def __init__(self):
        super().__init__(reference("files.blocked"))


def _device(drive):
    # Query the DOS namespace, never the root of a potentially mapped drive.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    buf = ctypes.create_unicode_buffer(32768)
    if not kernel.QueryDosDeviceW(drive, buf, len(buf)):
        raise UnsafePath()
    return buf.value


def _attributes(path):
    if os.name != "nt":
        try:
            return 0x400 if stat.S_ISLNK(path.lstat().st_mode) else 0
        except FileNotFoundError:
            return None
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    read = kernel.GetFileAttributesW
    read.restype = ctypes.c_uint32
    flags = read(str(path))
    if flags == 0xffffffff:
        if ctypes.get_last_error() in (2, 3):
            return None
        raise UnsafePath()
    return flags


def _valid(part):
    return (part not in (".", "..") and not part.endswith((" ", "."))
            and ":" not in part and not os.path.isreserved(part))


def _long_name(path):
    # Only expand DOS aliases after the entire existing prefix passed the
    # local drive and reparse checks. Do not follow links to canonicalize.
    buf = ctypes.create_unicode_buffer(32768)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    size = kernel.GetLongPathNameW(str(path), buf, len(buf))
    if not 0 < size < len(buf):
        raise UnsafePath()
    return Path(buf.value)


def _classify(value, *, expand=True):
    raw = os.fspath(value)
    if (not isinstance(raw, str) or not raw or raw != raw.strip()
            or re.search(r"[\x00-\x1f\u202a-\u202e\u2066-\u2069]", raw)):
        raise UnsafePath()
    win = PureWindowsPath(raw)
    if raw.startswith(("\\", "/")) and (os.name == "nt" or raw.startswith(("\\", "//"))):
        # Only ordinary server/share paths are eligible for a one-time prompt.
        parts = raw.replace("/", "\\").split("\\")
        if (len(parts) < 5 or parts[:2] != ["", ""] or
                not all(_valid(x) and x for x in parts[2:]) or
                not re.fullmatch(r"[\w.-]+", parts[2]) or
                parts[2].lower() in ("globalroot", "unc") or
                parts[3].lower() in ("pipe", "mailslot", "ipc$")):
            raise UnsafePath()
        return Path(str(win)), "network"
    if win.drive and (not re.fullmatch("[a-zA-Z]:", win.drive) or not win.root):
        raise UnsafePath()
    if not all(_valid(x) for x in win.parts[1 if win.anchor else 0:]):
        raise UnsafePath()
    path = Path(raw).absolute()
    if os.name == "nt":
        if not re.fullmatch("[a-zA-Z]:", path.drive):
            raise UnsafePath()
        device = _device(path.drive)
        if device.lower().startswith(("\\device\\lanmanredirector\\", "\\device\\mup\\",
                                       "\\device\\webdavredirector\\")):
            return path, device
        if not re.fullmatch(r"\\Device\\(?:HarddiskVolume|CdRom|Floppy)\d+", device, re.I):
            raise UnsafePath()
    # Check ancestors top down. A leaf-only stat or resolve follows parent links.
    existing = None
    for part in (*reversed(path.parents), path):
        flags = _attributes(part)
        if flags is None:
            break
        if flags & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT, including junctions
            raise UnsafePath()
        existing = part
    if expand and os.name == "nt" and existing and "~" in str(existing):
        # A new project or export may not exist yet. Keep its missing suffix.
        long = _long_name(existing)
        if long != existing:
            candidate = long / path.relative_to(existing)
            checked, remote = _classify(candidate, expand=False)
            if remote or checked.drive != path.drive or not existing.samefile(long):
                raise UnsafePath()
            return checked, None
    return path, None


def local(value):
    path, remote = _classify(value)
    if remote:
        raise UnsafePath()
    return path


def project_file(value):
    path = local(value)
    for suffix in ("-wal", "-shm", "-journal"):
        local(path.with_name(path.name + suffix))
    return path


def local_dir(value):
    try:
        return local(value).is_dir()
    except (OSError, ValueError, TypeError):
        return False


def local_file(value):
    try:
        return local(value).is_file()
    except (OSError, ValueError, TypeError):
        return False


def linked(value, confirm=None):
    """Only the interactive viewer supplies confirm. Never cache approval."""
    path, remote = _classify(value)
    if remote:
        if confirm is None or confirm(str(path)) is not True:
            raise UnsafePath()
        if _classify(value) != (path, remote):
            raise UnsafePath()
    return path
