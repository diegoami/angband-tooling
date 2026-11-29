"""Exercise the standalone viewer through its public dump command."""

import gzip
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

COMPONENT = Path(__file__).resolve().parent
FIXTURES = COMPONENT / "fixtures"


class FrameViewerTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix="legacy-frame-viewer-")
        self.addCleanup(workspace.cleanup)
        root = Path(workspace.name)
        self.unrelated = root / "unrelated"
        self.scratch = root / "scratch"
        bin_dir = root / "bin"
        toolkit = root / "toolkit"
        recordings = root / "recordings"
        for path in (self.unrelated, self.scratch, bin_dir, toolkit, recordings):
            path.mkdir()

        self.viewer = toolkit / "view-recorded-frames"
        shutil.copy2(COMPONENT / self.viewer.name, self.viewer)
        (bin_dir / "python3").symlink_to(Path(sys.executable).resolve())
        self.env = dict(
            os.environ, PATH=str(bin_dir), TMPDIR=str(self.scratch), TERM="dumb",
            PYTHONDONTWRITEBYTECODE="1",
        )
        for name in ("two-frames", "delta-first"):
            raw = (FIXTURES / name / "frames.jsonl").read_bytes()
            plain = recordings / name / "plain"
            compressed = recordings / name / "gzip"
            plain.mkdir(parents=True)
            compressed.mkdir()
            (plain / "frames.jsonl").write_bytes(raw)
            (compressed / "frames.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))

        self.recordings = recordings
        self.protected = (toolkit, recordings)
        for tree in self.protected:
            for path in (tree, *tree.rglob("*")):
                mode = path.stat().st_mode & 0o777
                self.addCleanup(path.chmod, mode)
                path.chmod(mode & ~0o222)
        self.before = self.snapshot()

    def snapshot(self):
        return {
            path: (path.stat().st_mode, path.read_bytes() if path.is_file() else None)
            for tree in self.protected
            for path in (tree, *tree.rglob("*"))
        }

    def tearDown(self):
        self.assertEqual(self.snapshot(), self.before)
        self.assertEqual(list(self.unrelated.iterdir()), [])
        self.assertEqual(list(self.scratch.iterdir()), [])

    def dump(self, fixture, encoding, turn):
        return subprocess.run(
            [self.viewer, self.recordings / fixture / encoding, "--turn", str(turn), "--dump"],
            cwd=self.unrelated, env=self.env, text=True, capture_output=True,
        )

    def assert_screen(self, requested_turn, recorded_turn, screen):
        for encoding in ("plain", "gzip"):
            with self.subTest(encoding=encoding, requested_turn=requested_turn):
                run = self.dump("two-frames", encoding, requested_turn)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(run.stderr, "")
                self.assertEqual(
                    run.stdout,
                    f"RECORDING ONLY / NOT RERUN-VERIFIED turn={recorded_turn} "
                    f"phase=command level=1 depth=0 HP=20\n{screen}\n",
                )

    def test_full_frame_at_recorded_turn(self):
        self.assert_screen(10, 10, "AB")

    def test_delta_updates_one_cell_and_retains_the_other(self):
        self.assert_screen(20, 20, "CB")

    def test_seek_uses_preceding_frame_between_turns(self):
        self.assert_screen(15, 10, "AB")

    def test_recording_must_start_with_full_frame(self):
        for encoding in ("plain", "gzip"):
            with self.subTest(encoding=encoding):
                run = self.dump("delta-first", encoding, 20)
                self.assertEqual(run.returncode, 1)
                self.assertEqual(run.stdout, "")
                self.assertEqual(
                    run.stderr,
                    "view-recorded-frames: Recording starts without a full terminal frame\n",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
