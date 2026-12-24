"""Run from source root after Build.bat. One fresh console process per measurement."""

from benchmark import fixture
from app.api import Core, ALL
from pathlib import Path
from tempfile import TemporaryDirectory
import json, subprocess, time, ctypes, sys
from ctypes import wintypes

exe = Path("dist/1.0.1/GeneaCheck/geneacheck-cli.exe").resolve()


def measure(args, raw=None):
    start = time.perf_counter()
    with subprocess.Popen(
        [exe, "--format", "json", *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as p:
        output, _ = p.communicate(raw)
        elapsed = time.perf_counter() - start
        assert p.returncode == 0, output[:500]
        counters = (ctypes.c_size_t * 12)()
        assert ctypes.windll.psapi.GetProcessMemoryInfo(
            wintypes.HANDLE(int(p._handle)), counters, ctypes.sizeof(counters)
        )
        return [round(elapsed, 3), round(counters[1] / 1048576, 1)]


for n in map(int, sys.argv[1:] or [1000, 10000, 50000]):
    with TemporaryDirectory() as d:
        path = Path(d) / "benchmark.gcs"
        ged = path.with_suffix(".ged")
        ged.write_text(
            "".join(fixture(n)).replace("1 BIRT", "1 DEAT Y\n1 BIRT", 1), "utf8"
        )
        with Core(path, ALL, gedcom=ged):
            pass
        sample = json.loads(Path("docs/cli/examples/discovery.json").read_text("utf8"))
        sample["target"] = "@I1@"
        result = dict(n=n, startup=measure(["--version"]))
        for key, args in dict(
            open="project revision",
            search="person search Ba --limit 10",
            ancestors=f"family ancestors @I{n}@ --depth 10",
            context="research context @I1@ --objective Father",
            submit="research submit --file -",
        ).items():
            result[key] = measure(
                ["--project", path, *args.split()],
                json.dumps(sample).encode() if key == "submit" else None,
            )
        print(json.dumps(result), flush=True)

