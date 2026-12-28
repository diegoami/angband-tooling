"""Exercise headless-runner-rust synthetic start options with a stub harness."""

import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

COMPONENT = Path(__file__).resolve().parent
RUNNER = COMPONENT / "headless-runner-rust"

BORG_RS = {
    "borg": {"id": "borg-rs", "revision": "d75e17a5ae743114c9b745934d36721800216f45"},
    "engine": {"id": "angband", "revision": "5e6cd07565d145d8d5044d4c31536318ba38f785",
               "tree": "3ea7a65540064ba31fca43b12aee1b0d070b8f7f",
               "upstream_revision": "574b618c3bfec595f3503a58f8e488b1c4ae3a46"},
    "adapter": {"id": "borg-rs/borgh", "version": 1,
                "source": "https://github.com/diegoami/borg-rs",
                "revision": "d75e17a5ae743114c9b745934d36721800216f45",
                "entry_point": "harness/run.sh", "frontend": "borgh",
                "required_hook": "BORG_HARNESS with -exact-turns"},
    "schema": "angband-tooling/borg-rs-build/v1",
    "runtime": [("harness/run.sh", "HARNESS"), ("harness/supervise.py", ""),
                ("harness/borg.txt", "")],
    "data_dir": "source/angband/lib",
}
REBORN = {
    "borg": {"id": "borg-reborn-rs", "revision": "c75c62e6f7dc5275136cfbfb9799795eacf4baec"},
    "engine": {"id": "angband", "revision": "c75c62e6f7dc5275136cfbfb9799795eacf4baec",
               "tree": "061ad3b43f0c8766b426e4fd37cb384be575eb52",
               "upstream_revision": "574b618c3bfec595f3503a58f8e488b1c4ae3a46",
               "upstream_tree": "88b243a5eba440cef82007fd5a2c6477467a95f7"},
    "adapter": {"id": "borg-reborn-rs/borgh", "version": 1,
                "source": "https://github.com/diegoami/Parametrized-Borg",
                "revision": "c75c62e6f7dc5275136cfbfb9799795eacf4baec",
                "entry_point": "harness/run.sh", "frontend": "borgh",
                "required_hook": "BORG_HARNESS with -exact-turns"},
    "schema": "angband-tooling/borg-reborn-rs-build/v1",
    "runtime": [("harness/run.sh", "HARNESS"), ("harness/supervise.py", ""),
                ("harness/borg.txt", ""),
                ("harness/profiles/reborn-default.txt", "PROFILE"),
                ("harness/scary_monsters.txt", ""), ("Cargo.lock", "")],
    "data_dir": "engine/game/lib",
}

FAKE_HARNESS = """#!/usr/bin/env bash
set -euo pipefail
exec python3 - "$@" <<'PY'
import hashlib
import json
import os
from pathlib import Path
import sys

out = Path(sys.argv[1])
seed = int(sys.argv[2])
cap = int(sys.argv[5])
flags = sys.argv[6]
rest = sys.argv[7:]
assert rest[0] == "--"
extras = rest[1:]
for name in ("user", "save", "archive", "panic", "scores"):
    (out / name).mkdir(parents=True, exist_ok=True)
flag_list = [] if flags == "-" else flags.split(",")
loaded = False
start_depth = None
monsters = None
save_name = None
for flag in flag_list:
    if flag.startswith("save="):
        save_name = flag.split("=", 1)[1]
    elif flag.startswith("start-depth="):
        start_depth = int(flag.split("=", 1)[1])
    elif flag.startswith("start-monsters="):
        monsters = flag.split("=", 1)[1]
if save_name:
    data = (Path(os.environ["SAVE_ROOT"]) / save_name).read_bytes()
    (out / "save" / "input.save").write_bytes(data)
    loaded = True
record_sha = None
for index, arg in enumerate(extras):
    if arg == "-start-build":
        data = Path(extras[index + 1]).read_bytes()
        (out / "start.build").write_bytes(data)
        record_sha = hashlib.sha256(data).hexdigest()
core = os.environ.get("BORG_CORE")
profile = os.environ.get("BORG_PROFILE")
config = []
profile_name = None
profile_sha = None
if core:
    config.append("borg_core=%s" % core)
if profile:
    path = Path(profile)
    profile_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    profile_name = str(path).split("/source/", 1)[-1]
    config.extend(("profile=%s" % profile_name,
                   "profile_sha256=%s" % profile_sha))
(out / "config.txt").write_text("\\n".join(config) + ("\\n" if config else ""))
if profile_name:
    (out / "params.json").write_text(json.dumps({
        "profile": profile_name, "profile_sha256": profile_sha,
        "parameters": {"stub": 1},
    }))
(out / "keys.log").write_text("1 1 36 0\\n")
(out / "state.log").write_text("1 1,1 d0/0 hp20/20\\n")
(out / "states.log").write_text("STATE start turn=1\\n")
(out / "messages.log").write_text("")
summary = {
    "seed": seed, "race": "Human", "class": "Warrior",
    "stop_reason": "turns", "game_turns": cap, "dead": False,
    "keys": 1, "borg_decisions": 1, "player_turns": 1,
    "exact_turns": True, "loaded": loaded, "loaded_turn": 1 if loaded else None,
}
if start_depth is not None:
    summary.update(
        synthetic=True,
        synthetic_contract="borg-reborn-rs/synthetic-start@2",
        start_depth=start_depth, initial_depth=start_depth,
        start_build="record" if record_sha else "birth",
        dungeon_mode="one_way",
    )
    if record_sha:
        summary["start_build_sha256"] = record_sha
if monsters is not None:
    summary.update(start_monsters=monsters,
                   start_monsters_requested=2, start_monsters_placed=2)
(out / "summary.json").write_text(json.dumps(summary, indent=2) + "\\n")
binary = Path(os.environ["ANGBAND_BIN"])
binary_sha = hashlib.sha256(binary.read_bytes()).hexdigest()
process = {
    "status": "success", "engine_returncode": 0, "exit_code": 0,
    "executable_sha256_before": binary_sha,
    "executable_sha256_after": binary_sha,
    "last_observed_turn": None, "signal": None, "timed_out": False,
    "stalled": False, "stderr_tail": "",
}
(out / "process.json").write_text(json.dumps(process, indent=2) + "\\n")
(out / "invoked.json").write_text(json.dumps({
    "args": sys.argv[1:], "flags": flags, "extras": extras,
    "save_root": os.environ.get("SAVE_ROOT"),
    "core": core, "profile": profile,
}, indent=2) + "\\n")
PY
"""


