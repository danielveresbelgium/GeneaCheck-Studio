import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from app.api import Core, ALL
from app.project import Project
from app.locking import lease, Locked

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "docs/cli/examples"
SAMPLE = (EXAMPLES / "discovery.json").read_bytes()
EXE = Path(os.environ.get("TEST_BIN", ROOT / "dist/1.0.7/GeneaCheck")) / "geneacheck-cli.exe"


class Console(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "Zoë project.gcs"
        with Core(self.path, ALL, gedcom=EXAMPLES / "family.ged"):
            pass
        self.cmd = (
            [sys.executable, str(ROOT / "cli.py")]
            if not os.getenv("FROZEN_CLI")
            else [str(EXE)]
        )

    def call(self, *args, code=0, raw=None):
        p = subprocess.run(
            [
                *self.cmd,
                *([] if "--project" in args else ["--project", self.path.name]),
                *args,
                "--format",
                "json",
            ],
            input=raw,
            cwd=self.root,
            capture_output=True,
            timeout=45,
        )
        self.assertEqual(p.stderr, b"")
        result = json.loads(p.stdout)
        self.assertEqual(p.returncode, code, result)
        self.assertEqual(result["exit"], code)
        return result

    def submit(self, *args, code=0, raw=SAMPLE):
        return self.call("research", "submit", "--file", "-", *args, code=code, raw=raw)

    def test_usage(self):
        self.assertIn("project", self.call("--help")["data"]["help"])
        self.assertEqual(self.call("--version")["api"], 1)
        self.assertNotIn("approve", self.call("capabilities")["data"]["default"])
        for args in (
            "person delete",
            "discovery approve",
            "backup restore",
            "research submit --force",
            "person list --limit 501",
        ):
            self.call(*args.split(), code=2)
        self.call("project", "info", "--project", "../data.gcs", code=2)
        self.call("project", "info", "--project", "missing.gcs", code=3)
        self.call("project", "info", "--project", "bad.ged", code=2)
        (self.root / "bad.gcs").write_bytes(b"not a database")
        self.call("project", "info", "--project", "bad.gcs", code=6)
        self.call("project", "create", "--project", "empty.gcs", "--name", "Demo")
        self.call(
            "project", "create", "--project", "empty.gcs", "--name", "Demo", code=7
        )

    def test_queries(self):
        for args in (
            "project integrity",
            "project revision",
            "project stats",
            "project info",
            "person list",
            "person show @A@",
            "person events @A@",
            "person relatives @A@",
            "person duplicates @A@",
            "family list",
            "family show @F@",
            "family parents @B@",
            "family children @A@",
            "family spouses @A@",
            "family siblings @B@",
            "family descendants @A@",
            "source search Book",
            "source show @S@",
            "source citations @S@",
            "source evidence @A@",
            "validate project",
            "validate person @A@",
            "validate family @F@",
            "validate duplicates",
            "research missing @A@",
            "research objectives @A@",
            "research history @A@",
        ):
            self.call(*args.split(), *(["--local-full"] if "@B@" in args or "@S@" in args else []))
        self.assertEqual(self.call("person", "search", "--id", "@Z@")["data"], [])
        self.call("family", "parents", "@B@", code=6)
        r = self.call(
            "person",
            "search",
            "Zoe",
            "--birth",
            "1830",
            "--death",
            "1900",
            "--birthplace",
            "Demo",
            "--limit",
            "1",
        )
        self.assertEqual(r["page"]["count"], 1)
        self.assertIn("Zoë", str(r))
        self.assertEqual(
            self.call("person", "search", "--id", "@Z@", "--local-full")["data"][0]["id"], "@Z@"
        )
        self.assertEqual(
            self.call("family", "ancestors", "@B@", "--depth", "2", "--local-full")["data"][0]["id"],
            "@A@",
        )
        self.assertEqual(self.call("source", "list")["data"], [])
        self.assertEqual(self.call("source", "list", "--local-full")["data"][0]["id"], "@S@")
        self.call("research", "context", "@B@", "--objective", "Parents", code=6)

    def test_input(self):
        for raw in [
            b"{}",
            b"[",
            b"1" * 1048577,
            b'{"a":1,"a":2}',
            SAMPLE.replace(b'record"', b'invalid"'),
            SAMPLE.replace(b'"father"', b'"delete"'),
            SAMPLE.replace(b'"found"', b"NaN"),
        ]:
            self.submit(code=6, raw=raw)
        self.assertEqual(self.submit("--dry-run")["revision"], 1)
        self.assertEqual(self.call("discovery", "list")["data"], [])
        row = self.submit()["data"]
        self.assertEqual(self.submit(code=6)["error"]["code"], "duplicate_submission")
        for verb in ["show", "status", "preview", "evidence"]:
            self.call("discovery", verb, row["id"])
        self.assertEqual(
            self.call(
                "discovery",
                "list",
                "--objective",
                "Father",
                "--status",
                "Pending",
                "--date",
                "2026-12-22",
                "--target",
                "@A@",
                "--outcome",
                "found",
            )["data"][0]["id"],
            row["id"],
        )
        self.assertFalse(
            self.call("research", "context", "@A@", "--objective", "Mother")["data"][
                "pending"
            ]
        )
        self.assertFalse(self.call("family", "parents", "@A@")["data"])

    def test_locks(self):
        stale = Project(self.path)
        self.addCleanup(stale.db.close)
        with lease(self.path, False):
            self.call("project", "info")
            self.submit(code=5)
            with self.assertRaises(Locked):
                stale.change("blocked")
        script = "from app.locking import lease\nfrom pathlib import Path\nimport sys,time\nwith lease(Path(sys.argv[1]),True):\n print('ready',flush=True)\n time.sleep(60)"
        with subprocess.Popen(
            [sys.executable, "-c", script, self.path], cwd=ROOT, stdout=subprocess.PIPE
        ) as holder:
            try:
                self.assertEqual(holder.stdout.readline().strip(), b"ready")
                self.call("project", "info", code=5)
                self.submit(code=5)
            finally:
                holder.kill()
        self.submit()
        with self.assertRaises(ValueError):
            stale.change("stale")
        self.assertEqual(self.call("project", "revision")["revision"], 2)

    def test_rollback(self):
        from app.api import external_submission

        original = Project.change

        def fail(p, *args, **kw):
            return original(
                p, *args, **kw, verify=lambda s: (_ for _ in ()).throw(ValueError())
            )

        with patch.object(Project, "change", fail), Core(self.path, origin="CLI") as c:
            with self.assertRaises(ValueError):
                c.submit(external_submission(json.loads(SAMPLE)))
        self.assertEqual(self.call("project", "revision")["revision"], 1)
        self.assertFalse(self.call("discovery", "list")["data"])

    def test_files(self):
        self.assertFalse(self.call("backup", "list")["data"])
        ident = self.call("backup", "create")["data"]["id"]
        self.assertEqual(self.call("backup", "verify", ident)["data"]["type"], "manual")
        for fmt, name in [("gedcom", "test.ged"), ("json", "test.json")]:
            self.call("export", fmt, "--output", name)
            self.call("export", fmt, "--output", name, code=7)
        self.assertIn("_KEEP custom", (self.root / "test.ged").read_text("utf8"))

    def test_gui_workflow(self):
        from app.ui import Window, QApplication
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QCheckBox, QLineEdit, QPushButton

        self.assertEqual(self.call("person", "search", "Hart, Zoe")["data"][0]["id"], "@A@")
        self.assertEqual(self.call("person", "search", "Zoë")["data"][0]["id"], "@A@")
        self.assertFalse(self.call("family", "parents", "@A@")["data"])
        self.call("research", "missing", "@A@")
        context = self.call("research", "context", "@A@", "--objective", "Father")[
            "data"
        ]
        self.assertNotIn("Ada", str(context))
        self.assertNotIn("Private", str(context))
        self.assertIn("parent", context["recorded"][0]["not_recorded"])
        self.submit("--dry-run")
        ident = self.call("research", "submit", "--file", EXAMPLES / "discovery.json")[
            "data"
        ]["id"]
        app = QApplication.instance() or QApplication([])
        w = Window()
        p = Project(self.path)
        self.addCleanup(p.db.close)
        self.addCleanup(w.close)
        w.select(p)
        w.nav.setCurrentRow(w.nav.count() - 1)
        view = w.discoveries
        self.assertEqual(view.table.rowCount(), 1)
        view.table.setCurrentCell(0, 0)
        self.assertIn("Zoë Hart, daughter of Peter Hart", view.detail.toPlainText())

        def confirm():
            d = app.activeModalWidget()
            if field := d.findChild(QLineEdit, "verification"):
                field.setText("Checked synthetic register, place and year")
            d.findChild(QCheckBox).click()
            d.findChild(QPushButton, "main").click()

        for action in ("accept", "import"):
            self.assertTrue(view.buttons[action].isEnabled())
            QTimer.singleShot(100, confirm)
            view.buttons[action].click()
        with Core(self.path, ALL) as c:
            self.assertEqual(c.discovery(ident)["status"], "Imported")
            self.assertEqual(c.revision(), 4)
            self.assertEqual([a["origin"] for a in c.audit()], ["CLI", "GUI"])
            self.assertEqual(len(c.relatives("@B@", "parent", 2)), 2)
            self.assertIn("Peter", str(c.get(c.relatives("@A@", "parent")[0]["id"])))
            self.assertTrue(
                any(
                    c.citations(s["id"]) and "Synthetic register" in str(s)
                    for s in c.search(tag="SOUR")
                )
            )
            original = (EXAMPLES / "family.ged").read_bytes().decode("utf8")
            self.assertEqual(
                p.s.split("0 @Z@")[1].split("0 @S@")[0],
                original.split("0 @Z@")[1].split("0 @S@")[0],
            )
            self.assertEqual(len(c.backups()), 1)

    @unittest.skipUnless(EXE.exists(), "Build.bat first")
    def test_package(self):
        self.cmd = [str(EXE)]
        self.call("project", "info")
        self.submit("--dry-run")

    def test_denial_and_catalogs(self):
        from app.i18n import catalogs, EN

        for code in ("en", "nl"):
            for key in EN:
                if key.startswith("cli."):
                    self.assertIn(key, catalogs[code])
        alias = self.root / "alias.gcs"
        os.link(self.path, alias)
        self.call("project", "info", code=4)
        denied = subprocess.run(
            [*self.cmd, "--lang", "nl", "--project", str(alias), "project", "info"],
            capture_output=True,
        )
        self.assertEqual(denied.returncode, 4)
        self.assertFalse(denied.stdout)
        self.assertIn(b"Geen toegang", denied.stderr)

    def test_interrupted_transaction(self):
        script = """from app.project import Project
import sys,time
p=Project(sys.argv[1])
def pause(text):
    print("uncommitted",flush=True)
    time.sleep(60)
p.change("Interrupted",marks={"temporary":True},verify=pause)
"""
        with subprocess.Popen(
            [sys.executable, "-c", script, self.path], cwd=ROOT, stdout=subprocess.PIPE
        ) as writer:
            try:
                self.assertEqual(writer.stdout.readline().strip(), b"uncommitted")
                self.submit(code=5)
            finally:
                writer.kill()
        with Core(self.path) as c:
            self.assertTrue(c.integrity())
            self.assertEqual(c.revision(), 1)
        self.assertEqual(self.submit()["revision"], 2)

    def test_race(self):
        from concurrent.futures import ThreadPoolExecutor

        def submit():
            return subprocess.run(
                [
                    *self.cmd,
                    "--project",
                    str(self.path),
                    "research",
                    "submit",
                    "--file",
                    "-",
                    "--format",
                    "json",
                ],
                input=SAMPLE,
                capture_output=True,
            )

        with ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(lambda i: submit(), range(2)))
        self.assertEqual(sorted(r.returncode for r in outcomes)[0], 0)
        self.assertIn(sorted(r.returncode for r in outcomes)[1], (5, 6))
        self.assertEqual(len(self.call("discovery", "list")["data"]), 1)

    def test_no_qt(self):
        script = """from pathlib import Path
import sys,cli
assert cli.main(["--project",sys.argv[1],"export","gedcom","--output",sys.argv[2]])==0
assert not any(k.startswith("PySide6") for k in sys.modules)
"""
        subprocess.run(
            [sys.executable, "-c", script, self.path, self.root / "out.ged"],
            cwd=ROOT,
            check=True,
            capture_output=True,
        )
