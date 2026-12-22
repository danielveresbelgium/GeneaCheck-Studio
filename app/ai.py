"""Per-user configuration and one-shot, cancellable chat transport."""

from .i18n import reference
import ctypes as c
import json
from base64 import b64encode, b64decode
from urllib.parse import urlsplit
from PySide6.QtCore import QSettings, QUrl, QTimer, QEventLoop
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkProxy
from PySide6.QtWidgets import QProgressDialog


class Blob(c.Structure):
    _fields_ = [("size", c.c_uint32), ("ptr", c.c_void_p)]


def protect(value, decrypt=False):
    if not value:
        return ""
    data = b64decode(value) if decrypt else value.encode()
    src = Blob(len(data), c.cast(c.c_char_p(data), c.c_void_p))
    dst = Blob()
    fn = (
        c.windll.crypt32.CryptUnprotectData
        if decrypt
        else c.windll.crypt32.CryptProtectData
    )
    if not fn(c.byref(src), None, None, None, None, 1, c.byref(dst)):
        raise ValueError(reference('message.windows_credential_protection_failed'))
    try:
        raw = c.string_at(dst.ptr, dst.size)
        return raw.decode() if decrypt else b64encode(raw).decode()
    finally:
        c.windll.kernel32.LocalFree(c.c_void_p(dst.ptr))


def local(url):
    u = urlsplit(url)
    loop = u.hostname in ("127.0.0.1", "::1")
    if (
        not u.hostname
        or u.username is not None
        or u.query
        or u.fragment
        or "\\" in url
        or any(ord(x) <= 32 for x in url)
        or not url.isascii()
        or not (u.scheme == "https" or loop and u.scheme == "http")
        or not QUrl(url, QUrl.StrictMode).isValid()
        or QUrl(url).host() != u.hostname
    ):
        raise ValueError(
            reference('message.use_https_or_numeric_loopback_http_without')
        )
    return loop


def models(response):
    ids = [m["id"] for m in response["data"]]
    if not all(type(x) == str and x for x in ids):
        raise ValueError(reference('message.invalid_model_list'))
    return ids


def request(parent, cfg, body=None, timeout_ms=None, *, archive_query=None):
    url = cfg["url"].rstrip("/")
    local(url)
    manager = QNetworkAccessManager()
    manager.setProxy(QNetworkProxy(QNetworkProxy.NoProxy))
    req = QNetworkRequest(
        QUrl(url + ("/models" if body is None else "/chat/completions"))
    )
    req.setAttribute(
        QNetworkRequest.RedirectPolicyAttribute, QNetworkRequest.ManualRedirectPolicy
    )
    key = protect(cfg.get("secret", ""), True)
    if archive_query is not None:
        from urllib.parse import urlencode

        if key or body is not None or url != OpenArchives.endpoint:
            raise ValueError(reference('message.invalid_archive_route'))
        req.setUrl(
            QUrl(
                url
                + "?"
                + urlencode({"name": archive_query, "lang": "en", "number_show": 5})
            )
        )
        req.setRawHeader(
            b"User-Agent", b"GeneaCheck-Studio/0.8.0 (Windows desktop; person search)"
        )
    if key:
        req.setRawHeader(b"Authorization", b"Bearer " + key.encode("ascii"))
    req.setRawHeader(b"Content-Type", b"application/json")
    from .widgets import t
    progress = QProgressDialog(t("ai.contacting").format(url=url), t("Cancel"), 0, 0, parent)
    progress.setWindowModality(progress.windowModality().__class__.ApplicationModal)
    progress.setMinimumDuration(0)
    progress.show()
    reply = (
        manager.get(req)
        if body is None
        else manager.post(req, json.dumps(body).encode())
    )
    loop = QEventLoop()
    reason = []

    def stop(message):
        reason.append(message)
        reply.abort()

    progress.canceled.connect(lambda: stop("Cancelled"))
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(lambda: stop("Timeout"))
    timer.start(timeout_ms or cfg["timeout"] * 1000)
    reply.readyRead.connect(
        lambda: stop("Response too large") if reply.bytesAvailable() > 2000000 else None
    )
    reply.finished.connect(loop.quit)
    if not reply.isFinished():
        loop.exec()
    timer.stop()
    progress.reset()
    status = reply.attribute(QNetworkRequest.HttpStatusCodeAttribute)
    if reason:
        raise ValueError(reason[0])
    if status != 200 or reply.error().value:
        raise ValueError(t("ai.http_error").format(status=status))
    raw = bytes(reply.readAll())
    if key and key.encode() in raw:
        raise ValueError(reference('message.unsafe_response'))
    return json.loads(raw)


