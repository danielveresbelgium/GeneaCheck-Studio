"""Local Core v1 adapter. No GUI or provider imports."""

import argparse, json, os, sqlite3, sys
from pathlib import Path
from app import VERSION, api, i18n

t = i18n.translate
COMMANDS = {
    "project": "info stats integrity revision create",
    "person": "list search show events relatives duplicates",
    "family": "list show parents spouses children siblings ancestors descendants",
    "source": "list search show citations evidence",
    "validate": "project person family duplicates",
    "research": "context objectives history missing submit",
    "discovery": "list show evidence preview status",
    "backup": "list verify create",
    "export": "gedcom json",
}
TAGS = {"person": "INDI", "family": "FAM", "source": "SOUR"}
ROLES = dict(
    parents="parent",
    spouses="partner",
    children="child",
    siblings="sibling",
    ancestors="parent",
    descendants="child",
)
ERRORS = {
    2: ("invalid_arguments", "cli.arguments"),
    3: ("project_not_found", "cli.absent"),
    4: ("permission_denied", "cli.denied"),
    5: ("project_locked", "cli.busy"),
    6: ("validation_failed", "cli.invalid"),
    7: ("transaction_failed", "cli.transaction"),
    8: ("internal_error", "cli.internal"),
}
MAXIMUM = 1048576


class Help(Exception):
    pass


class Usage(Exception):
    pass


class Missing(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)

    def print_help(self, file=None):
        raise Help(self.format_help())

    def error(self, message):
        raise Usage()


def parse(argv):
    for flag in ("--project", "--format", "--lang", "--output", "--file", "--name"):
        if sum(arg.split("=", 1)[0] == flag for arg in argv) > 1:
            raise Usage()
    global_args = Parser(add_help=False)
    global_args.add_argument("--local-full", action="store_true")
    global_args.add_argument("--project", metavar="FILE.gcs")
    global_args.add_argument("--lang", choices=("en", "nl"), default="en")
    global_args.add_argument("--format", choices=("text", "json"), default="text")
    opts, rest = global_args.parse_known_args(argv)
    i18n.select(opts.lang)
    parser = Parser(
        prog="geneacheck-cli", parents=[global_args], description=t("cli.help")
    )
    parser.add_argument("--version", action="store_true")
    groups = parser.add_subparsers(dest="group")
    groups.add_parser("capabilities")
    for group, verbs in COMMANDS.items():
        subs = groups.add_parser(group, help=verbs).add_subparsers(
            dest="verb", required=True
        )
        for verb in verbs.split():
            p = subs.add_parser(verb, description=t("cli.help"))
            add = p.add_argument
            if verb in ("list", "search") and group in TAGS:
                add("--id")
                if verb == "search":
                    add("query", nargs="?", default="")
                if group == "person":
                    add("--fuzzy", type=float, default=0)
                    for k in ("birth", "death", "birthplace"):
                        add("--" + k, default="")
            elif verb == "list" and group == "discovery":
                for k in ("target", "objective", "status", "outcome", "date"):
                    add("--" + k, default="")
            elif group == "export":
                add("--output", required=True)
            elif group == "project" and verb == "create":
                add("--name", required=True)
            elif verb == "submit":
                add("--file", required=True, help=t("cli.input"))
                add("--dry-run", action="store_true", help=t("cli.dry"))
            elif group == "validate" and verb == "duplicates":
                add("--id")
            elif (
                group not in ("backup", "project")
                and verb != "project"
                or verb == "verify"
            ):
                add("id", help=t("cli.identifier"))
                if verb in ("ancestors", "descendants"):
                    add("--depth", type=int, default=3, help=t("cli.depth"))
                if verb == "context":
                    add("--depth", type=int, choices=(1, 2), default=1)
                    add("--objective", required=True)
            if (
                verb
                in (
                    "list",
                    "search",
                    "events",
                    "relatives",
                    "duplicates",
                    "history",
                    "objectives",
                    "citations",
                    "missing",
                )
                or group == "validate"
                or verb in ROLES
                or (group == "source" and verb == "evidence")
            ):
                add("--offset", type=int, default=0)
                add("--limit", type=int, default=50, help=t("cli.page"))
    args = parser.parse_args(rest)
    vars(args).update(vars(opts))
    if args.version and args.group or not (args.version or args.group):
        raise Usage()
    if (
        not 1 <= getattr(args, "limit", 1) <= 500
        or not 0 <= getattr(args, "offset", 0) <= 1000000000
        or not 1 <= getattr(args, "depth", 1) <= 100
    ):
        raise Usage()
    return args


