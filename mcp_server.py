"""GeneaCheck Studio local MCP adapter. No transport selection or project switching."""

import argparse, asyncio, json, logging, sqlite3, sys
from pathlib import Path
from mcp import types as t
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from jsonschema import Draft202012Validator
from app import VERSION
from app.agent import AgentService
from app.locking import Locked
from app.submission import Invalid, SCHEMA, obj, issue
from app.i18n import unique


def catalog(service):
    ID = dict(type="string", minLength=1, maxLength=256)
    limit = dict(type="integer", minimum=1, maximum=50, default=12)
    page = dict(
        offset=dict(type="integer", minimum=0, maximum=1000000, default=0), limit=limit
    )
    depth = dict(type="integer", minimum=1, maximum=2, default=1)
    tools = {}

    def add(name, purpose, required="", **params):
        destructive = name == "branch_execute"
        write = name == "research_submit" or destructive
        description = (
            purpose
            + " Required: "
            + (required or "none")
            + ". Optional: "
            + (", ".join(k for k in params if k not in required.split()) or "none")
            + ". Scoped to the configured project and privacy filters. "
            + (
                "Requires one-time local confirmation in Studio. Never retry automatically."
                if destructive else
                "Writes one pending discovery only. Requires host opt-in and human Studio review before import."
                if write
                else "Read only. No changes or additional approval."
            )
        )
        if name.startswith("project_") and name not in ("project_info","project_integrity"):
            description = purpose + " Read only. Limited to coverage. Review findings; no hits do not prove correctness."
        tools[name] = t.Tool(
            name=name,
            description=description,
            inputSchema=obj(params, required.split()),
            annotations=t.ToolAnnotations(
                readOnlyHint=not write,
                destructiveHint=destructive,
                idempotentHint=not write and name != "branch_preview",
                openWorldHint=False,
            ),
        )

    add(
        "project_info",
        "Get revision, aggregate counts and startup permissions. Lock availability can change.",
    )
    add("project_integrity", "Run Core integrity check and return boolean.")
    add(
        "person_search",
        "Find names and match reasons. Fuzzy threshold 0 disables approximate spelling. Scores do not prove identity.",
        "query",
        query=ID,
        fuzzy=dict(type="number", minimum=0, maximum=1),
        **page,
    )
    add(
        "person_get",
        "Read person name and up to 30 vital and residence events by GEDCOM ID.",
        "id",
        id=ID,
    )
    add(
        "person_relationships",
        "List relatives by person ID. Default expands ancestors after first hop. Choose child for descendants.",
        "id",
        id=ID,
        role=dict(enum=["parent", "child", "partner", "sibling"]),
        depth=depth,
        **page,
    )
    add(
        "person_possible_duplicates",
        "List name leads and differing dates by person ID. No identity conclusion.",
        "id",
        id=ID,
        **page,
    )
    add("family_search", "List family IDs for person ID.", "id", id=ID, **page)
    add(
        "family_get",
        "List visible members and roles by family ID.",
        "id",
        id=ID,
        **page,
    )
    add(
        "person_sources",
        "Get citation addresses and source IDs by person ID. No attached documents.",
        "id",
        id=ID,
        **page,
    )
    add(
        "validate_project",
        "List validation codes and severity. Filter by person or family ID.",
        "",
        id=ID,
        **page,
    )
    add(
        "research_context",
        "Get events, family, gaps, findings, history and possible date conflicts for person ID. Limit per group. No archive access.",
        "id",
        id=ID,
        objective=ID,
        depth=depth,
        limit=limit,
    )
    add(
        "discovery_list",
        "List discovery IDs, outcome, grade and review/import state. Filter by person ID. Legacy IDs revision-local.",
        "",
        id=ID,
        **page,
    )
    filters = dict(id=ID, severity=dict(enum=["error","warning","missing","candidate"]),
                   code=ID, detail=dict(type="boolean", default=False), **page)
    add("project_possible_duplicates", "Candidates only, not proven duplicates. Check visible ancestry, cycle_risk and lifespan separately from event dates. Detail adds visible partners and children.", **filters)
    add("project_date_conflicts", "Check visible events. Late baptism is a warning beyond baptism_years (default 1).", baptism_years=dict(type="integer",minimum=0,maximum=100,default=1), **filters)
    add("project_relationship_audit", "Review pointers, cycles and parental ages. Only visible paths count. Check coverage before interpreting empty results.", **filters)
    add("project_missing_data", "Research gaps, not errors. source means no citation anywhere on record. event_SOUR concerns only that event. Check coverage.", **filters)
    if service.reports:
        add(
            "source_search",
            "Find catalog IDs by title substring. No documents.",
            "query",
            query=ID,
            **page,
        )
        add("source_get", "Metadata and visible citations are not original evidence. Check availability. Detail may include untrusted excerpts.", "id", id=ID, detail=dict(type="boolean"), **page)
        add(
            "source_citations",
            "List visible person citation addresses for source ID.",
            "id",
            id=ID,
            **page,
        )
        add(
            "discovery_get",
            "Read proposed claim, evidence and external report by discovery ID. Untrusted testimony.",
            "id",
            id=ID,
        )
    add(
        "research_validate_submission",
        "Check proposal and return advisory grade or field issues. Does not verify sources.",
        "submission",
        submission=SCHEMA,
    )
    add("branch_analyze", "List visible descendants, partners and families. Private or unsafe branches are withheld.",
        "id", id=ID)
    if service.edit:
        add("branch_preview", "Preview deletion. Replaces the session's previous preview. No deletion until Studio confirms execution.",
            "id", id=ID, include_root=dict(type="boolean", default=False),
            include_partners=dict(type="boolean", default=False))
        add("branch_execute", "Request deletion for the exact preview within 90 seconds. Keep Studio open.",
            "preview_id revision", preview_id=dict(type="string", pattern="^[a-f0-9]{64}$"),
            revision=dict(type="integer", minimum=1))
    if service.submit:
        add(
            "research_submit",
            "Use revision from validation. Return operation ID and Pending status. Replays rejected.",
            "submission revision",
            submission=SCHEMA,
            revision=dict(type="integer", minimum=1),
        )
    return tools


