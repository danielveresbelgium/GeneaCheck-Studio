"""Read-only MCP branch projections and a live, single-use request to Studio."""
from dataclasses import dataclass
import asyncio
import hmac
import json
import secrets
import sqlite3
import time

from . import branch, mcp_access, privacy
from .tree import Tree

TTL = 90
ACTION = "branch_execute"
FIELDS = ("root", "include_root", "include_partners", "revision", "descendants",
          "partners", "involved", "boundary_families", "protected", "people",
          "families", "removed_links")


def pipe_name(path):
    return "GeneaCheck-branch-" + mcp_access.identity(path)


def signature(policy, challenge, data):
    message = (challenge + ":" + mcp_access.digest(data)).encode()
    return hmac.digest(bytes.fromhex(policy.generation), message, "sha256").hex()


def binding(p, plan, policy):
    tree = Tree(p)
    local = privacy.load()
    members = {plan.root, *plan.descendants, *plan.partners, *plan.protected}
    for fid in plan.involved + plan.boundary_families:
        members.update(n.value for n in tree.find(fid).kids if n.tag in ("HUSB", "WIFE", "CHIL"))
    for key in members:
        person = tree.find(key)
        if not person or not policy.allows(person) or not local.allows(person):
            raise KeyError()
    public = {key: getattr(plan, key) for key in FIELDS}
    fingerprint = mcp_access.digest([public, p.s, p.marks, p.saved_settings, plan._text,
                                     vars(local), vars(policy)])
    return public, fingerprint


async def request_studio(path, policy, data):
    # A separate overlapped Windows pipe per execution. No worker survives
    # cancellation, and SQLite watchers stay on the original thread.
    reader = asyncio.StreamReader(limit=8192)
    protocol = asyncio.StreamReaderProtocol(reader)
    try:
        async with asyncio.timeout(max(0, data["expires"] - time.monotonic())):
            transport, _ = await asyncio.get_running_loop().create_pipe_connection(
                lambda: protocol, "\\\\.\\pipe\\" + pipe_name(path))
            try:
                hello = (await reader.readexactly(128)).decode("ascii")
                challenge = hello[:64]
                if not hmac.compare_digest(hello[64:], signature(policy, challenge, "studio")):
                    raise PermissionError()
                raw = json.dumps([data, signature(policy, challenge, data)]).encode() + b"\n"
                transport.write(raw)
                reply = await reader.read(1024)
                result, mac = json.loads(reply)
                if not hmac.compare_digest(mac, signature(policy, challenge, result)):
                    raise PermissionError()
            finally:
                transport.abort()
    except TimeoutError as error:
        raise ValueError("expired") from error
    except (OSError, EOFError, ValueError, TypeError) as error:
        raise ValueError("studio_unavailable") from error
    if result not in ("deleted", "expired", "cancelled", "denied", "stale_revision", "failed"):
        raise PermissionError()
    if result != "deleted":
        raise ValueError(result)


@dataclass
class Pending:
    token: str
    data: dict
    watcher: sqlite3.Connection | None
    version: tuple


class Requests:
    def __init__(self):
        self.session = secrets.token_hex(32)
        self.pending = None
        self.timeout = None

    def take(self):
        if self.timeout:
            self.timeout.cancel()
            self.timeout = None
        pending, self.pending = self.pending, None
        return pending

    def clear(self):
        pending = self.take()
        if pending and pending.watcher:
            pending.watcher.close()

    def expire(self):
        # Release the Windows file handle even if the client remains idle.
        if self.pending and self.pending.watcher:
            self.pending.watcher.close()
            self.pending.watcher = None

    def call(self, service, name, args, *, asynchronous=False):
        execute = name == ACTION
        analyze = name == "branch_analyze"
        if not analyze and not service.edit:
            self.clear()
            raise PermissionError()
        if execute:
            pending = self.take()
            if not pending:
                raise PermissionError()
            try:
                data = pending.data
                if (set(args) != {"preview_id", "revision"} or type(args["revision"]) is not int
                        or args["revision"] != data["revision"] or args["preview_id"] != pending.token):
                    raise PermissionError()
                if data["session"] != self.session or data["action"] != ACTION:
                    raise PermissionError()
                if not pending.watcher or time.monotonic() >= data["expires"]:
                    raise ValueError("expired")
                if pending.watcher.execute("pragma data_version").fetchone() != pending.version:
                    raise ValueError("stale_revision")
                options = data["options"]
            finally:
                if pending.watcher:
                    pending.watcher.close()
        else:
            if (not isinstance(args.get("id"), str) or not 1 <= len(args["id"]) <= 256
                    or analyze and set(args) != {"id"}
                    or set(args) - {"id", "include_root", "include_partners"}):
                raise ValueError("arguments")
            options = dict(root=args["id"], include_root=args.get("include_root", False),
                           include_partners=args.get("include_partners", False))
            if not analyze:
                self.clear()
        start = time.perf_counter()
        with service.open(False) as core:
            p = core._p
            revision = p.head
            if execute and data["revision"] != revision:
                raise ValueError("stale_revision")
            try:
                plan = branch.preview(p, **options)
                public, fingerprint = binding(p, plan, service.policy)
            except (ValueError, KeyError, TypeError) as error:
                raise KeyError() from error
            if not execute:
                from .agent import View
                public = View(core, policy=service.policy).redact(public)
                local = privacy.load()
                if local != service.policy:
                    public = View(core, policy=local).redact(public)
            if analyze:
                result = {k: public[k] for k in ("root", "descendants", "partners", "involved",
                                                  "boundary_families", "protected")}
            elif execute:
                if fingerprint != data["plan"] or not service.edit:
                    raise ValueError("stale_revision")
            else:
                result = dict(public)
                if plan.people:
                    watcher = sqlite3.connect(service.path.as_uri() + "?mode=ro", uri=True)
                    data = dict(action=ACTION, options=options, revision=revision, plan=fingerprint,
                                session=self.session, project=mcp_access.identity(service.path),
                                policy=vars(service.policy), expires=time.monotonic() + TTL)
                    self.pending = Pending(secrets.token_hex(32), data, watcher,
                                           watcher.execute("pragma data_version").fetchone())
                    try:
                        loop = asyncio.get_running_loop()
                    except RuntimeError:
                        pass  # Synchronous callers own clear().
                    else:
                        self.timeout = loop.call_later(TTL + 0.1, self.expire)
                    result.update(preview_id=self.pending.token, expires_in=TTL)
            lease_ms = (time.perf_counter() - core._lease_start) * 1000
        # Never hold a shared project lease while Studio attempts the exclusive change.
        if execute:
            async def finish():
                await request_studio(service.path, service.access, data)
                return dict(ok=True, data={"status": "deleted"}, revision=revision + 1,
                            lease_upper_ms=round(lease_ms, 2),
                            access_ms=round((time.perf_counter() - start) * 1000, 2))

            return finish() if asynchronous else asyncio.run(finish())
        return dict(ok=True, data=result, revision=revision, lease_upper_ms=round(lease_ms, 2),
                    access_ms=round((time.perf_counter() - start) * 1000, 2))
