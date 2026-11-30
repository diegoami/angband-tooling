# Run manifest v1

The C and Rust headless runners write `manifest.json` inside the unique
`attempt_dir` reported on stdout. Its `schema` is
`angband-tooling/run/v1`. The runners accept
`angband-tooling/specimen/v1` descriptors and verify the referenced build
receipt before starting an attempt. A crossed selector exits 2 before
creating an attempt or launching the engine.

| Field | Meaning |
| --- | --- |
| `attempt`, `operation`, `tool`, `specimen` | Attempt directory name, operation, toolkit executable ID and version, and specimen path. Both runners emit `fresh_run`. The C recorder emits `record` and adds `recording.frame_format`. |
| `borg`, `engine`, `adapter` | Implementation and engine source pins, plus the harness, frontend, and hook identity. |
| `build` | Build and source paths or provenance, receipt and executable hashes, compiler, and platform. Rust also supplies `binary_path`. Reborn supplies the probed C argument evaluation order in `c_argument_order`. |
| `seed`, `stopping_rule` | Unsigned 32-bit seed, absolute engine tick cap, and wall and stall limits in seconds. Rust also records the exact-stop hook in `boundary`. |
| `configuration` | Birth policy, checkpoint and cheat settings, and available configuration hashes. |
| `outcome` | Stop status, engine and harness exit codes, reported start and final ticks, and available game measurements. Rust includes the native stop reason, supervisor status, key count, and player turns. |
| `artifacts` | Available evidence files by role, with paths relative to the attempt. A partial attempt may omit files or measurements. |

## Engine identity

`engine.revision` identifies the engine integration commit used to build the
specimen. For vanilla C it is the upstream Angband commit. For patched C
and Rust it is a commit in the selected Borg repository. Where supplied,
`engine.tree` is the Git tree for the build's engine inputs. The borg-rs tree
is the vendored `angband/` source. The Reborn tree is the `engine/` directory
including the patch series and pristine Angband import. Reborn's build
applies those patches to a copy. `engine.upstream_revision` identifies the
Angband base when known, and Reborn also records `engine.upstream_tree`.

## Units and outcome

`stopping_rule.unit` is `absolute engine ticks` for current C and Rust runs.
The cap is an Angband world-clock value. Player turns, Borg decisions and
logged keys have separate counters. The C engine evidence supplies the
first and last observed ticks. Rust's exact-tick hook stops at the requested
world tick when the character survives and the run reaches the cap.
Reborn uses the first logged Borg key as its start-tick observation.
`outcome.last_observed_tick` is an optional supervisor progress sample.

| Runner | Successful `outcome.status` values | Other outcomes |
| --- | --- | --- |
| C | `turn_cap`, `death`, `completion` | Includes `wall_timeout`, `stalled`, `crash`, `harness_failure`, and `recording_failure`. |
| Rust | `turn_cap`, `death` | Includes `wall_timeout`, `stalled`, `crash`, `interrupted`, and `harness_failure`. |

Treat the outcome and exit codes together. A failed or interrupted run can
carry partial observations. Individual measurements can be null or absent.

## Target-specific configuration

- C and borg-rs set `configuration.native_config_sha256` from the generated
  native Borg options file when available.
- Current Rust manifests include `configuration.core`. Reborn supplies
  `profile` and `profile_sha256` for its pinned input, and
  `effective_parameters_sha256` for the parameter table written by the
  selected core. `harness_borg_txt_sha256` identifies the harness-generated
  Borg text file. Reborn uses its profile for decisions.
- Reborn artifacts include the harness configuration, native Borg text file,
  and available parameter table and decision trace. The native summary and
  supervisor receipt retain the reported engine outcome and process evidence.

Target-specific fields are additive in v1. Consumers should allow unfamiliar
fields and use the tool, target, and operation to determine which evidence is
available. Existing borg-rs M1 specimens and build receipts remain valid.

Save Manager has its own offline backup receipt and provenance sidecar.
[Save Manager schemas](save-backup-v1.md)
