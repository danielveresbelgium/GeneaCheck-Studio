"""Read-only release checks. Run from the repository root with the build interpreter."""

import argparse
import ast
import hashlib
import json
import posixpath
import re
import subprocess
import tomllib
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from urllib.request import Request, urlopen

import jsonschema
from PIL import Image

import cli
import mcp_server
from app import VERSION

REPO = "danielveresbelgium/GeneaCheck-Studio"
BASE = f"https://github.com/{REPO}/releases"
TAG = "v" + VERSION
PREFIX = "GeneaCheck-Studio-" + VERSION
ASSETS = [
    PREFIX + s for s in ("-Windows-x64-Setup.exe", "-Windows-x64.zip", "-Source.zip")
]
SUMS = "SHA256SUMS.txt"
TREE = [
    "README.md",
    "USER_GUIDE.md",
    "HANDLEIDING.md",
    "QUICKSTART.md",
    "QUICKSTART-NL.md",
    "docs/mcp/installation.md",
]


def require(ok, where):
    if not ok:
        raise SystemExit(f"Documentation check failed: {where}")


def read(p):
    return Path(p).read_text(encoding="utf-8-sig")


def inventory():
    if Path(".git").exists():
        return set(
            subprocess.check_output(
                ["git", "-c", "core.quotepath=false", "ls-files"], encoding="utf8"
            ).splitlines()
        )
    return {
        p.as_posix()
        for pattern in (
            "*",
            "docs/**/*",
            "screenshots/*",
            "assets/*",
            "locales/*",
            "notices/**/*",
        )
        for p in Path(".").glob(pattern)
        if p.is_file()
    }


def references(files):
    urls = set()
    count = 0
    docs = [f for f in files if f.endswith(".md") and not f.startswith("notices/")]
    for f in sorted(docs):
        for i, line in enumerate(read(f).splitlines(), 1):
            for pair in re.findall(r'\]\(([^)\s]+)\)|<img src="([^"]+)"', line):
                url = "".join(pair)
                if url.startswith("https://"):
                    urls.add(url)
                    continue
                path, _, anchor = url.partition("#")
                dest = (
                    posixpath.normpath(posixpath.join(posixpath.dirname(f), path))
                    if path
                    else f
                )
                where = f"{f}:{i} -> {url}"
                require(
                    dest in files
                    and Path(dest).is_file()
                    or path.endswith("/")
                    and any(x.startswith(dest + "/") for x in files),
                    where,
                )
                if anchor:
                    headings = re.findall(r"^#+ (.+)", read(dest), re.MULTILINE)
                    require(
                        anchor
                        in [
                            re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                            for h in headings
                        ],
                        where,
                    )
                if dest.endswith(".png"):
                    with Image.open(dest) as im:
                        im.verify()
                count += 1
    print(
        len(docs), "documents,", count, "local references,", len(urls), "external URLs"
    )
    return urls


def versions(tag, signing):
    require(tag == TAG, f"expected {TAG}, got {tag}")
    for f in ["version_info.txt", "cli_version.txt", "mcp_version.txt"]:
        for key in ["filevers", "prodvers"]:
            require(
                key + "=(" + VERSION.replace(".", ",") + ",0)"
                in read(f).replace(" ", ""),
                f + " " + key,
            )
    require(
        f'#define Version "{VERSION}"' in read("GeneaCheck.iss"), "installer version"
    )
    for f in ["Build.bat", "GeneaCheck.iss"]:
        require(
            set(re.findall(r"dist\\(\d+\.\d+\.\d+)", read(f))) == {VERSION},
            f + " output path",
        )
    for f in TREE:
        s = read(f).split("## Earlier releases")[0]
        for token in [BASE + "/latest", SUMS, "SmartScreen", VERSION]:
            require(token in s, f + " missing " + token)
        for i, line in enumerate(s.splitlines(), 1):
            for v in re.findall(r"(?<![\d.])(\d+\.\d+\.\d+)(?![\d.])", line):
                if re.search(
                    r"install|setup|\.zip|\.exe|download|release[s/ ]|installe|uitpak|GeneaCheck Studio|Windows x64",
                    line,
                    re.IGNORECASE,
                ) and not re.search(r"Research Skill " + re.escape(v) + r"\b", line):
                    require(v == VERSION, f"{f}:{i} expected {VERSION}, got {v}")
    for f, words in [
        ("USER_GUIDE.md", ["per-user", "upgrade", "uninstall", "not digitally signed"]),
        (
            "HANDLEIDING.md",
            ["per gebruiker", "bijwerken", "verwijderen", "niet digitaal ondertekend"],
        ),
    ]:
        s = read(f).lower()
        for w in words[:3] + ["portable", "sha256", "vc++", "windows 11 x64"]:
            require(w in s, f + " missing " + w)
        if signing:
            require(
                (words[3] if signing == "unsigned" else words[3].split(" ", 1)[1]) in s
                and (words[3] in s) == (signing == "unsigned"),
                f + " signing status",
            )
    for f in [
        "CHANGELOG.md",
        "RELEASE_NOTES.md",
        "USER_GUIDE.md",
        "HANDLEIDING.md",
        "docs/mcp/README.md",
        "docs/cli/README.md",
        "SOURCE-ACCESS.md",
    ]:
        require(VERSION in read(f).splitlines()[0], f + ":1 expected " + VERSION)
    current = read("RELEASE_NOTES.md").split("\n# ")[0]
    for name in ASSETS + [SUMS]:
        require(name in current, "release notes missing " + name)
    require(ASSETS[-1] in read("SOURCE-ACCESS.md"), "source archive name")


