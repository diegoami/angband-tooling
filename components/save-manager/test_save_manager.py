"""Regression tests for the public Save Manager commands."""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

COMPONENT = Path(__file__).resolve().parent
CLI = COMPONENT / "save-manager"
FIXTURE = COMPONENT / "fixtures" / "M1Fixture"


class SaveManagerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.input = self.root / "input"
        self.input.mkdir()
        self.save = self.input / FIXTURE.name
        shutil.copyfile(FIXTURE, self.save)
        self.sidecar = self.save.with_suffix(".provenance.json")
        self.evidence = json.loads(FIXTURE.with_suffix(".provenance.json").read_text())

    def command(self, *args, status=0):
        result = subprocess.run([sys.executable, "-B", CLI, *args], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr)
        return result

    def backup(self):
        result = json.loads(self.command("backup", self.save, "--output-dir", "backups").stdout)
        return self.root / result["backup"]

    def test_list_skips_unreadable_file(self):
        secret = self.input / "secret"
        secret.touch(mode=0o000)
        if os.access(secret, os.R_OK):
            self.skipTest("current user can read mode-000 files")
        result = self.command("list", self.input)
        self.assertEqual([item["path"] for item in json.loads(result.stdout)], [str(self.save)])
        self.assertIn(f"skipping {secret}", result.stderr)

    def test_provenance_statuses(self):
        cases = [
            (None, "missing", "unknown", "unknown"),
            ({**self.evidence, "schema": "unknown"}, "invalid", "unknown", "unknown"),
            ({**self.evidence, "sha256": "0" * 64}, "hash_mismatch", "unknown", "unknown"),
            ({**self.evidence, "borg": {"id": "borg", "revision": "zzz"}},
             "hash_matched_sidecar", self.evidence["engine"], "unknown"),
            (self.evidence, "hash_matched_sidecar", self.evidence["engine"], self.evidence["borg"]),
        ]
        for evidence, status, engine, borg in cases:
            with self.subTest(status=status, borg=borg):
                if evidence is not None:
                    self.sidecar.write_text(json.dumps(evidence))
                provenance = json.loads(self.command("list", self.input).stdout)[0]["provenance"]
                self.assertEqual(provenance["status"], status)
                self.assertEqual(provenance["engine"], engine)
                self.assertEqual(provenance["borg"], borg)

    def test_restore_parent_errors(self):
        bundle = self.backup()
        (self.root / "file").write_bytes(b"occupied parent")
        for parent in (self.root / "missing", self.root / "file"):
            with self.subTest(parent=parent):
                result = self.command("restore", bundle, parent / "Restored", status=2)
                self.assertIn(f"restore destination parent is not an existing directory: {parent}",
                              result.stderr)
                self.assertNotIn(".save-manager-", result.stderr)
        self.assertEqual((self.root / "file").read_bytes(), b"occupied parent")
        self.assertEqual(self.save.read_bytes(), FIXTURE.read_bytes())

    def test_receipt_identity_is_unauthenticated(self):
        bundle = self.backup()
        path = bundle / "manifest.json"
        receipt = json.loads(path.read_text())
        self.assertEqual(receipt["artifacts"], {"save": "save"})
        del receipt["artifacts"]  # Receipts from the initial v1 writer still work.
        receipt["provenance"]["engine"] = {"id": "edited", "revision": "0" * 40}
        path.write_text(json.dumps(receipt))
        verified = json.loads(self.command("verify", bundle).stdout)
        self.assertTrue(verified["verified"])
        self.assertEqual(verified["verification_scope"], "save_content")
        self.assertFalse(verified["receipt_authenticated"])
        destination = self.root / "Restored"
        restored = json.loads(self.command("restore", bundle, destination).stdout)
        self.assertFalse(restored["receipt_authenticated"])
        self.assertEqual(destination.read_bytes(), self.save.read_bytes())
        self.assertEqual(stat.S_IMODE(destination.stat().st_mode) & 0o077, 0)
        self.assertEqual(stat.S_IMODE((bundle / "save").stat().st_mode) & 0o077, 0)

    def test_old_python_diagnostic(self):
        result = subprocess.run(
            [sys.executable, "-B", "-c",
             "import runpy, sys; sys.version_info = (3, 10);"
             "runpy.run_path(sys.argv[1], run_name='__main__')", str(CLI)],
            capture_output=True, text=True, cwd=self.root,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, "save-manager: Python 3.11 or later is required\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
