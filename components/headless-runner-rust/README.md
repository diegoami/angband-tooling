# headless-runner-rust

Run a fresh, seeded Human Warrior game with **borg-rs** or
**Parametrized-Borg**. Each specimen uses its project's native Angband
engine, `borgh` headless frontend, and existing harness scripts. Synthetic
starts can load a native save, start at a fixed depth, place named monsters,
or apply a character build record.

## borg-rs specimen (M1)

On Linux, install Git, Python 3.12, Bash, GNU coreutils, a C compiler, binutils,
CMake, Make, the X11 development headers, and a Rust toolchain with Cargo.
The X11 headers are needed to compile this Angband build. Running the headless
frontend requires the linked runtime libraries and works without a display.

Set `toolkit` to the absolute path of your angband-tooling checkout. Choose a
writable directory outside both repositories for the build, specimen, and
runs. These commands use a new temporary directory and can run the toolkit
from a read-only checkout.

```sh
toolkit=/absolute/path/to/angband-tooling
work=$(mktemp -d /tmp/angband-rust.XXXXXXXX)
runner="$toolkit/components/headless-runner-rust/headless-runner-rust"
borg_pin=d75e17a5ae743114c9b745934d36721800216f45

git init -q "$work/borg-rs"
git -C "$work/borg-rs" fetch --depth=1 https://github.com/diegoami/borg-rs.git "$borg_pin"
git -C "$work/borg-rs" checkout --detach "$borg_pin"
# Populate ordinary Cargo prerequisites in the registry cache once.
GIT_ALLOW_PROTOCOL= CARGO_REGISTRIES_CRATES_IO_PROTOCOL=sparse \
  cargo fetch --locked --manifest-path "$work/borg-rs/Cargo.toml"

mkdir "$work/unrelated"
cd "$work/unrelated"
GIT_ALLOW_PROTOCOL= CARGO_NET_OFFLINE=true "$runner" prepare \
  --source "$work/borg-rs" --build "$work/build" --specimen "$work/specimen.json"
```

Preparation always disables Git transports and puts Cargo in offline mode.
It archives the required files from the pinned Git object, so mutable checkout
files cannot affect the build. The engine is already in the pin's `angband/`
tree. Its last modifying commit is `5e6cd07565d145d8d5044d4c31536318ba38f785`,
its tree ID is `3ea7a65540064ba31fca43b12aee1b0d070b8f7f`, and its imported
upstream Angband source is `574b618c3bfec595f3503a58f8e488b1c4ae3a46`.

