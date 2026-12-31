"""Synthetic benchmark. Run each size in a fresh Windows process."""

from app.ui import *
from app.matching import profiles, candidates
from tempfile import TemporaryDirectory
import sys, time, ctypes, json, gc
from ctypes import wintypes


def token(x):
    syllables = "ba de fo gi hu ja ko li mo nu pe ri sa te vo za".split()
    return "".join(syllables[(x >> i) % 16] for i in [8, 4, 0]).title()


def fixture(n):
    yield "0 HEAD\n1 GEDC\n2 VERS 7.0\n0 @S@ SOUR\n1 TITL Example register\n"
    for i in range(1, n + 1):
        parent = i // 3
        nameindex = i - 1 if i % 500 == 0 else i
        year = 1600 + 25 * int(__import__("math").log(nameindex, 3))
        yield f"0 @I{i}@ INDI\n1 NAME {token((nameindex % 401) * 317 % 4096)} /{token((nameindex % 997) * 193 % 4096)}/\n1 BIRT\n2 DATE {year}\n2 PLAC Town {i % 101}\n1 SOUR @S@\n"
        if parent:
            yield f"1 FAMC @F{parent}@\n"
        if i * 3 <= n:
            yield f"1 FAMS @F{i}@\n"
    for i in range(1, n // 3 + 1):
        yield f"0 @F{i}@ FAM\n1 HUSB @I{i}@\n1 SOUR @S@\n"
        for j in range(i * 3, min(i * 3 + 3, n + 1)):
            yield f"1 CHIL @I{j}@\n"
    yield "0 TRLR\n"


def memory():
    class Counters(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (s, ctypes.c_size_t) for s in "peak working a b c d e f".split()
        ]

    c = Counters()
    c.size = ctypes.sizeof(c)
    assert ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.c_void_p(-1), ctypes.byref(c), c.size
    )
    return round(c.peak / 1048576, 1)


def run(n):
    from time import perf_counter as clock

    app = QApplication([])
    w = Window()
    w.show()
    app.processEvents()
    with TemporaryDirectory() as d:
        path = Path(d) / "data.ged"
        with path.open("w") as f:
            f.writelines(fixture(n))
        start = clock()
        p = Project(path.with_suffix(".gcs"), path)
        w.select(p)
        app.processEvents()
        load = clock() - start
        start = clock()
        count = sum(1 for _ in candidates(profiles(p.rs, p.settings), p.settings))
        detect = clock() - start
        start = clock()
        w.nav.setCurrentRow(8)
        app.processEvents()
        app.processEvents()
        w.graph.view.grab()
        first = clock() - start
        start = clock()
        for _ in range(5):
            w.graph.draw()
            app.processEvents()
            w.graph.view.grab()
        redraw = (clock() - start) / 5
        start = clock()
        w.nav.setCurrentRow(1)
        app.processEvents()
        people = clock() - start
        assert len(w.rows) == n
        start = last = clock()
        gap = 0
        w.query.setText(f"@I{n}@")
        while getattr(w, "people_search", None) and w.people_search.isActive():
            app.processEvents()
            now = clock()
            gap = max(gap, now - last)
            last = now
            if now - start > 120:
                raise TimeoutError("People search")
            time.sleep(.001)
        search = clock() - start
        assert len(w.rows) == 1 and w.tree.roots[w.rows[0][0]].id == f"@I{n}@"
        start = clock()
        p.change("Benchmark", marks={**p.marks, "note:benchmark": "synthetic"})
        note = clock() - start
        print(
            json.dumps(
                dict(
                    size=n, people=round(people, 3), search=round(search, 3),
                    searchGap=round(gap, 3), note=round(note, 3),
                    load=round(load, 3),
                    detect=round(detect, 3),
                    first=round(first, 3),
                    redraw=round(redraw, 4),
                    cards=len(w.graph.cards),
                    pairs=count,
                    peakMiB=memory(),
                )
            )
        )
        p.db.close()
        w.close()


if __name__ == "__main__":
    run(int(sys.argv[1]))
