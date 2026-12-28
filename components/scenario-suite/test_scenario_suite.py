"""Exercise the suite CLI with local specimen and runner stubs."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


COMPONENT = Path(__file__).resolve().parent
STUB = '''
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser()
for key in ('specimen', 'borg', 'output-dir', 'save', 'start-depth', 'start-monsters', 'start-build'):
    parser.add_argument('--' + key)
for key in ('seed', 'turn-cap', 'timeout', 'stall-timeout'):
    parser.add_argument('--' + key, type=int)
parser.add_argument('--keep-save-rng', action='store_true')
args = parser.parse_args()
if args.seed == 2:
    parser.exit(2, 'invalid save')
left = Path(args.specimen).stem == 'left'
specimen = json.loads(Path(args.specimen).read_text())
folder = Path(args.output_dir) / 'attempt-test'
folder.mkdir(parents=True)
status = 'wall_timeout' if args.seed == 3 and not left else ('turn_cap' if left else 'death')
limits = {'unit': 'absolute engine ticks', 'turn_cap': args.turn_cap,
          'wall_limit_seconds': args.timeout, 'stall_limit_seconds': args.stall_timeout}
if args.seed == 4 and not left:
    raise SystemExit(1)
if args.seed == 5 and not left:
    limits['boundary'] = 'another stopping boundary'
manifest = {'schema': 'angband-tooling/run/v1', 'borg': specimen['borg'], 'seed': args.seed,
            'build': {'receipt_sha256': specimen['build_receipt_sha256']},
            'stopping_rule': limits, 'outcome': {'status': status}}
if args.save:
    save = hashlib.sha256(Path(args.save).read_bytes()).hexdigest()
    if args.seed == 7 and not left:
        save = '0' * 64
    manifest.update(operation='save_run', save={'input_sha256': save})
    if args.keep_save_rng:
        manifest['save']['starting_tick'] = 10
        manifest['outcome']['start_tick'] = 10
        manifest['random_state'] = {'policy': 'preserve_loaded_engine_rng', 'applied_after_load': False}
else:
    record = hashlib.sha256(Path(args.start_build).read_bytes()).hexdigest()
    manifest.update(operation='synthetic_run', starting_conditions={
        'start_depth': int(args.start_depth), 'start_monsters': args.start_monsters,
        'start_build': {'input_sha256': record}})
(folder / 'manifest.json').write_text(json.dumps(manifest))
raise SystemExit(1 if status == 'wall_timeout' else 0)
'''


class ScenarioSuiteTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="scenario-suite-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.toolkit = self.root / "toolkit" / "components"
        suite = self.toolkit / "scenario-suite"
        suite.mkdir(parents=True)
        self.command = suite / "scenario-suite"
        shutil.copyfile(COMPONENT / "scenario-suite", self.command)
        for family in ("c", "rust"):
            path = self.toolkit / f"headless-runner-{family}" / f"headless-runner-{family}"
            path.parent.mkdir()
            path.write_text(STUB)
        (self.root / "fixture.save").write_bytes(b"SaveVNLA-paired-fixture")
        (self.root / "character.build").write_bytes(b"character record")

    def run_suite(self, cases, family="c", borg="patched-borg-c", right_borg=None):
        suite = self.root / "suite.json"
        suite.write_text(json.dumps({"schema": "angband-tooling/scenario-suite/v1", "turn_cap": 50, "cases": cases}))
        return self.invoke_suite(suite, family, borg, right_borg)

    def invoke_suite(self, suite, family="c", borg="patched-borg-c", right_borg=None):
        for side, prefix in (("left", "1"), ("right", "2")):
            (self.root / f"{side}.json").write_text(json.dumps({
                "schema": "angband-tooling/specimen/v1", "family": family,
                "borg": {"id": right_borg if side == "right" and right_borg else borg, "revision": prefix * 40},
                "build_receipt_sha256": prefix * 64,
            }))
        return subprocess.run([sys.executable, "-B", str(self.command), "--suite", str(suite),
                               "--left", str(self.root / "left.json"), "--right", str(self.root / "right.json"),
                               "--output-dir", str(self.root / "out")], cwd=self.root, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)

    def test_planned_cells_and_pairing(self):
        cases = [{"id": name, "seed": seed, "save": save} for name, seed, save in (
            ("matched", 1, "fixture.save"), ("rejected", 2, "fixture.save"),
            ("timed-out", 3, "fixture.save"), ("failed", 4, "fixture.save"),
            ("different-limit", 5, "fixture.save"), ("missing", 6, "absent.save"),
            ("different-input", 7, "fixture.save"),
        )]
        result = self.run_suite(cases)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        receipt = Path(result.stdout.strip())
        report = json.loads(receipt.read_text())
        self.assertTrue(report["synthetic"])
        pairs = report["pairs"]
        self.assertEqual(set(pairs), {case["id"] for case in cases})
        self.assertEqual(pairs["matched"]["comparison"], {"status": "compared", "left": "turn_cap", "right": "death"})
        for name, status in (("rejected", "rejected"), ("timed-out", "timed_out"),
                             ("failed", "failed"), ("different-limit", "measured"),
                             ("missing", "rejected"), ("different-input", "failed")):
            self.assertEqual(pairs[name]["cells"]["right"]["status"], status, name)
            self.assertEqual(pairs[name]["comparison"]["status"], "unavailable", name)
        text = (receipt.parent / "report.md").read_text()
        for case in cases:
            self.assertIn(f"| {case['id']} |", text)
        self.assertEqual((self.root / "fixture.save").read_bytes(), b"SaveVNLA-paired-fixture")

    def test_reborn_synthetic_definition(self):
        result = self.run_suite([{"id": "depth-five", "seed": 1, "synthetic": {
            "start_depth": 5, "start_monsters": "floating_eye:2", "start_build": "character.build",
        }}], family="rust", borg="borg-reborn-rs")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        pair = json.loads(Path(result.stdout.strip()).read_text())["pairs"]["depth-five"]
        for cell in pair["cells"].values():
            self.assertEqual(cell["starting_conditions"], pair["expected_start"])
        self.assertEqual(pair["comparison"]["status"], "compared")

    def test_separate_borg_implementations_are_rejected(self):
        result = self.run_suite([{"id": "one", "seed": 1, "save": "fixture.save"}], right_borg="original-c-borg")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("same Borg implementation", result.stderr)
        self.assertFalse((self.root / "out").exists())

    def test_extracts_and_replays_a_recorded_incident(self):
        attempt = self.root / "recording"
        native = attempt / "native"
        native.mkdir(parents=True)
        source_save = native / "recent.save"
        save_bytes = b"SaveVNLA-recorded-checkpoint"
        source_save.write_bytes(save_bytes)
        frames = native / "frames.jsonl"
        frames.write_text("\n".join(json.dumps({"turn": tick, "full": full, "depth": 1, "hp": hp, "level": 1})
                                    for tick, full, hp in ((10, 1, 20), (25, 0, 19), (40, 0, 19))) + "\n")
        (native / "result.json").write_text(json.dumps({
            "outcome": "turn_cap", "build": {"binary_sha256": "a" * 64},
            "states": [{"kind": "checkpoint", "turn": 10, "depth": 1, "hp": 20, "level": 1, "decisions": 5},
                       {"kind": "turn_cap", "turn": 50}],
        }))
        (attempt / "manifest.json").write_text(json.dumps({
            "schema": "angband-tooling/run/v1", "operation": "record", "tool": {"id": "headless-runner-c"},
            "recording": {"frame_format": "angband-tooling/legacy-c-frames/v1"},
            "seed": 1, "outcome": {"status": "turn_cap", "final_tick": 50},
            "borg": {"id": "patched-borg-c"}, "engine": {"id": "angband"},
            "build": {"receipt_sha256": "b" * 64, "binary_sha256": "a" * 64},
            "artifacts": {"native_result": "native/result.json", "terminal_frames": "native/frames.jsonl"},
            "stopping_rule": {"unit": "absolute engine ticks", "wall_limit_seconds": 60, "stall_limit_seconds": 20},
        }))
        root = self.root / "incidents"
        command = [sys.executable, "-B", str(self.command), "extract-incident", "--attempt", str(attempt),
                   "--output-dir", str(root), "--event-tick"]
        rejected = subprocess.run([*command, "24"], capture_output=True, text=True, check=False)
        self.assertEqual(rejected.returncode, 2, rejected.stdout + rejected.stderr)
        self.assertIn("no frame at the requested event tick", rejected.stderr)
        self.assertFalse(root.exists())
        extracted = subprocess.run([*command, "25"], capture_output=True, text=True, check=False)
        self.assertEqual(extracted.returncode, 0, extracted.stdout + extracted.stderr)
        definition = Path(extracted.stdout.strip())
        incident = json.loads((definition.parent / "incident.json").read_text())
        self.assertEqual(incident["checkpoint"]["sha256"], hashlib.sha256(save_bytes).hexdigest())
        self.assertEqual(incident["source"]["recording"]["selected_event_frame"]["hp"], 19)
        checkpoint = definition.parent / "checkpoint.save"
        self.assertEqual(checkpoint.read_bytes(), save_bytes)

        replayed = self.invoke_suite(definition)
        self.assertEqual(replayed.returncode, 0, replayed.stdout + replayed.stderr)
        pair = json.loads(Path(replayed.stdout.strip()).read_text())["pairs"]["incident"]
        self.assertEqual(pair["comparison"]["status"], "compared")
        for cell in pair["cells"].values():
            self.assertEqual(cell["starting_conditions"]["save"]["loaded_tick"], 10)
            self.assertEqual(cell["starting_conditions"]["random_state"]["policy"], "preserve_loaded_engine_rng")

        runner = self.toolkit / "headless-runner-c/headless-runner-c"
        runner.write_text(STUB.replace("['start_tick'] = 10", "['start_tick'] = 10 if left else 11"))
        mismatched = self.invoke_suite(definition)
        self.assertEqual(mismatched.returncode, 1, mismatched.stdout + mismatched.stderr)
        pair = json.loads(Path(mismatched.stdout.strip()).read_text())["pairs"]["incident"]
        self.assertEqual(pair["comparison"]["status"], "unavailable")
        self.assertFalse(pair["cells"]["right"]["evidence_matches"])

        checkpoint.chmod(0o600)
        checkpoint.write_bytes(b"changed checkpoint")
        rejected = self.invoke_suite(definition)
        self.assertEqual(rejected.returncode, 1, rejected.stdout + rejected.stderr)
        pair = json.loads(Path(rejected.stdout.strip()).read_text())["pairs"]["incident"]
        self.assertEqual(pair["comparison"]["status"], "unavailable")
        for cell in pair["cells"].values():
            self.assertEqual(cell["status"], "rejected")
            self.assertIn("do not match", cell["reason"])
        self.assertEqual(source_save.read_bytes(), save_bytes)


if __name__ == "__main__":
    unittest.main(verbosity=2)
