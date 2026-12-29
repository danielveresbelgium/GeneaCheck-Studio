"""Semantic link regression tests. All projects are disposable."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.project import Project
from app.archive import update, location, save_document
from app.tree import Tree
from app.record_edit import edited

A = "2 SOUR @S1@\n3 PAGE A\n"
B = "2 SOUR @S2@\n3 PAGE B\n"
C = "2 SOUR @S1@\n3 PAGE C\n"
START = "@I1@/BIRT:1"
ADDRESS = START + "/SOUR:1"
GED = ("0 HEAD\n1 GEDC\n2 VERS 7.0\n"
       "0 @I1@ INDI\n1 NAME Synthetic /Person/\n1 BIRT\n2 DATE 1800\n"
       + A + B +
       "0 @I2@ INDI\n1 NAME Other /Person/\n1 SOUR @S1@\n"
       "0 @S1@ SOUR\n1 TITL Register A\n0 @S2@ SOUR\n1 TITL Register B\n0 TRLR\n")


class References(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        g = self.root / "audit.ged"
        g.write_bytes(GED.encode())
        self.p = Project(g.with_suffix(".gcs"), g)
        self.p._synchronous = True
        self.addCleanup(lambda: self.p.db.close())
        self.key = update(self.p, "evidence", "", {
            "target": ADDRESS, "caption": "Register A", "title": "Evidence A",
            "reason": "Page A checked", "status": 3}, "Review A")

    def evidence(self):
        return self.p.research["evidence"][self.key]

    def linked(self):
        item = self.evidence()
        node = location(Tree(self.p), item["target"])
        self.assertIsNotNone(node)
        self.assertEqual((node.value, node.val("PAGE")), ("@S1@", "A"))
        self.assertEqual(item["status"], 3)
        self.assertEqual(Tree(self.p).find("@I2@").val("SOUR"), "@S1@")

    def detached(self):
        item = self.evidence()
        self.assertFalse(item["target"])
        self.assertEqual(item["status"], 0)
        self.assertEqual(item["reason"], "Page A checked")
        self.assertEqual(item["_detached"][-1]["status"], 3)
        self.assertEqual(item["_detached"][-1]["address"], ADDRESS)
        self.assertEqual(Tree(self.p).find("@I2@").val("SOUR"), "@S1@")

    def test_editor_delete(self):
        self.linked()
        lines = list(self.p.rs[1])
        del lines[4:6]
        self.p.change("editor", edited(self.p, 1, lines, lambda _: None))
        self.detached()
        self.p.change(step=-1)
        self.linked()
        self.p.change(step=1)
        self.detached()
        self.p.save()
        self.p.db.close()
        self.p = Project(self.p.path)
        self.detached()

    def test_insert_same_source_other_page(self):
        self.p.change("add", GED.replace(A, C+A))
        self.linked()

    def test_reorder(self):
        self.p.change("order", GED.replace(A+B, B+A))
        self.linked()

    def test_edit_page(self):
        self.p.change("edit", GED.replace(A, C))
        self.detached()

    def test_duplicate(self):
        self.p.change("ambiguous", GED.replace(A, A+A))
        self.detached()

    def test_events(self):
        task = update(self.p, "tasks", "", {"target": START, "title": "Check birth"}, "task")
        f = self.root / "page.txt"
        f.write_text("Synthetic page")
        doc = save_document(self.p, "", {"title": "Page", "links": [START,"@I2@"]}, f, True)
        self.p.change("earlier event", GED.replace("1 BIRT", "1 BIRT\n2 DATE 1700\n1 BIRT"))
        expected = "@I1@/BIRT:2"
        self.assertEqual(self.p.research["tasks"][task]["target"], expected)
        self.assertEqual(self.p.research["documents"][doc]["links"], [expected, "@I2@"])
        self.assertEqual(location(Tree(self.p), expected).val("DATE"), "1800")
        self.linked()

    def test_move_to_different_event(self):
        self.p.change("move", GED.replace(A, "").replace(B, B+"1 BIRT\n2 DATE 1900\n"+A))
        self.detached()

    def test_finding(self):
        text = GED.replace("1800", "UNKNOWN")
        self.p.change("date", text)
        key = next(x[-1] for x in self.p.results if "UNKNOWN" in x[3])
        task = update(self.p, "tasks", "", {"target": "finding:"+key,"title":"Review"}, "task")
        self.p.change("shift", text.replace("0 @I1@", "0 @N1@ NOTE Text\n0 @I1@"))
        expected = next(x[-1] for x in self.p.results if "UNKNOWN" in x[3])
        self.assertNotEqual(key, expected)
        self.assertEqual(self.p.research["tasks"][task]["target"], "finding:"+expected)

    def test_discovery_fork(self):
        from app import research
        from app.api import Core
        from test_research import fixture
        row = fixture(self.p, "OCCU", "labourer") | {"status":"Pending", "target":"@I1@"}
        research.review(self.p, [row])
        with Core(self.p.path, readonly=True) as c:
            old = c.discovery_index()[0]["id"]
            self.assertEqual(c.discovery(old)["target"], "@I1@")
        self.p.change(step=-1)
        research.review(self.p, [row | {"target":"@I2@"}])
        with Core(self.p.path, readonly=True) as c:
            with self.assertRaises(KeyError):
                c.discovery(old)

    def test_resolved_notes(self):
        text = GED.replace("1800", "UNKNOWN_A").replace(A+B, A+B+"1 DEAT\n2 DATE UNKNOWN_B\n")
        self.p.change("bad dates", text)
        notes = {"note:"+x[-1]: x[3] for x in self.p.results if "UNKNOWN_" in x[3]}
        self.assertEqual(len(notes), 2)
        self.p.change("notes", marks=self.p.marks | notes)
        self.p.change("dates", text.replace("UNKNOWN_A","1800").replace("UNKNOWN_B","1850"))
        self.assertEqual({x[2] for x in self.p.marks["_resolved"].values() if x[2]}, set(notes.values()))

    def test_backup_export_and_stable_uuid(self):
        from app import backups
        from app.archive import document_path
        token = self.evidence()["_linkIds"][ADDRESS]
        task = update(self.p,"tasks","",{"target":ADDRESS, "status":3, "title":"checked"},"task")
        self.assertEqual(self.p.research["tasks"][task]["_linkIds"][ADDRESS], token)
        path = self.root / "source.txt"
        path.write_text("Test transcript")
        doc = save_document(self.p,"",{"links":[START],"title":"File"},path,True)
        changed = GED.replace(A+B,B+A)
        self.p.change("move",changed)
        self.linked()
        dest = START+"/SOUR:2"
        self.assertEqual(self.p.research["tasks"][task]["target"],dest)
        self.assertEqual(self.evidence()["_linkIds"][dest],token)
        path = self.root / "export.ged"
        self.p.export(path)
        self.assertEqual(path.read_bytes(),changed.encode())
        self.assertEqual(self.root.joinpath("audit.ged").read_bytes(),GED.encode())
        copy = backups.create(self.p.path,"manual","test")
        output = self.root / "restored.gcs"
        backups.restore(self.p.path,copy,output)
        self.p.db.close()
        self.p = Project(output)
        self.linked()
        self.assertEqual(self.evidence()["_linkIds"][dest],token)
        self.assertEqual(document_path(self.p,self.p.research["documents"][doc]).read_text(),"Test transcript")
        self.p.change(step=-1)
        self.assertEqual(self.evidence()["_linkIds"][ADDRESS],token)
        self.p.change(step=1)
        self.linked()

    def test_rollback(self):
        old = self.p.head
        with self.assertRaises(ZeroDivisionError):
            self.p.change("fault",GED.replace(A,""),verify=lambda _:1/0)
        self.p.save()
        self.assertEqual(self.p.head,old)
        self.linked()

    def test_legacy_audit(self):
        import json
        from app.identity import diagnostics
        old = self.p.marks.copy()
        old.pop("_referenceIds")
        import copy
        old = copy.deepcopy(old)
        old["_research"]["evidence"][self.key].pop("_linkIds")
        with self.p.db as db:
            db.execute("update revisions set marks=? where id=2",(json.dumps(old),))
            db.execute("insert into revisions select 3,stamp,label,?,marks,settings from revisions where id=2",
                       (GED.replace(A,""),))
            db.execute("update meta set head=3")
        self.p.load()
        before = self.p.path.read_bytes()
        from app.identity import diagnostics
        hit = next(f for f in diagnostics(self.p) if f["reason"]=="legacy_target_changed")
        self.assertEqual((hit["certainty"],hit["compare_revision"]),("suspected",2))
        self.assertEqual(self.p.path.read_bytes(),before)
        self.p.change("change owner",self.p.s.replace("1800","1801"))
        self.detached()

    def test_confirmed_mismatch_and_missing(self):
        from app.identity import diagnostics
        self.p.marks["_referenceIds"][ADDRESS]["proof"] = "stale"
        self.assertIn(("binding_mismatch","confirmed"),
                      [(x["reason"],x["certainty"]) for x in diagnostics(self.p)])
        self.p.load()
        self.p.research["tasks"]["bad"] = {"target":"@missing@"}
        self.assertIn(("missing_link","confirmed"),
                      [(x["reason"],x["certainty"]) for x in diagnostics(self.p)])

    def test_no_resurrection(self):
        self.p.change("delete", GED.replace(A,""))
        self.p.change("restore text", GED)
        self.detached()
        self.assertNotIn(ADDRESS,self.p.marks["_referenceIds"])

    def test_merge_dropped_owner(self):
        from app.merge import Plan
        plan = Plan(self.p,"@I2@","@I1@")
        plan.preview("@I2@",{k:("A","") for k in plan.fields})
        plan.commit(confirmed=True)
        self.detached()
        self.assertIsNone(Tree(self.p).find("@I1@"))
        self.p.change(step=-1)
        self.linked()

    def test_family_event(self):
        from app.record_edit import deletion
        text = GED.replace("0 TRLR","0 @F1@ FAM\n1 MARR\n2 DATE 1800\n"+A+"0 TRLR")
        self.p.change("family",text)
        addr = "@F1@/MARR:1/SOUR:1"
        key = update(self.p,"evidence","",{"title":"Marriage","target":addr, "status":3},"marriage")
        text, marks, _ = deletion(self.p,"@F1@")
        self.p.change("remove",text,marks)
        item = self.p.research["evidence"][key]
        self.assertEqual((item["target"],item["status"]),("",0))
        self.assertEqual(item["_detached"][0]["address"],addr)
        self.linked()

    def test_cli_mcp_citations(self):
        import json, os, sys, subprocess
        from test_mcp import Client
        self.p.change("reorder", GED.replace(A+B,B+A))
        cmd = [sys.executable,"-B",str(Path(__file__).resolve().parents[1]/"cli.py")]
        if os.getenv("FROZEN_CLI"):
            from test_cli import EXE
            cmd = [str(EXE)]
        raw = subprocess.check_output(cmd+["--project",str(self.p.path),"source","citations",
                                          "@S1@","--local-full","--format","json"])
        address = START+"/SOUR:2"
        self.assertIn(address,str(json.loads(raw)["data"]))
        client = Client(self.p.path,"--reports","--living")
        self.addCleanup(client.close)
        result = client.tool("person_sources",id="@I1@")
        entry = next(r for r in result["data"]["items"] if r["source"]=="@S1@")
        self.assertEqual((entry["page"],entry["address"]),("A",address))
        self.linked()

    def test_discovery_delete_and_reopen(self):
        from app import research
        from app.api import Core
        from test_research import fixture
        rows = [fixture(self.p,"OCCU","labourer") | {"status":"Pending","target":x}
                for x in ("@I1@","@I2@")]
        research.review(self.p, rows)
        with Core(self.p.path,readonly=True) as c:
            first,second = [r["id"] for r in c.discovery_index()]
        research.delete_results(self.p,{0},self.p.head)
        with Core(self.p.path,readonly=True) as c:
            self.assertEqual(c.discovery(second)["target"],"@I2@")
            with self.assertRaises(KeyError):
                c.discovery(first)
        self.linked()

    def test_shared_source_and_attributes(self):
        text = GED.replace("1 BIRT","1 OCCU Carpenter\n1 OCCU Weaver\n1 BIRT")
        self.p.change("occupations",text)
        key = update(self.p,"tasks","",{"target":"@I1@/OCCU:2","title":"Trade"},"task")
        self.p.change("move",text.replace("1 OCCU Carpenter\n",""))
        addr = self.p.research["tasks"][key]["target"]
        self.assertEqual(location(Tree(self.p),addr).value,"Weaver")
        self.linked()

    def test_indistinguishable_events(self):
        self.p.change("duplicate event", GED.replace(A, "1 BIRT\n2 DATE 1800\n"+A))
        self.detached()

    def test_unmeasurable_after_record_shift(self):
        invalid = GED.replace("2 DATE 1800", "2 DATE 1800\n1 DEAT\n2 DATE 1700")
        self.p.change("faulty chronology", invalid)
        self.assertTrue(any(x[2].startswith("Born after") for x in self.p.results))
        self.p.change("remove date and shift",invalid.replace("1700","UNKNOWN").replace(
            "0 @I1@","0 @N1@ NOTE Text\n0 @I1@"))
        self.assertFalse(any(x[1][2].startswith("Born after")
                             for x in self.p.marks.get("_resolved",{}).values()))

    def test_detached_gui_and_report(self):
        from app.library import Research
        from app.report import Options, Publication
        from PySide6.QtWidgets import QApplication, QWidget, QLabel
        app = QApplication.instance() or QApplication([])
        self.p.change("remove", GED.replace(A, ""))
        widget = QWidget()
        widget.p, widget.tree = self.p, Tree(self.p)
        dialog = Research(widget, "evidence", self.key)
        self.assertFalse(dialog.target.currentData())
        self.assertEqual(dialog.status.currentIndex(),0)
        self.assertTrue(any(ADDRESS in label.text() for label in dialog.findChildren(QLabel)))
        dialog.reject()
        widget.close()
        app.processEvents()
        for lang in ("nl","en"):
            report = Publication(self.p,Options(notes=True,private=True,contacts=True,
                                                 years=False,living="include",nl=lang))
            self.assertTrue(report.notes)
            self.assertNotIn("Register A",str(report.notes))

    def test_media_and_note_identity(self):
        extra = "1 NOTE @N1@\n1 OBJE @M1@\n"
        text = GED.replace("0 @I2@",extra+"0 @I2@").replace(
            "0 TRLR","0 @N1@ NOTE Text\n0 @M1@ OBJE\n1 FILE sample.jpg\n0 TRLR")
        self.p.change("media",text)
        self.p.change("sort",text.replace(A+B,B+A))
        self.linked()
        root = Tree(self.p).find("@I1@")
        self.assertEqual((root.val("NOTE"),root.val("OBJE")),("@N1@","@M1@"))
        from app.identity import diagnostics
        self.assertFalse(list(diagnostics(self.p)))
        # Import damaged data as a legacy fixture. The write guard now
        # rejects removal of a referenced NOTE in an existing project.
        broken = self.root / "legacy.ged"
        broken.write_bytes(self.p.s.replace("0 @N1@ NOTE Text\n","").encode())
        legacy = Project(broken.with_suffix(".gcs"),broken)
        try:
            self.assertTrue(any(f["reason"]=="invalid_pointer" and f["certainty"]=="confirmed"
                                for f in diagnostics(legacy)))
        finally:
            legacy.db.close()
        self.p.change(step=-1)
        self.assertFalse(list(diagnostics(self.p)))

    def test_resolved_reopen_undo_redo(self):
        self.test_resolved_notes()
        self.p.change(step=-1)
        self.assertEqual(len([r for r in self.p.results if "UNKNOWN_" in r[3]]),2)
        self.p.change(step=1)
        self.p.db.close()
        self.p = Project(self.p.path)
        self.assertEqual({r[2] for r in self.p.marks["_resolved"].values() if r[2]},
                         {"2 DATE UNKNOWN_A","2 DATE UNKNOWN_B"})

    def test_removing_referenced_records_aborts(self):
        for tag, pointer in (("NOTE","@N1@"), ("OBJE","@M1@")):
            with self.subTest(tag=tag):
                extra = f"1 {tag} {pointer}\n"
                line = f"0 {pointer} {tag}\n"
                text = self.p.s.replace("0 @I2@",extra+"0 @I2@").replace("0 TRLR",line+"0 TRLR")
                self.p.change("add pointer",text)
                revision = self.p.head
                with self.assertRaises(ValueError):
                    self.p.change("remove while linked",text.replace(line,""))
                self.assertEqual(self.p.head,revision)
                self.p.save()
                self.linked()
