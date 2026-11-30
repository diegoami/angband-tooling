# headless-runner-rust

Run a fresh, seeded Human Warrior game with the pinned **borg-rs** Borg and its
patched native Angband engine. The specimen uses the original `borgh` headless
frontend and its existing run and supervision scripts.

## Prepare a specimen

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

## Run and verify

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

Try the selector mismatch with the same specimen.

```sh
"$runner" --borg borg-reborn-rs --specimen "$work/specimen.json" \
  --seed 42 --turn-cap 1000 --output-dir "$work/mismatch"
```

The mismatch exits 2, names both Borgs, and suggests `--borg borg-rs` before
launching anything or creating the output directory.

For the read-only check, use a disposable toolkit clone made with
`git clone --no-local` and remove write permissions with `chmod -R a-w`.
Run from `"$work/unrelated"` with `runner` pointing at the clone's executable.
You can trace the process tree with `strace -f -e trace=%file,%network` and put
the trace under `"$work"`.

M1 qualifies a fresh seeded borg-rs run at the documented pins. Qualification
of borg-reborn-rs, named-save resume, terminal recording, verified replay and
human takeover is separate. The supported frontend is `borgh` on Linux.