def local(value, suffix):
    p = Path(value)
    if (
        not value
        or p.suffix.lower() != suffix
        or ".." in p.parts
        or p.root
        and not p.drive
        or p.drive
        and len(p.drive) != 2
        or p.drive
        and not p.root
    ):
        raise Usage()
    from app import local_files
    p = local_files.local(p)
    if os.name == "nt":
        import ctypes

        if len(p.drive) != 2 or ctypes.windll.kernel32.GetDriveTypeW(p.anchor) not in (
            2,
            3,
        ):
            raise PermissionError()
    for part in [*reversed(p.parents), p]:
        if (
            ":" in part.name
            or part.name.endswith((" ", "."))
            or os.path.isreserved(part.name)
            or part.is_symlink()
            or part.is_junction()
        ):
            raise PermissionError()
    if p.exists() and (not p.is_file() or p.stat().st_nlink != 1):
        raise PermissionError()
    return p


def read_submission(file):
    if file == "-":
        raw = sys.stdin.buffer.read(MAXIMUM + 1)
    else:
        with local(file, ".json").open("rb") as stream:
            raw = stream.read(MAXIMUM + 1)
    if len(raw) > MAXIMUM:
        raise ValueError()
    try:
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=i18n.unique)
        return api.external_submission(data)
    except (RecursionError, TypeError, AttributeError, KeyError, OverflowError) as e:
        raise ValueError() from e


def dispatch(c, a):
    from app.agent import View
    if a.group not in (*TAGS, "validate", "discovery", "research"):
        return query(c, a, None)
    if a.local_full and a.group == "research":
        raise Usage()
    view = View(c, living=a.local_full)
    return view.redact(query(c, a, view))


def query(c, a, view):
    g, v = a.group, a.verb
    x = getattr(a, "id", None) or ""
    if g == "project":
        if v == "integrity":
            return {"valid": c.integrity()}
        info = c.project()
        policy = api.privacy.load()
        info.update(privacy_mode=policy.mode, age_threshold=policy.age)
        if v == "stats":
            return info["statistics"]
        if v == "revision":
            return dict(revision=info["revision"])
        return info
    if g in TAGS:
        def visible(n):
            if view.living:
                return True
            n = view.tree.find(n.id)
            if not n:
                return False
            if n.tag == "INDI":
                return view.allowed(n)
            if n.tag == "SOUR":
                return view.source_allowed(n.id)
            return any(view.members(n))

        if v in ("search", "list"):
            filters = {
                k: getattr(a, k)
                for k in ("birth", "death", "birthplace")
                if hasattr(a, k)
            }
            return c.search(
                getattr(a, "query", ""),
                TAGS[g],
                a.offset,
                a.limit,
                visible=visible,
                xref=x,
                fuzzy=getattr(a, "fuzzy", 0),
                **filters,
            )
        if not view.living:
            n = view.tree.find(x)
            if not n or not visible(n):
                raise ValueError("unavailable")
            if v == "duplicates":
                return [d for d in c.duplicates(x) if all(map(view.entity_allowed, d["ids"]))]
            if v == "citations":
                return [r for r in c.citations(x) if view.entity_allowed(r["owner"])]
            if v in ROLES or v == "relatives":
                return list(view.relatives(view.find(x), ROLES.get(v, ""), getattr(a, "depth", 1), a.offset + a.limit))
        if v == "show":
            return c.get(x, TAGS[g])
        if v == "events":
            return c.events(x)
        if v == "duplicates":
            return c.duplicates(x)
        if v == "citations":
            return c.citations(x)
        if v == "evidence":
            return c.evidence(x)
        return c.relatives(x, ROLES.get(v, ""), getattr(a, "depth", 1))
    if g == "validate":
        if v == "duplicates":
            return [
                dict(
                    code="possible_duplicate",
                    severity="warning",
                    entities=d["ids"],
                    params=dict(score=d["score"]),
                )
                for d in c.duplicates(x) if view.living or all(map(view.entity_allowed, d["ids"]))
            ]
        if x:
            c.get(x, TAGS[v])
        return [r for r in c.validate(x) if view.living or all(map(view.entity_allowed, r["entities"]))]
    if g == "research":
        if x and v != "submit":
            if not view.allowed(view.tree.find(x)):
                raise ValueError('unavailable')
        if v == "submit":
            return c.submit(read_submission(a.file), dry_run=a.dry_run, unique=True)
        if v == "context":
            return c.scoped(x, a.objective) | view.context(x, a.depth, 12)
        if v == "missing":
            return c.context(x)["missing"]
        history = c.history(x)
        if v == "history":
            return history
        return sorted({r["objective"] for r in history if r["objective"]})
    if g == "discovery":
        if v == "list":
            return [r for r in c.discovery_index(a.target, a.status, a.objective, a.outcome, a.date)
                    if view.living or view.allowed(view.tree.find(r["target"]))]
        row = c.discovery(x)
        if not view.living:
            view.find(row["target"])
        if v == "show":
            return row
        if v == "preview":
            return c.preview_discovery(row)
        return {v: row[v], "id": x}
    if g == "backup":
        if v == "list":
            return c.backups()
        if v == "verify":
            return c.prepare_restore(x)
        return dict(id=c.backup())
    if g == "export":
        path = local(a.output, ".ged" if v == "gedcom" else ".json")
        c.export(path)
        return dict(output=str(path))
    raise Usage()