def contracts(skill):
    table = read("docs/cli/commands.md")
    for k, v in cli.COMMANDS.items():
        row = next(
            (x for x in table.splitlines() if x.startswith("| " + k + " |")), None
        )
        require(
            row
            and set(v.split())
            == {y.split()[0] for y in row.split("|")[2].strip().split(", ")},
            "CLI group " + k,
        )
    core = next(
        n
        for n in ast.parse(read("app/api.py")).body
        if getattr(n, "name", "") == "Core"
    )
    actual = {
        n.name: ast.unparse(n.args)
        for n in core.body
        if isinstance(n, ast.FunctionDef)
        and (not n.name.startswith("_") or n.name == "__init__")
    }
    documented = {}
    for line in read("docs/core-api/services.md").splitlines():
        if line.startswith("def "):
            sig = ast.parse(line + ": pass").body[0]
            documented[sig.name] = ast.unparse(sig.args)
    require(
        actual == documented,
        "Core signatures " + str(actual.items() ^ documented.items()),
    )
    doc = json.loads(read("docs/mcp/tools.json"))
    if skill:
        require(json.loads(read(skill)) == doc, "Research Skill catalog")
    else:
        print("Companion catalog not supplied")
    rows = dict(
        re.findall(
            r"^\| (\w+) \| .* \| (base|--reports|Research or Edit|Edit) \|",
            read("docs/mcp/tools.md"),
            re.MULTILINE,
        )
    )
    sizes = []
    for reports in (False, True):
        for submit, edit in [(False, False), (True, False), (True, True)]:
            c = mcp_server.catalog(
                SimpleNamespace(reports=reports, submit=submit, edit=edit)
            )
            visible = {
                "base": True,
                "--reports": reports,
                "Research or Edit": submit,
                "Edit": edit,
            }
            require(
                set(c) == {k for k, v in rows.items() if visible[v]},
                f"MCP rights {reports=} {submit=} {edit=}",
            )
            sizes.append(len(c))
    require(
        doc == [t.model_dump(exclude_none=True, by_alias=True) for t in c.values()],
        "MCP schema",
    )
    for name, item in [
        ("research_submit", "submit"),
        ("research_validate_submission", "validate"),
    ]:
        jsonschema.validate(
            json.loads(read("docs/mcp/" + item + ".json")), c[name].inputSchema
        )
    jsonschema.validate(
        json.loads(read("docs/cli/examples/discovery.json")),
        json.loads(read("docs/mcp/submission.schema.json")),
    )
    for name, args in re.findall(
        r"^(\w+) (\{.*\})$", read("docs/mcp/examples.md"), re.MULTILINE
    ):
        jsonschema.validate(json.loads(args), c[name].inputSchema)
    for p in Path("docs").rglob("*.json"):
        json.loads(read(p))
    tomllib.loads(read("docs/mcp/codex.toml"))
    print(
        "CLI",
        sum(len(v.split()) for v in cli.COMMANDS.values()),
        "Core",
        len(actual),
        "MCP",
        sizes,
    )


