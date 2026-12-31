"""Studio owns the only destructive operation. The pipe accepts no project path."""
import hmac
import json
import secrets
import time

from PySide6.QtCore import QTimer, Qt
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMessageBox

from . import mcp_access, mcp_branch, privacy
from .branch_ui import BranchDialog
from .widgets import t


def start(window):
    old = getattr(window, "branch_server", None)
    if old:
        old.close()
        old.deleteLater()
        window.branch_server = None
    if not window.p or mcp_access.load(window.p.path).mode != "edit":
        return
    server = QLocalServer(window)
    server.setSocketOptions(QLocalServer.UserAccessOption)
    server.newConnection.connect(lambda: connect(window, server))
    if not server.listen(mcp_branch.pipe_name(window.p.path)):
        server.deleteLater()
        window.statusBar().showMessage(t("access.unavailable"))
        return
    window.branch_server = server


def connect(window, server):
    socket = server.nextPendingConnection()
    if not socket:
        return
    project = window.p
    policy = mcp_access.load(project.path)
    if policy.mode != "edit":
        socket.abort()
        socket.deleteLater()
        return
    challenge = secrets.token_hex(32)
    socket.setReadBufferSize(8192)
    socket.disconnected.connect(socket.deleteLater)
    timer = QTimer(socket)
    timer.setSingleShot(True)
    timer.timeout.connect(socket.abort)
    timer.start(5000)

    def receive():
        if not socket.canReadLine():
            return
        timer.stop()
        socket.readyRead.disconnect(receive)
        socket.disconnected.disconnect(socket.deleteLater)
        try:
            data, mac = json.loads(bytes(socket.readLine()))
            if (not policy.generation or policy.mode != "edit" or
                    not hmac.compare_digest(mac, mcp_branch.signature(policy, challenge, data))):
                raise PermissionError()
            status = review(window, project, policy, socket, data)
        except Exception:
            status = "denied"
        socket.disconnected.connect(socket.deleteLater)
        if socket.isValid() and policy.generation:
            reply = [status, mcp_branch.signature(policy, challenge, status)]
            socket.write(json.dumps(reply).encode())
            socket.disconnectFromServer()
        else:
            socket.abort()
            socket.deleteLater()

    socket.readyRead.connect(receive)
    socket.write((challenge + mcp_branch.signature(policy, challenge, "studio")).encode("ascii"))


def review(window, project, policy, socket, data):
    if (not window.isVisible() or QApplication.activeModalWidget() or window.p is not project
            or data["action"] != mcp_branch.ACTION or not data["session"]
            or data["project"] != mcp_access.identity(project.path)
            or policy != mcp_access.load(project.path)):
        return "denied"
    remaining = data["expires"] - time.monotonic()
    if not 0 < remaining <= mcp_branch.TTL:
        return "expired"
    if project.head != data["revision"]:
        return "stale_revision"
    options = data["options"]
    remote = privacy.Policy(**data["policy"])
    local = privacy.load()
    dialog = BranchDialog(window, options["root"])
    dialog.setWindowTitle(t("access.request") + " · " + project.path.name)
    dialog.include_root.setChecked(options["include_root"])
    dialog.partners.setChecked(options["include_partners"])
    dialog.include_root.setEnabled(False)
    dialog.partners.setEnabled(False)
    verdict = "cancelled"

    revoked = False

    def check(plan):
        nonlocal verdict
        verdict = "denied"
        if time.monotonic() >= data["expires"]:
            verdict = "expired"
            raise ValueError("access.expired")
        if (window.p is not project or policy != mcp_access.load(project.path)
                or socket.state() != QLocalSocket.ConnectedState
                or mcp_access.identity(project.path) != data["project"]):
            raise PermissionError("access.denied")
        if not plan or mcp_branch.binding(project, plan, remote)[1] != data["plan"]:
            verdict = "stale_revision"
            raise ValueError("project.reopen_project")
        # Re-read mutable permissions after the potentially expensive binding.
        # Revocation during validation must still roll back the staged revision.
        if (window.p is not project or privacy.load() != local
                or mcp_access.load(project.path) != policy):
            raise PermissionError("access.denied")
        # Qt cannot dispatch disconnected while validating a staged revision.
        # Probe the actual Windows handle last, inside the rollback boundary.
        import _winapi
        if revoked or time.monotonic() >= data["expires"]:
            verdict = "expired" if not revoked else "cancelled"
            raise PermissionError("access.denied")
        try:
            _winapi.PeekNamedPipe(socket.socketDescriptor(), 0)
        except OSError as error:
            verdict = "cancelled"
            raise PermissionError("access.denied") from error
        verdict = "failed"

    def expire():
        nonlocal revoked
        revoked = True
        for prompt in dialog.findChildren(QMessageBox):
            prompt.reject()
        dialog.reject()

    try:
        check(dialog.plan)
        verdict = "cancelled"
        dialog.authorization = check
        dialog.summary.setText(t("access.request") + " · " + dialog.summary.text())
        timer = QTimer(dialog)
        timer.setTimerType(Qt.PreciseTimer)
        timer.setSingleShot(True)
        timer.timeout.connect(expire)
        socket.disconnected.connect(expire)
        timer.start(max(1, int((data["expires"] - time.monotonic()) * 1000) + 1))
        try:
            accepted = dialog.exec()
        finally:
            revoked = True
            timer.stop()
            socket.disconnected.disconnect(expire)
        if accepted:
            window.refresh()
            return "deleted"
        return "expired" if time.monotonic() >= data["expires"] else verdict
    finally:
        dialog.deleteLater()
