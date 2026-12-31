"""Issue #3: disposable Studio window and real child stdio transports."""
import os
import json
import shlex
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from app import backups, mcp_access, mcp_branch, privacy
from app.agent import AgentService
from app.branch_ui import BranchDialog
from app.mcp_setup import Setup, snippet
from app.project import Project
from app.ui import Window
from test_branch import GED
from test_mcp import Client

app = QApplication.instance() or QApplication([])


class Access(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        env = patch.dict(os.environ, LOCALAPPDATA=str(root))
        env.start()
        self.addCleanup(env.stop)
        privacy.save(privacy.Policy())
        ged = root / "synthetic.ged"
        ged.write_text(GED.replace(" INDI\n", " INDI\n1 DEAT Y\n"), newline="")
        self.path = ged.with_suffix(".gcs")
        self.p = Project(self.path, ged)
        self.addCleanup(self.p.db.close)
        self.before = self.p.s

    def client(self, *args):
        c = Client(self.path, *args)
        self.addCleanup(c.close)
        return c

    def studio(self):
        scheduled = patch("app.management.scheduled")
        scheduled.start()
        self.addCleanup(scheduled.stop)
        cfg = QSettings(str(self.path.with_suffix(".ini")), QSettings.IniFormat)
        with patch("app.ui.QSettings", return_value=cfg):
            self.w = Window()
        self.addCleanup(self.w.close)
        self.w.select(self.p)
        setup = Setup(self.w)
        self.assertEqual(setup.access.currentIndex(), 0)
        for index, mode in enumerate(mcp_access.MODES):
            setup.access.setCurrentIndex(index)
            setup.save_access.click()
            self.assertEqual(mcp_access.load(self.path).mode, mode)
        setup.close()
        self.assertTrue(self.w.branch_server.isListening())
        self.addCleanup(self.w.branch_server.close)
        self.w.show()
        app.processEvents()

    def execute(self, c, data, approve, before_click=None):
        seen = []
        def answer():
            prompt = app.activeModalWidget()
            if isinstance(prompt, QMessageBox):
                seen.append(prompt.defaultButton().text())
                if before_click:
                    before_click()
                if approve:
                    next(b for b in prompt.buttons()
                         if prompt.buttonRole(b) == QMessageBox.DestructiveRole).click()
                else:
                    prompt.reject()

        def respond():
            dialog = app.activeModalWidget()
            if isinstance(dialog, BranchDialog):
                if not seen:
                    seen.append((dialog.root, dialog.partners.isChecked(),
                                 dialog.partners.isEnabled(), dialog.include_root.isEnabled()))
                    QTimer.singleShot(0, answer)
                    dialog.review.click()
                if dialog.isVisible():
                    dialog.reject()

        timer = QTimer()
        timer.timeout.connect(respond)
        timer.start(25)
        end = time.monotonic() + 10
        with ThreadPoolExecutor(1) as pool:
            future = pool.submit(c.tool, "branch_execute", **data)
            while not future.done() and time.monotonic() < end:
                app.processEvents()
                time.sleep(.005)
            timer.stop()
            if not future.done():
                c.p.kill()
                self.fail("Studio response timed out")
            result = future.result()
        self.assertTrue(seen, result)
        self.assertEqual(seen[0], ("@R@", True, False, False))
        return result

    def test_revocation_during_final_binding(self):
        self.studio()
        c = self.client("--edit")
        v = c.tool("branch_preview", id="@R@", include_partners=True)
        args = dict(preview_id=v["data"]["preview_id"], revision=v["revision"])
        original = mcp_branch.binding
        changed = []

        def revoke(project, plan, remote):
            result = original(project, plan, remote)
            if project.db.in_transaction:
                changed.append(True)
                mcp_access.save(self.path, "read_only")
            return result

        with patch("app.mcp_branch.binding", side_effect=revoke):
            result = self.execute(c, args, True)
        self.assertEqual(changed, [True])
        self.assertEqual((self.p.head, self.p.s), (1, self.before))
        self.assertEqual(len(self.p.history()), 1)
        self.assertEqual(result["code"], "denied")
        self.assertEqual(c.tool("branch_execute", **args)["code"], "denied")

    def test_disconnect_during_review(self):
        self.studio()
        c = Client(self.path, "--edit")
        self.addCleanup(c.p.stderr.close)
        self.addCleanup(c.p.stdout.close)
        self.addCleanup(c.p.wait, 10)
        self.addCleanup(c.p.kill)
        self.addCleanup(c.p.stdin.close)
        v = c.tool("branch_preview", id="@R@", include_partners=True)
        args = dict(preview_id=v["data"]["preview_id"], revision=v["revision"])
        c.send(dict(id=100, method="tools/call",
                    params=dict(name="branch_execute", arguments=args)))
        seen = []
        end = time.monotonic() + 8

        def disconnect():
            w = app.activeModalWidget()
            if isinstance(w, BranchDialog):
                if not seen:
                    seen.append(True)
                    c.p.stdin.close()
                if time.monotonic() > end:
                    seen.append(False)
                    w.reject()

        timer = QTimer()
        timer.timeout.connect(disconnect)
        timer.start(20)
        while time.monotonic() < end and not seen:
            app.processEvents()
            time.sleep(.005)
        timer.stop()
        self.assertEqual(seen, [True])
        self.assertIsNone(app.activeModalWidget())
        self.assertEqual((self.p.head, self.p.s), (1, self.before))
        self.assertFalse(backups.folder(self.path).exists())

    def test_client_cancellation(self):
        from app.branch import verified_backup
        self.studio()
        c = self.client("--edit")
        for stage in ("review", "confirm", "backup", "commit"):
            with self.subTest(stage=stage):
                v = c.tool("branch_preview", id="@R@", include_partners=True)
                args = dict(preview_id=v["data"]["preview_id"], revision=v["revision"])
                c.seq += 1
                request = c.seq
                c.send(dict(id=request, method="tools/call",
                            params=dict(name="branch_execute", arguments=args)))
                sent = []
                errors = []

                def cancel():
                    sent.append(stage)
                    c.send(dict(method="notifications/cancelled",
                                params=dict(requestId=request, reason="withdrawn")))
                    c.send(dict(id=900, method="ping", params={}))

                original_binding = mcp_branch.binding

                def binding(project, plan, remote):
                    result = original_binding(project, plan, remote)
                    if stage == "commit" and project.db.in_transaction:
                        withdraw()
                    return result

                def backup(project):
                    verified_backup(project)
                    if stage == "backup":
                        withdraw()

                def withdraw():
                    cancel()
                    # Hold the GUI thread until the server has processed cancellation.
                    try:
                        replies.result(5)
                    except Exception as exc:
                        errors.append(exc)

                def respond():
                    w = app.activeModalWidget()
                    if time.monotonic() > end and w:
                        errors.append("Modal dialog did not close")
                        w.reject()
                        return
                    if isinstance(w, BranchDialog):
                        if sent:
                            return
                        if stage == "review":
                            cancel()
                        else:
                            QTimer.singleShot(0, w.review.click)
                    elif isinstance(w, QMessageBox) and not sent:
                        if stage == "confirm":
                            cancel()
                        else:
                            next(b for b in w.buttons()
                                 if w.buttonRole(b) == QMessageBox.DestructiveRole).click()

                timer = QTimer()
                timer.timeout.connect(respond)
                timer.start(20)
                with (ThreadPoolExecutor(1) as pool,
                      patch("app.branch.verified_backup", side_effect=backup),
                      patch("app.mcp_branch.binding", side_effect=binding)):
                    replies = pool.submit(lambda: [json.loads(c.p.stdout.readline()) for _ in range(2)])
                    end = time.monotonic() + 8
                    while time.monotonic() < end:
                        app.processEvents()
                        if replies.done() and not app.activeModalWidget():
                            break
                        time.sleep(.005)
                    timer.stop()
                    if not replies.done():
                        c.p.kill()
                        self.fail("Cancellation timed out")
                    received = {item["id"]: item for item in replies.result()}
                self.assertEqual(errors, [])
                self.assertEqual(sent, [stage])
                self.assertIn("error", received[request])
                self.assertIn("result", received[900])
                self.assertIsNone(app.activeModalWidget())
                self.assertEqual((self.p.head, self.p.s), (1, self.before))
                self.assertEqual(len(self.p.history()), 1)
                reopened = Project(self.path, readonly=True)
                try:
                    self.assertEqual((reopened.head, reopened.s), (1, self.before))
                finally:
                    reopened.db.close()
                if stage in ("review", "confirm"):
                    self.assertFalse(backups.folder(self.path).exists())
                self.assertEqual(c.tool("branch_execute", **args)["code"], "denied")

    def test_stdio(self):
        self.studio()
        c = self.client("--edit")
        tools = {item["name"]: item for item in c.rpc("tools/list", {})["tools"]}
        self.assertTrue(tools["branch_execute"]["annotations"]["destructiveHint"])
        self.assertEqual(c.tool("project_info")["data"]["access_mode"], "edit")
        self.assertTrue(c.tool("branch_analyze", id="@R@")["ok"])
        self.assertEqual(c.tool("branch_preview", id="@R@", confirmed=True)["code"], "arguments")
        for approve in (False, True):
            preview = c.tool("branch_preview", id="@R@", include_partners=True)
            self.assertTrue(preview["ok"], preview)
            data = dict(preview_id=preview["data"]["preview_id"], revision=preview["revision"])
            self.assertEqual(c.tool("branch_execute", **data, include_root=True)["code"], "arguments")
            def unrelated():
                c.send(dict(method="notifications/cancelled", params=dict(requestId=99999)))
                time.sleep(.05)
            result = self.execute(c, data, approve, unrelated if approve else None)
            self.assertEqual(c.tool("branch_execute", **data)["code"], "denied")
            if not approve:
                self.assertEqual(result["code"], "cancelled")
                self.assertEqual(self.p.s, self.before)
                self.assertFalse(backups.folder(self.path).exists())
        self.assertTrue(result["ok"], result)
        self.assertNotIn("@P@", self.p.s)
        self.assertEqual(len(list(backups.entries(self.path))), 1)
        self.w.step(-1)
        self.assertEqual(self.before, self.p.s)
        self.w.step(1)
        self.assertNotIn("@P@", self.p.s)

    def service(self, **kwargs):
        server = AgentService(self.path, **kwargs)
        self.addCleanup(server.branches.clear)
        return server

    def ticket(self, service):
        result = service.call("branch_preview", {"id": "@R@"})
        return dict(preview_id=result["data"]["preview_id"], revision=result["revision"])

    def test_levels_and_legacy(self):
        self.assertFalse(self.service().submit)
        legacy = self.service(submit=True)
        self.assertTrue(legacy.submit)
        self.assertFalse(self.service(edit=True).edit)
        mcp_access.save(self.path, "read_only")
        self.assertFalse(legacy.submit)
        denied = self.service(submit=True, edit=True)
        self.assertFalse(denied.submit)
        with self.assertRaises(PermissionError):
            denied.call("branch_execute", {"confirmed": True})
        mcp_access.save(self.path, "research")
        research = self.service(submit=True, edit=True)
        self.assertTrue(research.submit)
        self.assertFalse(research.edit)
        info = research.call("project_info", {})["data"]
        self.assertEqual(info["access_mode"], "research")
        self.assertTrue(info["writable"] and info["submit_enabled"])
        for action in ("branch_preview", "branch_execute"):
            with self.assertRaises(PermissionError):
                research.call(action, {"id": "@R@"})
        mcp_access.save(self.path, "edit")
        self.assertFalse(research.edit)
        self.assertFalse(self.service(submit=True).edit)
        editor = self.service(edit=True)
        self.assertTrue(editor.edit)
        mcp_access.location(self.path).write_text("broken")
        self.assertFalse(editor.edit)
        self.assertFalse(self.service(submit=True, edit=True).submit)

    def test_transport_no_escalation(self):
        mcp_access.save(self.path, "read_only")
        client = self.client("--submit", "--edit")
        names = {item["name"] for item in client.rpc("tools/list", {})["tools"]}
        self.assertIn("branch_analyze", names)
        for name in ("research_submit", "branch_preview", "branch_execute", "set_access"):
            self.assertNotIn(name, names)
            self.assertEqual(client.tool(name, access="edit")["code"], "denied")
        self.assertEqual(client.tool("branch_analyze", id="@R@", edit=True)["code"], "arguments")
        self.assertEqual(client.tool("project_info")["data"]["access_mode"], "read_only")

    def test_catalog_and_settings(self):
        mcp_access.save(self.path, "edit")
        client = self.client("--edit", "--reports")
        catalog = Path(__file__).resolve().parents[1] / "docs/mcp/tools.json"
        self.assertEqual(client.rpc("tools/list", {})["tools"], json.loads(catalog.read_text("utf8")))
        for submit, edit, flags in ((False, False, []), (True, False, ["--submit"]),
                                    (False, True, ["--edit"])):
            text = snippet(Path("server.exe"), self.path, True, submit=submit, edit=edit)
            self.assertEqual(json.loads(text)["mcpServers"]["geneacheck"]["args"][2:], flags)
            exe = Path("Program Files/GeneaCheck/geneacheck-mcp.exe")
            project = Path("Fictional tree/example.gcs")
            command = snippet(exe, project, False, submit=submit, edit=edit, unsloth=True)
            self.assertEqual(shlex.split(command), [exe.as_posix(), "--project", project.as_posix(), *flags])

    def test_expired_replaced_and_session(self):
        mcp_access.save(self.path, "edit")
        a = self.service(edit=True)
        b = self.service(edit=True)
        ticket = self.ticket(a)
        with self.assertRaises(PermissionError):
            b.call("branch_execute", ticket)
        with patch.object(mcp_branch, "TTL", -1):
            expired = self.ticket(a)
        with self.assertRaisesRegex(ValueError, "expired"):
            a.call("branch_execute", expired)
        with self.assertRaises(PermissionError):
            a.call("branch_execute", expired)
        old = self.ticket(a)
        self.ticket(a)
        with self.assertRaises(PermissionError):
            a.call("branch_execute", old)
        self.assertEqual(self.p.head, 1)

    def test_modified_and_revoked(self):
        mcp_access.save(self.path, "edit")
        service = self.service(edit=True)
        for extra in ({"revision": 2}, {"include_partners": True}, {"session": "claimed"},
                      {"approved": True}, {"preview_id": "0"*64}):
            ticket = self.ticket(service)
            with self.assertRaises(PermissionError):
                service.call("branch_execute", ticket | extra)
            with self.assertRaises(PermissionError):
                service.call("branch_execute", ticket)
        ticket = self.ticket(service)
        service.branches.pending.data["plan"] = "0"*64
        with self.assertRaisesRegex(ValueError, "stale_revision"):
            service.call("branch_execute", ticket)
        ticket = self.ticket(service)
        mcp_access.save(self.path, "research")
        with self.assertRaises(PermissionError):
            service.call("branch_execute", ticket)
        self.assertEqual(self.p.s, self.before)

    def test_undo_invalidates_preview(self):
        mcp_access.save(self.path, "edit")
        service = self.service(edit=True)
        ticket = self.ticket(service)
        self.p.change("revision", marks={"x": 1})
        self.p.change(step=-1)
        with self.assertRaisesRegex(ValueError, "stale_revision"):
            service.call("branch_execute", ticket)

    def test_private_descendant(self):
        self.p.change("private", self.before.replace("@C@ INDI\n1 DEAT Y", "@C@ INDI\n1 DEAT N"))
        mcp_access.save(self.path, "edit")
        client = self.client("--edit", "--living")
        for name in ("branch_analyze", "branch_preview"):
            result = client.tool(name, id="@R@")
            self.assertEqual(result["code"], "not_found_or_private")
            self.assertNotIn("@C@", str(result))

    def test_project_identity(self):
        mcp_access.save(self.path, "edit")
        server = self.service(edit=True)
        ticket = self.ticket(server)
        self.p.db.close()
        other = self.path.with_suffix(".old")
        # Windows holds the identity stable while the preview watcher is open.
        with self.assertRaises(PermissionError):
            self.path.rename(other)
        server.branches.expire()
        self.path.rename(other)
        self.path.write_bytes(other.read_bytes())
        self.assertFalse(self.service(edit=True).edit)
        with self.assertRaises(PermissionError):
            server.call("branch_execute", ticket)

    def test_no_studio(self):
        mcp_access.save(self.path, "edit")
        server = self.service(edit=True)
        ticket = self.ticket(server)
        with self.assertRaisesRegex(ValueError, "studio_unavailable"):
            server.call("branch_execute", ticket)
        with self.assertRaises(PermissionError):
            server.call("branch_execute", ticket)
        self.assertEqual(self.p.s, self.before)

    def test_local_expiry_revocation_and_rollback(self):
        self.studio()
        c = self.client("--edit")

        def request(before=None):
            preview = c.tool("branch_preview", id="@R@", include_partners=True)
            data = dict(preview_id=preview["data"]["preview_id"], revision=preview["revision"])
            result = self.execute(c, data, True, before)
            self.assertEqual((self.p.head, self.p.s), (1, self.before))
            self.p.save()
            return result["code"]

        with patch("app.mcp_review.time") as clock:
            clock.monotonic.side_effect = time.monotonic
            def expire():
                clock.monotonic.side_effect = lambda: time.monotonic() + 120
            self.assertEqual(request(expire), "expired")
        self.assertFalse(backups.folder(self.path).exists())
        with patch("app.branch.verified_backup", side_effect=OSError("test")):
            self.assertEqual(request(), "failed")
        from app.branch import verified_backup
        with patch("app.mcp_review.time") as clock:
            clock.monotonic.side_effect = time.monotonic
            def slow_backup(project):
                verified_backup(project)
                clock.monotonic.side_effect = lambda: time.monotonic() + 120
            with patch("app.branch.verified_backup", side_effect=slow_backup):
                self.assertEqual(request(), "expired")
            self.assertEqual(len(self.p.history()), 1)
        self.p.db.execute("create temp trigger reject_change before update on meta "
                          "begin select raise(abort,'test'); end")
        self.assertEqual(request(), "failed")
        self.assertEqual(len(self.p.history()), 1)
        self.p.db.execute("drop trigger reject_change")
        self.assertEqual(request(lambda: mcp_access.save(self.path, "read_only")), "denied")
        self.assertEqual(c.tool("project_info")["data"]["access_mode"], "read_only")

    def test_cross_process_ticket(self):
        mcp_access.save(self.path, "edit")
        first = self.client("--edit")
        second = self.client("--edit")
        data = first.tool("branch_preview", id="@R@")["data"]
        second.tool("branch_preview", id="@R@")
        result = second.tool("branch_execute", preview_id=data["preview_id"], revision=1)
        self.assertEqual(result["code"], "denied")
