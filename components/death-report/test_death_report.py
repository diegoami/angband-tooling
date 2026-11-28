"""Offline CLI checks using the recorded and synthetic fixtures beside this file."""

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

COMPONENT = Path(__file__).resolve().parent
FIXTURES = COMPONENT / "fixtures"


class DeathReportTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="test-death-report-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.runner = self.root / "death-report"
        shutil.copy2(COMPONENT / self.runner.name, self.runner)
        self.unrelated = self.root / "unrelated"
        self.unrelated.mkdir()
        self.output = self.root / "reports" / "death.md"

    def command(self, attempt, output):
        return [self.runner, attempt, "--output", output]

    def invoke(self, attempt, output=None):
        return subprocess.run(
            self.command(attempt, output or self.output), cwd=self.unrelated,
            text=True, capture_output=True,
        )

    def copy_attempt(self):
        attempt = self.root / "attempt"
        (attempt / "native").mkdir(parents=True)
        for artifact in ("manifest.json", "native/result.json"):
            shutil.copyfile(FIXTURES / "death" / artifact, attempt / artifact)
        return attempt

    def edit_json(self, path, edit):
        data = json.loads(path.read_text(encoding="utf-8"))
        edit(data)
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_recorded_death(self):
        run = self.invoke(FIXTURES / "death")
        self.assertEqual(run.returncode, 0, run.stderr)
        content = self.output.read_text(encoding="utf-8")
        for line in (
            "| Borg | original-c-borg | manifest.json |",
            "| Borg revision | c14fa18b0c94c29904ce834f243a5d2af1152935 | manifest.json |",
            "| Engine | angband | manifest.json |",
            "| Engine revision | c14fa18b0c94c29904ce834f243a5d2af1152935 | manifest.json |",
            "| Seed | 42 | manifest.json |",
            "| Character | Measure Human Warrior | manifest.json |",
            "| Final engine tick | 30602 | manifest.json |",
            "| Borg decisions | 2919 | manifest.json |",
            "| Dungeon depth at death (levels) | 7 | native/result.json |",
            "**a wood spider**\n\nSource is manifest.json.",
        ):
            self.assertIn(line, content)
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_cause_absent(self):
        run = self.invoke(FIXTURES / "death-no-cause")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("cause not recorded.", self.output.read_text(encoding="utf-8"))

    def test_non_death_leaves_existing_and_new_paths_alone(self):
        self.output.parent.mkdir()
        self.output.write_bytes(b"preserve this report\n")
        before = self.output.stat()
        for name, status, diagnostic in (
            ("turn-cap", "turn_cap", "capped run"),
            ("stalled", "stalled", "stall limit reached"),
            ("harness-failure", "harness_failure", "harness failed"),
        ):
            with self.subTest(outcome=status):
                missing = self.root / "absent" / "death.md"
                for destination in (self.output, missing):
                    run = self.invoke(FIXTURES / name, destination)
                    self.assertEqual(run.returncode, 1, run.stderr)
                    self.assertIn(f"{diagnostic} ({status})", run.stderr)
                self.assertEqual(self.output.read_bytes(), b"preserve this report\n")
                after = self.output.stat()
                self.assertEqual((after.st_ino, after.st_mtime_ns), (before.st_ino, before.st_mtime_ns))
                self.assertFalse(missing.parent.exists())

    def test_optional_native_result_missing(self):
        attempt = self.copy_attempt()
        (attempt / "native/result.json").unlink()
        run = self.invoke(attempt)
        self.assertEqual(run.returncode, 0, run.stderr)
        content = self.output.read_text(encoding="utf-8")
        self.assertIn("| Dungeon depth at death (levels) | Unavailable |", content)
        self.assertIn("Optional native observations unavailable", content)
        self.assertIn("**a wood spider**\n\nSource is manifest.json.", content)

    def test_referenced_native_result_supplies_missing_facts(self):
        attempt = self.copy_attempt()
        (attempt / "native").rename(attempt / "observed")

        def remove_summary(data):
            data["artifacts"]["native_result"] = "observed/result.json"
            data["outcome"].pop("cause")
            data["outcome"].pop("character")
            data["outcome"].pop("final_tick")

        self.edit_json(attempt / "manifest.json", remove_summary)
        run = self.invoke(attempt)
        self.assertEqual(run.returncode, 0, run.stderr)
        content = self.output.read_text(encoding="utf-8")
        self.assertIn("| Final engine tick | 30602 | observed/result.json |", content)
        self.assertIn("| Character | Measure Human Warrior | observed/result.json |", content)
        self.assertIn("**a wood spider**\n\nSource is observed/result.json.", content)

    def test_conflicting_optional_record_keeps_manifest_facts(self):
        attempt = self.copy_attempt()
        self.edit_json(attempt / "native/result.json", lambda data: data.update(seed=43))
        run = self.invoke(attempt)
        self.assertEqual(run.returncode, 0, run.stderr)
        content = self.output.read_text(encoding="utf-8")
        self.assertIn("| Seed | 42 | manifest.json |", content)
        self.assertIn("| Dungeon depth at death (levels) | Unavailable |", content)
        self.assertIn("disagrees with manifest.json on seed", content)

    def test_native_reference_cannot_escape_attempt(self):
        attempt = self.copy_attempt()
        (attempt / "native/result.json").rename(self.root / "outside.json")
        (attempt / "native/result.json").symlink_to(self.root / "outside.json")
        run = self.invoke(attempt)
        self.assertEqual(run.returncode, 0, run.stderr)
        content = self.output.read_text(encoding="utf-8")
        self.assertIn("| Dungeon depth at death (levels) | Unavailable |", content)
        self.assertIn("reference must stay inside the attempt directory", content)

    def test_unsupported_manifest_schema_leaves_no_output(self):
        attempt = self.copy_attempt()
        self.edit_json(attempt / "manifest.json", lambda data: data.update(schema="angband-tooling/run/v9"))
        run = self.invoke(attempt)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("angband-tooling/run/v1", run.stderr)
        self.assertFalse(self.output.parent.exists())

    def test_protected_output_paths(self):
        attempt = self.copy_attempt()
        fake_checkout = self.root / "toolkit"
        entry = fake_checkout / "components/death-report/death-report"
        entry.parent.mkdir(parents=True)
        shutil.copy2(self.runner, entry)
        for protected in (attempt / "new/death.md", fake_checkout / "new/death.md"):
            run = self.invoke(attempt, protected)
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertIn("Choose an output path outside", run.stderr)
            self.assertFalse(protected.parent.exists())

    def test_concurrent_reports_do_not_overwrite(self):
        command = self.command(FIXTURES / "death", self.output)
        kwargs = dict(cwd=self.unrelated, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        with subprocess.Popen(command, **kwargs) as first, subprocess.Popen(command, **kwargs) as second:
            _, first_error = first.communicate()
            _, second_error = second.communicate()
        self.assertEqual(sorted((first.returncode, second.returncode)), [0, 2])
        self.assertIn("Output already exists", first_error + second_error)
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])
        self.assertIn("**a wood spider**", self.output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