def run(a, out):
    if a.version:
        return dict(version=VERSION, api=api.VERSION)
    if a.group == "capabilities":
        return dict(
            default=sorted(api.DEFAULT),
            commands={k: v.split() for k, v in COMMANDS.items()},
            max_bytes=MAXIMUM,
        )
    if not a.project or (hasattr(a, "id") and a.id is not None and not a.id.strip()):
        raise Usage()
    path = local(a.project, ".gcs")
    name = getattr(a, "name", None)
    if name is not None and not name.strip():
        raise Usage()
    if name is None and not path.is_file():
        raise Missing()
    for suffix in ("-wal", "-shm", "-journal", ".documents", ".backups"):
        from app import local_files
        side = local_files.local(path.with_name(path.name + suffix))
        if (
            side.is_symlink()
            or side.is_junction()
            or (side.is_file() and side.stat().st_nlink != 1)
        ):
            raise PermissionError()
    if name and path.exists():
        raise FileExistsError()
    write = a.verb == "submit" and not a.dry_run
    caps = api.DEFAULT if a.verb == "submit" else api.DEFAULT - {"submit", "evidence"}
    if name:
        caps = caps | {"create", "files"}
    if a.group == "backup":
        caps = caps | {"backup"}
    if a.group == "export":
        caps = api.DEFAULT | {"files"}
    with api.Core(
        path, caps, "CLI", name=name or "", readonly=not (write or name)
    ) as c:
        out["revision"] = c.revision()
        data = dispatch(c, a)
        out["revision"] = c.revision()
        if isinstance(data, list):
            if a.group == "validate" and any(r["severity"] == "error" for r in data):
                out["exit"] = 6
            if a.group not in TAGS or a.verb not in ("list", "search"):
                data = data[a.offset : a.offset + a.limit]
            out["page"] = dict(offset=a.offset, limit=a.limit, count=len(data))
        if a.verb == "integrity" and not data["valid"]:
            out["exit"] = 6
        return data


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    machine = "--format=json" in argv or any(
        i == "--format" and j == "json" for i, j in zip(argv, argv[1:])
    )
    out = dict(
        api=api.VERSION,
        version=VERSION,
        revision=None,
        page=None,
        data=None,
        error=None,
        exit=0,
    )
    issues = []
    duplicate = False
    try:
        a = parse(argv)
        out["data"] = run(a, out)
        json.dumps(out["data"], ensure_ascii=False, allow_nan=False).encode("utf-8")
    except Help as e:
        if not machine:
            print(str(e), end="")
            return 0
        out["data"] = dict(help=str(e))
    except Usage:
        out["exit"] = 2
    except Missing:
        out["exit"] = 3
    except PermissionError:
        out["exit"] = 4
    except api.Locked:
        out["exit"] = 5
    except sqlite3.Error as e:
        out["exit"] = {5: 5, 6: 5, 8: 4, 26: 6, 1: 6, 11: 6}.get(
            getattr(e, "sqlite_errorcode", 0) & 255, 7
        )
    except (ValueError, TypeError, KeyError, IndexError, RecursionError) as e:
        out["data"] = None
        issues = getattr(e, "issues", [])
        duplicate = str(e) == "duplicate_submission"
        out["exit"] = 6
    except OSError:
        out["exit"] = 7
    except Exception:
        out["exit"] = 8
    code = out["exit"]
    out["ok"] = not code
    if code:
        ident, key = ERRORS[code]
        if duplicate:
            ident, key = "duplicate_submission", "cli.duplicate"
        out["error"] = dict(code=ident, key=key)
        if issues:
            out["error"]["issues"] = issues
        if not machine:
            if issues:
                print(json.dumps(issues, ensure_ascii=False), file=sys.stderr)
            print(t(key), file=sys.stderr)
    if machine:
        print(json.dumps(out, ensure_ascii=False, allow_nan=False))
    elif out["data"] is not None:
        print(t("cli.result"))

        def render(item, indent=""):
            if isinstance(item, dict) and item:
                for key, value in item.items():
                    label = t(key) if key.startswith("cli.") else key
                    if isinstance(value, (list, dict)) and value:
                        print(indent + label)
                        render(value, indent + "  ")
                    else:
                        print(
                            indent
                            + label
                            + " = "
                            + json.dumps(value, ensure_ascii=False)
                        )
            elif isinstance(item, list) and item:
                for i, value in enumerate(item):
                    print(indent + f"[{i}]")
                    render(value, indent + "  ")
            else:
                print(indent + json.dumps(item, ensure_ascii=False))

        render(out["data"])
    return code


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    sys.exit(main())

