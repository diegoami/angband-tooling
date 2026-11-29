# Legacy C recording frame viewer

Browse or dump terminal frames from a retained native C Borg recording. The
viewer accepts a directory containing `frames.jsonl` or `frames.jsonl.gz`.
Use Python 3 with its curses module. Interactive viewing also needs a
terminal. The dump command writes the stored screen to standard output.

```sh
./view-recorded-frames /path/to/recording
./view-recorded-frames /path/to/recording --turn 5000 --dump
```

Viewing displays the stored frames. Verified replay requires the original
build, data and streams. The viewer comes from
[patched-borg-c](https://github.com/diegoami/patched-borg-c/blob/cc4c3e43aa0a863ad2fc4adab8f930277d181900/tools/borg-replay-viewer.py)
and retains its [Angband licence terms](https://github.com/diegoami/patched-borg-c/blob/cc4c3e43aa0a863ad2fc4adab8f930277d181900/docs/copying.rst).

## Milestone 1

The toolkit-authored fixture in [fixtures/two-frames](fixtures/two-frames)
uses the legacy native C terminal-frame stream. Each line is one JSON
object. The first frame uses `full: 1`, a 2×1 screen, a palette and both
cells. The next frame uses `full: 0`, the same dimensions and a null
palette. Each `cells` entry is a zero-based row-major offset, a character
code and an attribute. The delta changes offset 0 from `A` to `C` and
omits offset 1, which stays `B`. The gzip case compresses the same JSONL
bytes into a separate directory.

The dump header reports the selected engine turn. A seek between recorded
turns selects the preceding frame.

| Requested turn | Selected turn | Expected screen row |
| --- | --- | --- |
| 10 | 10 | `AB` |
| 15 | 10 | `AB` |
| 20 | 20 | `CB` |

The [delta-first control](fixtures/delta-first) starts with `full: 0` and
is rejected with exit 1 and the diagnostic
`Recording starts without a full terminal frame`.

### Reproduce offline

Run this setup from the toolkit checkout root at the commit you want to
check. It creates an external scratch directory and a disposable read-only
clone of the committed files.

```sh
toolkit=$(pwd)
work=$(mktemp -d /tmp/legacy-c-frame-viewer.XXXXXXXX)
git clone --no-local "$toolkit" "$work/toolkit"
component="$work/toolkit/components/legacy-c-frame-viewer"
mkdir -p "$work/recordings/plain" "$work/recordings/gzip" \
  "$work/recordings/delta-first" "$work/unrelated" "$work/scratch"
cp "$component/fixtures/two-frames/frames.jsonl" "$work/recordings/plain/"
cp "$component/fixtures/delta-first/frames.jsonl" "$work/recordings/delta-first/"
python3 - "$work/recordings" <<'PY'
import gzip
from pathlib import Path
import sys

recordings = Path(sys.argv[1])
plain = (recordings / "plain/frames.jsonl").read_bytes()
(recordings / "gzip/frames.jsonl.gz").write_bytes(gzip.compress(plain, mtime=0))
PY
chmod -R a-w "$work/toolkit" "$work/recordings"
cd "$work/unrelated"
export TMPDIR="$work/scratch" PYTHONDONTWRITEBYTECODE=1
for encoding in plain gzip; do
  for turn in 10 15 20; do
    "$component/view-recorded-frames" "$work/recordings/$encoding" --turn "$turn" --dump
  done
done
"$component/view-recorded-frames" "$work/recordings/delta-first" --turn 20 --dump
```

The last command is the expected exit-1 control. Run the automated checks
with `python3 -B "$component/test_view_recorded_frames.py"`. The suite
copies the viewer and fixtures from the checkout containing the test script.
The viewer uses an ephemeral index in the system temporary directory,
which the example sets with `TMPDIR`. To remove the disposable copy, restore its
owner write permission with `chmod -R u+w "$work/toolkit" "$work/recordings"`.

This qualification covers exact and between-turn text dumps of the
synthetic legacy full/delta stream on Linux with Python 3.12. Interactive
panels, colors and other recording layouts require separate checks.
Recording new games and verified engine replay are separate milestones
under [issue #4](https://github.com/diegoami/angband-tooling/issues/4).