The build uses borg-rs's CMake harness targets and Rust measurement overlay.
Their only adjacent paths are inside the same borg-rs archive. Cargo's
lockfile contains registry crates and an already vendored recorder package
whose integrity check runs during compilation. Native recording is disabled
for M1, and no separate recorder checkout is needed. The runner invokes
`harness/run.sh` and `harness/supervise.py` from the archive. Build and run
bypass the named-character and death-publication workflows. The build logs
are in the chosen build directory. Keep that directory and the specimen
together since the specimen locates the build relative to its JSON file.
The original source checkout can be moved after preparation.
[Harness source](https://github.com/diegoami/borg-rs/tree/d75e17a5ae743114c9b745934d36721800216f45/harness)
· [Engine import provenance](https://github.com/diegoami/borg-rs/blob/d75e17a5ae743114c9b745934d36721800216f45/docs/adoption/c-v15r/README.md)

## Run the borg-rs specimen

```sh
"$runner" --borg borg-rs --specimen "$work/specimen.json" \
  --seed 42 --turn-cap 1000 --output-dir "$work/runs"
```

`--turn-cap` is an absolute Angband world tick. The native `-exact-turns`
hook checks it immediately after the engine increments its world clock,
before the next key request. A fresh game starts at tick 1. Player turns,
Borg decisions, and emitted keys are measured separately. The run can end
earlier on death, wall or stall limits, or a harness failure. The defaults
are 120 seconds wall time and 30 seconds without progress in the flushed
key log. A turn cap or natural death exits 0. The harness supervisor uses the same
Python interpreter as the runner. Process or harness failures
exit 1 and retain their receipts. The qualification run reached tick 1,000
with 100 player turns, 131 Borg decisions and 261 keys. The engine and
harness each exited 0.

The command prints the unique `attempt_dir`. Its `manifest.json` uses the
same run schema as the C runner, with the seed, engine and Borg pins, stopping
rule, and actual tick and outcome. `outcome.final_tick` comes from the native
summary. `outcome.last_observed_tick` is the supervisor’s most recent
progress sample and can be earlier or absent. The build receipt pins the executable,
harness scripts, configuration and native game data. The run manifest records
the executable path and SHA-256, and the supervisor rehashes the executable
before and after launch. The raw summary, supervisor receipt, key log,
message log, and native state traces remain under `native/`.

## Parametrized-Borg specimen (M2)

Use the same external `work` and toolkit paths as above. To prepare only
Reborn, set up those paths and create the unrelated directory without
building a borg-rs specimen. Reborn uses the same base tools and Rust
toolchain. It also needs GNU `patch` and the OpenSSL development headers
(for example `libssl-dev` on Debian). Its headless build disables the X11
and curses frontends. Use GCC on Linux x86-64. Preparation runs Reborn's
argument-order probe because the C compiler's evaluation order changes the
engine's seeded draws. The qualified right-to-left order is recorded in the
build receipt.

```sh
reborn_pin=c75c62e6f7dc5275136cfbfb9799795eacf4baec
git init -q "$work/Parametrized-Borg"
git -C "$work/Parametrized-Borg" fetch --depth=1 \
  https://github.com/diegoami/Parametrized-Borg.git "$reborn_pin"
git -C "$work/Parametrized-Borg" checkout --detach "$reborn_pin"
GIT_ALLOW_PROTOCOL= CARGO_REGISTRIES_CRATES_IO_PROTOCOL=sparse \
  cargo fetch --locked --manifest-path "$work/Parametrized-Borg/Cargo.toml"

cd "$work/unrelated"
GIT_ALLOW_PROTOCOL= CARGO_NET_OFFLINE=true "$runner" prepare --borg borg-reborn-rs \
  --source "$work/Parametrized-Borg" --build "$work/reborn-build" \
  --specimen "$work/reborn.json"
"$runner" --borg borg-reborn-rs --specimen "$work/reborn.json" \
  --seed 42 --turn-cap 1000 --output-dir "$work/reborn-runs"
```

The selected native engine starts with upstream Angband
`574b618c3bfec595f3503a58f8e488b1c4ae3a46`, tree
`88b243a5eba440cef82007fd5a2c6477467a95f7`, already imported under
`engine/angband/`. Reborn's CMake applies its patch series to a build-local
copy and compiles its own frontend. The specimen records the Reborn
integration commit and its `engine/` tree
`061ad3b43f0c8766b426e4fd37cb384be575eb52` in `engine.revision` and
`engine.tree`. The two `engine.upstream_*` fields identify the upstream
Angband commit and tree. Preparation checks both trees. The build receipt
pins the Cargo lockfile and the runner rechecks it before launch.
[Run manifest reference](../../docs/run-manifest-v1.md)

The export preserves Reborn's workspace layout, including the vendored
`borg-core` and the local optional recorder crate that Cargo resolves.
Preparation uses offline Cargo and disables Git transports. Runtime uses
Reborn's `harness/run.sh` and `harness/supervise.py` with explicit paths.
The export omits the optional depth-stream and death-export helpers, so the
harness does not enter the Cemetery workflow.
[Reborn build and harness](https://github.com/diegoami/Parametrized-Borg/tree/c75c62e6f7dc5275136cfbfb9799795eacf4baec/harness)
· [Angband import pin](https://github.com/diegoami/Parametrized-Borg/blob/c75c62e6f7dc5275136cfbfb9799795eacf4baec/engine/UPSTREAM)

The runner explicitly selects `BORG_CORE=reborn` and
`harness/profiles/reborn-default.txt`. The manifest records the core, profile,
and SHA-256 of the effective parameter table. The harness-generated Borg
text file has a separate `harness_borg_txt_sha256` digest. The harness records the core
and input profile in `native/config.txt`, and the selected core records the
values it used in `native/params.json`. The runner checks that both report the
pinned profile and keeps the native configuration and decision trace.
Reborn's `exact` harness flag enforces the same absolute world-tick cap as the
borg-rs example. Reborn's start tick is the tick on its first logged Borg key.
The seed-42 qualification run went from tick 1 to 1,000 with 101 player
turns, 110 Borg decisions, 291 keys, and engine and harness exit 0. The
borg-rs run reproduced its own M1 counts with the existing specimen.

## Synthetic starts: saves, depth, monsters and character records

These options set an artificial starting point and are passed through the
selected project's own `harness/run.sh`:

| Option | borg-rs `d75e17a5` | Parametrized-Borg `c75c62e6` |
| --- | --- | --- |
| `--save FILE` | yes, nonempty file | yes, nonempty file |
| `--start-depth N` | rejected before output | yes, `1..999`, incompatible with `--save` |
| `--start-monsters SPEC` | rejected before output | yes, requires depth or save |
| `--start-build FILE` | rejected before output | yes, requires `--start-depth` |

`--save` copies the save to `input.save` under the attempt, sets the
harness `SAVE_ROOT`, and passes `save=input.save` so the harness copies it
again to `native/save/input.save` and loads that disposable copy. The
original stays unchanged and its SHA-256 is recorded. `--start-monsters`
takes `NAME:COUNT[:DIST]` entries joined by `+` (use `_` for spaces), with
`COUNT` 1..100 and `DIST` 1..40. `--start-build` accepts a regular record
file up to 16 KiB, copies it into the attempt, and passes it as the
harness's `-start-build` extra option.

Any synthetic start sets `operation: "synthetic_run"`, `synthetic: true`, and
a `starting_conditions` object in the manifest with each requested condition
and input hash (`save` and `start_build` include the input path, SHA-256,
attempt copy and harness copy). After a successful harness receipt, the
summary's observed starting fields (`loaded`, `loaded_turn`,
`synthetic_contract`, `start_depth`, `initial_depth`, `start_build`,
`start_build_sha256`, `dungeon_mode`, `start_monsters`, requested/placed
counts) are recorded under `starting_conditions.observed`.
`configuration.birth` identifies the requested starting method for a synthetic
run. Fresh runs retain the fixed Human Warrior birth description and
`operation: "fresh_run"`. Natural-run statistics exclude synthetic starts.

The small example definition in
[`examples/depth5-monsters.json`](examples/depth5-monsters.json) maps to:

```sh
"$runner" --borg borg-reborn-rs --specimen "$work/reborn.json" \
  --start-depth 5 --start-monsters floating_eye:2 \
  --seed 42 --turn-cap 100 --output-dir "$work/depth5-runs"
```

A borg-rs run with any start option other than `--save` exits 2 with a clear
unsupported-option message before creating output. Invalid depth, monster
spec, record file, missing depth/save prerequisites, or a missing save also
exit 2 before output creation.

Qualified on Linux x86-64 with the pinned specimens above:

- Save run on both Borgs with the same C-generated native save
  (`c-fresh-start.sav`, SHA-256
  `210623ec87a4fd936223a15398ca42bf423a3e9a26623a5b6fb4867363f28253`,
  start tick 1), `--seed 42 --turn-cap 50`: borg-rs reached tick 50 with 5
  Borg decisions and 5 keys; Reborn reached tick 50 with 5 decisions and 10
  keys. Two runs on each Borg produced byte-identical `keys.log` (borg-rs
  `7b6b4ec3154d7ecf036d598d2692261f73e9e9b8fc572e557bab326ac63668ee`,
  Reborn `5305a9630f2eeead287fa912d54de88225d377ccb1019c8d66852372746da0d9`).
- A scenario-generated C save (`killpower662-one.sav`, Human Warrior) was
  tried on Reborn: compatible, reaching tick 50 with 6 decisions. On borg-rs
  it loaded but the Borg stopped at tick 1 (`native_stop_reason:
  borg_stopped`, outcome `harness_failure`); the Mage scenario save was
  rejected at load because the requested default race/class differs.
- Reborn `--start-depth 5 --start-monsters floating_eye:2`, seed 42, cap
  100: placed 2 of 2 monsters, reached tick 100 with 10 decisions and 26
  keys; two runs produced identical `keys.log` (SHA-256
  `b4135d356192722d3a498ba3d81a54914d3794886d7b66acb112d6232200f9bd`).
- Reborn `--start-depth 5 --start-build warrior-level5.build` (SHA-256
  `d2e5957bede9901b5e9294ce627d0feeec4ae558cf36622fe1f2cbf44c8a0ac4`),
  seed 42, cap 100: `start_build=record` and matching hash recorded; two
  runs produced identical `keys.log` (SHA-256
  `0790d6fdc0e69029f3433189271a6e7ecd6da376c32dd70759e0609cd1a83281`).
- borg-rs rejected `--start-depth`, `--start-monsters` and `--start-build`
  with exit 2 and no output directory.

## Check both selector mismatches

Use the two prepared specimens with the opposite selectors.

```sh
"$runner" --borg borg-reborn-rs --specimen "$work/specimen.json" \
  --seed 42 --turn-cap 1000 --output-dir "$work/mismatch-borg-rs"
"$runner" --borg borg-rs --specimen "$work/reborn.json" \
  --seed 42 --turn-cap 1000 --output-dir "$work/mismatch-reborn"
```

Each mismatch exits 2, names both Borgs, and suggests the selector for the
supplied specimen before engine launch or output creation.

For the read-only check, use a disposable toolkit clone made with
`git clone --no-local` and remove write permissions with `chmod -R a-w`.
Run from `"$work/unrelated"` with `runner` pointing at the clone's executable.
Trace the process tree with `strace -f -e trace=%file,%network` and put the
trace under `"$work"`.

Qualification covers fresh seeded games and the synthetic save/depth/monster
starts on Linux with the documented builds and cores; the borg-rs target
accepts `--save` but rejects the newer synthetic start options, and earlier
fresh runs remain unchanged. Terminal recording, verified replay and human
takeover have separate qualification criteria.
