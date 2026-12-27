"""Exercise headless-runner-c save starts without a game build."""

import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
import unittest

COMPONENT = Path(__file__).resolve().parent
RUNNER = COMPONENT / "headless-runner-c"
NATIVE = COMPONENT / "native"
VANILLA_REVISION = "c14fa18b0c94c29904ce834f243a5d2af1152935"
HARNESS_REVISION = "cc4c3e43aa0a863ad2fc4adab8f930277d181900"
PATCHED_BASE = "574b618c3bfec595f3503a58f8e488b1c4ae3a46"
ADAPTER = {
    "id": "patched-borg-c/measure-native",
    "version": 1,
    "source": "https://github.com/diegoami/patched-borg-c",
    "revision": HARNESS_REVISION,
    "entry_point": "native/measure-native.py",
    "frontend": "test",
    "required_hook": "native measurement observer",
}
BLOCK = struct.Struct("<16sIII")

FAKE_GAME = """#!{python}
import os
from pathlib import Path
import struct
import sys

out = Path(os.environ["BORG_MEASURE_DIR"])
cap = int(os.environ["BORG_MEASURE_CAP"])
seed = int(os.environ["BORG_MEASURE_SEED"])
load = os.environ.get("BORG_MEASURE_LOAD")

def save_tick(path):
    raw = Path(path).read_bytes()
    offset = 8
    while offset < len(raw):
        name, version, size, checksum = struct.unpack_from("<16sIII", raw, offset)
        name = name.split(b"\\0", 1)[0].decode()
        if name == "misc":
            return struct.unpack_from("<i", raw, offset + 28 + 13)[0]
        offset += 28 + ((size + 3) & ~3)
    raise SystemExit(2)

start = save_tick(load) if load else 1
kind = "Loaded" if load else "Fresh"
lines = [
    "CHARACTER %s Human Warrior" % kind,
    "STATE start turn=%d decisions=0 borg_rng=%d" % (start, seed),
    "STATE borg_start turn=%d decisions=1 borg_rng=%d" % (start, seed),
    "STATE turn_cap turn=%d decisions=1 borg_rng=%d" % (cap, seed + 1),
    "CAUSE (alive and well)",
]
(out / "trace.txt").write_text("\\n".join(lines) + "\\n")
(out / "terminal.log").write_text("")
sys.exit(0)
"""

REJECT_GAME = """#!{python}
import os
from pathlib import Path
import sys

out = Path(os.environ["BORG_MEASURE_DIR"])
(out / "terminal.log").write_text(
    "Savefile is corrupted -- incorrect file header.\\nBroken savefile\\n")
sys.exit(0)
"""


def sha_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def sha_file(path):
    return sha_bytes(Path(path).read_bytes())


def write_executable(path, text):
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def make_save(turn):
    data = struct.pack("<IIHHBi", 0, 0, 0, 0, 0, turn)
    padded = (len(data) + 3) & ~3
    header = BLOCK.pack(b"misc".ljust(16, b"\0"), 1, len(data),
                        sum(data) & 0xFFFFFFFF)
    return b"SaveVNLA" + header + data + b"\0" * (padded - len(data))


class HeadlessRunnerCTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix="headless-runner-c-")
        self.addCleanup(workspace.cleanup)
        root = Path(workspace.name)
        self.work = root / "work"
        self.work.mkdir()
        self.env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        self.specimens = {
            "fresh": self.make_build("vanilla", "original-c-borg",
                                     VANILLA_REVISION, VANILLA_REVISION, FAKE_GAME),
            "patched": self.make_build("patched", "patched-borg-c",
                                       HARNESS_REVISION, PATCHED_BASE, FAKE_GAME),
            "reject": self.make_build("reject", "original-c-borg",
                                      VANILLA_REVISION, VANILLA_REVISION, REJECT_GAME),
        }

    def make_build(self, name, borg_id, revision, upstream, game_source):
        build = self.work / f"{name}-build"
        game = build / "build" / "game"
        game.mkdir(parents=True)
        (build / "source").mkdir()
        binary = game / "angband"
        write_executable(binary, game_source.format(python=sys.executable))
        receipt = {
            "source_commit": revision,
            "harness_commit": HARNESS_REVISION,
            "source_provenance": {"kind": "local_checkout",
                                  "path": str(self.work / f"{name}-source")},
            "complete": True,
            "instrumented": True,
            "binary_sha256": sha_file(binary),
            "data_sha256": {},
            "tools_sha256": {
                "measure-native.py": sha_file(NATIVE / "measure-native.py"),
                "native-observer.c": sha_file(NATIVE / "native-observer.c"),
                "native-observer.h": sha_file(NATIVE / "native-observer.h"),
            },
            "compiler": "stub cc",
            "platform": "stub platform",
        }
        receipt_path = build / "build.json"
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
        specimen = self.work / f"{name}.json"
        engine = {"id": "angband", "revision": revision}
        if upstream and upstream != revision:
            engine["upstream_revision"] = upstream
        elif borg_id == "original-c-borg":
            engine["upstream_revision"] = upstream
        descriptor = {
            "schema": "angband-tooling/specimen/v1",
            "family": "c",
            "borg": {"id": borg_id, "revision": revision},
            "engine": engine,
            "adapter": ADAPTER,
            "build_dir": build.name,
            "build_receipt_sha256": sha_file(receipt_path),
        }
        specimen.write_text(json.dumps(descriptor, indent=2) + "\n")
        return specimen

    def command(self, specimen, *arguments, seed=42):
        return subprocess.run(
            [sys.executable, "-B", str(RUNNER), "--specimen",
             str(self.specimens[specimen]), "--seed", str(seed),
             "--timeout", "30", "--stall-timeout", "10", *arguments],
            cwd=self.work, env=self.env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )

    def attempt(self, result):
        attempt = Path(json.loads(result.stdout)["attempt_dir"])
        return attempt, json.loads((attempt / "manifest.json").read_text())

    def test_save_run_records_copy_tick_and_random_policy(self):
        save = self.work / "input.sav"
        raw = make_save(2000)
        save.write_bytes(raw)
        result = self.command(
            "fresh", "--borg", "original-c-borg", "--save", str(save),
            "--turn-cap", "2010", "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        attempt, manifest = self.attempt(result)
        self.assertEqual(save.read_bytes(), raw)
        copy = attempt / "input.save"
        self.assertEqual(copy.read_bytes(), raw)
        self.assertEqual(manifest["operation"], "save_run")
        self.assertEqual(manifest["tool"]["version"], "0.5.0")
        self.assertEqual(manifest["save"], {
            "format": "angband/native-vnla",
            "input": str(save.resolve()),
            "input_sha256": sha_bytes(raw),
            "copy": "input.save",
            "starting_tick": 2000,
        })
        self.assertEqual(manifest["random_state"], {
            "policy": "reseeded_from_seed",
            "applied_after_load": True,
        })
        self.assertEqual(manifest["outcome"]["start_tick"], 2000)
        self.assertEqual(manifest["outcome"]["final_tick"], 2010)
        self.assertEqual(manifest["outcome"]["status"], "turn_cap")
        self.assertEqual(manifest["artifacts"]["starting_save"], "input.save")
        native = json.loads((attempt / "native" / "result.json").read_text())
        self.assertEqual(native["starting_save_sha256"], sha_bytes(raw))
        self.assertEqual(native["environment"]["BORG_MEASURE_LOAD"], str(copy))
        self.assertEqual(native["random_state"]["policy"], "reseeded_from_seed")
        patched = self.command(
            "patched", "--borg", "patched-borg-c", "--save", str(save),
            "--turn-cap", "2010", "--output-dir", str(self.work / "patched"))
        self.assertEqual(patched.returncode, 0, patched.stdout + patched.stderr)
        _, patched_manifest = self.attempt(patched)
        self.assertEqual(patched_manifest["operation"], "save_run")
        self.assertEqual(patched_manifest["save"]["starting_tick"], 2000)

    def test_save_seed_changes_observation_but_not_input(self):
        save = self.work / "seed.sav"
        raw = make_save(5)
        save.write_bytes(raw)
        runs = []
        for seed in ("1", "2"):
            result = self.command(
                "fresh", "--borg", "original-c-borg", "--save", str(save),
                "--turn-cap", "8", "--output-dir", str(self.work / f"seed-{seed}"),
                seed=int(seed))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            attempt, manifest = self.attempt(result)
            native = json.loads((attempt / "native" / "result.json").read_text())
            runs.append((attempt, native["states"][0]["borg_rng"]))
        self.assertNotEqual(runs[0][1], runs[1][1])
        self.assertEqual(save.read_bytes(), raw)

    def test_fresh_run_is_unchanged(self):
        result = self.command(
            "fresh", "--borg", "original-c-borg", "--turn-cap", "50",
            "--output-dir", str(self.work / "fresh"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        attempt, manifest = self.attempt(result)
        self.assertEqual(manifest["operation"], "fresh_run")
        self.assertNotIn("save", manifest)
        self.assertNotIn("random_state", manifest)
        self.assertEqual(manifest["outcome"]["start_tick"], 1)
        self.assertEqual(manifest["outcome"]["final_tick"], 50)
        native = json.loads((attempt / "native" / "result.json").read_text())
        self.assertNotIn("BORG_MEASURE_LOAD", native["environment"])
        self.assertNotIn("random_state", native)

    def test_cap_at_or_before_start_tick_is_rejected_before_output(self):
        save = self.work / "late.sav"
        save.write_bytes(make_save(1010))
        for cap in ("1010", "1009"):
            output = self.work / f"reject-{cap}"
            result = self.command(
                "fresh", "--borg", "original-c-borg", "--save", str(save),
                "--turn-cap", cap, "--output-dir", str(output))
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertIn("--turn-cap", result.stderr)
            self.assertIn("starting tick 1010", result.stderr)
            self.assertIn("original-c-borg", result.stderr)
            self.assertIn(VANILLA_REVISION, result.stderr)
            self.assertFalse(output.exists())

    def test_damaged_or_incompatible_save_reports_build_and_reason(self):
        raw = make_save(3)
        bad_checksum = bytearray(raw)
        # Flip a byte in the misc payload without updating its checksum.
        bad_checksum[8 + 28] ^= 0x01
        bad_version = bytearray(raw)
        struct.pack_into("<I", bad_version, 8 + 16, 2)
        probes = {
            "header": (b"JPEG data, not a savefile", "header mismatch"),
            "truncated": (raw[:40], "truncated native save block"),
            "checksum": (bytes(bad_checksum), "checksum mismatch"),
            "version": (bytes(bad_version), "unsupported native save block"),
        }
        for name, (payload, reason) in probes.items():
            save = self.work / f"{name}.sav"
            save.write_bytes(payload)
            output = self.work / f"out-{name}"
            result = self.command(
                "fresh", "--borg", "original-c-borg", "--save", str(save),
                "--turn-cap", "50", "--output-dir", str(output))
            self.assertEqual(result.returncode, 2, name)
            self.assertIn("is incompatible with build original-c-borg", result.stderr)
            self.assertIn(VANILLA_REVISION, result.stderr)
            self.assertIn(reason, result.stderr)
            self.assertFalse(output.exists(), name)
            self.assertEqual(save.read_bytes(), payload)

    def test_missing_save_is_rejected_before_output(self):
        output = self.work / "missing-out"
        result = self.command(
            "fresh", "--borg", "original-c-borg",
            "--save", str(self.work / "absent.sav"),
            "--turn-cap", "50", "--output-dir", str(output))
        self.assertEqual(result.returncode, 2)
        self.assertIn("No such savefile", result.stderr)
        self.assertFalse(output.exists())

    def test_engine_load_rejection_is_reported_with_build_and_reason(self):
        save = self.work / "reject.sav"
        raw = make_save(3)
        save.write_bytes(raw)
        result = self.command(
            "reject", "--borg", "original-c-borg", "--save", str(save),
            "--turn-cap", "50", "--output-dir", str(self.work / "reject-out"))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        attempt, manifest = self.attempt(result)
        self.assertEqual(manifest["outcome"]["status"], "save_rejected")
        self.assertIn("Savefile is corrupted", manifest["error"])
        self.assertIn("original-c-borg", manifest["error"])
        self.assertIn(VANILLA_REVISION, manifest["error"])
        self.assertIn("Savefile is corrupted", manifest["save"]["rejection"])
        self.assertIn("rejected save", result.stderr)
        self.assertEqual(save.read_bytes(), raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
