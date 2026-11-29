# headless-runner-c

Run a fresh, seeded game with the original C Borg from vanilla Angband or
explicitly select `patched-borg-c`. Both use the test frontend and the observer
shipped with this component.

## Install

The component needs no build or package install: it is one Python script plus
the native adapter and observer it ships with. Copy it anywhere you like and put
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
Earlier specimens from this toolkit also work with the current selectors.
All launches use local files. Keep each specimen with its build directory,
since the specimen resolves the build path relative to its JSON file. The
runner checks the pinned build receipt, executable and game data before launch.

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
[native/ATTRIBUTION.md](native/ATTRIBUTION.md). The verified operation is a
fresh run. Resume, recording, offline viewing, verified replay and human
takeover need their own adapters or evidence.
