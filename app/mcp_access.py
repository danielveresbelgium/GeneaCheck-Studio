"""Per-file Studio permissions. No MCP method can write these settings."""
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import secrets
import tempfile

from . import local_files
from . import privacy
from .i18n import unique

MODES = ("read_only", "research", "edit")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def identity(path):
    path = local_files.local(path).resolve(strict=True)
    s = path.stat()
    return digest([os.path.normcase(str(path)), s.st_dev, s.st_ino, s.st_birthtime_ns])


def location(path):
    key = digest(os.path.normcase(str(local_files.local(path).resolve(strict=True))))
    return local_files.local(privacy.location().parent / "mcp-access" / (key + ".json"))


@dataclass(frozen=True)
class Policy:
    mode: str = "read_only"
    generation: str = field(default="", repr=False)
    legacy: bool = False


def load(path):
    file = location(path)
    try:
        raw = file.read_text("utf8")
    except FileNotFoundError:
        return Policy(legacy=True)
    except (OSError, UnicodeError):
        return Policy()
    try:
        data = json.loads(raw, object_pairs_hook=unique)
        if (data["project"] == identity(path) and data["mode"] in MODES
                and len(bytes.fromhex(data["generation"])) == 32):
            return Policy(data["mode"], data["generation"])
    except (TypeError, ValueError, KeyError, OSError):
        pass
    return Policy()


def save(path, mode):
    if mode not in MODES:
        raise ValueError("invalid mode")
    file = location(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=file.parent, delete=False) as tmp:
        json.dump(dict(mode=mode, project=identity(path), generation=secrets.token_hex(32)), tmp)
    os.replace(tmp.name, file)