def sha_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def sha_file(path):
    return sha_bytes(Path(path).read_bytes())


def write_executable(path, text):
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


class HeadlessRunnerRustTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix="headless-runner-rust-")
        self.addCleanup(workspace.cleanup)
        self.work = Path(workspace.name) / "work"
        self.work.mkdir()
        self.env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        self.specimens = {
            "borg-rs": self.make_build("borg-rs", BORG_RS),
            "borg-reborn-rs": self.make_build("reborn", REBORN),
        }

    def make_build(self, name, spec):
        build = self.work / f"{name}-build"
        source = build / "source"
        (build / "engine" / "game").mkdir(parents=True)
        data = build / spec["data_dir"]
        for directory in ("gamedata", "customize", "help", "screens"):
            (data / directory).mkdir(parents=True)
        (data / "gamedata" / "stub.txt").write_text("stub\n")
        executable = build / "engine" / "game" / "angband"
        write_executable(executable, "#!/bin/sh\nexit 0\n")
        for relative, content in spec["runtime"]:
            path = source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            if content == "HARNESS":
                write_executable(path, FAKE_HARNESS)
            elif content == "PROFILE":
                path.write_text("name = drift\n")
            else:
                path.write_text("stub\n")
        inventory_files = [build / "engine" / "game" / "angband"]
        inventory_files.extend(source / relative for relative, _ in spec["runtime"])
        for directory in ("gamedata", "customize", "help", "screens"):
            inventory_files.extend(
                path for path in (data / directory).rglob("*") if path.is_file())
        files = {
            str(path.relative_to(build)): sha_file(path)
            for path in sorted(inventory_files)
        }
        receipt = {
            "schema": spec["schema"], "complete": True,
            "borg": spec["borg"], "engine": spec["engine"],
            "adapter": spec["adapter"],
            "compiler": {"cc": "stub cc", "rustc": "stub rustc",
                         "cargo": "stub cargo", "cmake": "stub cmake"},
            "platform": "Linux stub",
            "source_provenance": {"kind": "local_checkout",
                                  "path": str(self.work / f"{name}-source")},
            "source_archive_sha256": "a" * 64, "cargo_lock_sha256": "b" * 64,
            "binary_sha256": files["engine/game/angband"],
            "files_sha256": files,
        }
        if spec is REBORN:
            receipt["c_argument_order"] = "rtl"
        receipt_path = build / "build.json"
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
        specimen = self.work / f"{name}.json"
        specimen.write_text(json.dumps({
            "schema": "angband-tooling/specimen/v1", "family": "rust",
            "borg": spec["borg"], "engine": spec["engine"],
            "adapter": spec["adapter"], "build_dir": build.name,
            "build_receipt_sha256": sha_file(receipt_path),
        }, indent=2) + "\n")
        return specimen

    def command(self, borg, *arguments, output):
        return subprocess.run(
            [sys.executable, "-B", str(RUNNER), "--borg", borg,
             "--specimen", str(self.specimens[borg]), "--seed", "42",
             "--turn-cap", "50", "--timeout", "30", "--stall-timeout", "10",
             "--output-dir", str(self.work / output), *arguments],
            cwd=self.work, env=self.env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )

    def attempt(self, result):
        attempt = Path(json.loads(result.stdout)["attempt_dir"])
        manifest = json.loads((attempt / "manifest.json").read_text())
        invoked = json.loads((attempt / "native" / "invoked.json").read_text())
        return attempt, manifest, invoked

    def test_borg_rs_save_run_records_synthetic_start(self):
        save = self.work / "input.sav"
        raw = b"SaveVNLA-stub-save"
        save.write_bytes(raw)
        result = self.command("borg-rs", "--save", str(save), output="borg-save")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        attempt, manifest, invoked = self.attempt(result)
        self.assertEqual(manifest["operation"], "synthetic_run")
        self.assertTrue(manifest["synthetic"])
        self.assertEqual(manifest["configuration"]["birth"], "character loaded from supplied save")
        self.assertEqual(manifest["tool"]["version"], "0.3.0")
        self.assertEqual(manifest["starting_conditions"]["save"], {
            "input": str(save.resolve()),
            "input_sha256": sha_bytes(raw),
            "copy": "input.save",
            "harness_copy": "native/save/input.save",
        })
        self.assertEqual(manifest["starting_conditions"]["observed"]["loaded"], True)
        self.assertEqual(manifest["starting_conditions"]["observed"]["loaded_turn"], 1)
        self.assertEqual(invoked["save_root"], str(attempt))
        self.assertIn("save=input.save", invoked["flags"].split(","))
        self.assertIn("-exact-turns", invoked["extras"])
        self.assertEqual((attempt / "input.save").read_bytes(), raw)
        self.assertEqual((attempt / "native/save/input.save").read_bytes(), raw)
        self.assertEqual(save.read_bytes(), raw)
        self.assertEqual(manifest["artifacts"]["starting_save"],
                         "native/save/input.save")
        self.assertEqual(manifest["outcome"]["status"], "turn_cap")

    def test_reborn_depth_and_monsters_run(self):
        result = self.command(
            "borg-reborn-rs", "--start-depth", "5", "--start-monsters",
            "floating_eye:2", output="reborn-depth")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        _, manifest, invoked = self.attempt(result)
        self.assertEqual(manifest["operation"], "synthetic_run")
        self.assertTrue(manifest["synthetic"])
        self.assertEqual(manifest["configuration"]["birth"], "synthetic birth at requested depth")
        conditions = manifest["starting_conditions"]
        self.assertEqual(conditions["start_depth"], 5)
        self.assertEqual(conditions["start_monsters"], "floating_eye:2")
        self.assertEqual(conditions["observed"]["start_monsters_placed"], 2)
        self.assertIn("exact", invoked["flags"].split(","))
        self.assertIn("start-depth=5", invoked["flags"].split(","))
        self.assertIn("start-monsters=floating_eye:2", invoked["flags"].split(","))
        self.assertEqual(manifest["outcome"]["status"], "turn_cap")

    def test_reborn_start_build_run_records_hash_and_copy(self):
        record = self.work / "character.build"
        raw = b"schema:borg-reborn-rs/character-build@1\nstub\n"
        record.write_bytes(raw)
        result = self.command(
            "borg-reborn-rs", "--start-depth", "5", "--start-build", str(record),
            output="reborn-record-out")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        attempt, manifest, invoked = self.attempt(result)
        self.assertEqual(manifest["configuration"]["birth"],
                         "synthetic character from supplied build record")
        conditions = manifest["starting_conditions"]
        self.assertEqual(conditions["start_build"], {
            "input": str(record.resolve()),
            "input_sha256": sha_bytes(raw),
            "copy": "start-build.record",
            "harness_copy": "native/start.build",
        })
        self.assertEqual(count := conditions["observed"]["start_build_sha256"],
                         sha_bytes(raw))
        self.assertEqual(manifest["artifacts"]["starting_build"],
                         "native/start.build")
        self.assertEqual((attempt / "start-build.record").read_bytes(), raw)
        self.assertEqual((attempt / "native/start.build").read_bytes(), raw)
        self.assertIn("-start-build", invoked["extras"])
        self.assertIn(str(attempt / "start-build.record"), invoked["extras"])
        self.assertEqual(record.read_bytes(), raw)

    def test_fresh_runs_have_no_synthetic_label(self):
        for borg, name in (("borg-rs", "fresh-borg"), ("borg-reborn-rs", "fresh-reborn")):
            result = self.command(borg, output=name)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            _, manifest, invoked = self.attempt(result)
            self.assertEqual(manifest["operation"], "fresh_run")
            self.assertNotIn("synthetic", manifest)
            self.assertNotIn("starting_conditions", manifest)
            self.assertEqual(manifest["configuration"]["birth"],
                             "fixed Human Warrior via borgh scripted native UI")
            if borg == "borg-rs":
                self.assertEqual(invoked["flags"], "-")
                self.assertIn("-exact-turns", invoked["extras"])
            else:
                self.assertEqual(invoked["flags"], "exact")

    def test_borg_rs_rejects_unsupported_synthetic_starts_before_output(self):
        record = self.work / "character.build"
        record.write_bytes(b"record")
        probes = (
            (["--start-depth", "5"], "--start-depth"),
            (["--start-depth", "5", "--start-monsters", "floating_eye:2"],
             "--start-monsters"),
            (["--start-depth", "5", "--start-build", str(record)], "--start-build"),
        )
        for arguments, option in probes:
            output = self.work / f"reject-{option.strip('-')}"
            result = self.command("borg-rs", *arguments, output=output.name)
            self.assertEqual(result.returncode, 2, arguments)
            self.assertIn("borg-rs does not support", result.stderr)
            self.assertIn(option, result.stderr)
            self.assertFalse(output.exists(), arguments)

    def test_start_option_validation_precedes_output(self):
        record = self.work / "character.build"
        record.write_bytes(b"record")
        symlink = self.work / "link.build"
        symlink.symlink_to(record)
        large = self.work / "large.build"
        large.write_bytes(b"x" * 16385)
        save = self.work / "input.sav"
        save.write_bytes(b"SaveVNLA-stub-save")
        empty_save = self.work / "empty.sav"
        empty_save.touch()
        probes = (
            (["--start-depth", "0"], "--start-depth must be 1..999"),
            (["--start-depth", "1000"], "--start-depth must be 1..999"),
            (["--start-build", str(record)], "--start-build requires --start-depth"),
            (["--start-monsters", "floating_eye:2"],
             "--start-monsters requires --start-depth or --save"),
            (["--start-depth", "5", "--start-monsters", "bad"],
             "--start-monsters must be"),
            (["--start-depth", "5", "--start-monsters", "floating_eye:101"],
             "COUNT 1..100"),
            (["--start-depth", "5", "--start-monsters", "floating_eye:2:41"],
             "DIST 1..40"),
            (["--start-depth", "5", "--start-build", str(self.work / "absent")],
             "--start-build requires a regular record file"),
            (["--start-depth", "5", "--start-build", str(symlink)],
             "--start-build requires a regular record file"),
            (["--start-depth", "5", "--start-build", str(large)],
             "record too large"),
            (["--save", str(self.work / "absent.sav")], "No such savefile"),
            (["--save", str(empty_save)], "Savefile is empty"),
            (["--save", str(save), "--start-depth", "5"],
             "--start-depth cannot be combined with --save"),
        )
        for index, (arguments, message) in enumerate(probes):
            output = self.work / f"invalid-{index}"
            result = self.command("borg-reborn-rs", *arguments, output=output.name)
            self.assertEqual(result.returncode, 2, arguments)
            self.assertIn(message, result.stderr)
            self.assertFalse(output.exists(), arguments)

    def test_native_path_length_preflight_covers_synthetic_inputs(self):
        save = self.work / "input.sav"
        save.write_bytes(b"SaveVNLA-stub-save")
        record = self.work / "character.build"
        record.write_bytes(b"record")
        probes = (
            (["--save", str(save)], "native/save/input.save"),
            (["--start-depth", "5", "--start-build", str(record)], "native/start.build"),
        )
        for arguments, native_path in probes:
            with self.subTest(native_path=native_path):
                parent = self.work / ("a" * 220)
                suffix = f"/attempt-12345678/{native_path}"
                remaining = 511 - len(os.fsencode(parent)) - len(suffix) - 1
                output = parent / ("b" * remaining)
                self.assertEqual(len(os.fsencode(output)) + len(suffix), 511)
                self.assertLess(len(os.fsencode(output / "attempt-12345678/native/archive")), 511)
                result = self.command("borg-reborn-rs", *arguments, output=output)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(f"Choose a shorter native path without '=': {output}{suffix}",
                              result.stderr)
                self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
