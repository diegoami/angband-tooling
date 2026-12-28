"""Exercise the scenario creator's public commands without a game build."""

import hashlib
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
CMAKE_PREPARE_STUB = """#!/bin/sh
if [ "$1" = "--build" ]; then exit 0; fi
build=""
prev=""
for arg in "$@"; do
  if [ "$prev" = "-B" ]; then build="$arg"; fi
  prev="$arg"
done
[ -n "$build" ] || exit 1
mkdir -p "$build/game" "$build/fixture"
printf '#!/bin/sh\\nexit 0\\n' > "$build/game/angband"
chmod +x "$build/game/angband"
cat > "$build/game/scenario-savegen" <<'STUB_EOF'
""" + SAVEGEN_STUB + """STUB_EOF
cat > "$build/game/scenario-saveplay" <<'STUB_EOF'
""" + SAVEPLAY_STUB + """STUB_EOF
chmod +x "$build/game/scenario-savegen" "$build/game/scenario-saveplay"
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

    def explore_stub(self, builds, generator, *extra, scenario=None):
        arguments = ["explore", "--scenario", str(scenario or self.scenario),
                     "--generator", generator,
                     "--output-dir", str(self.work / "explore-results")]
        for label, build in builds:
            arguments += ["--build", f"{label}={build}"]
        return self.command(*arguments, *extra)

    def attempt_result(self, result, line=-1):
        path = Path(result.stdout.strip().splitlines()[line]
                    .removeprefix("Result ").strip())
        return json.loads(path.read_text())

    def test_version(self):
        result = self.command("--version")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0.3.0", result.stdout)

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

    def test_explore_compares_unpinned_free_label_builds(self):
        first = self.make_stub_build("candidate", "patched-borg-c", "1" * 40)
        second = self.make_stub_build("vanilla", "angband", "2" * 40)
        result = self.explore_stub([("candidate", first), ("vanilla", second)],
                                   "candidate", "--timeout", "30", "--jobs", "3")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("candidate/alpha: OK", result.stdout)
        self.assertIn("candidate/vanilla/alpha: logs differ", result.stdout)
        self.assertIn("+OUTCOME state=vanilla", result.stdout)
        self.assertIn("candidate/vanilla/beta: byte-identical", result.stdout)
        receipt = self.attempt_result(result)
        self.assertEqual(receipt["schema"],
                         "angband-tooling/scenario-exploration/v1")
        self.assertEqual(receipt["mode"], "exploratory")
        self.assertEqual(receipt["operation"], "scenario_exploration")
        self.assertEqual(receipt["timeout"], 30)
        self.assertEqual(receipt["jobs"], 3)
        self.assertTrue(receipt["setup_ok"])
        self.assertNotIn("ok", receipt)
        self.assertEqual(receipt["generator"], "candidate")
        self.assertEqual(set(receipt["builds"]), {"candidate", "vanilla"})
        self.assertEqual(receipt["builds"]["vanilla"]["source_commit"], "2" * 40)
        self.assertEqual(receipt["builds"]["vanilla"]["borg"]["id"], "original-c-borg")
        self.assertEqual(
            receipt["builds"]["vanilla"]["source_provenance"],
            {"kind": "local_checkout", "path": str(second)})
        self.assertTrue(receipt["builds"]["vanilla"]["fixture_compile"]["ok"])
        self.assertIn("savegen.c",
                      receipt["builds"]["vanilla"]["fixture_sources_sha256"])
        self.assertIn("scenario-saveplay",
                      receipt["builds"]["vanilla"]["observer_binaries_sha256"])
        observation = receipt["observations"]["alpha"]["candidate"]
        self.assertEqual(observation["log"], "logs/candidate/observe-alpha.log")
        self.assertTrue(observation["observer_binary_unchanged"])
        self.assertTrue(observation["ran"])
        self.assertTrue(observation["setup_ok"])
        self.assertTrue(observation["loaded"])
        self.assertEqual(observation["exit_code"], 0)
        self.assertEqual(observation["assertion_result"]["passed_count"], 1)
        self.assertTrue(observation["assertion_result"]["passed"])
        self.assertTrue(observation["save_copy_unchanged"])
        self.assertIn("OUTCOME state=candidate", "\n".join(observation["log_lines"]))
        comparisons = {
            (entry["case"], tuple(entry["builds"])): entry
            for entry in receipt["comparisons"]
        }
        differing = comparisons[("alpha", ("candidate", "vanilla"))]
        self.assertFalse(differing["identical"])
        self.assertIn("+OUTCOME state=vanilla", differing["diff"])
        self.assertTrue(comparisons[("beta", ("candidate", "vanilla"))]["identical"])
        attempt = Path(result.stdout.strip().splitlines()[-1]
                       .removeprefix("Result ").strip()).parent
        original = (attempt / "generated" / "save" / "stub-alpha.sav").read_bytes()
        copy = attempt / "observers" / "vanilla" / "alpha" / "save" / "stub-alpha.sav"
        self.assertEqual(copy.read_bytes(), original)

    def test_draft_manifest_explores_but_cannot_qualify(self):
        scenario = self.make_stub_scenario({
            "schema": "angband-tooling/scenario/v1",
            "cases": {"alpha": {"save": "stub-alpha.sav"}},
        })
        explored = self.explore_stub([("base", self.base_build),
                                      ("fix", self.fix_build)], "base", scenario=scenario)
        self.assertEqual(explored.returncode, 0, explored.stdout + explored.stderr)
        receipt = self.attempt_result(explored)
        self.assertEqual(receipt["scenario"]["name"], scenario.name)
        self.assertTrue(receipt["setup_ok"])
        for label, count in (("base", 0), ("fix", 1)):
            observation = receipt["observations"]["alpha"][label]
            self.assertTrue(observation["loaded"])
            self.assertTrue(observation["save_copy_unchanged"])
            self.assertEqual(observation["assertion_result"]["passed_count"], count)

        qualified = self.run_stub(scenario=scenario)
        self.assertEqual(qualified.returncode, 2)
        self.assertIn("no build pins", qualified.stderr)
        self.assertFalse((self.work / "results").exists())

    def test_explore_assertion_failure_is_not_failure_exit(self):
        result = self.explore_stub([("base", self.base_build),
                                    ("peer", self.fix_build)], "peer")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = self.attempt_result(result)
        self.assertTrue(receipt["setup_ok"])
        base = receipt["observations"]["alpha"]["base"]
        self.assertTrue(base["setup_ok"])
        self.assertEqual(base["assertion_result"],
                         {"passed": False, "passed_count": 0, "total_count": 1,
                          "summary": "0/1 passed"})
        self.assertTrue(receipt["observations"]["alpha"]["peer"]
                        ["assertion_result"]["passed"])
        self.assertFalse(receipt["comparisons"][0]["identical"])

    def test_explore_reports_fixture_compile_failure_and_continues(self):
        write_executable(self.bin_dir / "cmake", """#!/bin/sh
