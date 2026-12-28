# Scenario Suite

Run a batch of synthetic starts on two pinned builds of the same Borg.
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
