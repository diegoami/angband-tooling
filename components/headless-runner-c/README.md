# headless-runner-c

Run a fresh, seeded game with the original C Borg from vanilla Angband or
select patched-borg-c explicitly. Both use Angband's test frontend and the
patched-borg-c measurement observer. The runner is a single executable with
Python 3.12 and Git runtime dependencies. Preparing a specimen also requires a Linux C
toolchain, CMake, Make and X11 development headers (for example `libx11-dev`
on Debian). The test frontend runs without a display server.

## Install and prepare vanilla Angband

With `toolkit` set to the absolute path to your angband-tooling checkout:

```sh
work=$(mktemp -d /tmp/angband-runner.XXXXXXXX)
mkdir -p "$work/bin" "$work/unrelated" "$work/patched-borg-c"
install -m 755 "$toolkit/components/headless-runner-c/headless-runner-c" "$work/bin/"
export PATH="$work/bin:$PATH"

revision=cc4c3e43aa0a863ad2fc4adab8f930277d181900
git -C "$work/patched-borg-c" init -q
git -C "$work/patched-borg-c" fetch --depth=1 https://github.com/diegoami/patched-borg-c.git "$revision"
git -C "$work/patched-borg-c" checkout --detach FETCH_HEAD

headless-runner-c prepare --source "$work/patched-borg-c" \
  --build "$work/vanilla-build" --specimen "$work/vanilla.json"
```

`prepare` resolves the current [Angband upstream HEAD](https://github.com/angband/angband)
and fetches that commit into the external harness checkout. It builds the
official source with the pinned measurement hooks and writes a specimen with
the exact engine and Borg commit and build receipt hash. Passing `--revision`
with an official commit reproduces a source pin. The verified upstream HEAD
was `c14fa18b0c94c29904ce834f243a5d2af1152935`. Each run uses the local specimen
and can run offline. A new upstream revision needs its own compatibility evidence.

```sh
cd "$work/unrelated"
headless-runner-c --specimen "$work/vanilla.json" \
  --seed 42 --turn-cap 1000 --timeout 120 --stall-timeout 30 \
  --output-dir "$work/results"
```

The default selector is `original-c-borg`. The verified command exits 0
and prints the attempt directory and `turn_cap`.

```sh
headless-runner-c --borg patched-borg-c --specimen "$work/vanilla.json" \
  --seed 42 --turn-cap 1000 --timeout 120 --stall-timeout 30 \
  --output-dir "$work/vanilla-mismatch"
```

This selector conflict exits 2 before launch or output creation.

## Select patched-borg-c

Existing specimens keep their original IDs. The old selector remains an alias.

```sh
python3 -I -B "$work/patched-borg-c/tools/measure-native.py" prepare \
  --ref "$revision" --observe --output "$work/observer-build"
headless-runner-c pin --source "$work/patched-borg-c" --build "$work/observer-build" \
  --specimen "$work/patched-borg-c.json"
```

For an existing compatible observer build, use `pin` with its directory
containing `build.json` and the matching harness checkout. Keep the specimen,
build and harness checkout together when moving the bundle. Specimen paths are
relative to the JSON file. The specimen pins the native build receipt. The
native harness checks the executable and game data against that receipt before
launch. Builds may differ across compilers and build locations.

```sh
cd "$work/unrelated"
headless-runner-c --borg patched-borg-c --specimen "$work/patched-borg-c.json" \
  --seed 42 --turn-cap 1000 --timeout 120 --stall-timeout 30 \
  --output-dir "$work/results"

headless-runner-c --borg original-c-borg --specimen "$work/patched-borg-c.json" \
  --seed 42 --turn-cap 1000 --timeout 120 --stall-timeout 30 \
  --output-dir "$work/mismatch"
```

The first command exits 0 and prints the attempt directory and `turn_cap`.
The second exits 2 before launch, identifies both selectors, and suggests
a matching selector or specimen. It leaves the mismatch output path untouched.

The cap is an absolute engine tick, starting from tick 1 in the verified game.
An ordinary move uses about ten engine ticks at normal speed. The native run
ends at the tick cap, a natural end, a wall limit or an observed turn stall.
Output includes the actual outcome. Wall limits, stalls and engine failures
return a nonzero status. Fresh birth uses the harness's fixed Human Warrior
input and the native system clock. The time-dependent metadata in saves and
logs can vary between runs.

## Output and read-only checks

Supply `--output-dir` for every invocation. Choose an ordinary directory or an
external results checkout. Use a new `attempt-*` subdirectory for each run.
Concurrent invocations and retries under the same root get distinct paths.
The runner and native harness write locally. Publication is a separate
explicit action.

The attempt contains `manifest.json` and `harness.log`. Native output is
preserved under `native/`, including `result.json`, `terminal.log`,
`trace.txt`, preferences, maps and checkpoint saves. The wrapper manifest
records the effective controls, identities and final state. Its artifact paths
are relative to the attempt. The native receipt retains the original schema and
per-file hashes. For a native preflight failure, use the harness log and native
result to identify the changed input.

To exercise checkout permissions, use a disposable copy of the toolkit with
`chmod -R a-w "$toolkit"`. Set
`PATH="$toolkit/components/headless-runner-c:$PATH"` to execute directly from
that checkout. From `"$work/unrelated"`, repeat the supported command with
the same specimen and an external output directory. Run under
`strace -f -e trace=%file -s 4096 -o "$work/files.strace"` to inspect file
access by the runner, native engine and snapshot children.

## Provenance and scope

The runner uses the unmodified [native measurement harness](https://github.com/diegoami/patched-borg-c/blob/cc4c3e43aa0a863ad2fc4adab8f930277d181900/tools/measure-native.py)
and its [observer](https://github.com/diegoami/patched-borg-c/blob/cc4c3e43aa0a863ad2fc4adab8f930277d181900/tools/native-observer.c)
at the inventory pin. The upstream [named-play launcher](https://github.com/diegoami/patched-borg-c/blob/cc4c3e43aa0a863ad2fc4adab8f930277d181900/run-borg-headless.py)
uses the same measurement harness for a separate operation. The toolkit
references the source checkout and local native build. Upstream code and game
data retain their original credits and license terms for
[vanilla Angband](https://github.com/angband/angband/blob/c14fa18b0c94c29904ce834f243a5d2af1152935/docs/copying.rst)
and [patched-borg-c](https://github.com/diegoami/patched-borg-c/blob/cc4c3e43aa0a863ad2fc4adab8f930277d181900/docs/copying.rst),
including the Angband/GPLv2 licensing and asset exceptions.

The verified operation is a fresh run. Resume, recording, offline viewing,
verified replay and human takeover need their own adapters or evidence.
