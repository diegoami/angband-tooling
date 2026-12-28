# headless-runner-c

Run a fresh, seeded game with the original C Borg from vanilla Angband or
explicitly select `patched-borg-c`, or start a bounded run from a native C
save. Both use the test frontend and the observer
shipped with this component. The pinned patched-borg-c build also supports
opt-in terminal recording.

## Install

The component needs no build or package install: it is a Python CLI with a
bundled native adapter, observer and terminal recorder. Copy it anywhere you like and put
it on `PATH`; the commands below work from the root of your angband-tooling
checkout.

```sh
toolkit=$(pwd)          # the angband-tooling checkout you are in
work=$(mktemp -d /tmp/angband-runner.XXXXXXXX)
mkdir -p "$work/bin" "$work/unrelated"
cp -a "$toolkit/components/headless-runner-c/." "$work/bin/"
export PATH="$work/bin:$PATH"
cd "$work/unrelated"
```

`$toolkit` is the checkout the component was copied from, and the source for the
read-only clone at the end of this README. `$work` is a throwaway directory for
the whole walkthrough: it holds the copy that goes on `PATH` in `$work/bin`,
plus every build, specimen and results path used below. Nothing is written back
into the checkout, so delete `$work` when you are done. If you start somewhere
else, set `toolkit` to the absolute path of the checkout instead of `$(pwd)`.

Running needs Python 3.12 and the native binary's runtime libraries. Preparing a
build on Linux also needs Git, a C toolchain, CMake, Make and X11 development
headers (for example `libx11-dev` on Debian). The test frontend runs without a
display server.

## Example 1 · vanilla Angband

`prepare` defaults to the official Angband repository. This example pins its
verified `master` HEAD, `c14fa18b0c94c29904ce834f243a5d2af1152935`.

```sh
headless-runner-c prepare --revision c14fa18b0c94c29904ce834f243a5d2af1152935 \
  --build "$work/vanilla-build" --specimen "$work/vanilla.json"

headless-runner-c --specimen "$work/vanilla.json" \
  --seed 42 --turn-cap 1000 --timeout 120 --stall-timeout 30 \
  --output-dir "$work/vanilla-results"
```

## Example 2 · patched-borg-c

This example pins the patched repository's verified `main` HEAD,
`cc4c3e43aa0a863ad2fc4adab8f930277d181900`.

```sh
headless-runner-c prepare --borg patched-borg-c \
  --revision cc4c3e43aa0a863ad2fc4adab8f930277d181900 \
  --build "$work/patched-build" --specimen "$work/patched-borg-c.json"

headless-runner-c --borg patched-borg-c --specimen "$work/patched-borg-c.json" \
  --seed 42 --turn-cap 1000 --timeout 120 --stall-timeout 30 \
  --output-dir "$work/patched-results"
```

Both examples exit 0 and print the attempt directory and an `outcome` of
`turn_cap`. The limits and observed ticks are in the run manifest. Omit
`--revision` on `prepare` to resolve the selected repository's current HEAD.
Use `prepare --source /absolute/path/to/game-checkout` to build from a local Git
repository with fetching disabled. When both flags are supplied, the specified
commit must already exist in that repository. Each example requires source
from its own selected game repository only. A new revision needs its own
compatibility evidence.

The build receipt's `source_provenance` records the local checkout path for
`--source` and the fetch URL for a remote build. The run manifest carries it
under `build.source_provenance`. The runner rejects a crossed
selector at either example pin. For other local commits, you supply the source
identity through the selected Borg and the manifest records the checkout and
revision as supplied. Earlier receipts with no recorded source location report
it as unavailable.

An existing native observer build at the patched pin can be packaged with
`headless-runner-c pin --build "$work/existing-build" --specimen "$work/existing.json"`.
Earlier specimens built before the 0.5.0 save-run observer still work for
fresh runs and recording; a `--save` run refuses them with a message to
re-prepare, because the old observer lacks native load activation, reseeding
and startup-prompt suppression. All launches use local files. Keep each
specimen with its build directory,
since the specimen resolves the build path relative to its JSON file. The
runner checks the pinned build receipt, executable and game data before launch.

## Starting from a native save

