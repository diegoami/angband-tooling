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
import time
import unittest

COMPONENT = Path(__file__).resolve().parent
RUNNER = COMPONENT / "headless-runner-c"
NATIVE = COMPONENT / "native"
FIXTURES = COMPONENT / "fixtures"
VANILLA_REVISION = "c14fa18b0c94c29904ce834f243a5d2af1152935"
HARNESS_REVISION = "cc4c3e43aa0a863ad2fc4adab8f930277d181900"
PATCHED_BASE = "574b618c3bfec595f3503a58f8e488b1c4ae3a46"
OLD_HARNESS_HASH = "5987fd58d5a8fb5d65735ad28836bfbcb48667cbc67332970f5e1a3810eb6e7e"
OLD_OBSERVER_HASHES = {
    "native-observer.c": "a601054b156076d43cb47d62a27a6040ab02e23b5d78875d93e163496665e900",
    "native-observer.h": "14a5f4576ae19203e482b6fb26d7b38ace0f3d06c54c0cc9f53ee0a60d74043a",
}
FRAME_FORMAT = "angband-tooling/legacy-c-frames/v1"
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
frames = os.environ.get("BORG_RECORD_FRAMES")
if frames:
    Path(frames).write_text('{{"frame": 1}}\\n')
sys.exit(0)
"""

REJECT_GAME = """#!{python}
import os
from pathlib import Path
import sys

out = Path(os.environ["BORG_MEASURE_DIR"])
(out / "trace.txt").write_text(
    "INITSTATUS Savefile is corrupted -- incorrect file header.\\n")
(out / "terminal.log").write_text("angband: Broken savefile\\n")
sys.exit(0)
"""

CRASH_GAME = """#!{python}
import sys
sys.exit(3)
"""

TIMEOUT_GAME = """#!{python}
import time
time.sleep(5)
"""

SLOW_GAME = """#!{python}
import os
from pathlib import Path
import struct
import sys
import time

out = Path(os.environ["BORG_MEASURE_DIR"])
cap = int(os.environ["BORG_MEASURE_CAP"])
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
(out / "started").write_text("")
time.sleep(0.6)
(out / "trace.txt").write_text(
    "STATE start turn=%d decisions=0\\nSTATE turn_cap turn=%d decisions=1\\n"
    % (start, cap))
sys.exit(0)
"""

MUTATE_GAME = """#!{python}
import os
from pathlib import Path
import struct
import sys

out = Path(os.environ["BORG_MEASURE_DIR"])
cap = int(os.environ["BORG_MEASURE_CAP"])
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
with open(load, "ab") as stream:
    stream.write(b"changed")
(out / "trace.txt").write_text(
    "STATE start turn=%d decisions=0\\nSTATE turn_cap turn=%d decisions=1\\n"
    % (start, cap))
