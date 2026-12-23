"""Packaged Windows end-to-end harness. Seconds, peak MiB and access seconds."""

import sys, os, time, subprocess, ctypes, tempfile, json, shutil
from pathlib import Path
from benchmark import fixture
from app.api import Core, ALL

sys.path.insert(0, str(Path(__file__).parent / "tests"))
import test_mcp as test

os.environ["FROZEN_MCP"] = "1"
test.BIN = Path(os.environ.get("TEST_BIN", test.BIN))


def peak(p):
    counters = (ctypes.c_size_t * 12)()
    assert ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.c_void_p(int(p._handle)), counters, ctypes.sizeof(counters)
    )
    return round(counters[1] / 1048576, 1)


clock = time.perf_counter
for n in map(int, sys.argv[1:] or [1000, 10000, 50000]):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "benchmark.gcs"
        ged = path.with_suffix(".ged")
        ged.write_text(
            "".join(fixture(n)).replace("1 BIRT", "1 DEAT Y\n1 BIRT", 1), "utf8"
        )
        with Core(path, ALL, gedcom=ged):
            pass
        cli = Path(d) / "cli.gcs"
        shutil.copyfile(path, cli)
        sample = dict(test.SAMPLE, target="@I1@")
        start = clock()
        c = test.Client(path, "--submit", "--living")

        def log(name, lock=None):
            print(n, name, round(clock() - start, 3), peak(c.p), lock, flush=True)

        log("startup")
        start = clock()
        c.rpc("tools/list", {})
        log("list")
        for name, args in [
            ("person_search", dict(query="Ba", limit=10)),
            ("family_get", dict(id="@F1@")),
            ("research_context", dict(id="@I1@", objective="Father")),
            ("research_validate_submission", dict(submission=sample)),
            ("research_submit", dict(submission=sample, revision=1)),
        ]:
            start = clock()
            r = c.tool(name, **args)
            assert r["ok"], str(r)[:300]
            log(name, r["lease_upper_ms"] / 1000)
        c.close()
        for args in [
            "--version",
            "project revision",
            "person search Ba --limit 10",
            "family show @F1@",
            "research context @I1@ --objective Father",
            "research submit --file - --dry-run",
            "research submit --file -",
        ]:
            start = clock()
            with subprocess.Popen(
                [
                    test.BIN / "geneacheck-cli.exe",
                    "--format",
                    "json",
                    *([] if args == "--version" else ["--project", cli]),
                    *args.split(),
                ],
                stdin=-1,
                stdout=-1,
            ) as p:
                out = p.communicate(json.dumps(sample).encode())[0]
                assert p.returncode == 0, out[:300]
                print(n, "CLI", args, round(clock() - start, 3), peak(p), flush=True)