case "$*" in
  *broken-build*) printf 'fixture compile failed\\n' >&2; exit 1;;
esac
exit 0
""")
        broken = self.make_stub_build("broken", "patched-borg-c", "5" * 40)
        good = self.make_stub_build("good", "patched-borg-c", "6" * 40)
        result = self.explore_stub([("broken", broken), ("good", good)], "good")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("broken/alpha: SETUP FAILED", result.stdout)
        self.assertIn("good/alpha: OK", result.stdout)
        receipt = self.attempt_result(result)
        self.assertFalse(receipt["setup_ok"])
        compile_result = receipt["builds"]["broken"]["fixture_compile"]
        self.assertFalse(compile_result["ok"])
        self.assertIn("did not compile", compile_result["error"])
        self.assertTrue(receipt["builds"]["good"]["fixture_compile"]["ok"])
        observation = receipt["observations"]["alpha"]["broken"]
        self.assertFalse(observation["ran"])
        self.assertFalse(observation["setup_ok"])
        self.assertIn("fixture did not compile", observation["error"])
        self.assertTrue(receipt["observations"]["alpha"]["good"]["setup_ok"])
        self.assertTrue(receipt["observations"]["beta"]["good"]["ran"])
        self.assertTrue(receipt["saves"]["alpha"]["generated"])
        unavailable = [entry for entry in receipt["comparisons"]
                       if entry["case"] == "alpha"]
        self.assertEqual(len(unavailable), 1)
        self.assertIsNone(unavailable[0]["identical"])
        self.assertIn("broken: fixture did not compile", unavailable[0]["reason"])

    def test_explore_reports_load_rejection_and_continues(self):
        reject = self.make_stub_build("reject", "patched-borg-c", "7" * 40)
        write_executable(reject / "build" / "game" / "scenario-saveplay",
                         "#!/bin/sh\nprintf 'SETUPFAIL load\\n'\nexit 1\n")
        good = self.make_stub_build("good", "patched-borg-c", "8" * 40)
        result = self.explore_stub([("reject", reject), ("good", good)], "good")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        receipt = self.attempt_result(result)
        self.assertFalse(receipt["setup_ok"])
        rejected = receipt["observations"]["alpha"]["reject"]
        self.assertTrue(rejected["ran"])
        self.assertFalse(rejected["loaded"])
        self.assertTrue(rejected["load_rejected"])
        self.assertEqual(rejected["setup_failure"], "load")
        self.assertEqual(rejected["exit_code"], 1)
        self.assertFalse(rejected["setup_ok"])
        self.assertTrue(receipt["observations"]["alpha"]["good"]["setup_ok"])
        self.assertTrue(receipt["observations"]["beta"]["good"]["ran"])

    def test_explore_rejects_unknown_case_and_generator(self):
        result = self.explore_stub([("base", self.base_build),
                                    ("fix", self.fix_build)], "base",
                                   "--case", "nope")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown case 'nope'", result.stderr)
        self.assertFalse((self.work / "explore-results").exists())
        result = self.explore_stub([("base", self.base_build)], "other")
        self.assertEqual(result.returncode, 2)
        self.assertIn("must name one of the --build labels", result.stderr)
        self.assertFalse((self.work / "explore-results").exists())

    def test_explore_rejects_malformed_build_arguments(self):
        output = self.work / "explore-results"
        probes = (
            (["--build", str(self.base_build), "--generator", "base"],
             "--build must be LABEL=DIR"),
            (["--build", f"bad label={self.base_build}", "--generator", "base"],
             "build label 'bad label' must use"),
            (["--build", f"base={self.base_build}",
              "--build", f"base={self.fix_build}", "--generator", "base"],
             "--build base given twice"),
            (["--build", f"base={self.base_build}",
              "--build", f"alias={self.base_build}", "--generator", "base"],
             "point to the same build directory"),
        )
        for extra, message in probes:
            result = self.command(
                "explore", "--scenario", str(self.scenario), *extra,
                "--output-dir", str(output))
            self.assertEqual(result.returncode, 2, (extra, result.stdout))
            self.assertIn(message, result.stderr, extra)
            self.assertFalse(output.exists())

    def test_explore_rejects_receipt_missing_compiler(self):
        receipt_path = self.base_build / "build.json"
        receipt = json.loads(receipt_path.read_text())
        receipt.pop("compiler")
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
        result = self.explore_stub([("base", self.base_build),
                                    ("fix", self.fix_build)], "base")
        self.assertEqual(result.returncode, 2)
        self.assertIn("does not record the compiler", result.stderr)
        self.assertFalse((self.work / "explore-results").exists())

    def test_explore_reports_generator_compile_failure(self):
        write_executable(self.bin_dir / "cmake", """#!/bin/sh
