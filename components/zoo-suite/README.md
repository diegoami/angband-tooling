# Zoo native C pilot

`zoo-suite` prepares two pinned Angband builds, runs both with seeds `42`
and `43`, and summarizes the attempts with `zoo-report`. Each cell uses a
fresh Human Warrior and stops at 1,000 absolute engine ticks, after 30
seconds of wall time, or after 10 seconds without observed progress. Natural
outcomes can end an attempt sooner. The suite makes one attempt per cell.

| Selector | Engine and Borg pin | Source |
| --- | --- | --- |
| `original-c-borg` | `c14fa18b0c94c29904ce834f243a5d2af1152935` | [Upstream Angband](https://github.com/angband/angband/tree/c14fa18b0c94c29904ce834f243a5d2af1152935) |
| `patched-borg-c` | `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | [Patched Borg and its integrated Angband](https://github.com/diegoami/patched-borg-c/tree/cc4c3e43aa0a863ad2fc4adab8f930277d181900) |

## Run locally

Use Linux with Git, Python 3.12, a C compiler, CMake, Make, and X11 development
headers. Preparation needs access to the two pinned source repositories. Set
`toolkit` to the absolute path of the angband-tooling checkout.

```sh
work=$(mktemp -d /tmp/zoo-suite.XXXXXXXX)
cd "$work"
"$toolkit/components/zoo-suite/zoo-suite" --output-dir "$work/pilot"
cat "$work/pilot/artifacts/report.md"
```

Use a new output directory for each invocation. The suite runs the public
`headless-runner-c prepare` command for both selectors before scheduling
their cells. Each launch uses `headless-runner-c` with the prepared specimen,
and the suite runs `zoo-report` once over the resulting `runs/` tree. Use the
same reporter directly to render an unpacked artifact to a new path.

```sh
"$toolkit/components/zoo-report/zoo-report" "$work/pilot/artifacts/runs" \
  --output "$work/regenerated.md"
```

`artifacts/` contains the plan and execution receipt (`suite.json`), specimen
descriptors, build receipts and logs, raw attempts, and the rendered report.
The receipt maps each planned cell to its runner exit code and relative attempt
paths. Build files are kept under the sibling `builds/` directory. The
artifact is sufficient for auditing and offline reporting. Rebuild the pinned
specimens to execute new attempts.

The suite continues after a runner fails and still invokes the reporter. A
failed attempt with a manifest keeps the producer's outcome. An attempt
directory with no manifest is counted as incomplete. A failed preparation
or launch that creates no attempt is recorded with its reason in `suite.json`.
The Markdown attempt denominator counts only directories that exist. Use the
receipt for the planned-cell denominator. A runner or report error makes the
suite exit nonzero after retaining the evidence.

## Run in GitHub Actions

Once the workflow is on the default branch, open **Actions → Zoo native C
pilot → Run workflow**. The workflow invokes the same suite command using
the runner's temporary directory. The `zoo-native-c-<run-id>-<run-attempt>`
artifact contains `artifacts/` contents, including when a completed suite
command exits nonzero. A workflow cancelled before the upload step can lack
an artifact.

## Compare the results

Both builds use the toolkit's native test frontend, fixed Human Warrior
birth inputs, seeded Angband RNG, and the observer's absolute world-tick stop.
The engine uses the native system clock. In the qualification run, both
builds recorded matching birth input and native configuration hashes. For
each seed, the two `native/result.json` files recorded identical observer
start states at tick 1, including engine RNG state, HP, level, and depth.
These checks qualify a paired comparison of cap attainment for these runs.

The two engine revisions differ. A Borg-only effect would require controlling
for engine differences, including changes to seeded world generation. A cap
establishes that the run reached the stopping tick. Two capped seeds per build
give no survival ranking. Borg decisions are a separate measurement from
absolute world ticks.

For example, native seed `42` and Neo seed `42` can be listed as descriptive
results alongside their respective engine versions, limits and units. The
numeric seed alone supplies no pairing evidence. A native cap of 1,000 world
ticks can be compared with a Neo cap only after qualifying the Neo counter
and stopping rule. Neo is outside this pilot's supported cells and is not
included in either denominator.

## Local qualification

On Linux x86-64 with GCC 14.2.0 and CMake 4.4.5, the suite reported four
attempts across two exact builds. All four stopped at tick 1,000. The
manifests and the regenerated offline report agreed. All other outcome and
input problem counts were zero.

| Build | Seed 42 | Seed 43 | Caps / attempts |
| --- | --- | --- | --- |
| Original C Borg | `turn_cap`, 131 decisions | `turn_cap`, 128 decisions | 2 / 2 |
| Patched C Borg | `turn_cap`, 131 decisions | `turn_cap`, 128 decisions | 2 / 2 |
