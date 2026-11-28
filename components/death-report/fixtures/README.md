# Fixture provenance

`death/` is a field-for-field reduction of an observed Angband run. Toolkit
commit [`fc7b2dcf6ec5d1bcaad3247f7e5092d7e7800950`](https://github.com/diegoami/angband-tooling/commit/fc7b2dcf6ec5d1bcaad3247f7e5092d7e7800950)
provided `headless-runner-c` 0.3.1. The specimen built vanilla Angband and the
original C Borg from [`c14fa18b0c94c29904ce834f243a5d2af1152935`](https://github.com/angband/angband/commit/c14fa18b0c94c29904ce834f243a5d2af1152935)
with the bundled observer. The observed attempt was `attempt-pqqdo9a1`.
Its executable SHA-256 was
`33292bedfe28c55f4b5e8da2032482501ed2bb0c1b173f050b958a4782331592`.

Given a local specimen for that source pair and an external directory in
`$results`, the fixture-producing command was

```sh
headless-runner-c --borg original-c-borg --specimen "$specimen" \
  --seed 42 --turn-cap 1000000 --timeout 45 --stall-timeout 20 \
  --output-dir "$results/raw-death"
```

The attempt exited 0 with `death`. It recorded Measure Human Warrior, tick
30,602, 2,919 Borg decisions, depth 7 and the cause `a wood spider`.

| Original artifact | SHA-256 before reduction |
| --- | --- |
| `manifest.json` | `d557df6bb4effa08228fea3c396d91809688a60d49e3d9887584802328fb1f75` |
| `native/result.json` | `7c1481192461836b7160febdb4ded1fdd6c1563170488d94a8bb778125aec387` |

The reduction retains the manifest identity, seed, outcome facts and native
result reference. The native fixture retains its producer and outcome markers,
seed, source commit, cause, character and the terminal observation's kind,
tick, decision count and depth. Saves, logs, game data and earlier states stay
in the external run. The fixture is data for offline reporting.

- `death-no-cause/` copies that fixture with the cause fields removed from
  both JSON files.
- `turn-cap/` retains the manifest format and status from a real seed-42 run
  of the same specimen with `--turn-cap 1000`. It came from
  `attempt-_yjfahl7` with manifest SHA-256
  `56e9cf3cd070a7fc1ba2421151b8eb4d8452779af6df472a0514daaa58f11385`.
- `stalled/` and `harness-failure/` are synthetic manifest fixtures based
  on the writer's outcome values.
