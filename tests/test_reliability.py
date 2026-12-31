"""Issue #14. Synthetic projects and on-disk exports only."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PySide6.QtGui import QTextDocument, QTextTable
from PySide6.QtWidgets import QApplication

from app import privacy
from app.identity import reserved
from app.project import Project
from app.publish import generate
from app.redaction import Redactor, without_contacts
from app.report import Options, Publication
from test_mcp import Client, ROOT


BASE = """0 HEAD
1 GEDC
2 VERS 7.0
0 @A@ INDI
1 NAME Anna /Jansen/
1 BIRT
2 DATE 1850
2 PLAC Hannover
2 SOUR @S@
1 BIRT
2 DATE 1900
1 DEAT Y
0 @S@ SOUR
1 TITL Hannover 1850-1910 en 1850-03-12 tel +32 123 456 789
"""


class Reliability(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        env = patch.dict(os.environ, LOCALAPPDATA=str(self.root))
        env.start()
        self.addCleanup(env.stop)
        privacy.save(privacy.Policy())

    def project(self, extra="", key="tree"):
        ged = self.root / (str(key) + ".ged")
        ged.write_text(BASE + extra + "0 TRLR\n", encoding="utf8")
        p = Project(ged.with_suffix(".gcs"), ged)
        self.addCleanup(p.db.close)
        return p

    def table(self, data, width):
        app = QApplication.instance() or QApplication([])
        doc = QTextDocument()
        doc.setMarkdown(data.decode(), QTextDocument.MarkdownFeature.MarkdownDialectGitHub)
        tables = [t for t in doc.rootFrame().childFrames() if isinstance(t, QTextTable)]
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0].columns(), width)
        rows = data.decode().splitlines()[2:]
        self.assertEqual(tables[0].rows(), len(rows) - 1)
        self.assertGreater(len(rows), 2)
        self.assertEqual(rows[1], "| " + " | ".join(["---"] * width) + " |")
        for row in rows:
            self.assertTrue(row.startswith("| ") and row.endswith(" |"), row)
            self.assertEqual(row.count("|"), width + 1)
            self.assertNotIn("project._alt", row)
        return rows

    def test_report_markdown(self):
        p = self.project()
        for kind, width in (("duplicates", 5), ("validation", 6), ("workbook", 4)):
            pub = Publication(p, Options(kind=kind))
            if kind == "duplicates":
                pub.dupes.append(["Anna", "Anne", "97", "A|B\r\nÉ", ""])
            rows = self.table(generate(pub, "md"), width)
            if kind == "duplicates":
                self.assertEqual(rows[-1], "| Anna | Anne | 97 | A&#124;B<br>É |  |")

    def test_project_markdown(self):
        p = self.project()
        self.assertTrue(p.results)
        p.marks["note:" + p.results[0][-1]] = "A|B\nZoë"
        for lang in (0, 1):
            path = self.root / f"{lang}.md"
            p.export(path, lang)
            rows = self.table(path.read_bytes(), 7)
            self.assertIn("A&#124;B<br>Zoë", rows[2])

    def test_literal_markdown(self):
        from app.tables import markdown
        app = QApplication.instance() or QApplication([])
        text = "![scan](https://example.invalid/a.png)"
        doc = QTextDocument()
        doc.setMarkdown(markdown(text, ["Title"], [[text]]).decode(),
                        QTextDocument.MarkdownFeature.MarkdownDialectGitHub)
        self.assertNotIn("<img ", doc.toHtml())
        self.assertEqual(doc.toPlainText().count(text), 2)

    def test_dates_and_contacts(self):
        pub = Publication(self.project(), Options())
        self.assertEqual(pub.cites[0][2], "Hannover 1850-1910 en 1850-03-12 tel […]")
        self.assertEqual(without_contacts("1850 - 1910"), "1850 - 1910")
        self.assertEqual(without_contacts("tel: 1850-1910"), "tel: […]")
        self.assertEqual(without_contacts("1850-1910 1850-03-12"), "1850-1910 1850-03-12")
        for text in ("12.03.1850 12.03.1910", "12/03/1850 12/03/1910",
                     "12.03.1850-12.03.1910", "1850-03-12 (1850-1910)", "1850-1910 - 1850-03-12"):
            self.assertEqual(without_contacts(text), text)
        for value in ("0491/12.34.56", "+32 456.12.34.56", "+32 (0) 123 456 789", "0032-1850-1910", "0123-1234", "0491.12.34.56", "1850-02-31",
                      "a@example.org", "https://example.org/1850-1910", "+1850-1910"):
            self.assertEqual(without_contacts(value), "[…]", value)

    def test_privacy(self):
        p = self.project("0 @N@ INDI\n1 NAME NN //\n0 @L@ INDI\n1 NAME Ann /Test/\n")
        c = Client(p.path, "--privacy", "strict")
        self.addCleanup(c.close)
        visible = c.tool("person_get", id="@A@")["data"]
        self.assertEqual(visible["name"], "Anna /Jansen/")
        self.assertEqual(visible["events"][0]["place"], "Hannover")
        self.assertEqual(c.tool("person_get", id="@L@")["code"], "not_found_or_private")
        raw = subprocess.check_output([sys.executable, ROOT / "cli.py", "--project",
                                       p.path, "person", "show", "@A@", "--format", "json"])
        self.assertEqual(json.loads(raw)["data"]["children"][0]["value"], "Anna /Jansen/")
        pub = Publication(p, Options())
        self.assertEqual(pub.safe("Anna, Hannover"), "Anna, Hannover")
        self.assertNotIn("Ann", pub.safe("Ann Test en Ann /Test/"))
        self.assertNotIn("@L@", pub.safe("Fiche @L@"))
        self.assertNotIn("Ann", pub.safe("Ann/Test/"))
        names = Redactor(["Anna /Jansen/", "Jansen /de Wit/"])
        self.assertEqual(names.sub("*", "Anna Jansen de Wit, Hannover"), "*, Hannover")
        mask = Redactor(["Li //", "Éva /D'Arc-Smit/"], ["@N@"])
        self.assertEqual(Redactor(["NN //"]).sub("*", "@NN@ Anna NN"), "@NN@ Anna *")
        self.assertEqual(mask.sub("*", "Lisa Li ÉVA D'Arc-Smit @N@ @NN@"), "Lisa * * * @NN@")

    def test_large_tree(self):
        for size in (1499, 1500, 1501):
            with self.subTest(size=size):
                p = self.project("".join(f"0 @I{i}@ INDI\n1 NAME Fictief{i} /Test/\n"
                                         for i in range(size)), size)
                pub = Publication(p, Options(title="Fictief0 Test"))
                self.assertEqual(pub.eventrows[0][3], "Hannover")
                self.assertTrue(pub.cites[0][2].startswith("Hannover 1850-1910"))
                self.assertNotIn("Fictief", pub.title)
                self.assertEqual(len(pub.people), size + 1)
                self.assertEqual(len(pub.sources), 1)
                self.assertEqual(len(pub.cites), 1)
                report = Publication(p, Options(kind="workbook"))
                output = generate(report, "md").decode()
                self.assertIn("Hannover 1850-1910", output)
                self.assertNotIn("Fictief", output)
                self.assertNotIn("Fictief", pub.safe(f"Fictief{size-1} Test"))

    def test_history(self):
        p = self.project()
        queries = []
        p.db.set_trace_callback(queries.append)
        for i in range(12):
            p.change("revision", p.s.replace("Anna", "Anne") if i % 2 == 0
                     else p.s.replace("Anne", "Anna"))
        self.assertEqual(queries.count("select id,content,marks from revisions"), 1)
        self.assertIn("@A@", reserved(p))
        other = sqlite3.connect(p.path)
        self.addCleanup(other.close)
        with other:
            other.execute("update revisions set marks=? where id=1",
                          (json.dumps({"_retiredIds": ["@OLD@"]}),))
        self.assertIn("@OLD@", reserved(p))
        p.db.execute("update revisions set marks=? where id=2",
                     (json.dumps({"_discoveries": [{"source": "@SRC@"}]}),))
        self.assertIn("@SRC@", reserved(p))
        p.db.rollback()
        self.assertNotIn("@SRC@", reserved(p))

    def test_ci(self):
        workflow = (ROOT / ".github/workflows/regression.yml").read_text("utf8")
        for item in ("pull_request:", "windows-latest", "contents: read",
                     "python -B -m unittest discover -s tests -v"):
            self.assertIn(item, workflow)
        # A plain YAML scalar containing ": " breaks workflow parsing.
        self.assertIn('run: "python -m pip install --only-binary=:all: -r requirements-lock.txt"', workflow)
        self.assertNotIn("continue-on-error", workflow)
