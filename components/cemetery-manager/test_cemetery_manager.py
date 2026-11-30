"""Public CLI checks with a read-only toolkit and local dossier inputs."""

import concurrent.futures
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest

COMPONENTS = Path(__file__).resolve().parents[1]
DEATH = COMPONENTS / "death-report/fixtures/death"
FRAMES = COMPONENTS / "legacy-c-frame-viewer/fixtures/two-frames/frames.jsonl"
CASE_ID = "death-e9103fbafe1cd0ddda234fcdbc836621c4e3ca098fb94f38426499c3b6a332bc"


class CemeteryManagerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="test-cemetery-manager-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.attempt = self.root / "attempt"
        self.report = self.root / "reports/death.md"
        self.cemetery = self.root / "external"
        toolkit = self.root / "toolkit"
        toolkit.mkdir()
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        (bin_dir / "python3").symlink_to(sys.executable)
        self.env = {"PATH": str(bin_dir), "HOME": str(self.root / "empty-home")}
        self.cli = Path(shutil.copy(COMPONENTS / "cemetery-manager/cemetery-manager", toolkit))
        self.reporter = Path(shutil.copy(COMPONENTS / "death-report/death-report", toolkit))
        self.protect(toolkit)
        shutil.copytree(DEATH, self.attempt)
        shutil.copy(FRAMES, self.attempt / "native/frames.jsonl")
        for path in (COMPONENTS / "cemetery-manager/fixtures/native").iterdir():
            shutil.copy(path, self.attempt / "native")

    def protect(self, directory):
        for path in [directory, *directory.rglob("*")]:
            mode = stat.S_IMODE(path.stat().st_mode)
            self.addCleanup(path.chmod, mode)
            path.chmod(mode & ~0o222)

    def prepare_report(self):
        self.protect(self.attempt)
        result = subprocess.run(
            [self.reporter, self.attempt, "--output", self.report],
            cwd=self.root, env=self.env, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.protect(self.report.parent)

    def command(self, *args):
        return [self.cli, "--cemetery", self.cemetery, *args]

    def invoke(self, *args, status=0):
        result = subprocess.run(self.command(*args), cwd=self.root, env=self.env,
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, status, result.stderr)
        return json.loads(result.stdout) if status == 0 else result.stderr

    def import_args(self, attempt=None, report=None):
        return ("import", "--attempt", attempt or self.attempt, "--report", report or self.report)

    def test_import_duplicate_relocate_and_conflict(self):
        self.prepare_report()
        self.assertEqual(self.invoke("list"), [])
        self.assertEqual(self.invoke(*self.import_args()), {"status": "imported", "case_id": CASE_ID})
        self.assertEqual(self.invoke("list"), [CASE_ID])
        manifest = self.invoke("get", CASE_ID, "--verify")
        self.assertEqual(len(manifest["files"]), 6)
        self.assertEqual(
            {gap["role"] for gap in manifest["missing_optional"]},
            {"harness_log", "observer_trace", "build_receipt"},
        )
        retained = self.cemetery / "cases" / CASE_ID
        self.assertEqual(stat.S_IMODE(retained.stat().st_mode), 0o700)
        originals = {}
        for entry in manifest["files"]:
            source = Path(entry["source"])
            data = (retained / entry["path"]).read_bytes()
            originals[source] = source.read_bytes()
            self.assertEqual(data, originals[source])
            self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"])
        self.assertEqual(self.invoke(*self.import_args())["status"], "already_registered")
        self.assertEqual(self.invoke("list"), [CASE_ID])
        self.cemetery = self.cemetery.rename(self.root / "relocated")
        self.assertEqual(self.invoke("get", CASE_ID, "--verify"), manifest)

        conflict = self.root / "conflict.md"
        conflict.write_bytes(self.report.read_bytes() + b"Different report\n")
        error = self.invoke(*self.import_args(report=conflict), status=2)
        self.assertIn("Conflicting dossier", error)
        self.assertEqual(self.invoke("list"), [CASE_ID])
        self.assertEqual(self.invoke("get", CASE_ID, "--verify"), manifest)
        self.assertEqual({source: source.read_bytes() for source in originals}, originals)

    def test_record_operation_and_flat_save_discovery(self):
        run_path = self.attempt / "manifest.json"
        run = json.loads(run_path.read_text())
        run["tool"]["version"] = "0.4.0"
        run["operation"] = "record"
        revision = "cc4c3e43aa0a863ad2fc4adab8f930277d181900"
        run["engine"]["revision"] = revision
        run["borg"].update(id="patched-borg-c", revision=revision)
        native = self.attempt / "native/result.json"
        result = json.loads(native.read_text())
        result["build"]["source_commit"] = revision
        native.write_text(json.dumps(result), encoding="utf-8")
        run["recording"] = {"frame_format": "angband-tooling/legacy-c-frames/v1"}
        # Use a non-default relative path to prove the declared stream is read.
        run["artifacts"]["terminal_frames"] = "native/recorded.jsonl"
        (self.attempt / "native/frames.jsonl").rename(self.attempt / "native/recorded.jsonl")
        run_path.write_text(json.dumps(run), encoding="utf-8")
        saves = self.attempt / "native/save"
        (saves / "unrelated-directory").mkdir(parents=True)
        (saves / "Measure").write_bytes(b"synthetic named save")
        self.prepare_report()
        expected_id = "death-" + hashlib.sha256(run_path.read_bytes()).hexdigest()
        self.assertEqual(self.invoke(*self.import_args())["case_id"], expected_id)
        self.assertEqual(self.invoke("list"), [expected_id])
        case = self.invoke("get", expected_id, "--verify")
        self.assertEqual(case["provenance"]["run"]["operation"], "record")
        self.assertEqual(case["provenance"]["run"]["recording"], run["recording"])
        retained_report = (self.cemetery / "cases" / expected_id / "report.md").read_text()
        self.assertIn("| Operation | record | manifest.json |", retained_report)
        self.assertIn(
            "| Recording frame format | angband-tooling/legacy-c-frames/v1 | manifest.json |",
            retained_report,
        )
        files = {entry["path"]: entry["role"] for entry in case["files"]}
        recorded = "attempt/native/recorded.jsonl"
        self.assertEqual(files[recorded], "recording")
        self.assertEqual(
            (self.cemetery / "cases" / expected_id / recorded).read_bytes(), FRAMES.read_bytes(),
        )
        self.assertEqual(files["attempt/native/save/Measure"], "save")
        self.assertNotIn("attempt/native/save/unrelated-directory", files)
        self.assertNotIn("recording", {gap["role"] for gap in case["missing_optional"]})

    def test_non_death_attempt_is_rejected(self):
        self.prepare_report()
        capped = COMPONENTS / "death-report/fixtures/turn-cap"
        error = self.invoke(*self.import_args(attempt=capped), status=2)
        self.assertIn("requires a recorded death", error)
        self.assertEqual(self.invoke("list"), [])

    def test_interruption_is_invisible_and_concurrent_retries_are_safe(self):
        self.prepare_report()
        self.invoke(*self.import_args())
        original = self.invoke("get", CASE_ID, "--verify")
        attempt = self.root / "another"
        shutil.copytree(self.attempt, attempt)
        run_path = attempt / "manifest.json"
        run_path.chmod(0o600)
        run = json.loads(run_path.read_text())
        run["attempt"] = "interruption-control"
        run_path.write_text(json.dumps(run), encoding="utf-8")
        sources = {path: path.read_bytes() for path in attempt.rglob("*") if path.is_file()}
        self.protect(attempt)
        interrupted = "death-" + hashlib.sha256(sources[run_path]).hexdigest()
        args = self.import_args(attempt=attempt)
        index = self.cemetery / "cases"
        descriptor = os.open(index, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            with subprocess.Popen(self.command(*args), cwd=self.root, env=self.env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE) as writer:
                try:
                    deadline = time.monotonic() + 10
                    while not list(index.glob(".import-*/manifest.json")):
                        self.assertIsNone(writer.poll())
                        self.assertLess(time.monotonic(), deadline)
                        time.sleep(0.01)
                finally:
                    writer.kill()
                    writer.communicate(timeout=10)
        finally:
            os.close(descriptor)

        self.assertEqual(writer.returncode, -9)
        self.assertEqual(self.invoke("list"), [CASE_ID])
        self.assertIn("Case not registered", self.invoke("get", interrupted, status=2))
        self.assertEqual(self.invoke("get", CASE_ID, "--verify"), original)
        self.assertEqual({path: path.read_bytes() for path in sources}, sources)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: self.invoke(*args)["status"], range(2)))
        self.assertCountEqual(outcomes, ["imported", "already_registered"])
        self.assertEqual(self.invoke("list"), sorted([CASE_ID, interrupted]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