def digest(p):
    with p.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def assets(folder, files):
    hashes = {name: digest(folder / name) for name in ASSETS + [SUMS]}
    require(
        sorted(read(folder / SUMS).splitlines())
        == sorted(hashes[n] + "  " + n for n in ASSETS),
        SUMS,
    )
    required = set(TREE) | {
        "CHANGELOG.md",
        "RELEASE_NOTES.md",
        "LICENSE",
        "assets/geneacheck.png",
    }
    required.update(
        f
        for f in files
        if f.startswith(("docs/", "screenshots/"))
        and f.endswith((".png", ".md", ".json", ".toml", ".ged", ".ps1", ".py"))
    )
    for root in (
        "README.md",
        "SOURCE-ACCESS.md",
        "TRANSLATING.md",
        "THIRD_PARTY_NOTICES.md",
    ):
        required.update(
            x
            for x in re.findall(r"\]\(([^)#]+)\)", read(root))
            if not x.startswith("https:") and not x.endswith("/")
        )
    for name in ASSETS[1:]:
        with zipfile.ZipFile(folder / name) as z:
            entries = set(z.namelist())
            extra = {"Build.bat", "check_docs.py"} if name == ASSETS[-1] else set()
            for f in sorted(required | extra):
                key = "GeneaCheck/" + f
                require(key in entries, name + " missing " + f)
                a, b = z.read(key), Path(f).read_bytes()
                if not f.endswith(".png"):
                    a, b = (x.replace(b"\r\n", b"\n") for x in (a, b))
                require(a == b, name + " stale " + f)
    print("Both ZIPs and SHA256SUMS verified")
    return hashes


def probe(url):
    for method in ["HEAD", "GET"]:
        try:
            with urlopen(
                Request(
                    url, method=method, headers={"User-Agent": "GeneaCheck-doc-check"}
                ),
                timeout=15,
            ) as response:
                if response.status == 200:
                    return True
        except OSError:
            pass
    return False


def draft(number, hashes):
    require(hashes is not None, "draft check needs --assets")
    data = json.loads(
        subprocess.check_output(["gh", "api", f"repos/{REPO}/releases/{number}"])
    )
    require(
        data["draft"] and data["tag_name"] == TAG and not data["prerelease"],
        "stable draft tag",
    )
    require(
        {x["name"]: x["digest"] for x in data["assets"]}
        == {n: "sha256:" + h for n, h in hashes.items()},
        "draft names or hashes",
    )


def published(hashes):
    with urlopen(
        "https://api.github.com/repos/" + REPO + "/releases/latest", timeout=20
    ) as r:
        release = json.load(r)
    require(
        release["tag_name"] == TAG
        and not release["draft"]
        and not release["prerelease"],
        "latest stable tag",
    )
    items = {x["name"]: x for x in release["assets"]}
    require(set(items) == set(ASSETS + [SUMS]), "asset inventory")
    for name, item in items.items():
        url = BASE + "/download/" + TAG + "/" + name
        require(item["browser_download_url"] == url and probe(url), url)
        require(
            0 < item["size"] <= 1024**3
            and re.fullmatch(r"sha256:[a-f0-9]{64}", item["digest"] or ""),
            name,
        )
        if hashes:
            require("sha256:" + hashes[name] == item["digest"], name + " digest")
    print("Public release metadata and downloads verified")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", default=TAG)
    parser.add_argument("--skill", type=Path)
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--signing", choices=["signed", "unsigned"])
    parser.add_argument("--external", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--draft-id", type=int)
    mode.add_argument("--published", action="store_true")
    args = parser.parse_args()
    require(not args.assets or args.signing, "confirm --signing before release")
    files = inventory()
    versions(args.tag, args.signing)
    urls = references(files)
    contracts(args.skill)
    hashes = assets(args.assets, files) if args.assets else None
    if args.external:
        if not args.published:
            urls.discard(BASE + "/tag/" + TAG)
        with ThreadPoolExecutor(max_workers=5) as pool:
            failed = [
                u
                for u, ok in zip(sorted(urls), pool.map(probe, sorted(urls)))
                if not ok
            ]
        for u in failed:
            print("External link requires review:", u)
        require(not any(u.startswith(BASE) for u in failed), "release link")
    if args.draft_id is not None:
        draft(args.draft_id, hashes)
    if args.published:
        published(hashes)
    print("Documentation OK", TAG)


if __name__ == "__main__":
    main()