case "$*" in
  *broken-build*) printf 'fixture compile failed\\n' >&2; exit 1;;
esac
exit 0
""")
        generator = self.make_stub_build("broken", "patched-borg-c", "e" * 40)
        peer = self.make_stub_build("peer", "patched-borg-c", "f" * 40)
        result = self.explore_stub([("broken", generator), ("peer", peer)],
                                   "broken", "--case", "alpha")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        receipt = self.attempt_result(result)
        self.assertFalse(receipt["setup_ok"])
        failed_save = receipt["saves"]["alpha"]
        self.assertFalse(failed_save["generated"])
        for field in ("filename", "generator_build", "exit_code", "error",
                      "assertion_result", "log", "log_sha256", "log_lines"):
            self.assertIn(field, failed_save)
        self.assertIsNone(failed_save["exit_code"])
        self.assertIn("fixture did not compile", failed_save["error"])
        for label in ("broken", "peer"):
            self.assertFalse(receipt["observations"]["alpha"][label]["ran"])
        comparison = receipt["comparisons"][0]
        self.assertIsNone(comparison["identical"])
        self.assertIn("generator build 'broken' fixture did not compile",
                      comparison["reason"])

    def test_explore_reports_generator_failure(self):
        generator = self.make_stub_build("gen", "patched-borg-c", "a" * 40)
        write_executable(generator / "build" / "game" / "scenario-savegen",
                         "#!/bin/sh\nprintf 'generator exploded\\n'\nexit 3\n")
        peer = self.make_stub_build("peer", "patched-borg-c", "b" * 40)
        result = self.explore_stub([("gen", generator), ("peer", peer)], "gen",
                                   "--case", "alpha")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("generate/alpha: FAILED (generator exited 3",
                      result.stdout)
        receipt = self.attempt_result(result)
        self.assertFalse(receipt["setup_ok"])
        failed_save = receipt["saves"]["alpha"]
        self.assertFalse(failed_save["generated"])
        self.assertEqual(failed_save["exit_code"], 3)
        self.assertEqual(failed_save["error"], "generator exited 3")
        for field in ("filename", "generator_build", "assertion_result",
                      "log", "log_sha256", "log_lines"):
            self.assertIn(field, failed_save)
        self.assertEqual(failed_save["assertion_result"]["passed"], None)
        for label in ("gen", "peer"):
            self.assertFalse(receipt["observations"]["alpha"][label]["ran"])
            self.assertEqual(receipt["observations"]["alpha"][label]["error"],
                             "save stub-alpha.sav was not generated")
        self.assertEqual(len(receipt["comparisons"]), 1)
        comparison = receipt["comparisons"][0]
        self.assertIsNone(comparison["identical"])
        self.assertIn("gen: save stub-alpha.sav was not generated",
                      comparison["reason"])

    def test_explore_detects_changed_fixture_during_observation(self):
        changed = self.make_stub_build("changed", "patched-borg-c", "c" * 40)
        mutating = SAVEPLAY_STUB.replace(
            "#!/bin/sh\n",
            "#!/bin/sh\nprintf '# changed during observation\\n' >> \"$0\"\n", 1)
        write_executable(changed / "build" / "game" / "scenario-saveplay",
                         mutating)
        peer = self.make_stub_build("peer", "patched-borg-c", "d" * 40)
        result = self.explore_stub([("changed", changed), ("peer", peer)],
                                   "peer", "--case", "alpha")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("fixture_changed=True", result.stdout)
        receipt = self.attempt_result(result)
        self.assertFalse(receipt["setup_ok"])
        observation = receipt["observations"]["alpha"]["changed"]
        self.assertFalse(observation["setup_ok"])
        self.assertFalse(observation["observer_binary_unchanged"])
        self.assertEqual(observation["error"],
                         "fixture changed during observation")
        self.assertTrue(receipt["observations"]["alpha"]["peer"]["setup_ok"])
        comparison = receipt["comparisons"][0]
        self.assertIsNone(comparison["identical"])
        self.assertIn("changed: observer error: fixture changed",
                      comparison["reason"])

    def test_prepare_local_source_records_unpushed_commit(self):
        missing = [tool for tool in ("git", "tar", "cc", "uname")
                   if not shutil.which(tool, path=os.defpath)]
        if missing:
            self.skipTest(f"missing host tools: {', '.join(missing)}")
        repo = self.work / "local-repo"
        repo.mkdir(parents=True)
        env = dict(self.env, PATH=str(self.bin_dir) + os.pathsep + os.defpath)
        subprocess.run(["git", "init", "-q"], cwd=repo, env=env, check=True)
        (repo / "CMakeLists.txt").write_text(
            "cmake_minimum_required(VERSION 3.12)\n"
            "if((NOT SUPPORT_GCU_FRONTEND) AND (NOT SUPPORT_SDL_FRONTEND))\n"
            "    set(SUPPORT_X11_FRONTEND ON)\n"
            "endif()\n")
        (repo / "src").mkdir()
        (repo / "src" / "main.c").write_text("int main(void) { return 0; }\n")
        subprocess.run(["git", "add", "."], cwd=repo, env=env, check=True)
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "commit", "-q", "-m", "unpushed local commit"],
                       cwd=repo, env=env, check=True)
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo,
                                         env=env, text=True).strip()
        upstream = "c14fa18b0c94c29904ce834f243a5d2af1152935"
        write_executable(self.bin_dir / "cmake", CMAKE_PREPARE_STUB)
        draft = self.make_stub_scenario({
            "schema": "angband-tooling/scenario/v1",
            "name": "local-fix",
            "borg_config": "custom.txt",
            "cases": {"alpha": {"save": "stub-alpha.sav"}},
        })
        (draft / "custom.txt").write_text("# custom profile\n")
        (draft / "savegen.c").write_text("/* local fixture */\n")
        build = self.work / "prepared-local"
        result = subprocess.run(
            [sys.executable, str(self.runner), "prepare", "--repo", "patched-borg-c",
             "--upstream-revision", upstream, "--scenario", str(draft),
             "--source", str(repo), "--build", str(build), "--jobs", "1"],
            cwd=self.unrelated, env=env, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = json.loads((build / "build.json").read_text())
        self.assertTrue(receipt["complete"])
        self.assertEqual(receipt["scenario"], "local-fix")
        for file in ("savegen.c", "saveplay.c"):
            copied = (build / "build" / "fixture" / file).read_bytes()
            self.assertEqual(copied, (draft / file).read_bytes())
            self.assertEqual(receipt["tools_sha256"][file], hashlib.sha256(copied).hexdigest())
        self.assertEqual(receipt["tools_sha256"]["borg.txt"],
                         hashlib.sha256((draft / "custom.txt").read_bytes()).hexdigest())
        self.assertEqual(receipt["source_commit"], commit)
        self.assertEqual(receipt["source_repository"]["id"], "patched-borg-c")
        self.assertEqual(receipt["source_provenance"],
                         {"kind": "local_checkout", "path": str(repo.resolve())})
        self.assertEqual(receipt["upstream_revision"], upstream)
        self.assertIn("if((NOT SUPPORT_TEST_FRONTEND) AND (NOT SUPPORT_GCU_FRONTEND)",
                      (build / "source" / "CMakeLists.txt").read_text())
        peer = self.make_stub_build("peer", "patched-borg-c", "9" * 40)
        explored = self.explore_stub([("local", build), ("peer", peer)], "local",
                                     "--case", "alpha")
        self.assertEqual(explored.returncode, 0, explored.stdout + explored.stderr)
        explore_receipt = self.attempt_result(explored)
        local = explore_receipt["builds"]["local"]
        self.assertEqual(local["source_commit"], commit)
        self.assertEqual(local["source_provenance"],
                         {"kind": "local_checkout", "path": str(repo.resolve())})
        self.assertEqual(local["engine"]["upstream_revision"], upstream)
        self.assertTrue(explore_receipt["observations"]["alpha"]["local"]["setup_ok"])
        self.assertTrue(explore_receipt["saves"]["alpha"]["generated"])

    def test_play_starts_from_verified_disposable_copy_each_time(self):
        comparison = self.run_stub("--case", "alpha")
        self.assertEqual(comparison.returncode, 0, comparison.stdout + comparison.stderr)
        attempt = Path(comparison.stdout.splitlines()[-1].removeprefix("Result ")).parent
        save = attempt / "generated/save/stub-alpha.sav"
        original = save.read_bytes()
        game = self.fix_build / "build/game/angband"
        write_executable(game, "#!/bin/sh\n"
                         "for arg do case $arg in -dsave=*) save_dir=${arg#-dsave=};; esac; done\n"
                         "[ \"$arg\" = '-uScenario' ] || exit 3\n"
                         "read -r input < \"$save_dir/Scenario\"\n"
                         "[ \"$input\" = 'SaveVNLA-stub-alpha' ] || exit 4\n"
                         "printf 'played' > \"$save_dir/Scenario\"\n")
        build_path = self.fix_build / "build.json"
        build = json.loads(build_path.read_text())
        build["frontends"] = ["test", "gcu"]
        build["binaries_sha256"]["angband"] = hashlib.sha256(game.read_bytes()).hexdigest()
        build_path.write_text(json.dumps(build))
        output = self.work / "play"
        command = ("play", "--attempt", str(attempt), "--case", "alpha",
                   "--build", str(self.fix_build), "--output-dir", str(output))
        for _ in range(2):
            played = self.command(*command)
            self.assertEqual(played.returncode, 0, played.stdout + played.stderr)
            receipt = self.attempt_result(played)
            self.assertTrue(receipt["source_unchanged"])
            self.assertEqual(receipt["input_sha256"], hashlib.sha256(original).hexdigest())
            self.assertEqual(save.read_bytes(), original)
        self.assertEqual(len(list(output.glob("attempt-*/session.json"))), 2)
        (attempt / "generated/borg.txt").write_bytes(b"changed profile")
        rejected = self.command(*command)
        self.assertEqual(rejected.returncode, 2, rejected.stdout + rejected.stderr)
        self.assertIn("does not match the scenario receipt", rejected.stderr)
        self.assertEqual(len(list(output.glob("attempt-*/session.json"))), 2)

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
