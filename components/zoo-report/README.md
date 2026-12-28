# Zoo statistics M1

`zoo-report` summarizes existing C and Rust runner attempts in Markdown.
It requires Python 3.9 or later and the standard library. The toolkit and
the inputs can be read-only. Reporting works offline without a game
installation or another checkout.

## Run

With `toolkit` set to the absolute path of the angband-tooling checkout:

```sh
export PATH="$toolkit/components/zoo-report:$PATH"
zoo-report /external/runs --output /external/reports/summary.md
```

You can also copy the executable onto your `PATH`. Pass a results root
containing `attempt-*` directories, separate runner roots nested within
that root, or a single attempt directory. A directory containing
`manifest.json` also counts as an attempt, even if it has been renamed.
The scanner stops at each attempt boundary and skips symlinked containers.
Symlinked attempt directories and manifests are reported as unreadable.
An empty results root produces a report with zero attempts. A scan error
outside a recognized attempt exits with an error because the total is unknown.

Choose a new output file outside the toolkit and the input tree. The command
creates parent directories as needed and publishes the complete file on a
filesystem that supports hard links. An existing destination is preserved.
Exit 0 means the report was written, including reports with input problems.
Exit 2 means the command could not scan the root or write the report, or the
arguments were invalid.

## Counts and units

Every discovered attempt directory contributes one count. A retry with the
same seed or a repeated attempt ID in a different directory counts again.
Supply each retained attempt once if you want duplicates excluded.
The report lists relative paths so you can reconcile every count with its
input.

The build key uses Borg ID and revision, engine ID and revision, engine tree
when recorded, and both the build receipt and executable SHA-256. An omitted,
null or empty engine tree means the tree is unavailable. Two receipts
at the same source revisions can represent distinct builds. A manifest with
a usable recorded outcome and missing build fields contributes to that
outcome in the **Unassigned** row, with the reason in its attempt record.

Outcome columns use `outcome.status` from the producer. The standard
columns are `death`, `turn_cap`, `completion`, `stalled`, `wall_timeout`
and `harness_failure`. Additional recorded statuses get their own columns.
A missing manifest or missing outcome is **Incomplete**. Unreadable or
malformed manifests and unsupported formats have their own columns. All
outcome and input problem columns sum to the attempt total in each row.

The record lists the cap in its declared unit, the final engine tick,
the separately recorded last observed engine tick, and Borg decisions.
An em dash marks an unavailable field. The reporter uses the manifest
alone and never infers a cap outcome from a tick or decision count.

M1 reads `fresh_run` manifests in `angband-tooling/run/v1` from
`headless-runner-c` and `headless-runner-rust`. C `record` and Rust
`synthetic_run` attempts appear in the **Unsupported** count. They contribute
to **All attempts** and stay out of natural outcome counts.
See the [compatibility table](../../docs/compatibility.md) for the
producer revisions exercised on real outputs. Neo and legacy JSONL need
separate format qualification. The [native C pilot](../zoo-suite/README.md)
uses this report and documents which comparisons its results support.

## Verify the fixture

```sh
work=$(mktemp -d /tmp/zoo-report.XXXXXXXX)
zoo-report "$toolkit/components/zoo-report/fixtures/cell" \
  --output "$work/reports/fixture.md"
cat "$work/reports/fixture.md"
python3 -B "$toolkit/components/zoo-report/test_zoo_report.py"
```

The toolkit-authored fixture has eight attempts across three build identities.
The two C identities share both source revisions and the executable hash.
Their receipt hashes differ. The C death and cap attempts use the same seed
and both count, even though their recorded final ticks are equal.

| Fixture group | Attempts | Death | Cap | Completion | Stall | Wall timeout | Harness failure | Interrupted | Incomplete |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C, receipt starting with `1` | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| C, receipt starting with `2` | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| Rust, receipt starting with `3` | 5 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 1 |
| **All attempts** | **8** | **1** | **1** | **1** | **1** | **1** | **1** | **1** | **1** |

Unreadable and unsupported counts are zero for this fixture. The test also
exercises missing, malformed and unsupported manifests and a recorded death
with incomplete build identity. The **Verify offline reports** pull-request
workflow runs the same test and checks the exact counts through the public CLI.

## Runner output qualification

### Original C and borg-rs

Both producers were run from toolkit revision
`06cb566ddf1b0e7f109d7a556d0480b06616918b` (Linux x86-64, GCC 14.2.0,
CMake 4.4.5 and, for borg-rs, Rust 1.100.1). Each produced
`angband-tooling/run/v1` manifests for `fresh_run`.
The C input was runner 0.4.0 with the original C Borg and Angband both at
`c14fa18b0c94c29904ce834f243a5d2af1152935`.
The Rust input was runner 0.1.0 with Borg
`d75e17a5ae743114c9b745934d36721800216f45`, Angband
`5e6cd07565d145d8d5044d4c31536318ba38f785` and engine tree
`3ea7a65540064ba31fca43b12aee1b0d070b8f7f`. The reader also accepts v1
`fresh_run` manifests from Rust runner 0.2.0 and 0.3.0.

