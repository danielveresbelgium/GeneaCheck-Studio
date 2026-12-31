"""Runner differences must not affect local project identity or privacy."""
import ctypes
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, Mock

from app import archive, local_files, privacy
from app.agent import AgentService
from app.project import Project
from app.report import Publication, Options
from app.publish import generate


class Environment(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve(strict=True)
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(self.root)))

    @unittest.skipUnless(os.name == "nt", "Windows DOS aliases")
    def test_short_directory_and_project(self):
        folder = self.root / "Synthetic long directory"
        folder.mkdir()
        buf = ctypes.create_unicode_buffer(32768)

        def short(path):
            size = ctypes.windll.kernel32.GetShortPathNameW(str(path), buf, len(buf))
            self.assertTrue(0 < size < len(buf))
            return Path(buf.value)

        alias = short(folder)
        if alias == folder:
            self.skipTest("volume does not create 8.3 aliases")
        target = alias / "Synthetic project.gcs"
        project = Project.new(target, "Example")
        self.addCleanup(project.db.close)
        self.assertEqual(project.path, folder / target.name)
        note = alias / "example.txt"
        note.write_text("fiction")
        key = archive.save_document(project, "", {"title": "Synthetic"}, note, True)
        copied = project.save_as(alias / "copy.gcs")
        self.addCleanup(copied.db.close)
        self.assertEqual(archive.document_path(copied, copied.research["documents"][key]).read_text(), "fiction")
        client = AgentService(short(target))
        self.assertEqual(client.path, project.path)
        self.assertEqual(client.call("project_info", {})["revision"], project.head)
        hard = folder / "second.gcs"
        os.link(target, hard)
        with self.assertRaises(PermissionError):
            AgentService(short(target))

    def test_no_expansion_before_reparse_check(self):
        with patch.object(local_files, "_attributes", return_value=0x400), \
                patch.object(local_files, "_long_name", side_effect=AssertionError):
            with self.assertRaises(local_files.UnsafePath):
                local_files.local(self.root / "SHORT~1" / "doc.txt")

    def test_fresh_and_existing_profile(self):
        ged = self.root / "privacy.ged"
        ged.write_text("0 HEAD\n1 GEDC\n2 VERS 7.0\n0 @D@ INDI\n1 NAME Recorded /Example/\n1 DEAT Y\n"
                       "0 @A@ INDI\n1 NAME Historic /Example/\n1 BIRT\n2 DATE 1881\n"
                       "0 @Y@ INDI\n1 NAME Recent /Example/\n1 BIRT\n2 DATE 2018\n"
                       "0 @U@ INDI\n1 NAME Uncertain /Example/\n0 TRLR\n")
        project = Project(ged.with_suffix(".gcs"), ged)
        self.addCleanup(project.db.close)
        for keys, mode in [([], "historical"), (["language020"], "strict")]:
            with self.subTest(mode=mode), patch.dict(os.environ, LOCALAPPDATA=str(self.root / mode)):
                settings = Mock()
                settings.status.return_value.value = 0
                settings.allKeys.return_value = keys
                privacy.initialize(settings)
                self.assertEqual(privacy.load(), privacy.Policy(mode))
                client = AgentService(project.path)
                results = client.call("person_search", {"query": "Example"})["data"]["items"]
                self.assertEqual({r["id"] for r in results}, {"@D@", "@A@"} if not keys else {"@D@"})
                html = generate(Publication(project, Options(kind="website", living="mask")), "html")
                self.assertIn(b"Recorded Example", html)
                self.assertEqual(b"Historic Example" in html, mode == "historical")
                self.assertNotIn(b"Recent Example", html)
                self.assertNotIn(b"Uncertain Example", html)
