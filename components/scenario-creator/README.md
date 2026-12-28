# scenario-creator

Generate a native C scenario save once, record its hash, and compare what
the Borg does with disposable copies of those identical bytes on two
pinned game builds. `explore` runs the same flow without build pins or
expected outcomes against any prepared C builds. The toolkit ships the
editable `killpower-662` fixture, six authored scenarios with pinned builds,
and the [`ownfoe-721` pending fix scenario](fixtures/ownfoe-721/README.md).
You can also supply a scenario by filesystem path.

## Install

The component needs no build or package install: it is a Python CLI with
a bundled scenario fixture. Copy it anywhere you like and put it on
`PATH`, or invoke it by absolute path; the commands below work from a
directory unrelated to your checkout.

Running needs Python 3.12+. Preparing a build on Linux also needs Git, a
C toolchain, CMake 3.12+ and Make. The comparison itself runs offline
from prepared builds. The upstream qualification walkthrough uses `jq`
to edit example manifests. Scenario Creator itself does not require `jq`.
The default test frontend needs no display server, X11 headers, or curses
headers. Add `prepare --interactive` and install the curses development
headers to enable terminal play.

```sh
toolkit=/absolute/path/to/angband-tooling
work=/absolute/path/to/external-work
```

`$toolkit` is a read-only checkout in the walkthrough below. `$work` is
a caller-selected ordinary directory holding every build, save, log and
result. Nothing is written back into the checkout; delete `$work` when
you are done. Every command that writes takes an explicit
`--output-dir` (or `--build`) under `$work`, each attempt gets its own
`attempt-*` directory, and the per-build fixture refresh takes the same
lock as the build, so retries and concurrent runs sharing a build pair
cannot overwrite one another.

## The scenario

