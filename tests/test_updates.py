import hashlib
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app import updates


class Updates(unittest.TestCase):
    def setUp(self):
        self.data = b"synthetic release"
        self.name = "GeneaCheck-Studio-1.0.9-Windows-x64.zip"
        self.asset = dict(name=self.name, size=len(self.data),
                          browser_download_url=updates.WEB + "/download/v1.0.9/" + self.name,
                          digest="sha256:" + hashlib.sha256(self.data).hexdigest())
        self.meta = dict(tag_name="v1.0.9", draft=False, prerelease=False,
                         assets=[self.asset], body="Synthetic notes")

    def get(self, installed=False):
        with patch.object(updates, "fetch", return_value=BytesIO(json.dumps(self.meta).encode())) as f:
            result = updates.latest(installed)
            f.assert_called_once_with(updates.LATEST)
            return result

    def test_channels(self):
        self.assertEqual(self.get().notes, "Synthetic notes")
        self.assertFalse(self.get(True).digest)
        for key in ("name", "browser_download_url"):
            self.asset[key] = self.asset[key].replace(".zip", "-Setup.exe")
        self.assertTrue(self.get(True).digest)
        self.assertFalse(self.get().digest)

    def test_only_new_stable(self):
        for values in (dict(prerelease=True), dict(draft=True), dict(tag_name="v1.0.9-beta"),
                       dict(tag_name="v1.0.3"), dict(tag_name="v1.0.4"), dict(tag_name="v1.0.5"),
                       dict(tag_name="v1.0.6"), dict(tag_name="v1.0.7"), dict(tag_name="v1.0.8")):
            with patch.dict(self.meta, values):
                self.assertIsNone(self.get())

    def test_unverified(self):
        for values in (dict(digest=None), dict(digest="sha256:abc"), dict(size=0),
                       dict(browser_download_url="https://example.org/file")):
            with patch.dict(self.asset, values):
                self.assertFalse(self.get().digest)
        self.meta["assets"].append(self.asset)
        self.assertFalse(self.get().digest)
        for url in ("http://github.com/x", "https://github.com.example.org", "https://user@github.com"):
            self.assertFalse(updates.trusted(url))

    def test_offline(self):
        with patch.object(updates, "fetch", side_effect=OSError), self.assertRaises(OSError):
            updates.latest(False)
        with patch.object(updates, "fetch", return_value=BytesIO(b"bad")), self.assertRaises(ValueError):
            updates.latest(False)

    def test_damage_and_cleanup(self):
        release = self.get()
        with tempfile.TemporaryDirectory() as folder:
            for body in (b"", self.data[:-1], self.data + b"!", b"X" + self.data[1:]):
                with patch.object(updates, "fetch", return_value=BytesIO(body)), self.assertRaises(ValueError):
                    updates.download(release, folder)
                self.assertEqual(list(Path(folder).iterdir()), [])
            with patch.object(updates, "fetch", side_effect=OSError), self.assertRaises(OSError):
                updates.download(release, folder)
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_valid_no_overwrite(self):
        release = self.get()
        with tempfile.TemporaryDirectory() as folder:
            existing = Path(folder) / release.name
            existing.write_bytes(b"keep")
            with patch.object(updates, "fetch", return_value=BytesIO(self.data)):
                saved = updates.download(release, folder)
            self.assertEqual(saved.read_bytes(), self.data)
            self.assertEqual(existing.read_bytes(), b"keep")

    def test_opt_in_and_silent_offline(self):
        from app import update_ui
        from unittest.mock import Mock
        window = Mock(update_busy=False)
        window.cfg.value.return_value = "0"
        with patch.object(update_ui.QTimer, "singleShot") as schedule:
            update_ui.startup(window)
            schedule.assert_not_called()
            window.cfg.value.return_value = "1"
            update_ui.startup(window)
            schedule.assert_called_once()
        with patch.object(update_ui, "background", side_effect=lambda w, job, done: done(False, None)), patch.object(
                update_ui.QMessageBox, "information") as alert:
            update_ui.check(window, True)
            alert.assert_not_called()
            update_ui.check(window)
            alert.assert_called_once()
