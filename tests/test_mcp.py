"""Black box stdio, synthetic fixtures only."""

import os, sys, json, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from app.api import Core, ALL, DEFAULT
from app.agent import AgentService
from app.locking import lease
from app.submission import Invalid
from app import research

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "docs/cli/examples"
SAMPLE = json.loads((EX / "discovery.json").read_text("utf8"))
BIN = Path(os.environ.get("TEST_BIN", ROOT / "dist/1.0.3/GeneaCheck"))


def fixture(path):
    ged = path.with_suffix(".ged")
    ged.write_text(
        (EX / "family.ged")
        .read_text("utf8")
        .replace(
            "1 FAMS @F@", "1 NAME Gillis /Vinck/\n1 SOUR @S@\n1 NOTE Hidden\n1 FAMS @F@"
        )
        .replace(
            "0 TRLR", "0 @V@ INDI\n1 NAME Aegidius /Vink/\n1 DEAT\n2 DATE 1784\n0 TRLR"
        ),
        "utf8",
    )
    with Core(path, ALL, gedcom=ged):
        pass


class Client:
    def __init__(self, path, *flags):
        cmd = (
            [BIN / "geneacheck-mcp.exe"]
            if os.getenv("FROZEN_MCP")
            else [sys.executable, ROOT / "mcp_server.py"]
        )
        env = os.environ.copy()
        if os.getenv("FROZEN_MCP"):
            env.update(
                PATH=r"C:\Windows\System32;C:\Windows", PYTHONHOME="", PYTHONPATH=""
            )
        self.p = subprocess.Popen(
            [*cmd, "--project", path, *flags], stdin=-1, stdout=-1, stderr=-1, env=env
        )
        self.seq = 0
        self.init = self.rpc(
            "initialize",
            dict(
                protocolVersion="2025-11-25",
                capabilities={},
                clientInfo=dict(name="harness", version="1"),
            ),
        )
        self.send(dict(method="notifications/initialized"))

    def send(self, d):
        self.p.stdin.write(json.dumps(dict(jsonrpc="2.0", **d)).encode() + b"\n")
        self.p.stdin.flush()

    def rpc(self, method, params):
        self.seq += 1
        self.send(dict(id=self.seq, method=method, params=params))
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError(self.p.stderr.read()[:500])
        out = json.loads(line)
        assert out["id"] == self.seq and "result" in out, str(out)[:300]
        return out["result"]

    def tool(self, name, **arguments):
        r = self.rpc("tools/call", dict(name=name, arguments=arguments))
        assert "structuredContent" in r, str(r)[:300]
        return r["structuredContent"]

    def close(self):
        self.p.stdin.close()
        assert self.p.wait(15) == 0, self.p.stderr.read()[:300]
        assert not self.p.stdout.read()
        err = self.p.stderr.read()
        assert not err, err[:500]
        self.p.stdout.close()
        self.p.stderr.close()


