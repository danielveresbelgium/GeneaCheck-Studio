import json
import os
from pathlib import Path
import tempfile
import tomllib
import unittest
from app.agent import AgentService
from app.project import Project
from app.mcp_setup import snippet
from app.submission import safe_url


class Candidate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "Zoë sample.gcs"
        ged = self.path.with_suffix(".ged")
        data = (Path(__file__).parents[1]/"docs/cli/examples/family.ged").read_text("utf8")
        ged.write_text(data.replace("1 FAMC", "1 SOUR @S@\n1 FAMC"), "utf8")
        Project(self.path, ged).db.close()

    def test_hidden_source(self):
        service = AgentService(self.path, reports=True)
        self.assertEqual(service.call("source_search", {})["data"]["items"], [])
        for name in ("source_get", "source_citations"):
            with self.assertRaises(KeyError):
                service.call(name, {"id":"@S@"})
        full = AgentService(self.path, reports=True, living=True)
        self.assertEqual(full.call("source_get", {"id":"@S@"})["data"]["title"],"Synthetic Book")

    def test_sidecar(self):
        service = AgentService(self.path)
        other = self.root / "other"
        other.write_bytes(b"untouched")
        os.link(other, str(self.path)+"-journal")
        with self.assertRaises(PermissionError):
            service.call("project_info", {})
        self.assertEqual(other.read_bytes(),b"untouched")

    def test_host_files(self):
        exe = self.root / "server.exe"
        for claude in (True,False):
            raw = snippet(exe,self.path,claude)
            config = (json.loads(raw)["mcpServers"] if claude else tomllib.loads(raw)["mcp_servers"])["geneacheck"]
            self.assertEqual(config["args"],["--project",self.path.as_posix()])
            self.assertEqual(config["command"],exe.as_posix())

    def test_links(self):
        for url in ["file:///C:/test.exe", "shell:apps", "javascript:void(0)", "https://a@b", "https://x/?key=1"]:
            self.assertFalse(safe_url(url))

    def test_cli_core_permissions(self):
        from app.api import Core, ALL
        with self.assertRaises(PermissionError):
            Core(self.path, ALL, "CLI")
