from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import subprocess, sys, os, unittest
from unittest.mock import patch, Mock
from app import privacy
from app.core import parse
from app.tree import Tree
from app.agent import AgentService
from app.api import Core, ALL


class Privacy(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, LOCALAPPDATA=str(self.root))
        env.start()
        self.addCleanup(env.stop)

    def test_calendar(self):
        for facts, expected in [
            ("1 DEAT", 0), ("1 DEAT Y", 0), ("1 DEAT N", 2), ("", 3),
            ("1 BIRT\n2 DATE 2020", 2), ("1 BAPM\n2 DATE 1893", 1),
            ("1 CHR\n2 DATE 23 MAR 1906", 1), ("1 BIRT\n2 DATE 24 MAR 1906", 2),
            ("1 BIRT\n2 DATE 1906", 2), ("1 BIRT\n2 DATE ABT 1904", 2),
            ("1 BIRT\n2 DATE BET 1870 AND 1890", 1),
            ("1 BIRT\n2 DATE FROM 1890 TO 1910", 2),
            ("1 BIRT\n2 DATE AFT 1850", 3), ("1 BIRT\n2 DATE 31 FEB 1890", 3),
            ("1 BIRT\n2 DATE 1850\n1 BIRT\n2 DATE 2000", 2)]:
            with self.subTest(facts=facts):
                node = Tree(SimpleNamespace(rs=parse("0 @P@ INDI\n"+facts))).roots[0]
                self.assertEqual(privacy.Policy().classify(node, date(2026,3,23)), privacy.STATES[expected])

    def test_migration_restart(self):
        settings = Mock()
        settings.status.return_value.value = 0
        settings.allKeys.return_value = ["language020"]
        privacy.initialize(settings)
        self.assertEqual(privacy.load(), privacy.Policy())
        privacy.save(privacy.Policy("historical", 135))
        privacy.initialize(settings)
        subprocess.check_call([sys.executable, "-B", "-c",
            "from app.privacy import *; assert load()==Policy('historical',135)"],
            cwd=Path(__file__).resolve().parents[1])
        privacy.location().write_text("broken")
        self.assertEqual(privacy.load(), privacy.Policy())

    def test_first_run(self):
        settings = Mock()
        settings.status.return_value.value = 0
        settings.allKeys.return_value = []
        privacy.initialize(settings)
        self.assertEqual(privacy.load(), privacy.Policy("historical"))

    def test_maria_and_family(self):
        path = self.root / "sample.gcs"
        ged = path.with_suffix(".ged")
        ged.write_text("0 HEAD\n1 GEDC\n2 VERS 7.0\n0 @TEST54@ INDI\n1 NAME Fictional Sample /Example/\n1 BIRT\n2 DATE 11 FEB 1885\n1 FAMS @F@\n1 SOUR @S@\n0 @H@ INDI\n1 NAME Hidden /Example/\n1 FAMC @F@\n0 @F@ FAM\n1 WIFE @TEST54@\n1 CHIL @H@\n0 @S@ SOUR\n1 TITL Hidden Example @H@\n0 TRLR\n")
        with Core(path, ALL, gedcom=ged):
            pass
        privacy.save(privacy.Policy("historical"))
        service = AgentService(path, reports=True)
        for mode, count in zip(privacy.MODES, (0,1,1)):
            client = AgentService(path, mode=mode)
            self.assertEqual(len(client.call("person_search",dict(query="Fictional Sample"))["data"]["items"]),count)
        for tool, identifier in (("person_relationships","@TEST54@"), ("family_get","@F@"),
                                 ("source_get","@S@"),("research_context","@TEST54@")):
            result = str(service.call(tool,dict(id=identifier)))
            self.assertNotIn("@H@", result)
            self.assertNotIn("Hidden", result)
        legacy = AgentService(path, living=True, mode="strict")
        info = legacy.call("project_info", {})["data"]
        self.assertEqual((info["privacy_mode"], info["age_threshold"]), ("unrestricted",120))
        self.assertIn("@H@",str(legacy.call("family_get",dict(id="@F@"))))
