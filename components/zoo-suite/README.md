# Zoo native C pilot

`zoo-suite` prepares two pinned Angband builds, runs both with seeds `42`
and `43`, and summarizes the attempts with `zoo-report`. Each cell uses a
fresh Human Warrior and stops at 1,000 absolute engine ticks, after 120
seconds of wall time, or after 30 seconds without observed progress. Natural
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
their cells. Preparation has a five-minute limit per specimen, including
source fetch and build. Each launch uses the prepared specimen and the
runner's default wall and stall limits. The suite runs `zoo-report` once
over the resulting `runs/` tree. Use the
same reporter directly to render an unpacked artifact to a new path.

```sh
"$toolkit/components/zoo-report/zoo-report" "$work/pilot/artifacts/runs" \
  --output "$work/regenerated.md"
```

`artifacts/` contains the plan and execution receipt (`suite.json`), specimen
descriptors, build receipts and logs, raw attempts, and the rendered report.
The receipt maps each planned cell to its runner exit code, attempt paths,
outcomes, and pairing evidence. Build files are kept under the sibling
`builds/` directory. The artifact is sufficient for auditing and offline
reporting. Rebuild the pinned
specimens to execute new attempts.

The suite continues after a runner fails and still invokes the reporter. A
failed attempt with a manifest keeps the producer's outcome. An attempt
directory with no manifest is counted as incomplete. A failed preparation
or launch that creates no attempt is recorded with its reason in `suite.json`.
The Markdown attempt denominator counts only directories that exist. Use the
receipt for the planned-cell denominator. The suite writes the report and
receipt before returning an outcome status.

| Exit code | Meaning |
| --- | --- |
| 0 | All cells recorded a cap, death, or completion with a successful runner exit. |
| 1 | At least one preparation, launch, runner, input, or report failure occurred. |
| 2 | Invalid invocation or an output error prevented completing the suite. |
| 3 | At least one run timed out or stalled and the other cells produced measurements or hit those same limits. |

### Suite receipt v1

`suite.json` uses `angband-tooling/zoo-suite/v1`. All recorded file paths
are relative to `artifacts/`.

| Field | Contents |
| --- | --- |
| `schema`, `suite`, `operation` | Receipt version, suite ID, and runner operation. |
| `seeds`, `limits` | Planned seeds, tick cap and unit, and wall, stall, and preparation limits in seconds. |
| `specimens` | By Borg selector. Each entry has the pinned revision, then the preparation exit code and log path. A successful preparation adds the specimen descriptor path. Exit code 124 records a preparation timeout. |
| `cells` | One entry per Borg selector and seed. Status starts at `planned` and becomes `attempted` when an attempt directory exists or `not_run` with a reason otherwise. Invoked cells record the runner exit code, log path, and attempt list. |
| `cells[].attempts[]` | Attempt path, manifest outcome (null if unavailable), and pairing evidence from the native result. The evidence contains birth input and configuration SHA-256 values and the first observer state at tick 1, or null if those inputs are unavailable or invalid. |
| `start_comparisons` | After the run, one entry per seed. `matched` means the input hash, configuration hash, and start state match. `mismatch` lists the differing fields. `unavailable` means the evidence is incomplete. |
| `report_exit_code`, `suite_exit_code` | Final reporter and suite exit codes. The suite updates the receipt as it runs, so an interrupted receipt can omit fields for pending work. |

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
The receipt records these checks for each seed. A matched start qualifies
the paired comparison of cap attainment for these runs. Use descriptive
comparisons when the receipt records a mismatch or lacks start evidence.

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
manifests and the regenerated offline report agreed. The suite receipt
recorded matched starts for both seeds. All other outcome and input problem
counts were zero.

| Build | Seed 42 | Seed 43 | Caps / attempts |
| --- | --- | --- | --- |
| Original C Borg | `turn_cap`, 131 decisions | `turn_cap`, 128 decisions | 2 / 2 |
| Patched C Borg | `turn_cap`, 131 decisions | `turn_cap`, 128 decisions | 2 / 2 |

The Original C Borg seed-42 cap reproduced the M1 count of 131 Borg
decisions. [M1 qualification](../zoo-report/README.md#runner-output-qualification)
· [Pilot build hashes](../../docs/compatibility.md#zoo-native-c-pilot-builds)
