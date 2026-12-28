# Run manifest v1

The C and Rust headless runners write `manifest.json` inside the unique
`attempt_dir` reported on stdout. Its `schema` is
`angband-tooling/run/v1`. The runners accept
`angband-tooling/specimen/v1` descriptors and verify the referenced build
receipt before starting an attempt. A crossed selector exits 2 before
creating an attempt or launching the engine.

| Field | Meaning |
| --- | --- |
| `attempt`, `operation`, `tool`, `specimen` | Attempt directory name, operation, toolkit executable ID and version, and specimen path. Both runners emit `fresh_run` for fresh starts. The C runner emits `save_run` when started from `--save`; the Rust runner emits `synthetic_run` for any save/depth/monster/character-record start; the C recorder emits `record` and adds `recording.frame_format`. |
| `synthetic`, `starting_conditions` | Rust synthetic starts only: `synthetic: true` and `starting_conditions.synthetic: true`, plus requested starting conditions and input hashes (`save` with input path/SHA-256/attempt and harness copies; `start_build` with the same; `start_depth`; `start_monsters`). After a successful harness receipt, `starting_conditions.observed` records the summary's observed load/depth/monsters/build fields. Synthetic runs are excluded from natural fresh-run counts. |
| `save` | C `--save` runs only: `format` (`angband/native-vnla`), original `input` path and `input_sha256`, attempt-relative `copy` (`input.save`), and parsed `starting_tick`. |
| `random_state` | C `--save` runs record `reseeded_from_seed` and `applied_after_load: true` when the observer reseeds at the first command boundary. With `--keep-save-rng`, the policy is `preserve_loaded_engine_rng` and `applied_after_load` is false. Fresh runs seed at startup and omit this field. |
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
| C | `turn_cap`, `death`, `completion` | Includes `wall_timeout`, `stalled`, `crash`, `harness_failure`, `recording_failure`, `save_changed`, and `save_rejected`. |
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

Rust synthetic runs use `operation: "synthetic_run"` and `synthetic: true`.
Their `starting_conditions` records the requested save (`input`,
`input_sha256`, `copy`, `harness_copy`), `start_depth`, `start_monsters`, and
`start_build` (`input`, `input_sha256`, `copy`, `harness_copy`), plus
`observed` fields from the native summary after the run (for example
`loaded`, `loaded_turn`, `start_depth`, `start_monsters_placed`,
`synthetic_contract`, `start_build_sha256`). The borg-rs target supports only
`--save`; it rejects depth, monsters and character-record starts before
launch. Input copies are kept under the attempt; the original save and
character record are read-only to the runner. Fresh runs without any of
these options keep `operation: "fresh_run"` and omit synthetic fields.
`configuration.birth` describes the requested starting method for Rust
synthetic runs, whether a supplied save, a build record, or a synthetic
birth at the requested depth. The native summary carries observed evidence.

For C save runs, `outcome.start_tick` and `save.starting_tick` both report the
parsed save tick; `outcome.start_tick` comes from the observer trace while
`save.starting_tick` comes from the preflight `misc` block. The runner
cross-checks them after the run and records `save_changed` (exit 1) if the
original or attempt copy changed, the ticks disagree, or the running copy no
longer matches the recorded SHA-256. `--turn-cap` is an absolute engine tick
and must be greater than that tick. Saves are preflighted before an attempt:
the SaveVNLA header, complete block boundaries, known block names and
versions, non-empty unique blocks, block checksums and a usable `misc` tick
are required. This includes block checksums, which the native engine itself
does not verify. A rejection before launch exits 2 naming the build and
reason without creating output. If the engine still rejects a save after
launch, the C runner requires positive evidence: a captured `INITSTATUS`
loader note in `native/trace.txt` or the loader's terminal message. It then
records outcome `save_rejected`, sets `error` to the build and captured
reason, and adds `save.rejection`; it exits 1 because an attempt ran. Without
such evidence (for example a timeout, crash, stalled run or harness preflight
failure) the native outcome is kept, `manifest.error` surfaces the native
error when present, and `native_phase` records a native preflight phase; the
run is not reported as a save rejection. The original save is left untouched
and the disposable copy is under the attempt as `input.save`.

Save Manager has its own offline backup receipt and provenance sidecar.
[Save Manager schemas](save-backup-v1.md)
