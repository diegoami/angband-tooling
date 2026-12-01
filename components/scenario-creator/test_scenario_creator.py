"""Exercise the scenario creator's public commands without a game build."""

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
FIXTURES = COMPONENT / "fixtures"
SAVEGEN_STUB = """#!/bin/sh
printf 'stub savegen: starting...\\n'
mkdir -p "$SCENARIO_PROFILE/save"
printf 'SaveVNLA-stub-%s' "$SCENARIO_MODE" > "$SCENARIO_PROFILE/save/$SCENARIO_SAVE"
printf 'stub savegen finished: 1/1 passed\\n'
"""
SAVEPLAY_STUB = """#!/bin/sh
label=$(printf '%s' "$SCENARIO_PROFILE" | sed 's#.*/observers/\\([^/]*\\)/.*#\\1#')
save="$SCENARIO_PROFILE/save/$SCENARIO_SAVE"
if grep -q setupfail "$save"; then
    printf 'SETUPFAIL player=(3,12)\\n'
    exit 1
fi
if ! grep -q stub "$save"; then
    printf 'SETUPFAIL load\\n'
    exit 1
fi
printf 'LOADED mode=%s save=%s\\n' "$SCENARIO_MODE" "$SCENARIO_SAVE"
if [ "$SCENARIO_MODE" = alpha ]; then
    printf 'OUTCOME state=%s\\n' "$label"
    if [ "$label" = base ]; then printf 'x finished: 0/1 passed\\n';
    else printf 'x finished: 1/1 passed\\n'; fi
else
    printf 'OUTCOME state=control\\n'
    printf 'x finished: 1/1 passed\\n'
fi
"""
CMAKE_STUB = """#!/bin/sh
exit 0
"""


def write_executable(path, text):
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def scenario_with_cases(cases, identical=None, builds=None):
    return {
        "schema": "angband-tooling/scenario/v1",
        "name": "stub-scenario",
        "issue": "https://example.invalid/issue/1",
        "repositories": {"patched-borg-c": "https://github.com/diegoami/patched-borg-c"},
        "builds": builds or {
            "base": {"repository": "patched-borg-c",
                     "revision": "490e8aca0e194484863f4d799c7e373a167606ba"},
            "fix": {"repository": "patched-borg-c",
                    "revision": "8f4ea49e8bc783f41a8b859b893afd1437036946"},
        },
        "generator": "base",
        "borg_config": "borg.txt",
        "cases": json.loads(json.dumps(cases)),
        "identical_logs": identical or [],
    }


STUB_CASES = {
    "alpha": {"save": "stub-alpha.sav", "expect": {
        "base": {"passed": 0, "matches": ["^OUTCOME state=base$"]},
        "fix": {"passed": 1, "matches": ["^OUTCOME state=fix$"]},
    }},
    "beta": {"save": "stub-beta.sav", "expect": {
        "base": {"passed": 1, "matches": ["^OUTCOME state=control$"]},
        "fix": {"passed": 1, "matches": ["^OUTCOME state=control$"]},
    }},
}


class ScenarioCreatorTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix="scenario-creator-")
        self.addCleanup(workspace.cleanup)
        root = Path(workspace.name)
        self.toolkit = root / "toolkit" / "components" / "scenario-creator"
        self.toolkit.parent.mkdir(parents=True)
        shutil.copytree(COMPONENT, self.toolkit)
        self.toolkit.parent.chmod(0o555)
        self.addCleanup(self.toolkit.parent.chmod, 0o755)
        self.unrelated = root / "unrelated"
        self.bin_dir = root / "bin"
        self.unrelated.mkdir()
        self.bin_dir.mkdir()
        write_executable(self.bin_dir / "cmake", CMAKE_STUB)
        # No flock on PATH: the runner takes its lock with fcntl, so the
        # comparison path must not need the external binary.
        self.scratch = root / "scratch"
        self.scratch.mkdir()
        self.runner = self.toolkit / "scenario-creator"
        self.env = dict(os.environ, PATH=str(self.bin_dir), TMPDIR=str(self.scratch),
                        PYTHONDONTWRITEBYTECODE="1")
        self.work = root / "work"
        self.scenario = self.make_stub_scenario()
        self.base_build = self.make_stub_build("base", "patched-borg-c",
                                               "490e8aca0e194484863f4d799c7e373a167606ba")
        self.fix_build = self.make_stub_build("fix", "patched-borg-c",
                                              "8f4ea49e8bc783f41a8b859b893afd1437036946")

    def command(self, *arguments, cwd=None):
        return subprocess.run(
            [sys.executable, str(self.runner), *arguments],
            cwd=cwd or self.unrelated, env=self.env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )

    def make_stub_scenario(self, manifest=None):
        scenario = self.work / "stub-scenario"
        scenario.mkdir(parents=True, exist_ok=True)
        for name in ("savegen.c", "saveplay.c", "borg.txt"):
            shutil.copyfile(FIXTURES / "killpower-662" / name, scenario / name)
        (scenario / "scenario.json").write_text(
            json.dumps(manifest or scenario_with_cases(STUB_CASES,
                                                        [["base", "fix", "beta"]]), indent=2) + "\n")
        return scenario

    def make_stub_build(self, label, repository, revision):
        build = self.work / f"{label}-build"
        game = build / "build" / "game"
        fixture = build / "build" / "fixture"
        game.mkdir(parents=True)
        fixture.mkdir()
        (game / "angband").write_text(f"stub game binary for {label}\n")
        for name, stub in (("scenario-savegen", SAVEGEN_STUB),
                           ("scenario-saveplay", SAVEPLAY_STUB)):
            write_executable(game / name, stub)
        source = build / "source"
        (source / "src" / "borg").mkdir(parents=True)
        (source / "CMakeLists.txt").write_text("# stub exported project\n")
        (source / "src" / "main.c").write_text("/* stub engine source */\n")
        (source / "src" / "borg" / "borg.c").write_text("/* stub borg source */\n")
        import hashlib
        receipt = {
            "schema": "angband-tooling/scenario-build/v1",
            "source_repository": {"id": repository,
                                  "url": "https://example.invalid/repo"},
            "source_commit": revision,
            "source_provenance": {"kind": "local_checkout", "path": str(build)},
            "binaries_sha256": {"angband": hashlib.sha256(
                (game / "angband").read_bytes()).hexdigest()},
            "fixture_binaries_sha256": {},
            "data_sha256": {},
            "source_sha256": {
                str(path.relative_to(source)): hashlib.sha256(
                    path.read_bytes()).hexdigest()
                for path in sorted(source.rglob("*")) if path.is_file()
            },
            "compiler": "stub cc",
            "platform": "stub platform",
            "complete": True,
        }
        (build / "build.json").write_text(json.dumps(receipt, indent=2) + "\n")
        return build

    def run_stub(self, *extra, scenario=None):
        return self.command(
            "run", "--scenario", str(scenario or self.scenario),
            "--build", f"base={self.base_build}", "--build", f"fix={self.fix_build}",
            "--output-dir", str(self.work / "results"), *extra)

    def attempt_result(self, result, line=-1):
        path = Path(result.stdout.strip().splitlines()[line]
                    .removeprefix("Result ").strip())
        return json.loads(path.read_text())

    def test_version(self):
        result = self.command("--version")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0.2.0", result.stdout)

    def test_run_compares_stub_builds(self):
        result = self.run_stub()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("base/alpha: OK", result.stdout)
        self.assertIn("fix/alpha: OK", result.stdout)
        self.assertIn("base/fix/beta: byte-identical", result.stdout)
        receipt = self.attempt_result(result)
        self.assertEqual(receipt["schema"], "angband-tooling/scenario-result/v1")
        self.assertTrue(receipt["ok"])
        self.assertEqual(receipt["operation"], "scenario_comparison")
        self.assertEqual(receipt["scenario"]["name"], "stub-scenario")
        self.assertEqual(receipt["generator"], "base")
        self.assertEqual(set(receipt["builds"]), {"base", "fix"})
        for label in ("base", "fix"):
            self.assertEqual(receipt["builds"][label]["borg"]["id"], "patched-borg-c")
            self.assertEqual(receipt["builds"][label]["engine"]["id"], "angband")
        self.assertEqual(receipt["saves"]["alpha"]["generator_build"], "base")
        self.assertTrue(receipt["saves"]["alpha"]["sha256"])
        self.assertTrue(receipt["observations"]["alpha"]["base"]["ok"])
        self.assertFalse(receipt["observations"]["alpha"]["base"]["summary_ok"]
                         is False)
        self.assertTrue(receipt["comparisons"][0]["identical"])
        # The observer works on disposable copies: the original save is intact.
        attempt = Path(result.stdout.strip().splitlines()[-1]
                       .removeprefix("Result ").strip()).parent
        original = (attempt / "generated" / "save" / "stub-alpha.sav").read_bytes()
        copy = (attempt / "observers" / "base" / "alpha" / "save" / "stub-alpha.sav")
        self.assertEqual(copy.read_bytes(), original)

    def test_run_creates_unique_attempts(self):
        first = self.run_stub()
        second = self.run_stub()
        self.assertEqual(first.returncode, 0)
        self.assertEqual(second.returncode, 0)
        results = sorted((self.work / "results").glob("attempt-*"))
        self.assertEqual(len(results), 2)

    def test_concurrent_runs_share_the_build_pair(self):
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(self.run_stub) for _ in range(2)]
            results = [future.result() for future in futures]
        for result in results:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipts = [self.attempt_result(result) for result in results]
        # Each run refreshed and observed with its own fixture copy under
        # the shared lock, and recorded its own unique attempt.
        self.assertEqual(len({r["attempt"] for r in receipts}), 2)
        for receipt in receipts:
            self.assertTrue(receipt["ok"])
            self.assertEqual(
                receipt["builds"]["base"]["fixture_sources_sha256"]["saveplay.c"],
                receipt["builds"]["fix"]["fixture_sources_sha256"]["saveplay.c"])

    def test_run_case_filter(self):
        result = self.run_stub("--case", "alpha")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("base/alpha: OK", result.stdout)
        self.assertNotIn("beta", result.stdout)

    def test_run_rejects_unknown_case(self):
        result = self.run_stub("--case", "nope")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown case 'nope'", result.stderr)
        self.assertFalse((self.work / "results").exists())

    def test_run_rejects_missing_build(self):
        result = self.command("run", "--scenario", str(self.scenario),
                              "--build", f"base={self.base_build}",
                              "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("Missing builds", result.stderr)

    def test_run_rejects_unknown_build_label(self):
        result = self.command("run", "--scenario", str(self.scenario),
                              "--build", "zero=/nowhere",
                              "--build", f"fix={self.fix_build}",
                              "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("declares builds", result.stderr)

    def test_run_rejects_incompatible_repository(self):
        vanilla = self.make_stub_build("vanilla", "angband",
                                       "c14fa18b0c94c29904ce834f243a5d2af1152935")
        result = self.command(
            "run", "--scenario", str(self.scenario),
            "--build", f"base={vanilla}", "--build", f"fix={self.fix_build}",
            "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("incompatible with this scenario", result.stderr)
        self.assertIn("'angband'", result.stderr)
        self.assertIn("pins 'patched-borg-c'", result.stderr)
        self.assertFalse((self.work / "results").exists())

    def test_run_rejects_unpinned_revision(self):
        other = self.make_stub_build("other", "patched-borg-c", "c" * 40)
        result = self.command(
            "run", "--scenario", str(self.scenario),
            "--build", f"base={other}", "--build", f"fix={self.fix_build}",
            "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("incompatible with this scenario", result.stderr)
        self.assertIn("pins 490e8aca0", result.stderr)
        self.assertFalse((self.work / "results").exists())

    def test_run_rejects_missing_receipt(self):
        empty = self.work / "empty-build"
        empty.mkdir()
        result = self.command(
            "run", "--scenario", str(self.scenario),
            "--build", f"base={empty}", "--build", f"fix={self.fix_build}",
            "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("is not a scenario-creator build", result.stderr)

    def test_run_rejects_incomplete_receipt(self):
        receipt = json.loads((self.fix_build / "build.json").read_text())
        receipt["complete"] = False
        (self.fix_build / "build.json").write_text(json.dumps(receipt) + "\n")
        result = self.run_stub()
        self.assertEqual(result.returncode, 2)
        self.assertIn("does not describe a complete scenario build", result.stderr)

    def test_run_reports_expectation_mismatch(self):
        cases = json.loads(json.dumps(STUB_CASES))
        cases["alpha"]["expect"]["fix"]["matches"] = ["^OUTCOME state=other$"]
        scenario = self.make_stub_scenario(scenario_with_cases(cases))
        result = self.run_stub(scenario=scenario)
        self.assertEqual(result.returncode, 1)
        self.assertIn("fix/alpha: FAIL", result.stdout)
        receipt = self.attempt_result(result)
        self.assertFalse(receipt["ok"])
        self.assertIn("^OUTCOME state=other$",
                      receipt["observations"]["alpha"]["fix"]["missing_patterns"])

    def test_bundled_fixture_manifest_loads(self):
        result = self.command("run", "--scenario", "killpower-662",
                              "--build", f"base={self.base_build}",
                              "--build", f"fix={self.fix_build}",
                              "--case", "nope", "--output-dir",
                              str(self.work / "results"))
        # The bundled manifest is valid (the stub builds are not, but the
        # case error proves the fixture parsed and its cases were read).
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown case 'nope'", result.stderr)
        self.assertIn("cross", result.stderr)

    def test_observe_rejects_non_savefile(self):
        bogus = self.work / "not-a-save.sav"
        bogus.write_bytes(b"JPEG data, not a savefile")
        result = self.command(
            "observe", "--scenario", str(self.scenario),
            "--build", f"fix={self.fix_build}", "--mode", "alpha", "--save", str(bogus),
            "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("not an Angband savefile", result.stderr)
        self.assertFalse((self.work / "results").exists())

    def test_observe_rejects_unknown_mode(self):
        save = self.work / "some.sav"
        save.write_bytes(b"SaveVNLA")
        result = self.command(
            "observe", "--scenario", str(self.scenario),
            "--build", f"fix={self.fix_build}", "--mode", "nope", "--save", str(save),
            "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown mode 'nope'", result.stderr)

    def test_observe_rejects_missing_save(self):
        result = self.command(
            "observe", "--scenario", str(self.scenario),
            "--build", f"fix={self.fix_build}", "--mode", "alpha",
            "--save", str(self.work / "absent.sav"),
            "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("No such savefile", result.stderr)

    def test_observe_reports_load_rejection(self):
        save = self.work / "broken.sav"
        save.write_bytes(b"SaveVNLA\x00broken bytes")
        result = self.command(
            "observe", "--scenario", str(self.scenario),
            "--build", f"fix={self.fix_build}", "--mode", "alpha", "--save", str(save),
            "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("rejected the save", result.stderr)
        receipt = self.attempt_result(result, line=0)
        self.assertTrue(receipt["load_rejected"])
        self.assertFalse(receipt["loaded"])
        self.assertEqual(receipt["setup_failure"], "load")
        self.assertTrue(receipt["save_copy_unchanged"])
        self.assertEqual(save.read_bytes(), b"SaveVNLA\x00broken bytes")

    def test_observe_reports_setup_failure_separately(self):
        save = self.work / "setupfail.sav"
        save.write_bytes(b"SaveVNLA-stub-setupfail")
        result = self.command(
            "observe", "--scenario", str(self.scenario),
            "--build", f"fix={self.fix_build}", "--mode", "alpha", "--save", str(save),
            "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("could not set up", result.stderr)
        self.assertNotIn("rejected the save", result.stderr)
        receipt = self.attempt_result(result, line=0)
        self.assertEqual(receipt["setup_failure"], "player=(3,12)")
        self.assertFalse(receipt["load_rejected"])
        self.assertFalse(receipt["loaded"])

    def test_observe_runs_stub_observer(self):
        save = self.work / "good.sav"
        save.write_bytes(b"SaveVNLA-stub-good")
        result = self.command(
            "observe", "--scenario", str(self.scenario),
            "--build", f"fix={self.fix_build}", "--mode", "alpha", "--save", str(save),
            "--output-dir", str(self.work / "results"))
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = self.attempt_result(result, line=0)
        self.assertTrue(receipt["loaded"])
        self.assertEqual(receipt["build"]["borg"]["id"], "patched-borg-c")
        self.assertEqual(save.read_bytes(), b"SaveVNLA-stub-good")
        # The observation records the same evidence identity as a comparison.
        self.assertIn("scenario-saveplay", receipt["build"]["observer_binaries_sha256"])
        self.assertIn("saveplay.c", receipt["build"]["fixture_sources_sha256"])
        self.assertIn("savegen.c", receipt["scenario"]["sources_sha256"])

    def test_run_rejects_tampered_source_tree(self):
        borg_source = self.base_build / "source" / "src" / "borg" / "borg.c"
        borg_source.write_text("/* edited after prepare */\n")
        result = self.run_stub()
        self.assertEqual(result.returncode, 2)
        self.assertIn("changed since prepare", result.stderr)
        self.assertIn("compile from this tree", result.stderr)
        self.assertFalse((self.work / "results").exists())

    def test_run_records_engine_upstream_from_manifest(self):
        manifest = scenario_with_cases(STUB_CASES, [["base", "fix", "beta"]])
        manifest["builds"]["fix"]["upstream_revision"] = (
            "c14fa18b0c94c29904ce834f243a5d2af1152935")
        result = self.run_stub(scenario=self.make_stub_scenario(manifest))
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = self.attempt_result(result)
        self.assertEqual(receipt["builds"]["fix"]["engine"]["upstream_revision"],
                         "c14fa18b0c94c29904ce834f243a5d2af1152935")
        self.assertNotIn("upstream_revision", receipt["builds"]["base"]["engine"])

    def test_run_records_fixture_evidence(self):
        result = self.run_stub()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = self.attempt_result(result)
        for label in ("base", "fix"):
            build = receipt["builds"][label]
            self.assertIn("scenario-saveplay", build["observer_binaries_sha256"])
            self.assertIn("savegen.c", build["fixture_sources_sha256"])
            self.assertIn("saveplay.c", build["fixture_sources_sha256"])
            self.assertGreater(build["source_tree_files"], 0)

    def test_prepare_rejects_existing_directory_with_guidance(self):
        existing = self.work / "leftover-build"
        existing.mkdir()
        (existing / "build.json").write_text('{"complete": false}\n')
        result = self.command("prepare", "--build", str(existing))
        self.assertEqual(result.returncode, 2)
        self.assertIn("remove the existing directory first", result.stderr)

    def test_manifest_rejects_boolean_pass_count(self):
        cases = json.loads(json.dumps(STUB_CASES))
        cases["alpha"]["expect"]["fix"]["passed"] = True
        result = self.run_stub(scenario=self.make_stub_scenario(
            scenario_with_cases(cases)))
        self.assertEqual(result.returncode, 2)
        self.assertIn("0/1 pass count", result.stderr)

    def test_manifest_validates_upstream_revision(self):
        manifest = scenario_with_cases(STUB_CASES, [["base", "fix", "beta"]])
        manifest["builds"]["fix"]["upstream_revision"] = "short"
        result = self.run_stub(scenario=self.make_stub_scenario(manifest))
        self.assertEqual(result.returncode, 2)
        self.assertIn("upstream_revision must be a full 40-hex SHA", result.stderr)

    def test_manifest_validation(self):
        bad = scenario_with_cases(STUB_CASES)
        bad["builds"]["fix"]["revision"] = "short"
        for mutation, message in (
            (lambda m: m.update(schema="other"), "must declare"),
            (lambda m: m.update(generator="nope"), "generator must name"),
            (lambda m: m["builds"]["fix"].update(revision="short"), "full 40-hex"),
            (lambda m: m["builds"]["fix"].update(repository="angband"), "repositories must map"),
            (lambda m: m.update(borg_config="../escape.txt"), "relative path"),
            (lambda m: m["cases"]["alpha"]["expect"].pop("fix"), "every build"),
            (lambda m: m["cases"]["alpha"]["expect"]["fix"].update(passed=2), "0/1"),
            (lambda m: m["cases"]["alpha"]["expect"]["fix"].update(matches=["("]),
             None),
            (lambda m: m.update(identical_logs=[["base", "base", "alpha"]]), "log comparison"),
            (lambda m: m["cases"].update(beta=m["cases"]["alpha"]), "unique"),
        ):
            manifest = scenario_with_cases(STUB_CASES, [["base", "fix", "beta"]])
            mutation(manifest)
            scenario = self.make_stub_scenario(manifest)
            result = self.run_stub(scenario=scenario)
            self.assertEqual(result.returncode, 2, (mutation, result.stdout))
            if message:
                self.assertIn(message, result.stderr, mutation)
        missing = scenario_with_cases(STUB_CASES)
        missing["borg_config"] = "absent.txt"
        result = self.run_stub(scenario=self.make_stub_scenario(missing))
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing Borg configuration", result.stderr)

    def test_output_outside_toolkit(self):
        inside = self.toolkit.parent / "results"
        result = self.command(
            "run", "--scenario", str(self.scenario),
            "--build", f"base={self.base_build}", "--build", f"fix={self.fix_build}",
            "--output-dir", str(inside))
        self.assertEqual(result.returncode, 2)
        self.assertIn("outside the toolkit checkout", result.stderr)

    def test_toolkit_not_modified(self):
        before = {path: path.stat().st_mtime_ns for path in self.toolkit.rglob("*")}
        self.run_stub()
        self.command("observe", "--scenario", str(self.scenario),
                     "--build", f"fix={self.fix_build}", "--mode", "alpha",
                     "--save", str(self.work / "x.sav"), "--output-dir",
                     str(self.work / "results"))
        after = {path: path.stat().st_mtime_ns for path in self.toolkit.rglob("*")}
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main(verbosity=2)