Add `--save FILE` to a run to start from an existing native `SaveVNLA`
savefile instead of a fresh birth. The save is validated before any attempt
is created: the native container header, block headers, known block names and
versions, non-empty unique blocks, per-block checksums and the `misc` block's
starting tick. The engine itself does not verify the stored block checksums;
the runner's checksum gate is intentionally stricter. A
damaged or incompatible save exits 2 naming the selected build and reason,
and `--turn-cap` is an absolute engine tick, so a cap at or before the save's
starting tick is rejected the same way before output creation.

```sh
headless-runner-c --borg patched-borg-c --specimen "$work/patched-borg-c.json" \
  --save "$work/source.sav" --seed 42 --turn-cap 50 \
  --timeout 120 --stall-timeout 30 --output-dir "$work/save-results"
```

The save is copied into the attempt as `input.save` (artifact
`starting_save`) and the original is read-only to the runner; the manifest
records the original path and SHA-256, the copy and the parsed starting tick
under `save`, and the run's `operation` is `save_run`. After the run the
runner re-hashes the original and copy and cross-checks the parsed tick
against the engine's first observed tick; any mismatch records
`outcome.status: "save_changed"` and exits 1. Loaded saves keep
their world state but the randomizer is reseeded from `--seed` at the first
command boundary, before any turn or Borg decision; `random_state` records
`{"policy": "reseeded_from_seed", "applied_after_load": true}`. Add `--keep-save-rng` to preserve the
loaded engine RNG instead. It requires a specimen prepared with the
updated observer. Ordinary named-save runs can still use 0.5.0 specimens. Startup
message prompts are suppressed before that boundary so the test frontend
does not wait for input. The observer captures engine load `INITSTATUS`
notes in `native/trace.txt` for saved runs so a load rejection keeps its
reason. A save can therefore be replayed identically with
the same build and `--seed`, and tried on either build; a build whose engine
rejects it reports `outcome.status: "save_rejected"` and exit 1 with
`save.rejection` and the build and reason in `error`. Fresh seeded runs
without `--save` are unchanged (`fresh_run`).

Qualified on Linux x86-64 with the pinned builds `patched-borg-c`
`cc4c3e43aa0a863ad2fc4adab8f930277d181900` and original C Borg `c14fa18b0c94c29904ce834f243a5d2af1152935`:
the scenario save `killpower662-cross.sav` (SHA-256
`7c2403313dd12d484968d5894c89bd4805f7861a5fecdeffec8a1e1cfb5f1935`, starting
tick 1) ran on both builds with `--seed 42 --turn-cap 50`, each reaching
tick 50 with 5 Borg decisions and exit 0; repeated runs on each build had
byte-identical `native/trace.txt` (patched SHA-256
`c1fa7a5f58072d12489755dcc748a70e4e1d2a7d057698e5d36d3a26e5305923`, original
C Borg `5b842f3556237b724a14f8dd05e1e5e62c608ef46aa97210075c60e3d2e45136`)
and the original save hash was unchanged. A fresh run with the same seed
and cap matched the pre-save-change trace. A preflight-passing save whose
`object memory` block was altered to an invalid count was rejected by the
real engine with `Savefile corrupted - Couldn't load block object memory`,
recorded as `save_rejected` with that reason in `native/trace.txt`. Caps at
or before a save's starting tick and damaged, truncated, checksum-mismatched,
duplicate/empty or unsupported-version saves were rejected before creating
an output directory. The offline suite exercises the same real save bytes
from `fixtures/killpower662-cross.sav` as well as synthetic rejection cases.

## C recorder Milestone 1

From an unrelated directory, use an absolute path to your toolkit checkout and
choose an external work directory. The checkout can be read-only. The only
game source needed is the patched-borg-c pin below. To prepare from an existing
local game checkout, add `--source /absolute/path/to/patched-borg-c`.

```sh
toolkit=/absolute/path/to/angband-tooling
work=/absolute/path/to/external-work
runner="$toolkit/components/headless-runner-c/headless-runner-c"
viewer="$toolkit/components/legacy-c-frame-viewer/view-recorded-frames"

"$runner" prepare --record --borg patched-borg-c \
  --revision cc4c3e43aa0a863ad2fc4adab8f930277d181900 \
  --build "$work/record-build" --specimen "$work/record.json"

"$runner" --record --borg patched-borg-c --specimen "$work/record.json" \
  --seed 42 --turn-cap 1000 --timeout 120 --stall-timeout 30 \
  --output-dir "$work/recordings"
```

