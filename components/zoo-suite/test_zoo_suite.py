import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
REPORTER = HERE.parent / "zoo-report"
MANIFEST = REPORTER / "fixtures/cell/c/attempt-retry/manifest.json"
RUNNER = """\
import json
import os
from pathlib import Path
import sys

args = sys.argv[1:]
scenario = os.environ["ZOO_TEST_SCENARIO"]

def flag(name):
    return args[args.index(name) + 1]

if args[0] == "prepare":
    if scenario == "prepare_error":
        sys.exit(2)
    Path(flag("--specimen")).write_text("{}")
    sys.exit(0)

borg = flag("--borg")
seed = int(flag("--seed"))
first = borg == "original-c-borg" and seed == 42
if first and scenario == "no_attempt":
    sys.exit(2)
attempt = Path(flag("--output-dir")) / "attempt-fixture"
native = attempt / "native"
native.mkdir(parents=True)
if first and scenario == "incomplete":
    sys.exit(1)

outcome = scenario if first and scenario in {"harness_failure", "wall_timeout"} else "turn_cap"
manifest = json.loads(Path(__file__).with_name("manifest.json").read_text())
manifest.update(attempt=attempt.name, seed=seed, outcome={"status": outcome})
manifest["borg"]["id"] = borg
(attempt / "manifest.json").write_text(json.dumps(manifest))
hp = 19 if first and scenario == "mismatch" else 20
result = {
    "input_sha256": "a" * 64, "configuration_sha256": "b" * 64,
    "states": [{"kind": "start", "turn": 1, "rng": str(seed), "hp": hp, "level": 1, "depth": 0}],
}
(native / "result.json").write_text(json.dumps(result))
sys.exit(int(outcome != "turn_cap"))
"""


class ZooSuiteTests(unittest.TestCase):
    def run_scenario(self, scenario, expected_exit):
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary)
            components = work / "toolkit/components"
            for name in ("headless-runner-c", "zoo-suite", "zoo-report"):
                (components / name).mkdir(parents=True)
            runner = components / "headless-runner-c"
            (runner / "headless-runner-c").write_text(RUNNER, encoding="utf-8")
            shutil.copyfile(MANIFEST, runner / "manifest.json")
            cli = components / "zoo-suite/zoo-suite"
            shutil.copyfile(HERE / "zoo-suite", cli)
            shutil.copyfile(REPORTER / "zoo-report", components / "zoo-report/zoo-report")
            output = work / "output"
            result = subprocess.run(
                [sys.executable, "-B", cli, "--output-dir", output], cwd=work,
                env={**os.environ, "ZOO_TEST_SCENARIO": scenario},
                capture_output=True, text=True, timeout=20,
            )
            self.assertEqual(result.returncode, expected_exit, result.stdout + result.stderr)
            artifacts = output / "artifacts"
            receipt = json.loads((artifacts / "suite.json").read_text())
            self.assertEqual(receipt["suite_exit_code"], expected_exit)
            self.assertEqual(receipt["report_exit_code"], 0)
            for cell in receipt["cells"]:
                for attempt in cell.get("attempts", []):
                    self.assertTrue((artifacts / attempt["path"]).is_dir())
            report = (artifacts / "report.md").read_text()
            return receipt, report

    def test_completed_and_pairing_mismatch(self):
        for scenario, status in (("completed", "matched"), ("mismatch", "mismatch")):
            with self.subTest(scenario=scenario):
                receipt, report = self.run_scenario(scenario, 0)
                self.assertIn("| All attempts | 4 | 0 | 4 |", report)
                self.assertEqual([pair["status"] for pair in receipt["start_comparisons"]],
                                 [status, "matched"])
                self.assertEqual(receipt["start_comparisons"][0]["differences"],
                                 [] if status == "matched" else ["start_state"])

    def test_preparation_failure(self):
        receipt, report = self.run_scenario("prepare_error", 1)
        self.assertIn("| All attempts | 0 |", report)
        self.assertEqual([cell["status"] for cell in receipt["cells"]], ["not_run"] * 4)
        self.assertEqual({cell["reason"] for cell in receipt["cells"]},
                         {"specimen preparation failed"})

    def test_runner_creates_no_attempt(self):
        receipt, report = self.run_scenario("no_attempt", 1)
        self.assertIn("| All attempts | 3 | 0 | 3 |", report)
        cell = receipt["cells"][0]
        self.assertEqual(cell["attempts"], [])
        self.assertEqual(cell["reason"], "runner created no attempt directory")

    def test_runner_attempts_with_unsuccessful_outcomes(self):
        cases = (
            ("harness_failure", 1, "harness_failure", "| 0 | 0 | 1 | 0 | 0 | 0 |"),
            ("incomplete", 1, None, "| 0 | 0 | 0 | 1 | 0 | 0 |"),
            ("wall_timeout", 3, "wall_timeout", "| 0 | 1 | 0 | 0 | 0 | 0 |"),
        )
        for scenario, code, outcome, outcomes in cases:
            with self.subTest(scenario=scenario):
                receipt, report = self.run_scenario(scenario, code)
                self.assertIn("| All attempts | 4 | 0 | 3 | 0 " + outcomes, report)
                cell = receipt["cells"][0]
                self.assertEqual(cell["runner_exit_code"], 1)
                self.assertEqual(cell["attempts"][0]["outcome"], outcome)
                self.assertEqual(receipt["cells"][-1]["runner_exit_code"], 0)

    def test_prepare_timeout_retains_log(self):
        invoke = runpy.run_path(str(HERE / "zoo-suite"))["invoke"]
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary)
            script = work / "prepare"
            script.write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
            log = work / "prepare.log"
            self.assertEqual(invoke([script], work, log, timeout=0.1), 124)
            self.assertIn("Preparation exceeded", log.read_text())


if __name__ == "__main__":
    unittest.main()