`killpower-662` is extracted from the historical
[angband-scenarios](https://github.com/diegoami/angband-scenarios) kit
with its source configuration, and documents a real defect: the Borg
tracked a wounded monster's power through a rounded percentage, so a
floating eye at 1 hp was priced as **0 power** — nothing worth
attacking. See the [fixture README](fixtures/killpower-662/README.md)
for the case table, the before/after and control documentation, the
editable parameters and the provenance of every file.

The fixture manifest pins the two builds it compares:

| Build | Repository | Revision |
| --- | --- | --- |
| `base` (before) | [patched-borg-c](https://github.com/diegoami/patched-borg-c) | `490e8aca0e194484863f4d799c7e373a167606ba` |
| `fix` (after) | [patched-borg-c](https://github.com/diegoami/patched-borg-c) | `8f4ea49e8bc783f41a8b859b893afd1437036946` |

Both are obtainable from a permitted Borg repository, and the difference
between them is exactly the scenario's fix (the carried tracked-health
patch). The manifest records which repository and revision each build
must come from, and the runner rejects anything else.

## Public commands

```sh
scenario-creator prepare [--scenario NAME|PATH] [--repo patched-borg-c|angband] [--revision SHA]
                         [--upstream-revision SHA]
                         [--source DIR] [--jobs N] --build DIR
```

Fetches the pinned revision from the selected permitted repository (or a
local checkout with `--source`, fetching disabled), exports it, compiles
the game and the selected scenario's fixture targets (`killpower-662` by
default), and writes a `build.json`
receipt recording the source pin, provenance, compiler, platform, and
binary, game-data and **source-tree** hashes — the fixture programs
compile from that exported tree, so every comparison first verifies the
tree is still the prepared state; an edit under the build's `source/src`
after prepare is rejected instead of measured. Omit `--revision` to
build the repository's current HEAD. The build directory is reusable:
the fixture programs are recompiled from the active scenario before
every comparison. Both commands acquire `/tmp/angband-validation.lock`
internally. `--upstream-revision`
optionally records an upstream Angband base SHA in the receipt for builds
whose tree does not carry it; `explore` records that in `engine.upstream_revision`
(and also falls back to a scenario manifest build with the same repository
and revision). A failed
prepare leaves an incomplete build; remove the directory before
retrying.

```sh
scenario-creator run --scenario NAME|PATH --build LABEL=DIR [--build ...]
                     [--case MODE ...] [--timeout S] --output-dir ROOT
```

Validates every provided build against the manifest pins, generates each
case's save **once** with the generator build, records the save's
SHA-256, copies the identical bytes into a fresh profile per build, and
runs the observer on each copy. Every observation must match the
manifest's expected assertion count and log patterns, load the save, and
leave its copy byte-identical. `identical_logs` entries require the two
builds' raw logs to match byte for byte (the controls). The attempt's
`result.json` (`angband-tooling/scenario-result/v1`) records the tool
and observer identity, each build's repository, revisions, Borg and
engine identity (including the manifest's upstream Angband revision),
receipts, binary hashes, the fixture source hashes as compiled, the save
hashes, every observation, and the comparisons. Exit 0 when everything
passes, 1 on an expectation mismatch, 2 on a rejection before any
launch.

```sh
scenario-creator explore --scenario NAME|PATH --generator LABEL
                         --build LABEL=DIR [--build ...]
                         [--case MODE ...] [--timeout S] --output-dir ROOT
```

Runs an exploratory comparison against one or more prepared C builds with
free labels. It accepts a draft manifest with no build pins or expected
results. `--generator` names one of the `--build` labels, and build
directories must be distinct. It still
validates every receipt, executable, game data and exported source-tree
hash through `check_build(manifest=None)`, which skips only the manifest's
repository and revision pins. It generates each selected save once with
the generator build and observes disposable copies of those exact bytes on
every provided build, including the generator.

Each appends an `attempt-*` directory containing the saves, profiles,
logs and an `angband-tooling/scenario-exploration/v1` result with
`mode: "exploratory"` and `operation: "scenario_exploration"` (never the
pinned comparison schema or its `ok` field). The result records the
`timeout`/`jobs`, each
build's receipt, engine/Borg identity and source provenance (including
`{"kind": "local_checkout", "path": ...}` for `--source`), each build's
fixture compile outcome and fixture/observer hashes, each generated save
hash, and per build and case:
whether the observer ran, setup/load status, exit code, native assertion
summary and counts, save-copy integrity, and the observer's log lines and
hashes. Pairwise comparisons record whether the logs are byte-identical
and, when they differ, the unified diff lines; the command also prints the
per-build lines and differing log lines. A comparison is unavailable
(`identical: null` with a reason) for any build that did not run, errored,
or has an empty or missing log. Fixture sources and binaries are re-hashed
after each observation, marking the observation suspect if a concurrent
scenario refresh changed them. Exit 0 when every build compiled the
fixture, every save was generated and every observer loaded the save,
exited 0, left its copy unchanged, reported a `finished: N/M passed`
native assertion summary, and kept the fixture unchanged, regardless of
whether that summary records failed assertions or logs differ; exit 1
when a setup or launch step failed (for example fixture compile, generator
failure, timeout, load rejection, changed save copy or changed fixture),
after completing the other builds where possible; exit 2 on invalid
arguments or build receipts before creating an attempt. Like the pinned
comparison it does not publish anywhere, and `run` remains the pinned
qualification command.

```sh
scenario-creator observe --scenario NAME|PATH --build LABEL=DIR --mode MODE
                         --save FILE --timeout S --output-dir ROOT
```

Runs the observer once on a disposable copy of an existing savefile —
for probing a save you already have, and for checking that a build
accepts it. Exit 0 when the save loads, 1 when the observer cannot set
up (a fixture problem, reported with its `SETUPFAIL` reason), 2 when
the engine rejects the save bytes. The result records the observer
binary and fixture source hashes like the comparison does.

## Milestone 1 qualification

Run on Linux x86-64 with Python 3.14.4, GCC 15.2.0, CMake 4.2.3 and Make
4.4.1, from `$work/unrelated` with a read-only toolkit checkout, builds
fetched from the permitted remotes, and all output under `$work`.
`runner` below is `$toolkit/components/scenario-creator/scenario-creator`.

### 1 · Generate once, compare identical bytes

```sh
cd "$work/unrelated"
"$runner" prepare --repo patched-borg-c --revision 490e8aca0e194484863f4d799c7e373a167606ba --build "$work/base-build" --jobs 8
"$runner" prepare --repo patched-borg-c --revision 8f4ea49e8bc783f41a8b859b893afd1437036946 --build "$work/fix-build" --jobs 8
"$runner" run --scenario killpower-662 \
  --build "base=$work/base-build" --build "fix=$work/fix-build" \
  --output-dir "$work/out"
```

All 30 observations (15 cases × 2 builds) passed and the run exited 0.
The generator wrote each save once on the `base` build; the observers
ran disposable copies of those exact bytes. The recorded hashes include:

| Save | SHA-256 |
| --- | --- |
| `killpower662-cross.sav` | `7c2403313dd12d484968d5894c89bd4805f7861a5fecdeffec8a1e1cfb5f1935` |
| `killpower662-cross-full.sav` | `0dfc52213bd92460a71e65d48c0eef0624229d38bedea884fc2752799ec76281` |
| `killpower662-two.sav` | `2f85430fbb5b4613bdd9e5b3ffcfff88bd2ed44be2fde372dc0875fc5957da20` |

The `cross` case shows the documented difference on the same bytes —
the before build never prices the shot, the after build casts:

```text
logs/observe-base-cross.log   TURN 2 x=11 flowed=1 keys=1 sequence=6
                              STATE crossed=0 cast=0 x=11 eye_hp=1
                              OUTCOME crossed=0 cast=0 x=11
logs/observe-fix-cross.log    TURN 2 x=11 flowed=1 keys=12 sequence=*p366665maa5
                              STATE crossed=0 cast=1 x=11 eye_hp=1
                              OUTCOME crossed=0 cast=1 x=11
```

The same witnesses hold in the other families: `shoot` (`acted=0
cast_spell=0` before, `acted=1 cast_spell=1` with `*p6665maa5` after),
`one`/`two`/`zero` (tracked power 0/1/0 before, 1/2/1 after) and
`live-cross` (the before build's mage is paralysed and killed by the
floating eye; the after build casts and is never gazed).

### 2 · Control and identities

The full-health controls are byte-identical between the two builds:

```text
base/fix/full: byte-identical
base/fix/shoot-full: byte-identical
base/fix/cross-full: byte-identical
```

`logs/observe-{base,fix}-cross-full.log` both show `TURN 2 x=11
flowed=1 keys=12 sequence=*p366665maa5` and `OUTCOME crossed=0 cast=1
x=11`; `cmp` confirms identical bytes. The run manifest identifies
everything used:

- game revisions: patched-borg-c `490e8aca0e194484863f4d799c7e373a167606ba`
  and `8f4ea49e8bc783f41a8b859b893afd1437036946`, both declared in the
  manifest with the official Angband import
  `c14fa18b0c94c29904ce834f243a5d2af1152935` as their upstream revision
- Borg revisions: patched-borg-c at the same two commits (the `fix`
  build adds exactly the tracked-health carry `0147`)
- observer: `killpower-662/saveplay` from angband-scenarios
  `42292ec145c7a7c1b1358ef42a28c7369c84382e`, recompiled per build;
  configuration `borg.txt` SHA-256
  `ffd2a2dc635bd7afd08e5cfa4dcaf5c039eb01774ba83ce462ceac846477c57c`
- binaries: `angband` SHA-256 `2dd381a259886ea27fcde2b68253e7558a135bc953e56bb2d45419de954d3642`
  (base) and `1a1ae275668cbc9a2f50ad7caf42cd46e8ba13493285524a3e66682cdf998798`
  (fix); observer binaries `2a20ad8415da9ff519e9da3a631d35f403435915219f5d2f5df6c839b94033d3`
  and `90b3eeaf23b1f0781fd0283c291545777b24a9a856c880eecf7cc81f3f9ecb28`
- the pinned source tree each observer was compiled from: each build
  receipt pins all 696 files under its exported `src/` tree, and every
  comparison verifies them before generating or observing anything

The same qualification was also run at the first review head
(`c8b33dcb`) and reproduced independently by the reviewer on Debian GCC
12.2.0 and CMake 3.31.6: the executable hashes are build-specific, but
every save hash above is toolchain-independent and matched exactly.

### 3 · Edit a parameter and regenerate

Copy the fixture, edit one documented parameter — the eye's true hp in
`mode_hp()` — regenerate, and read the change:

```sh
mkdir "$work/my-killpower" && cd "$work/my-killpower"
cp "$toolkit/components/scenario-creator/fixtures/killpower-662/"{savegen.c,saveplay.c,scenario.json,borg.txt} .
sed -i 's/if (streq(mode, "two")) return 2;/if (streq(mode, "two")) return 3;/' savegen.c
cd "$work/unrelated"
"$runner" run --scenario "$work/my-killpower" --case two \
  --build "base=$work/base-build" --build "fix=$work/fix-build" \
  --output-dir "$work/editout"
```

The regenerated save's hash changed to
`46d52ed1c00fb06829b26bff83fa618bb7e1c0b48aab8cbae3889280fe82ba4e`, and
both builds fail their pinned expectations with the new measured lines:

```text
base KILLINFO ... game_hp=3 borg_power=2 injury=79 attack_cap=4
      OUTCOME power_ok=0 borg_power=2
fix  KILLINFO ... game_hp=3 borg_power=4 injury=70 attack_cap=8
      OUTCOME power_ok=1 borg_power=4
```

Pinning those lines in `my-killpower/scenario.json` (the `two` case's
`matches`) makes the same command exit 0 — the authoring loop: edit
`savegen.c`, run, read the observer log, pin the expectations. The
[fixture README](fixtures/killpower-662/README.md) walks through it.

### 4 · Incompatible build and input

Prepare a build from the other permitted repository — upstream Angband
at `c14fa18b0c94c29904ce834f243a5d2af1152935` — and try to use it as the
scenario's before build:

```sh
"$runner" prepare --repo angband --revision c14fa18b0c94c29904ce834f243a5d2af1152935 --build "$work/vanilla-build" --jobs 8
"$runner" run --scenario killpower-662 \
  --build "base=$work/vanilla-build" --build "fix=$work/fix-build" \
  --output-dir "$work/out"
```

This exits 2 before creating any attempt or launching anything:

```text
scenario-creator: Build 'base' is incompatible with this scenario: it was
prepared from 'angband', but the scenario pins 'patched-borg-c'. Prepare a
build from patched-borg-c
```

A tampered build is rejected the same way. The observer compiles from
the build's exported source tree, so the receipt pins all files under
that tree (696 for each pinned build) and every comparison verifies
them first. Edit one line of the base build's Borg source after
prepare — for example `kill->power = (m_ptr->maxhp * pct) / 100;` to
`kill->power = m_ptr->hp;` in `source/src/borg/borg-flow-kill.c`, the
tracked-health defect itself — and run the comparison again:

```text
scenario-creator: .../base-build/source/src/borg/borg-flow-kill.c is
missing or changed since prepare. The fixture programs compile from this
tree; prepare a fresh build to change it
```

Exit 2, no attempt created, the generated saves and the toolkit fixture
unchanged. Without the check that edit would have changed what the
comparison measures while the receipt still certified the pinned
revision. Restoring the file and re-running passes again; a patched-borg-c
build at any other revision is rejected with its identity and the
pinned revision.

An incompatible input is identified the same way. Take the generated
`killpower662-two.sav`, change the first block's savefile version in a
copy (byte 24, as a save from an engine version this build cannot load
would), and observe it:

```sh
"$runner" observe --scenario killpower-662 --build "fix=$work/fix-build" \
  --mode two --save "$work/incompatible.sav" --output-dir "$work/out"
```

The observer's engine rejects the load (`SETUPFAIL load` in the log),
the command exits 2 with "the build rejected the save", and the
attempt's `result.json` records `load_rejected: true` and
`save_copy_unchanged: true`. A fixture that cannot set up after a
successful load is reported separately: `observe` exits 1 with the
observer's own `SETUPFAIL` reason instead of blaming the save. After
every rejection the toolkit's fixture tree and each generated save were
re-hashed and unchanged (`2f85430f...` above); the disposable copy is
quarantined in its own attempt directory.

## Exploratory comparison (milestone 2)

Qualified on Linux x86-64 with Python 3.14.4, GCC 15.2.0, CMake 3.31.10
and Make 4.4.1 from `$work/unrelated`, with all builds, saves and results
under the external work directory. Two prepared builds that are not pinned
by `killpower-662` were compared through the bundled scenario:

```sh
"$runner" prepare --repo patched-borg-c \
  --revision c06ea80861862434fbd4383876d0538cb3686bae \
  --build "$work/product-build" --jobs 8
"$runner" prepare --repo angband \
  --revision df767401d73577d5164d635fe8203eb5c95d0470 \
  --build "$work/vanilla-build" --jobs 8
"$runner" explore --scenario killpower-662 --generator product \
  --build "product=$work/product-build" \
  --build "vanilla=$work/vanilla-build" \
  --output-dir "$work/explore-out" --jobs 8
```

The command exited 0 with `setup_ok: true`: all 15 cases generated once
(`cross` save SHA-256
`7c2403313dd12d484968d5894c89bd4805f7861a5fecdeffec8a1e1cfb5f1935`)
and all 30 observations loaded, reported `1/1 passed`, exited 0 and left
their disposable copy unchanged. Every pairwise comparison reported
`logs differ`, with the differing lines printed and stored in the result;
for example `product`/`vanilla` `cross` showed:

```text
-  kill_power_matches_hp  KILLINFO k=1 race=floating eye maxhp=13 game_hp=1 borg_power=1 injury=90 attack_cap=2
+  kill_power_matches_hp  KILLINFO k=1 race=floating eye maxhp=13 game_hp=1 borg_power=2 injury=90 attack_cap=4
-NOTE # Performing attack type 4 with value 4.
+NOTE # Performing attack type 4 with value 8.
```

Then a local, unpushed commit prepared with `--source` was observed too:
the clone's `main` plus one local commit
`beadc3a61585dda46b8007969c79877a439d61b3` prepared from
`$work/local-checkout` (source binary SHA-256
`cfd5aebbd79b0ed7ea2ec5ca04622d280147708f21bc0c4c47bd623d9da150ae`).
The receipt recorded
`"source_provenance": {"kind": "local_checkout", "path": ".../local-checkout"}`
and `explore --case one --generator local --build local=... --build product=...`
accepted it with exit 0, all observations OK and
`local/product/one: byte-identical`. The offline test suite also covers
fixture compile failure and save-load rejection reported for the affected
build while the other build still completes (exit 1), and assertion
failure or log differences leaving exit 0.

## Play or record a generated save

Use the attempt directory containing `result.json` from `run` or `explore`.
Both commands check the requested case's generated save and Borg configuration
against the recorded hashes. Every launch stages a new, writable copy in a
unique external session directory and writes a `session.json` receipt.

```sh
runner="$toolkit/components/scenario-creator/scenario-creator"
revision=cc4c3e43aa0a863ad2fc4adab8f930277d181900
"$runner" prepare --interactive --repo patched-borg-c --revision "$revision" \
  --build "$work/play-build" --jobs 6
"$runner" explore --scenario killpower-662 --case one --generator play \
  --build "play=$work/play-build" --output-dir "$work/scenario" --jobs 6
"$runner" play --attempt "$attempt" --case one --build "$work/play-build" \
  --output-dir "$work/play"
```

Set `attempt` to the directory printed by `explore`, with `result.json`
removed from the path. In a terminal, press Space at the title screen, use
`C` for the character sheet and Escape to leave it, and press Ctrl-X to save
and exit. Dismiss any final screen with Escape. Rerunning `play` starts
from the original generated bytes. The
session's save can be updated by play, and its Borg profile comes from the
generated attempt.

Recording uses the bundled C terminal recorder in the actual game loop. Use a
C runner specimen prepared with `--record` at the supported recorder pin.
The recorder uses the C runner's measurement configuration and retains the
loaded engine RNG. The observer used for scenario comparisons operates on a
separate fixture loop with its own seed. To vary the authored game start,
regenerate its save with different fixture parameters or seed.

```sh
c_runner="$toolkit/components/headless-runner-c/headless-runner-c"
flock /tmp/angband-validation.lock "$c_runner" prepare --record --borg patched-borg-c \
  --revision "$revision" --build "$work/record-build" --specimen "$work/record.json"
"$runner" record --attempt "$attempt" --case one --specimen "$work/record.json" \
  --seed 42 --turn-cap 50 --output-dir "$work/record"
frames=$(find "$work/record" -name frames.jsonl -print -quit)
"$toolkit/components/legacy-c-frame-viewer/view-recorded-frames" "${frames%/frames.jsonl}" --turn 50 --dump
```

The native recording harness supplies its own startup input and enforces the
wall and stall limits. The frame file and the C runner manifest are under the
record session's `recordings` directory. The session's `runner.log` records
its exit and diagnostics.

On the pinned build, two curses launches opened separate copies of the
level 20 Human Warrior save and exited 0 after saving. The source hash
`75a603c93f18fb70bbde71568a16a6f692f76500f9c78f9f8793ba65fc1b6157`
matched both receipts and remained unchanged. Two recordings at seed 42
reached tick 50 with three Borg decisions and produced byte-identical
8-frame logs at SHA-256
`e290a66c2107c2a9c98722225bae9775d35a68a5074589c6620cbb15eb78f93b`.
The offline viewer rendered the last available frame at tick 15 with the
Human Warrior on dungeon level 5 at 210 HP.

## Offline and read-only checks

Prepare every build first (with `--source` for a local checkout of a
permitted repository, fetching disabled), then run the comparison with
the network unavailable: only the prepared builds and the read-only
toolkit are read. For a read-only check, clone the toolkit and remove
write permission, then run every command above by absolute path from an
unrelated directory with an external output root:

```sh
git clone -q <this-repository> "$work/toolkit-ro"
chmod -R a-w "$work/toolkit-ro"
```

The qualification above ran exactly that way. Use
`strace -f -e trace=%file -s 4096 -o "$work/files.strace"` to inspect
writes from the runner and the fixture programs; the only writes land
under `$work`. Run the offline test suite with
`python3 -B components/scenario-creator/test_scenario_creator.py`.

## Authored scenario imports

Each pair uses [patched-borg-c](https://github.com/diegoami/patched-borg-c).
The before build generates each save. The two observers load disposable copies
from that single generation. The fixtures retain their pinned source profiles.

| Scenario | Before | After | Evidence |
| --- | --- | --- | --- |
| `flowkillhall-98` | `9ca986616cca66fe0f09de2b4cdc48591f94d33d` | `2c96f8d3a4de74649857c4a36758ad62fc309f7e` | 4 cases. The single flow change resets per-monster decisions. `leak` starts flowing, `hall` stops, and `reverse` and `hallctl` are byte-identical. |
| `killspeed-663` | `10919ea0301e948e2236fba8f6621c16ade78f2b` | `9d42c961c5aa655509feb2b2fad60fcac3651603` | 10 cases. The tracking change records net monster speed on both tracking paths. The hasted example tracks 120 instead of 110. `plain`, `live-plain`, and `hunt-plain` are byte-identical. |
| `lightmap-644` | `41eef0bfe22b35f82ec8788cb5f3f2664e68b564` | `046d18d5450a657659b0f811c63dfa13fcd4feb2` | 7 cases. The pair includes the torch-radius correction and the bounded geometry scan. `retreat`, `worm`, and `lure` retain their monster record on the after build. `stay` and `live-bounce-lit` are byte-identical. |
| `recallpoison-661` | `a314ec9dcf1a4b5c7caf1fe1de6ab2923d9ab7c6` | `2264471e1ac5580895961ff6ca689e4ccbfef378` | 8 cases. The carry changes Recall rest and healing in `borg-caution.c`. `lethal-no-cure` stops choosing rest. `hunted` and `survivable` still fail the historical assertions on both builds. `survivable`, `unpoisoned`, and `live-survivable` are byte-identical. |
| `speedmodel-648` | `4f0077d42f2fe7d77c0b300af5eb016b25cffb6f` | `f05c8186fd982c311da40291161f76e539aa0337` | 5 cases. The haste carry includes timing, message, speed, and danger changes. After the carry, Borg speed matches the engine under Slow, Terror, and combined Fast and Terror. `none` and `fast` are byte-identical. |
| `statcurse-645` | `23450e8f407471083b1d6e5f54cf123b432933ca` | `f2a0d41023c388f55776f5f078190ca60df6a5f8` | 3 cases. The trait change incorporates worn stat curses in derived stats. The Weak and Sickly cases match the engine after the change, and `plain` is byte-identical. |

For each row, use the scenario name and the two full pins from the table:

```sh
runner="$toolkit/components/scenario-creator/scenario-creator"
git clone --no-checkout https://github.com/diegoami/patched-borg-c.git "$work/patched-history"
"$runner" prepare --repo patched-borg-c --source "$work/patched-history" \
  --revision "$base_pin" --build "$work/$scenario-base" --jobs 6
"$runner" prepare --repo patched-borg-c --source "$work/patched-history" \
  --revision "$fix_pin" --build "$work/$scenario-fix" --jobs 6
"$runner" run --scenario "$scenario" --build "base=$work/$scenario-base" \
  --build "fix=$work/$scenario-fix" --output-dir "$work/results/$scenario" --jobs 6
```

All six `run` commands exited 0 on Linux x86-64 with GCC 14.2.0 and
CMake 3.31.10. The results recorded 37 generated saves, 74 matching
observations with unchanged input copies, and 13 byte-identical controls.
For an expected `0/1` assertion, the native program loaded and observed the
save and the pinned assertion mismatch matched the manifest.

## Authoring a scenario

A scenario is a directory containing `scenario.json`, `savegen.c`,
`saveplay.c` and `borg.txt`. Write the generator to set up the smallest
state that reaches the changed behavior and the observer to log a specific
outcome from that state. Include a nearby control where the outcome should
stay the same. The bundled [fixture README](fixtures/killpower-662/README.md)
and the [original authoring guide](https://github.com/diegoami/angband-scenario-creator/blob/7673c88a27e1b3313aea2a4cd060a52185198604/README.md)
show how to implement both C programs.

A draft manifest needs the schema and the case-to-save mapping. It can
also record the tracker issue and fixture provenance. `borg_config`
defaults to `borg.txt`.

```json
{
  "schema": "angband-tooling/scenario/v1",
  "name": "flowkillhall-upstream",
  "issue": "https://github.com/diegoami/neo-angband-tracker/issues/98",
  "cases": {
    "leak": {"save": "fk98-leak"},
    "reverse": {"save": "fk98-reverse"},
    "hall": {"save": "fk98-hall"},
    "hallctl": {"save": "fk98-hallctl"}
  }
}
```

### Qualify a tracker fix for upstream Angband

For a pending fix with a local candidate, see the
[`ownfoe-721` qualification](fixtures/ownfoe-721/README.md).

Start from the upstream commit the fix targets. Apply the tracker patch
and commit it locally in an Angband checkout outside the toolkit. Use
`prepare --scenario` to compile the authored fixture on each commit, then
`explore` to give both builds copies of the same save per case. Check
`setup_ok`, each observation's `loaded` and `save_copy_unchanged` fields,
the outcome lines, and the control log comparisons. Native assertion
differences are evidence to inspect even when `explore` exits 0. If a
build rejects the save or the fixture fails to compile, the report records
the failure per build and case.

The following reproduces the workflow on the [tracker's hallway fix](https://github.com/diegoami/neo-angband-tracker/issues/98).
To recreate the before-submission step, it exports the patch from the
[landed upstream commit](https://github.com/angband/angband/commit/380ab30383abd8e8d184882c96d689d83f6fec86).
For a pending fix, use its patch and the upstream base it applies to.
The example reuses the attributed `flowkillhall-98` fixture already in the
toolkit. The tracker is the source of the issue and configuration provenance.

```sh
runner="$toolkit/components/scenario-creator/scenario-creator"
fixture="$toolkit/components/scenario-creator/fixtures/flowkillhall-98"
base=c14fa18b0c94c29904ce834f243a5d2af1152935
landed=380ab30383abd8e8d184882c96d689d83f6fec86

git init -q "$work/angband"
git -C "$work/angband" fetch --depth=2 --no-tags https://github.com/angband/angband.git "$landed"
git -C "$work/angband" checkout --detach "$base"
git -C "$work/angband" diff --binary "$base" "$landed" > "$work/flowkillhall.patch"
git -C "$work/angband" apply --index "$work/flowkillhall.patch"
git -C "$work/angband" commit -m 'Apply the hallway fix to its upstream base'
candidate=$(git -C "$work/angband" rev-parse HEAD)
test "$(git -C "$work/angband" rev-parse "$candidate^{tree}")" = \
     "$(git -C "$work/angband" rev-parse "$landed^{tree}")"

draft="$work/flowkillhall-upstream"
mkdir -p "$draft"
cp "$fixture/savegen.c" "$fixture/saveplay.c" "$fixture/borg.txt" "$draft/"
jq '.name = "flowkillhall-upstream" | del(.repositories, .builds, .generator, .identical_logs) |
    del(.cases[].expect)' "$fixture/scenario.json" > "$draft/scenario.json"
"$runner" prepare --repo angband --source "$work/angband" --revision "$base" \
  --scenario "$draft" --build "$work/base-build" --jobs 6
"$runner" prepare --repo angband --source "$work/angband" --revision "$candidate" \
  --upstream-revision "$base" --scenario "$draft" --build "$work/candidate-build" --jobs 6
"$runner" prepare --repo angband --revision "$landed" \
  --scenario "$draft" --build "$work/landed-build" --jobs 6
"$runner" explore --scenario "$draft" --generator before \
  --build "before=$work/base-build" --build "candidate=$work/candidate-build" \
  --build "landed=$work/landed-build" --output-dir "$work/explore-final" --jobs 6
```

For a repeatable qualification, add the canonical `repositories` map,
each `builds` label with its repository and full commit SHA, the
`generator` label, and each case's `expect` with its per-build assertion
count and log patterns. Add `identical_logs` triples for the unchanged
controls. `run` and `observe` require the pins. The example's upstream
observations matched the bundled fixture's existing expectations, so the
qualification can reuse them with the upstream pins.

```sh
qualified="$work/flowkillhall-qualified"
mkdir -p "$qualified"
cp "$draft/savegen.c" "$draft/saveplay.c" "$draft/borg.txt" "$qualified/"
jq --arg base "$base" --arg fix "$landed" '
  .name = "flowkillhall-upstream" |
  .repositories = {"angband": "https://github.com/angband/angband"} |
  .builds.base = {repository: "angband", revision: $base} |
  .builds.fix = {repository: "angband", revision: $fix}
' "$fixture/scenario.json" > "$qualified/scenario.json"
"$runner" run --scenario "$qualified" --build "base=$work/base-build" \
  --build "fix=$work/landed-build" --output-dir "$work/qualification" --jobs 6
```

On Linux x86-64 with Debian GCC 14.2.0 and CMake 3.31.10, the draft
generated four saves and loaded all 12 disposable copies unchanged.
`leak` changed from `flowed=0` to `flowed=1` and `hall` changed from
`flowed=1` to `flowed=0`. Both controls (`reverse` and `hallctl`) had
byte-identical logs across all three builds. The local candidate's logs
matched the landed build on all four cases. The separate pinned `run`
matched all eight expectations and both byte-identical controls.

## Limitations

- M1 qualifies generated native C scenarios on pinned patched-borg-c
  builds. Cemetery incident replay, cross-engine scenarios, and the
  `zero`-build boundary (tracker draft #679) are separate milestones; the fixture README records what was
  dropped from the source manifest and why.
- The before build's `cross` expectation is pinned to the measured
  product behaviour (`x=11`, no cast) rather than the source kit's
  pristine-base walk to `x=15`; the no-cast defect is the same. Other
  Angband or patched-borg-c revisions are untested for this scenario and
  are rejected.
- Savefile format compatibility beyond the pinned pair is asserted only
  by the engine's own loader: `observe` reports a load rejection
  instead of a diagnosis of which block version differs.
- The runner compares behavior through the fixture observer; it does
  not measure population survival or progress, and neither `run` nor
  `explore` publishes anywhere. `explore` reports observed differences
  without deciding pass/fail and requires a scenario manifest with cases
  and fixture sources. Attribution and the update owner are in
  [ATTRIBUTION.md](ATTRIBUTION.md). See the [compatibility table](../../docs/compatibility.md)
  for qualified builds and operations.
