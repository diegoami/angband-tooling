# Scenario Suite

Run a batch of scenario starts on two pinned builds of the same Borg.
Give the suite definition, two specimen descriptors, and an external output
root. This component uses the bundled C and Rust headless runners.

```sh
scenario-suite --suite /external/cases.json \
  --left /external/before.json --right /external/after.json \
  --output-dir /external/results
```

A suite uses this format. Resolve save and character-record paths relative
to the definition file. `turn_cap` is an absolute engine tick limit.

```json
{
  "schema": "angband-tooling/scenario-suite/v1",
  "turn_cap": 50,
  "timeout": 60,
  "stall_timeout": 20,
  "cases": [
    {"id": "one-seed-42", "seed": 42, "save": "one.save"},
    {"id": "one-seed-43", "seed": 43, "save": "one.save"}
  ]
}
```

For two Parametrized-Borg specimens, an entry may use `synthetic` instead of
`save`. Give `start_depth` and optionally `start_monsters` and `start_build`,
using the [Rust runner's input rules](../headless-runner-rust/README.md#synthetic-starts-saves-depth-monsters-and-character-records).
The suite stages each input once and passes the same start, seed and limits
to the two runners.

Each external `suite-*` directory contains `report.md` and `suite.json`.
Every planned cell has a status and retains its runner log and any manifest.
A pair is compared only when both outcomes are measured and both manifests
verify the specimen receipt, seed, starting save hash or synthetic definition,
and the complete stopping rule. Timeout, stall, rejection and failure keep
both sides visible with comparison unavailable. The suite receipt has
`synthetic: true` and invokes only save or synthetic starts. Zoo fresh-run
statistics exclude these attempts. Exit 0 means every pair was compared,
1 means at least one pair was unavailable, and 2 means the suite invocation
or output root was invalid.

## Extract and replay a recorded incident

Use a completed `headless-runner-c --record` attempt on patched-borg-c.
The extractor uses the attempt manifest, native result, terminal frames, and
`native/recent.save`. The recorder retains one rolling checkpoint. Choose an
event at or after that checkpoint by its exact frame tick. If the source
checkpoint has rolled past the event, capture the source again with an
earlier cap. Omit `--event-tick` to select the final recorded frame at or
before the run's final tick.

```sh
suite="$toolkit/components/scenario-suite/scenario-suite"
definition=$("$suite" extract-incident --attempt "$recording" --event-tick "$event_tick" \
  --output-dir "$work/extracted")
"$suite" --suite "$definition" --left "$work/pair-left.json" \
  --right "$work/pair-right.json" --output-dir "$work/paired"
```

The external `incident-*` directory contains `checkpoint.save`,
`incident.json`, and a one-case `suite.json`. The incident receipt records
source attempt and build provenance, hashes of the input manifest, native
result, frames and copied save, and the selected frame and checkpoint ticks.
The generated definition retains the original seed and stopping limits and
uses the recorded final tick as the cap. You can move the three extracted
files together. Replaying checks the packaged save hash, passes disposable
copies through the C runner with `--keep-save-rng`, and checks that both
engine load ticks match the extracted checkpoint tick. The original
recording and source checkpoint are read-only inputs.

## Recorded incident qualification

The source was a fresh seed-42 terminal recording on patched-borg-c
`cc4c3e43aa0a863ad2fc4adab8f930277d181900`. At depth 1, the native trace
logged a fruit-bat hit at tick 3,528 and the recorded frame showed 19 HP,
down from 20 at tick 3,518. The retained checkpoint was tick 3,016, level 1
with 20 HP. The source run reached tick 3,700 at level 1 and 20 HP.

Prepare the two C specimens in [Qualification](#qualification). Use the
right specimen, built with `--record`, for the source recording. Reuse the
working paths from that example.

```sh
runner="$toolkit/components/headless-runner-c/headless-runner-c"
suite="$toolkit/components/scenario-suite/scenario-suite"
viewer="$toolkit/components/legacy-c-frame-viewer/view-recorded-frames"
flock /tmp/angband-validation.lock "$runner" --record --borg patched-borg-c \
  --specimen "$work/pair-right.json" --seed 42 --turn-cap 3700 \
  --timeout 120 --stall-timeout 30 --output-dir "$work/recorded-encounter"
recording=$(find "$work/recorded-encounter" -name manifest.json -printf '%h\n' -quit)
chmod -R a-w "$recording"
sha256sum "$recording/manifest.json" "$recording/native/frames.jsonl" \
  "$recording/native/result.json" "$recording/native/recent.save" > "$work/source.sha256"
"$viewer" "$recording/native" --turn 3528 --dump > "$work/recorded-event.txt"
definition=$("$suite" extract-incident --attempt "$recording" --event-tick 3528 \
  --output-dir "$work/extracted")
"$suite" --suite "$definition" --left "$work/pair-left.json" \
  --right "$work/pair-right.json" --output-dir "$work/paired"
sha256sum -c "$work/source.sha256"
```

Both builds loaded the same save SHA-256
`3cb729603f247d4f2c6566d5edcd66fd7fade38905d78d3fc06eff28c6657baf`
at tick 3,016. Their native start receipts recorded the same engine RNG
state as the source checkpoint. Both exited 0 at the tick cap with 42 Borg
decisions, level 2, and 27 HP. The recorded fruit-bat hit was absent from
both continuation traces. A checkpoint restores engine state, and the
C runner initializes Borg memory for each continuation.

The terminal frames had SHA-256
`03b9db91b94b3a83a81c7d8a953f51d94576fac2ffd34747662b8cc89cb178df`.
The source manifest, frame stream, native result, and save all retained
identical hashes after extraction and replay. Selecting the real
Parametrized-Borg Rust specimen for one side exited 2 before creating any
outputs because paired incident replay requires two builds of one Borg.

## Qualification

The two pinned patched-borg-c builds were
`2787c59470c447f765315c0c8b6c1ff5d2bd0958` and
`cc4c3e43aa0a863ad2fc4adab8f930277d181900`. Prepare them with the C runner
and its [documented build tools](../headless-runner-c/README.md#install).
Use a `killpower-662` `one` save generated with the
[Scenario Creator](../scenario-creator/README.md).

```sh
runner="$toolkit/components/headless-runner-c/headless-runner-c"
flock /tmp/angband-validation.lock "$runner" prepare --borg patched-borg-c \
  --revision 2787c59470c447f765315c0c8b6c1ff5d2bd0958 \
  --build "$work/pair-left" --specimen "$work/pair-left.json"
flock /tmp/angband-validation.lock "$runner" prepare --record --borg patched-borg-c \
  --revision cc4c3e43aa0a863ad2fc4adab8f930277d181900 \
  --build "$work/pair-right" --specimen "$work/pair-right.json"
cp "$attempt/generated/save/killpower662-one.sav" "$work/one.save"
"$toolkit/components/scenario-suite/scenario-suite" --suite "$work/cases.json" \
  --left "$work/pair-left.json" --right "$work/pair-right.json" \
  --output-dir "$work/runs"
```

With the example definition above and save SHA-256
`75a603c93f18fb70bbde71568a16a6f692f76500f9c78f9f8793ba65fc1b6157`,
all four runs exited 0 at tick 50. Both pairs recorded matching start and
stopping evidence. Offline stubs also exercise Parametrized-Borg depth,
monster and character-record plumbing, plus rejected, failed, timed-out and
mismatched-limit cells.

```sh
python3 -B components/scenario-suite/test_scenario_suite.py
```