Set `attempt` to the `attempt_dir` printed by the run. Its `manifest.json`
records the engine and Borg revisions, executable SHA-256, seed, stopping rules
and frame format. The build receipt pins the recorder sources and game data.
The native result includes the executable path and the frame file SHA-256.

```sh
attempt=/absolute/path/to/the/printed/attempt-directory
"$viewer" "$attempt/native" --turn 1 --dump
"$viewer" "$attempt/native" --turn 990 --dump
```

The qualification run ended at tick 1,000 with 131 Borg decisions and 158
frames. At tick 1 the dump showed `Town`, a broad town map and a `Down
staircase` under the player. At tick 990 the dump showed `50' (L1)`, a small
dungeon room and `Open floor` under the player. Both dumps showed HP 20.

The plain `frames.jsonl` stream uses
`angband-tooling/legacy-c-frames/v1`. Each row captures the main terminal after
the command-boundary redraw. Rows contain absolute engine ticks, dimensions,
game status, row-major cell offsets with character codes and attributes, and
an RGB palette when needed. The stream starts with a full frame and emits a
new full frame every 100 frames or when the terminal geometry changes. Between
full frames it stores changed cells. Multiple frames can share one tick and
the viewer selects the last frame at that tick. The last captured command
boundary can precede the engine tick cap.

Use the observer-only specimen from Example 2 to exercise the missing-hooks
diagnostic. It uses the same Angband and Borg revision.

```sh
"$runner" --record --borg patched-borg-c --specimen "$work/patched-borg-c.json" \
  --seed 42 --turn-cap 1000 --output-dir "$work/missing-hooks"
```

This exits 2 with “Specimen build lacks compatible terminal recording hooks”
and directs you to `prepare --record`. It exits before creating the output
directory or launching Angband. Omit `--record` from the run command for
ordinary headless play with either specimen.

M1 qualifies fresh seeded terminal recording and offline text dumps on the
pinned build. The seed configures the game and the harness continues to use
the native system clock. Deterministic key replay, human takeover and
interactive viewer panels have separate acceptance criteria. `--save` may be
combined with `--record`; the manifest then keeps operation `record` with
the save fields.

## Verify a selector mismatch

```sh
headless-runner-c --borg patched-borg-c --specimen "$work/vanilla.json" \
  --seed 42 --turn-cap 1000 --timeout 120 --stall-timeout 30 \
  --output-dir "$work/mismatch"
```

The mismatch exits 2, identifies both selectors, and suggests a matching
selector or specimen. It leaves the output path untouched.

## Output and read-only checks

Supply `--output-dir` for every invocation. Choose an ordinary directory or an
external results checkout. Concurrent runs and retries under the same root
get distinct `attempt-*` subdirectories. Publication is a separate explicit
action.

The attempt contains `manifest.json` and `harness.log`. Native output is
preserved under `native/`, including `result.json`, `terminal.log`,
`trace.txt`, preferences, maps and checkpoint saves. The cap is an absolute
engine tick, starting from tick 1 in the verified games. The run ends at the
tick cap, a natural end, a wall limit or an observed turn stall. Wall limits,
stalls and engine failures return a nonzero status. Fresh birth uses the
harness's fixed Human Warrior input and the native system clock.
The recorded character comes from the observer trace.

For a read-only check, clone the toolkit into `$work/toolkit-ro` and make that
clone read-only, leaving your own checkout writable:

```sh
rokit="$work/toolkit-ro"
git clone -q "$toolkit" "$rokit"
chmod -R a-w "$rokit"
```

From `"$work/unrelated"`, invoke the executable directly at
`"$rokit/components/headless-runner-c/headless-runner-c"` with the same input
and an external results path. Use
`strace -f -e trace=%file -s 4096 -o "$work/files.strace"` to inspect writes
from the runner, native engine and snapshot children. The clone is disposable
with `$work`; run `chmod -R u+w "$rokit"` before you remove it.

The shipped observer and measurement harness are attributed in
[native/ATTRIBUTION.md](native/ATTRIBUTION.md). See the [compatibility table](../../docs/compatibility.md) for qualified builds
and operations.