sys.exit(0)
"""


def sha_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def sha_file(path):
    return sha_bytes(Path(path).read_bytes())


def write_executable(path, text):
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def misc_data(turn):
    return struct.pack("<IIHHBi", 0, 0, 0, 0, 0, turn)


def make_save_blocks(blocks, magic=b"SaveVNLA"):
    raw = bytearray(magic)
    for name, version, data in blocks:
        raw += BLOCK.pack(name.encode().ljust(16, b"\0"), version, len(data),
                          sum(data) & 0xFFFFFFFF)
        raw += data
        raw += b"\0" * (((len(data) + 3) & ~3) - len(data))
    return bytes(raw)


def make_save(turn):
    return make_save_blocks([("misc", 1, misc_data(turn))])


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
            "crash": self.make_build("crash", "original-c-borg",
                                     VANILLA_REVISION, VANILLA_REVISION, CRASH_GAME),
            "slow": self.make_build("slow", "original-c-borg",
                                    VANILLA_REVISION, VANILLA_REVISION, SLOW_GAME),
            "timeout": self.make_build("timeout", "original-c-borg",
                                       VANILLA_REVISION, VANILLA_REVISION, TIMEOUT_GAME),
            "mutate": self.make_build("mutate", "original-c-borg",
                                      VANILLA_REVISION, VANILLA_REVISION, MUTATE_GAME),
            "record": self.make_build("record", "patched-borg-c",
                                      HARNESS_REVISION, PATCHED_BASE, FAKE_GAME,
                                      record=True),
            "legacy": self.make_build("legacy", "original-c-borg",
                                      VANILLA_REVISION, VANILLA_REVISION, FAKE_GAME,
                                      old_receipt=True),
        }

    def make_build(self, name, borg_id, revision, upstream, game_source,
                   record=False, old_receipt=False):
        build = self.work / f"{name}-build"
        game = build / "build" / "game"
        game.mkdir(parents=True)
        (build / "source").mkdir()
        binary = game / "angband"
        write_executable(binary, game_source.format(python=sys.executable))
        if old_receipt:
            tools = {"measure-native.py": OLD_HARNESS_HASH,
                     **OLD_OBSERVER_HASHES}
        else:
            tools = {
                "measure-native.py": sha_file(NATIVE / "measure-native.py"),
                "native-observer.c": sha_file(NATIVE / "native-observer.c"),
                "native-observer.h": sha_file(NATIVE / "native-observer.h"),
                **{name: sha_file(NATIVE / name)
                   for name in ("terminal-recorder.c", "terminal-recorder.h")},
            }
        receipt = {
            "source_commit": revision,
            "harness_commit": HARNESS_REVISION,
            "source_provenance": {"kind": "local_checkout",
                                  "path": str(self.work / f"{name}-source")},
            "complete": True,
            "instrumented": True,
            "binary_sha256": sha_file(binary),
            "data_sha256": {},
            "tools_sha256": {key: value for key, value in tools.items()
                             if old_receipt or not key.startswith("terminal-")},
            "compiler": "stub cc",
            "platform": "stub platform",
        }
        if record:
            receipt["terminal_frame_format"] = FRAME_FORMAT
            receipt["tools_sha256"].update({
                name: sha_file(NATIVE / name)
                for name in ("terminal-recorder.c", "terminal-recorder.h")
            })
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

    def command_arguments(self, specimen, *arguments, seed=42, timeout=30,
                          stall=10):
        return [sys.executable, "-B", str(RUNNER), "--specimen",
                str(self.specimens[specimen]), "--seed", str(seed),
                "--timeout", str(timeout), "--stall-timeout", str(stall),
                *arguments]

    def command(self, specimen, *arguments, seed=42, timeout=30, stall=10):
        return subprocess.run(
            self.command_arguments(specimen, *arguments, seed=seed,
                                   timeout=timeout, stall=stall),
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

    def test_real_save_fixture_and_runtime_tick_cross_check(self):
        fixture = FIXTURES / "killpower662-cross.sav"
        raw = fixture.read_bytes()
        self.assertEqual(sha_bytes(raw),
                         "7c2403313dd12d484968d5894c89bd4805f7861a5fecdeffec8a1e1cfb5f1935")
        saved = self.work / "fixture.sav"
        saved.write_bytes(raw)
        result = self.command(
            "fresh", "--borg", "original-c-borg", "--save", str(saved),
            "--turn-cap", "50", "--output-dir", str(self.work / "fixture-out"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        _, manifest = self.attempt(result)
        self.assertEqual(manifest["save"]["starting_tick"], 1)
        self.assertEqual(manifest["outcome"]["start_tick"], 1)
        self.assertEqual(manifest["outcome"]["final_tick"], 50)
        self.assertEqual(saved.read_bytes(), raw)
        self.assertEqual(fixture.read_bytes(), raw)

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
        # The stub copies BORG_MEASURE_SEED into its trace, so this checks the
        # driver passes the seed; the real-engine reseed is qualification evidence.
        self.assertNotEqual(runs[0][1], runs[1][1])
        self.assertEqual(save.read_bytes(), raw)

    def test_save_rng_policy_is_opt_in(self):
        save = self.work / "keep-rng.sav"
        save.write_bytes(make_save(5))
        result = self.command(
            "fresh", "--borg", "original-c-borg", "--save", str(save), "--keep-save-rng",
            "--turn-cap", "8", "--output-dir", str(self.work / "keep-rng"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        attempt, manifest = self.attempt(result)
        self.assertEqual(manifest["random_state"], {
            "policy": "preserve_loaded_engine_rng", "applied_after_load": False,
        })
        native = json.loads((attempt / "native" / "result.json").read_text())
        self.assertEqual(native["environment"]["BORG_MEASURE_KEEP_SAVE_RNG"], "1")
        self.assertEqual(native["random_state"]["policy"], "preserve_loaded_engine_rng")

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
        bad_checksum[8 + 28] ^= 0x01
        bad_version = bytearray(raw)
        struct.pack_into("<I", bad_version, 8 + 16, 2)
        probes = {
            "header": (b"JPEG data, not a savefile", "header mismatch"),
            "truncated": (raw[:40], "truncated native save block"),
            "checksum": (bytes(bad_checksum), "checksum mismatch"),
            "version": (bytes(bad_version), "unsupported native save block"),
            "unknown-block": (make_save_blocks([
                ("misc", 1, misc_data(3)), ("future", 1, b"x")]),
                "unsupported native save block 'future'"),
            "empty-block": (make_save_blocks([
                ("misc", 1, misc_data(3)), ("traps", 1, b"")]),
                "empty native save block 'traps'"),
            "missing-misc": (make_save_blocks([
                ("description", 1, b"\0")]), "has no misc block"),
            "duplicate-misc": (make_save_blocks([
                ("misc", 1, misc_data(3)), ("misc", 1, misc_data(99))]),
                "duplicate native save block 'misc'"),
            "negative-tick": (make_save_blocks([
                ("misc", 1, misc_data(-4))]), "invalid native save starting tick"),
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
        self.assertIn("Savefile is corrupted -- incorrect file header.",
                      manifest["error"])
        self.assertIn("original-c-borg", manifest["error"])
        self.assertIn(VANILLA_REVISION, manifest["error"])
        self.assertIn("Savefile is corrupted", manifest["save"]["rejection"])
        self.assertIn("rejected save", result.stderr)
        self.assertEqual(save.read_bytes(), raw)

    def test_no_states_failure_is_not_misreported_as_rejection(self):
        save = self.work / "failure.sav"
        save.write_bytes(make_save(3))
        crash = self.command(
            "crash", "--borg", "original-c-borg", "--save", str(save),
            "--turn-cap", "50", "--output-dir", str(self.work / "crash-out"))
        self.assertEqual(crash.returncode, 1, crash.stdout + crash.stderr)
        _, manifest = self.attempt(crash)
        self.assertEqual(manifest["outcome"]["status"], "harness_failure")
        self.assertNotIn("rejection", manifest["save"])
        slow = self.command(
            "timeout", "--borg", "original-c-borg", "--save", str(save),
            "--turn-cap", "50", "--output-dir", str(self.work / "slow-out"),
            timeout=1, stall=10)
        self.assertEqual(slow.returncode, 1, slow.stdout + slow.stderr)
        _, slow_manifest = self.attempt(slow)
        self.assertEqual(slow_manifest["outcome"]["status"], "wall_timeout")
        self.assertNotIn("rejection", slow_manifest["save"])

    def test_harness_preflight_failure_surfaces_native_error(self):
        save = self.work / "preflight.sav"
        save.write_bytes(make_save(3))
        binary = self.work / "vanilla-build" / "build" / "game" / "angband"
        binary.write_bytes(binary.read_bytes() + b"tampered")
        result = self.command(
            "fresh", "--borg", "original-c-borg", "--save", str(save),
            "--turn-cap", "50", "--output-dir", str(self.work / "preflight-out"))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        _, manifest = self.attempt(result)
        self.assertEqual(manifest["outcome"]["status"], "harness_failure")
        self.assertEqual(manifest["native_phase"], "preflight")
        self.assertIn("Binary no longer matches build manifest",
                      manifest["error"])
        self.assertNotIn("rejection", manifest["save"])

    def test_changed_save_copy_fails_the_run(self):
        save = self.work / "mutate.sav"
        raw = make_save(3)
        save.write_bytes(raw)
        result = self.command(
            "mutate", "--borg", "original-c-borg", "--save", str(save),
            "--turn-cap", "50", "--output-dir", str(self.work / "mutate-out"))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        attempt, manifest = self.attempt(result)
        self.assertEqual(manifest["outcome"]["status"], "save_changed")
        self.assertIn("The starting save copy changed during the run",
                      manifest["error"])
        self.assertEqual(save.read_bytes(), raw)
        self.assertNotEqual((attempt / "input.save").read_bytes(), raw)
        self.assertIn("save copy changed", result.stderr)

    def test_changed_input_save_fails_the_run(self):
        save = self.work / "changed.sav"
        raw = make_save(3)
        save.write_bytes(raw)
        output = self.work / "changed-out"
        process = subprocess.Popen(
            self.command_arguments(
                "slow", "--borg", "original-c-borg", "--save", str(save),
                "--turn-cap", "50", "--output-dir", str(output)),
            cwd=self.work, env=self.env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        started = None
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            started = next(output.glob("attempt-*/native/started"), None)
            if started:
                break
            time.sleep(0.01)
        self.assertIsNotNone(started)
        save.write_bytes(make_save(5))
        stdout, stderr = process.communicate(timeout=10)
        self.assertEqual(process.returncode, 1, stdout + stderr)
        manifest = json.loads((started.parent.parent / "manifest.json").read_text())
        self.assertEqual(manifest["outcome"]["status"], "save_changed")
        self.assertIn("The input save changed during the run", manifest["error"])
        self.assertIn("input save changed", stderr)

    def test_save_with_record_keeps_record_operation(self):
        save = self.work / "record.sav"
        raw = make_save(2)
        save.write_bytes(raw)
        result = self.command(
            "record", "--borg", "patched-borg-c", "--record", "--save", str(save),
            "--turn-cap", "10", "--output-dir", str(self.work / "record-out"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        attempt, manifest = self.attempt(result)
        self.assertEqual(manifest["operation"], "record")
        self.assertEqual(manifest["recording"]["frame_format"], FRAME_FORMAT)
        self.assertEqual(manifest["save"]["starting_tick"], 2)
        self.assertEqual(manifest["random_state"]["policy"], "reseeded_from_seed")
        self.assertEqual(manifest["outcome"]["status"], "turn_cap")
        self.assertEqual(manifest["artifacts"]["terminal_frames"],
                         "native/frames.jsonl")
        self.assertEqual(manifest["artifacts"]["starting_save"], "input.save")
        self.assertEqual(save.read_bytes(), raw)

    def test_legacy_specimen_allows_fresh_run_but_refuses_save_run(self):
        fresh = self.command(
            "legacy", "--borg", "original-c-borg", "--turn-cap", "50",
            "--output-dir", str(self.work / "legacy-fresh"))
        self.assertEqual(fresh.returncode, 0, fresh.stdout + fresh.stderr)
        _, manifest = self.attempt(fresh)
        self.assertEqual(manifest["operation"], "fresh_run")
        save = self.work / "legacy.sav"
        save.write_bytes(make_save(3))
        output = self.work / "legacy-save"
        result = self.command(
            "legacy", "--borg", "original-c-borg", "--save", str(save),
            "--turn-cap", "50", "--output-dir", str(output))
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("predates the 0.5.0 save-run observer", result.stderr)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