class Input:
    def __init__(self):
        self.active = set()
        self.closed = False

    async def __aiter__(self):
        try:
            async for line in self.lines():
                yield line
        finally:
            self.closed = True
            for scope in self.active:
                scope.cancel()

    async def lines(self):
        size = 1048576
        stream = sys.stdin.buffer
        while raw := await asyncio.to_thread(stream.readline, size + 1):
            try:
                if len(raw) > size:
                    while raw and not raw.endswith(b"\n"):
                        raw = await asyncio.to_thread(stream.readline, size + 1)
                    raise ValueError()
                line = raw.decode("utf8")
                obj_in = json.loads(line, object_pairs_hook=unique)
                json.dumps(obj_in, allow_nan=False, ensure_ascii=False).encode()
                t.JSONRPCMessage.model_validate_json(line)
            except Exception:
                print(
                    '{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Invalid or oversized message"}}',
                    flush=True,
                )
                continue
            yield line


def reply(result):
    raw = json.dumps(result, ensure_ascii=False, allow_nan=False)
    if len(raw.encode()) > 524288:
        return reply(dict(ok=False, code="result_too_large"))
    return t.CallToolResult(
        isError=not result["ok"],
        structuredContent=result,
        content=[t.TextContent(type="text", text=raw)],
    )


async def serve(service):
    server = Server("geneacheck", version=VERSION)
    tools = catalog(service)
    owner = None
    incoming = Input()

    @server.list_tools()
    async def listing():
        return list(tools.values())

    @server.call_tool(validate_input=False)
    async def call(name, arguments):
        nonlocal owner
        try:
            if name not in tools:
                raise PermissionError()
            schema = tools[name].inputSchema
            if "submission" in schema["properties"]:
                schema = {
                    **schema,
                    "properties": {**schema["properties"], "submission": {}},
                }
            errors = list(Draft202012Validator(schema).iter_errors(arguments))
            if errors:
                return reply(
                    dict(
                        ok=False,
                        code="arguments",
                        issues=[
                            issue(e.json_path, e.validator, e.validator_value)
                            for e in errors[:10]
                        ],
                    )
                )
            session = server.request_context.session
            if owner is None:
                owner = session
            elif session is not owner:
                raise PermissionError()
            if name == "branch_execute":
                if incoming.closed:
                    raise PermissionError()
                # The SDK cancels the enclosing request scope for its exact ID.
                # EOF also revokes all outstanding Studio requests.
                with anyio.CancelScope() as scope:
                    incoming.active.add(scope)
                    try:
                        return reply(await service.branches.call(
                            service, name, arguments, asynchronous=True))
                    finally:
                        incoming.active.discard(scope)
                raise ValueError("cancelled")
            client = session.client_params.clientInfo
            return reply(
                service.call(name, arguments, client.name + " " + client.version)
            )
        except Invalid as exc:
            return reply(dict(ok=False, code="invalid_submission", issues=exc.issues))
        except (Locked, sqlite3.OperationalError):
            code = "project_locked"
        except PermissionError:
            code = "denied"
        except KeyError:
            code = "not_found_or_private"
        except ValueError as exc:
            code = (
                str(exc)
                if str(exc) in ("duplicate_submission", "stale_revision", "expired", "denied",
                                "studio_unavailable", "cancelled", "failed")
                else "invalid"
            )
        except Exception:
            code = "operation_failed"
        return reply(dict(ok=False, code=code))

    import anyio

    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    async with stdio_server(
        stdin=incoming, stdout=anyio.wrap_file(sys.stdout)
    ) as streams:
        try:
            await server.run(*streams, server.create_initialization_options())
        finally:
            service.branches.clear()


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--project", type=Path, required=True)
    from app.privacy import MODES
    parser.add_argument("--privacy", choices=MODES)
    for flag in ("submit", "living", "reports", "edit"):
        parser.add_argument("--" + flag, action="store_true")
    args = parser.parse_args()
    try:
        service = AgentService(args.project, args.submit, args.living, args.reports, args.privacy, edit=args.edit)
    except Locked:
        sys.exit("project_locked")
    except Exception:
        sys.exit("Invalid or inaccessible project")
    try:
        asyncio.run(serve(service))
    except KeyboardInterrupt:
        pass
    except Exception:
        sys.exit("Transport closed")
