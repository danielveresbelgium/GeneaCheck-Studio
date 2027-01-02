"""Synthetic GEDCOM benchmark. Run each size/charset in a fresh process."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from benchmark import fixture, memory
from app.project import Project


def run(n, charset):
    suffix = {"ANSEL": b"Jos\xe2e", "ANSI": b"Jos\xe9", "UTF-8": "José".encode()}[charset]
    with TemporaryDirectory() as folder:
        src = Path(folder) / "in.ged"
        db = src.with_suffix(".gcs")
        out = src.with_name("out.ged")
        with src.open("wb") as stream:
            for part in fixture(n):
                part = part.replace("2 VERS 7.0", "2 VERS 5.5.1\n1 CHAR " + charset)
                stream.write(part.encode().replace(b"2 PLAC Town", b"2 PLAC San " + suffix))
        start = perf_counter()
        p = Project(db, src)
        imported = perf_counter()
        p.db.close()
        p = Project(db)
        reopened = perf_counter()
        try:
            assert sum(r[0].tag == "INDI" for r in p.rs) == n
            p.export(out)
            end = perf_counter()
            assert src.read_bytes() == out.read_bytes()
            print(json.dumps(dict(size=n, charset=charset, load=round(imported-start, 3),
                                  reopen=round(reopened-imported, 3), export=round(end-reopened, 3),
                                  peakMiB=memory(), findings=len(p.results))))
        finally:
            p.db.close()


if __name__ == "__main__":
    run(int(sys.argv[1]), sys.argv[2])
