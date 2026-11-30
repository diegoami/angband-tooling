import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


COMPONENT = Path(__file__).resolve().parent
FIXTURE = COMPONENT / "fixtures/cell"


def rows(report):
    summary = report.split("## Build identities", 1)[0]
    lines = [line for line in summary.splitlines() if line.startswith("|")]
    return {
        name: [int(value) for value in counts]
        for name, *counts in (line[2:-2].split(" | ") for line in lines[2:])
    }


class ZooReportTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        self.command = self.work / "zoo-report"
        shutil.copy2(COMPONENT / "zoo-report", self.command)
        self.output = self.work / "reports/summary.md"

    def run_report(self, root):
        return subprocess.run(
            [self.command, root, "--output", self.output],
            cwd=self.work, capture_output=True, text=True,
        )

    def read_report(self, root):
        result = self.run_report(root)
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.output.read_text(encoding="utf-8")

    def test_fixture_counts_and_producer_measurements(self):
        report = self.read_report(FIXTURE)
        self.assertEqual(rows(report), {
            # Total, death, cap, completion, stall, wall timeout, failure,
            # interrupted, incomplete, unreadable, unsupported.
            "Build 1": [5, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0],
            "Build 2": [2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0],
            "Build 3": [1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0],
            "All attempts": [8, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0],
        })
        self.assertIn("`death` | 1000 | `absolute engine ticks` | 1000 | — | 131", report)
        self.assertIn("`stalled` | 1000 | `absolute engine ticks` | — | 85 | —", report)
        self.assertIn("`harness_failure` | 1000 | `absolute engine ticks` | — | — | 0", report)
        self.assertIn("missing or invalid outcome.status", report)
        self.assertEqual(self.run_report(FIXTURE).returncode, 2)
        self.assertEqual(self.output.read_text(encoding="utf-8"), report)

    def test_problem_attempts_and_unassigned_outcome(self):
        root = self.work / "runs"
        for name in ("missing", "corrupt", "unsupported", "no-build"):
            (root / f"attempt-{name}").mkdir(parents=True)
        (root / "attempt-corrupt/manifest.json").write_text("{")
        (root / "attempt-unsupported/manifest.json").write_text('{"schema": "legacy"}')
        manifest = json.loads((FIXTURE / "c/attempt-death/manifest.json").read_text())
        del manifest["build"]
        (root / "attempt-no-build/manifest.json").write_text(json.dumps(manifest))
        report = self.read_report(root)
        self.assertEqual(rows(report), {
            "Unassigned": [4, 1, 0, 0, 0, 0, 0, 1, 1, 1],
            "All attempts": [4, 1, 0, 0, 0, 0, 0, 1, 1, 1],
        })
        for diagnostic in ("missing manifest.json", "manifest schema legacy",
                           "exact build identity missing or invalid"):
            self.assertIn(diagnostic, report)


if __name__ == "__main__":
    unittest.main()