def config(group, default=None, save=None):
    s = QSettings("GeneaCheck", "Research070")
    if save is not None:
        s.setValue(group, json.dumps(save))
        s.sync()
        if s.status() != QSettings.NoError:
            raise ValueError(reference('message.settings_unavailable'))
    return json.loads(s.value(group, json.dumps(default or [])))


sites = {
    "Geneanet": "nl.geneanet.org",
    "FamilySearch": "www.familysearch.org",
    "AGATHA": "agatha.arch.be",
    "Made in Aalst": "www.madeinaalst.be",
    "Open Archives": "www.openarchieven.nl",
    "Europeana": "www.europeana.eu",
    "Library of Congress": "www.loc.gov",
}
defaults = [
    dict(
        name=k,
        url="https://" + v,
        enabled=True,
        mode="Manual browser",
        restrictions="Check item rights before copying or sharing",
    )
    for k, v in sites.items()
] + [dict(name="Personal research", enabled=True, mode="User text", url="")]


class ManualSource:
    def __init__(self, data):
        if not data.get("enabled"):
            raise ValueError(reference('management.disabled'))
        self.data = data

    def open(self):
        from PySide6.QtGui import QDesktopServices

        local(self.data["url"])
        return QDesktopServices.openUrl(QUrl(self.data["url"]))

    def retrieve(self, *args):
        raise PermissionError(reference('message.no_approved_adapter'))


class OpenArchives(ManualSource):
    endpoint = "https://api.openarchieven.nl/1.1/records/search.json"
    last = 0

    @staticmethod
    def available(data):
        return (
            data.get("enabled")
            and data.get("mode") == "Official API"
            and data.get("url", "").rstrip("/") == "https://www.openarchieven.nl"
        )

    def retrieve(self, parent, query):
        import time

        if not self.available(self.data):
            raise PermissionError(reference('message.no_approved_adapter'))
        if not 2 <= len(query) <= 100 or not all(
            c.isalpha() or c in " .'-’" for c in query
        ):
            raise ValueError(reference('message.enter_a_name_only'))
        if time.monotonic() - OpenArchives.last < 1:
            raise ValueError(reference('message.wait_one_second'))
        OpenArchives.last = time.monotonic()
        data = request(parent, dict(url=self.endpoint, timeout=20), archive_query=query)
        out = []
        self.returned=len(data["response"]["docs"])
        for doc in data["response"]["docs"][:5]:
            url = doc.get("url", "")
            if urlsplit(url).hostname not in (
                "www.openarchieven.nl",
                "openarchieven.nl",
            ):
                continue
            local(url)
            info = "\n".join(
                f"{k}   {doc[k]}"
                for k in (
                    "personname",
                    "relationtype",
                    "eventtype",
                    "eventdate",
                    "eventplace",
                    "sourcetype",
                    "archive_org",
                    "identifier",
                )
                if doc.get(k)
            )
            out.append(
                (
                    str(
                        doc.get("archive_org") or doc.get("archive") or "Open Archives"
                    ),
                    str(doc["identifier"]),
                    url,
                    info,
                )
            )
        return out