Prepare the vanilla C and pinned Rust specimens using the
[C runner](../headless-runner-c/README.md#example-1--vanilla-angband) and
[borg-rs specimen](../headless-runner-rust/README.md#borg-rs-specimen-m1)
walkthroughs. See [Run the borg-rs specimen](../headless-runner-rust/README.md#run-the-borg-rs-specimen)
for the Rust runner's output fields and units. Put the absolute specimen paths
in `c_specimen` and `rust_specimen`, then run from a new external work directory:

```sh
work=$(mktemp -d /tmp/zoo-runner-outputs.XXXXXXXX)
c_runner="$toolkit/components/headless-runner-c/headless-runner-c"
rust_runner="$toolkit/components/headless-runner-rust/headless-runner-rust"
cd "$work"
for cap in 1000 100000; do
  "$c_runner" --specimen "$c_specimen" --seed 42 --turn-cap "$cap" \
    --timeout 120 --stall-timeout 30 --output-dir "$work/runs/c"
  "$rust_runner" --borg borg-rs --specimen "$rust_specimen" --seed 42 \
    --turn-cap "$cap" --timeout 120 --stall-timeout 30 --output-dir "$work/runs/rust"
done
chmod -R a-w "$work/runs"
zoo-report "$work/runs" --output "$work/reports/summary.md"
```

Reading the manifests directly gave the following results. The report
matched each record and counted 4 attempts with 1 death and 3 caps.
All other outcome and input problem counts were zero.

| Input | Cap (absolute engine ticks) | Outcome | Final engine tick | Borg decisions |
| --- | --- | --- | --- | --- |
| `c/attempt-55t9c389` | 1000 | `turn_cap` | 1000 | 131 |
| `c/attempt-uimqt1o5` | 100000 | `death` | 30602 | 2919 |
| `rust/attempt-80gj__zz` | 1000 | `turn_cap` | 1000 | 131 |
| `rust/attempt-altzgrr1` | 100000 | `turn_cap` | 100000 | 10087 |

The longer Rust attempt also recorded last observed tick 76846.
The reporter was run from an unrelated directory with the toolkit component
and inputs read-only. A file and network syscall trace showed writes only
in the external report directory and no network calls.

| Qualification build | Build receipt SHA-256 | Executable SHA-256 |
| --- | --- | --- |
| Original C Borg | `5e6ed27c97b1c6ff7bffe5ecb3dd3a0a7744fa42a1552ccb1d8e70ea838261c7` | `1fbc8e7c3d97021afae9c8f3f0f7a245301ff41875255ac909679a58271a10de` |
| borg-rs | `6e5df2babfd5f65a72fa0f275fc3da4ce3934523669ab5a0bf75e4a1557b6dd7` | `5166865ebaa0ee19726680a158ceda82617432fd2deaf1c53e304c313613d2e5` |

### Parametrized-Borg fresh runs and synthetic control

Rust runner 0.3.0 at toolkit revision
`65e3a5dfd2a153ae433100159ebc2d27b4cadea7` ran Parametrized-Borg
`c75c62e6f7dc5275136cfbfb9799795eacf4baec` with core `reborn` and the
`reborn-default.txt` profile. The integrated Angband tree was
`061ad3b43f0c8766b426e4fd37cb384be575eb52` from upstream Angband
`574b618c3bfec595f3503a58f8e488b1c4ae3a46`. The build used Linux x86-64,
GCC 14.2.0, Rust and Cargo 1.100.1, and CMake 3.31.10. The receipt recorded
right-to-left C argument evaluation. The build receipt SHA-256 was
`b5d40d3f2b89eb509eb500a60f33e80f42eb595fb579a82868b828de974713fc` and
its executable SHA-256 was
`9635b4ddb0afb628577aef4362fd778c5cd4563f18d8c5a334f6bb0847d35b6a`.

Follow the [Parametrized-Borg specimen instructions](../headless-runner-rust/README.md#parametrized-borg-specimen-m2)
through checkout and `cargo fetch --locked`. From the resulting external
`work` directory and with external toolchain paths set, build and run:

```sh
runner="$toolkit/components/headless-runner-rust/headless-runner-rust"
reporter="$toolkit/components/zoo-report/zoo-report"
cd "$work/unrelated"
GIT_ALLOW_PROTOCOL= CARGO_NET_OFFLINE=true flock /tmp/angband-validation.lock "$runner" prepare \
  --borg borg-reborn-rs --source "$work/Parametrized-Borg" --build "$work/reborn-build" \
  --specimen "$work/reborn.json" --jobs 5
for seed in 42 43 44; do
  flock /tmp/angband-validation.lock "$runner" --borg borg-reborn-rs --specimen "$work/reborn.json" \
    --seed "$seed" --turn-cap 1000 --timeout 120 --stall-timeout 30 --output-dir "$work/runs/fresh"
done
flock /tmp/angband-validation.lock "$runner" --borg borg-reborn-rs --specimen "$work/reborn.json" \
  --seed 42 --turn-cap 100 --timeout 120 --stall-timeout 30 --start-depth 5 \
  --start-monsters floating_eye:2 --output-dir "$work/runs/control"
chmod -R a-w "$work/runs"
strace -f -qq -e trace=%network -e signal=none -e inject=socket,socketpair:error=ENETUNREACH \
  -o "$work/report.network" "$reporter" "$work/runs" --output "$work/reports/mixed.md"
test ! -s "$work/report.network"
"$reporter" "$work/runs/fresh" --output "$work/reports/fresh.md"
```

All four runner calls exited 0 with `turn_cap`. Fresh seeds 42, 43 and 44
reached tick 1,000 with 110, 110 and 98 Borg decisions respectively. The
synthetic seed-42 control placed both requested floating eyes at depth 5
and reached tick 100 with 10 Borg decisions. Both reporter calls exited 0.
The mixed report's network trace was empty.

| Report row | Attempts | Natural caps | Unsupported |
| --- | --- | --- | --- |
| Fresh-only report and its sole build | 3 | 3 | 0 |
| Mixed report, same build | 3 | 3 | 0 |
| Mixed report, Unassigned | 1 | 0 | 1 |
| Mixed report, All attempts | 4 | 3 | 1 |

All other outcome and input problem counts were zero. The mixed report
listed the synthetic control by path and operation. The build row and its
recorded identity matched the fresh-only report.
