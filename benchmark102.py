"""Synthetic cross-version MCP client workload, Windows only."""

from benchmark import fixture
from app.api import Core, ALL
from pathlib import Path
import tempfile, ctypes, time, sys, json, os

sys.path.insert(0, str(Path(__file__).parent / "tests"))
import test_mcp as rpc

os.environ["FROZEN_MCP"] = "1"
for size in [100, 10000]:
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "sample.gcs"
        ged = path.with_suffix(".ged")
        ged.write_text("".join(fixture(size)).replace("1 BIRT", "1 DEAT Y\n1 BIRT"))
        with Core(path, ALL, gedcom=ged):
            pass
        for version in ("1.0.1", "1.0.2"):
            rpc.BIN = (
                Path(os.environ.get("GC_BUILD_ROOT", ".."))
                / ("v101" if version == "1.0.1" else "v102")
                / "dist"
                / version
                / "GeneaCheck"
            )
            c = rpc.Client(path)

            def run(names):
                t = time.perf_counter()
                count = 0
                for name, args in names:
                    result = c.tool(name, **args)
                    assert result["ok"], result
                    count += len(
                        json.dumps(
                            result, ensure_ascii=False, separators=(",", ":")
                        ).encode()
                    )
                buf = (ctypes.c_size_t * 12)()
                assert ctypes.windll.psapi.GetProcessMemoryInfo(
                    ctypes.c_void_p(int(c.p._handle)), buf, ctypes.sizeof(buf)
                )
                print(
                    version,
                    size,
                    name,
                    len(names),
                    count,
                    round(time.perf_counter() - t, 3),
                    round(buf[1] / 1048576, 1),
                    result["data"].get("total"),
                    flush=True,
                )

            if version == "1.0.1":
                run(
                    [
                        ("person_possible_duplicates", dict(id=f"@I{i}@"))
                        for i in range(1, 101 if size == 100 else 11)
                    ]
                )
            else:
                for name in (
                    "project_possible_duplicates",
                    "project_date_conflicts",
                    "project_relationship_audit",
                    "project_missing_data",
                ):
                    run([(name, {})])
            c.close()
