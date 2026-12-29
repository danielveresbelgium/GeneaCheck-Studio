"""Stable public GitHub releases. No credentials, project context or executable launch."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

from . import VERSION

REPO = "danielveresbelgium/GeneaCheck-Studio"
LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
WEB = f"https://github.com/{REPO}/releases"
HOSTS = {"api.github.com", "github.com", "release-assets.githubusercontent.com",
         "objects.githubusercontent.com"}


def trusted(url):
    parsed = urlsplit(url)
    return parsed.scheme == "https" and parsed.netloc in HOSTS


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not trusted(newurl):
            raise ValueError("Unexpected release host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    if not trusted(url):
        raise ValueError("Unexpected release host")
    req = Request(url, headers={"User-Agent": "GeneaCheck-Studio"})
    return build_opener(Redirect()).open(req, timeout=15)


@dataclass(frozen=True)
class Release:
    version: str
    notes: str
    name: str
    digest: str
    size: int

    @property
    def url(self):
        return f"{WEB}/download/v{self.version}/{self.name}"


def latest(installed):
    with fetch(LATEST) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("Oversized metadata")
    data = json.loads(raw)
    if data["draft"] is not False or data["prerelease"] is not False:
        return None
    tag = data["tag_name"]
    if not re.fullmatch(r"v[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", tag):
        return None
    version = tag[1:]
    if tuple(map(int, version.split("."))) <= tuple(map(int, VERSION.split("."))):
        return None
    suffix = "-Setup.exe" if installed else ".zip"
    name = f"GeneaCheck-Studio-{version}-Windows-x64{suffix}"
    matches = [a for a in data["assets"] if a["name"] == name]
    notes = str(data.get("body") or "")[:32000]
    info = Release(version, notes, name, "", 0)
    if len(matches) != 1:
        return info
    asset = matches[0]
    digest = asset.get("digest") or ""
    size = asset.get("size")
    if (asset.get("browser_download_url") != info.url or
            not re.fullmatch("sha256:[0-9a-f]{64}", digest) or
            type(size) is not int or not 0 < size <= 1024**3):
        return info
    return Release(version, notes, name, digest[7:], size)


def download(release, folder):
    if not release.digest:
        raise ValueError("Unverified metadata")
    # New private directory. No overwrites, archive extraction or execution.
    folder = Path(tempfile.mkdtemp(prefix="GeneaCheck-", dir=folder))
    partial = folder / "download.part"
    target = folder / release.name
    try:
        h = hashlib.sha256()
        count = 0
        with fetch(release.url) as response, partial.open("xb") as out:
            while chunk := response.read(256 * 1024):
                count += len(chunk)
                if count > release.size:
                    raise ValueError("Oversized download")
                h.update(chunk)
                out.write(chunk)
        if count != release.size or h.hexdigest() != release.digest:
            raise ValueError("Invalid download")
        # Preserve the Internet security zone for Windows Attachment Manager.
        import sys
        if sys.platform == "win32":
            Path(str(partial) + ":Zone.Identifier").write_bytes(b"[ZoneTransfer]\r\nZoneId=3\r\n")
        partial.rename(target)
        return target
    except Exception:
        partial.unlink(missing_ok=True)
        folder.rmdir()
        raise