class Integration(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "Zoë 研究.gcs"
        fixture(self.path)

    def client(self, *flags):
        c = Client(self.path, *flags)
        self.addCleanup(c.close)
        return c

    def test_protocol(self):
        c = self.client()
        self.assertEqual(c.init["protocolVersion"], "2025-11-25")
        tools = c.rpc("tools/list", {})["tools"]
        self.assertTrue(
            all(x["inputSchema"]["additionalProperties"] == False for x in tools)
        )
        self.assertNotIn("research_submit", [x["name"] for x in tools])
        for name in [
            "research_submit",
            "discovery_approve",
            "delete",
            "backup",
            "project_switch",
        ]:
            self.assertEqual(c.tool(name)["code"], "denied")
        self.assertFalse(c.tool("project_info", path="../x")["ok"])
        self.assertFalse(c.tool("person_get", id="@B@")["ok"])
        self.assertNotIn("Ada", str(c.tool("family_get", id="@F@")))
        self.assertNotIn("Hidden", str(c.tool("person_get", id="@A@")))
        for raw in [b"{", b"x" * 1050000]:
            c.p.stdin.write(raw + b"\n")
            c.p.stdin.flush()
            self.assertIn("error", json.loads(c.p.stdout.readline()))
        with lease(self.path, True):
            self.assertEqual(c.tool("project_info")["code"], "project_locked")
        with lease(self.path, False):
            self.assertTrue(c.tool("project_info")["ok"])

    def test_research(self):
        c = self.client("--reports", "--submit")
        for q in ["Zoë", "Zoe", "Gillis Vinck", "Vinck, Gillis", "Gillis /Vinck/", "Egidius Vincke"]:
            self.assertIn("@A@", str(c.tool("person_search", query=q)))
        self.assertIn("Synthetic Book", str(c.tool("source_get", id="@S@")))
        self.assertIn("@A@", str(c.tool("source_citations", id="@S@")))
        ctx = c.tool("research_context", id="@A@")
        self.assertIn("@S@", str(ctx))
        self.assertTrue(ctx["data"]["conflicts"])
        self.assertNotIn("Ada", str(ctx))
        self.assertTrue(c.tool("family_search", id="@A@")["data"]["items"])
        bad = c.tool(
            "research_validate_submission",
            submission=dict(SAMPLE, date="oops", claim={"kind": "bad"}),
        )
        self.assertEqual(len(bad["issues"]), 2)
        sample = dict(
            SAMPLE, outcome="completed", model="test", consulted=[SAMPLE["evidence"]]
        )
        valid = c.tool("research_validate_submission", submission=sample)
        self.assertEqual(valid["revision"], 1)
        with lease(self.path, False):
            self.assertEqual(
                c.tool("research_submit", submission=sample, revision=1)["code"],
                "project_locked",
            )
        result = c.tool("research_submit", submission=sample, revision=1)
        self.assertEqual(result["revision"], 2, result)
        for rev, code in [(1, "stale_revision"), (2, "duplicate_submission")]:
            self.assertEqual(
                c.tool("research_submit", submission=sample, revision=rev)["code"], code
            )
        row = c.tool("discovery_get", id=result["data"]["id"])["data"]
        self.assertEqual(row["status"], "Pending")
        self.assertEqual(row["external"]["channel"], "MCP")
        self.assertEqual(row["outcome"], "completed")
        self.assertNotEqual(row["outcome"], row["evidence_grade"])
        with Core(self.path, readonly=True) as db:
            self.assertNotIn("Peter", db._p.s)

    def test_scope(self):
        for path in [
            Path("x.gcs"),
            self.path.with_suffix(".ged"),
            self.path.parent / ".." / "x.gcs",
        ]:
            with self.assertRaises(ValueError):
                AgentService(path)
        with self.assertRaises(PermissionError):
            Core(self.path, ALL, "MCP")
        s = AgentService(self.path, living=True)
        self.assertIn("Ada", str(s.call("person_get", {"id": "@B@"})))
        with self.assertRaises(PermissionError):
            s.call("research_submit", {})

    def test_rollback(self):
        s = AgentService(self.path, True)
        with patch("app.project.Project.change", side_effect=RuntimeError()):
            with self.assertRaises(RuntimeError):
                s.call("research_submit", dict(submission=SAMPLE, revision=1))
        self.assertEqual(s.call("project_info", {})["revision"], 1)

    def test_variants(self):
        from app.ordering import tokens

        for a, b in [
            ("Gíllis", "Aegidius"),
            ("Jan", "Joannes"),
            ("Johannes", "Jan"),
            ("Hubertus", "Hubert"),
            ("Vincke", "Vink"),
        ]:
            self.assertEqual(tokens(a), tokens(b))

    def test_gui_mcp(self):
        from app.ui import Window, QApplication
        from app.project import Project
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QCheckBox, QLineEdit, QPushButton, QFileDialog
        from app import widgets, i18n

        client = self.client("--submit")
        sample = dict(
            SAMPLE,
            summary="Long <b>literal</b>\nSecond line",
            outcome="completed",
            consulted=[
                dict(
                    SAMPLE["evidence"],
                    name="Other source",
                    url="https://example.org/scan",
                )
            ],
            uncertainties="Fictional page",
            next_steps="Find folio",
        )
        result = client.tool("research_submit", submission=sample, revision=1)
        self.assertTrue(result["ok"])
        app = QApplication.instance() or QApplication([])
        for lang in ("nl", "en"):
            with patch.object(widgets, "nl", lang == "nl"):
                w = Window()
                widgets.nl = lang == "nl"
                self.addCleanup(w.close)
                p = Project(self.path)
                self.addCleanup(p.db.close)
                w.select(p)
                w.nav.setCurrentRow(w.nav.count() - 1)
                view = w.discoveries
                view.table.setCurrentCell(0, 0)
                text = view.detail.toPlainText()
                for v in (
                    "MCP",
                    "harness",
                    "completed",
                    "Other source",
                    "Fictional page",
                    "Find folio",
                    "<b>literal</b>",
                    i18n.translate("submission.grade", lang),
                ):
                    self.assertIn(v, text)
                dest = self.path.with_suffix(".txt")
                with patch.object(
                    QFileDialog, "getSaveFileName", return_value=(str(dest), "")
                ):
                    view.save_report.click()
                self.assertEqual(dest.read_text("utf8"), text)

        def confirm():
            d = app.activeModalWidget()
            if field := d.findChild(QLineEdit, "verification"):
                field.setText("Synthetic identity and register checked")
            d.findChild(QCheckBox).click()
            d.findChild(QPushButton, "main").click()

        for action in ("accept", "import"):
            self.assertTrue(view.buttons[action].isEnabled())
            QTimer.singleShot(100, confirm)
            view.buttons[action].click()
        with Core(self.path, ALL) as db:
            self.assertEqual(db.revision(), 4)
            self.assertEqual(db.discovery(result["data"]["id"])["status"], "Imported")
            self.assertEqual(len(db.relatives("@A@", "parent")), 1)

    def test_field_errors(self):
        from app.api import external_submission

        bad = dict(
            SAMPLE,
            consulted=[
                dict(SAMPLE["evidence"], url="file:///C:/test", access="yesterday")
            ],
            claim={"kind": "father", "value": "@bad", "quote": "absent"},
        )
        with self.assertRaises(Invalid) as cm:
            external_submission(bad)
        self.assertEqual(
            {i["path"] for i in cm.exception.issues},
            {
                "$.consulted[0].url",
                "$.consulted[0].access",
                "$.claim.value",
                "$.claim.quote",
            },
        )
        cmd = (
            [BIN / "geneacheck-cli.exe"]
            if os.getenv("FROZEN_MCP")
            else [sys.executable, ROOT / "cli.py"]
        )
        p = subprocess.run(
            [
                *cmd,
                "--format",
                "json",
                "--project",
                self.path,
                "research",
                "submit",
                "--file",
                "-",
            ],
            input=json.dumps(bad).encode(),
            capture_output=True,
        )
        self.assertEqual(json.loads(p.stdout)["error"]["issues"], cm.exception.issues)

    def test_interrupted_commit(self):
        import sqlite3
        from app.project import Project

        service = AgentService(self.path, True)
        saved = Project.change

        def fail(project, *a, **kw):
            def reject_update(op, table, column, db, trigger):
                if op == sqlite3.SQLITE_UPDATE and table == "meta":
                    return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK

            project.db.set_authorizer(reject_update)
            return saved(project, *a, **kw)

        with patch.object(Project, "change", fail):
            with self.assertRaises(sqlite3.DatabaseError):
                service.call("research_submit", dict(submission=SAMPLE, revision=1))
        with Core(self.path, readonly=True) as db:
            self.assertEqual(db.revision(), 1)
            self.assertEqual(
                db._p.db.execute("select count(*) from revisions").fetchone()[0], 1
            )
            self.assertEqual(db.discoveries(), [])
            self.assertEqual(db.audit(), [])

    def test_two_clients(self):
        from concurrent.futures import ThreadPoolExecutor

        clients = [self.client("--submit") for _ in range(2)]
        with ThreadPoolExecutor(2) as pool:
            result = list(
                pool.map(
                    lambda c: c.tool("research_submit", submission=SAMPLE, revision=1),
                    clients,
                )
            )
        self.assertEqual(sum(r["ok"] for r in result), 1)
        self.assertIn(
            next(r["code"] for r in result if not r["ok"]),
            ("project_locked", "stale_revision"),
        )
        self.assertEqual(len(clients[0].tool("discovery_list")["data"]["items"]), 1)

    def test_tools_and_privacy(self):
        client = self.client("--reports", "--living")
        for tool, params in [
            ("project_integrity", {}),
            ("validate_project", {"id": "@A@"}),
            ("person_relationships", {"id": "@A@", "role": "child"}),
            ("person_sources", {"id": "@A@"}),
            ("person_possible_duplicates", {"id": "@A@"}),
            ("source_search", {"query": "Book"}),
        ]:
            self.assertTrue(client.tool(tool, **params)["ok"], tool)
        page = client.tool("person_search", query="Hart", limit=1)["data"]
        self.assertEqual(page["next_offset"], 1)
        self.assertFalse(client.tool("person_search", query="Hart", limit=501)["ok"])
        self.assertFalse(client.tool("person_relationships", id="@A@", depth=4)["ok"])
        restricted = self.client()
        self.assertFalse(restricted.tool("source_get", id="@S@")["ok"])
        self.assertFalse(
            restricted.tool(
                "research_validate_submission", submission=dict(SAMPLE, target="@B@")
            )["ok"]
        )
        self.assertTrue(
            restricted.tool("research_validate_submission", submission=SAMPLE)["ok"]
        )
        self.assertFalse(restricted.tool("project_info")["data"]["writable"])
