# Backlog

Use the [17-repository source inventory](https://github.com/diegoami/angband-tooling/issues/1)
for original entry points, provenance and non-default branches. Keep
independent installation and versioned dependencies visible in
[#2](https://github.com/diegoami/angband-tooling/issues/2), and external
storage, retries and explicit publication in
[#3](https://github.com/diegoami/angband-tooling/issues/3).

## Delivered milestones

| Component | Delivered |
| --- | --- |
| [C headless runner](../components/headless-runner-c/README.md) | Seeded fresh runs and bounded native-save starts on pinned vanilla Angband and patched-borg-c builds. The pinned patched-borg-c recorder also captures terminal frames. [#4](https://github.com/diegoami/angband-tooling/issues/4) · [#24](https://github.com/diegoami/angband-tooling/issues/24) |
| [Rust headless runner](../components/headless-runner-rust/README.md) | Seeded fresh runs and save starts on borg-rs and Parametrized-Borg. Parametrized-Borg also supports depth, monsters, and character records. [#25](https://github.com/diegoami/angband-tooling/issues/25) · [Compatibility](compatibility.md) |
| [Save Manager](../components/save-manager/README.md) | Offline list, backup, verify, and restore with provenance. One pinned C build loaded and played the restored copy. [#15](https://github.com/diegoami/angband-tooling/issues/15) · [PR #19](https://github.com/diegoami/angband-tooling/pull/19) |
| [Death report](../components/death-report/README.md) | Offline Markdown reports from C runner death manifests and available native observer evidence. [#5](https://github.com/diegoami/angband-tooling/issues/5) |
| [Cemetery Manager](../components/cemetery-manager/README.md) | Offline import, list, and retrieval by stable case ID, with deduplication, relocation, and conflict checks. [#16](https://github.com/diegoami/angband-tooling/issues/16) · [PR #18](https://github.com/diegoami/angband-tooling/pull/18) |
| [Legacy C frame viewer](../components/legacy-c-frame-viewer/README.md) | Offline terminal frame dumps by engine tick from plain or gzip-compressed legacy C recordings. [#4](https://github.com/diegoami/angband-tooling/issues/4) |
| [Scenario Creator](../components/scenario-creator/README.md) | Seven authored scenarios with pinned comparisons, exploratory comparisons, and play and recording of generated saves. [#6](https://github.com/diegoami/angband-tooling/issues/6) · [#26](https://github.com/diegoami/angband-tooling/issues/26) · [#27](https://github.com/diegoami/angband-tooling/issues/27) |
| [Scenario Suite](../components/scenario-suite/README.md) | Paired outcomes from two builds of the same Borg with matching starts and stopping rules. One recorded C encounter was extracted and replayed from its retained checkpoint. [#28](https://github.com/diegoami/angband-tooling/issues/28) |
| [Zoo report](../components/zoo-report/README.md) | Offline counts from v1 attempt manifests, grouped by exact build, with qualification on C, borg-rs, and Parametrized-Borg output. [#7](https://github.com/diegoami/angband-tooling/issues/7) |
| [Zoo suite](../components/zoo-suite/README.md) | Bounded two-build native C seeded pilot, with local and manual Actions entry points and start-pairing evidence. [#7](https://github.com/diegoami/angband-tooling/issues/7) |

## Remaining work

| Capability | Qualification |
| --- | --- |
| Neo runners | Pin the original Neo Borg and Mandos with their engines, exercise a seeded bounded run and selector mismatch, and document tick units. [#4](https://github.com/diegoami/angband-tooling/issues/4) |
| Recorder and player | Qualify recorder hooks, offline playback by format without an engine, and verified replay against exact executable, data, configuration and streams. Share readers when formats permit. [#4](https://github.com/diegoami/angband-tooling/issues/4) |
| Save restore and takeover | Qualify compatible checkpoints, native save restoration and the interactive frontend. Preserve the original save and recording and test incompatible inputs. [#4](https://github.com/diegoami/angband-tooling/issues/4) |
| Death reports, debuggers and evidence producers | Exercise C and Rust investigations, legacy and current offline inputs, missing streams, and live mismatches. Include Cemetery tools and the tracker's native C evidence suite on `task/c-evidence-tooling`. Preserve the distinction between synthetic checks, observed incidents and verified reruns. [#5](https://github.com/diegoami/angband-tooling/issues/5) |
| Scenarios | Qualify additional incident sources and recording formats with pinned builds. [#6](https://github.com/diegoami/angband-tooling/issues/6) |
| Zoo statistics | Qualify a descriptive native/Neo comparison once a Neo runner is available. Preserve evidence identity, counts, exclusions and legacy missing fields in external output. [#7](https://github.com/diegoami/angband-tooling/issues/7) |

## Source inventory update, 28 December 2026

These additions supplement the [28 November survey](https://github.com/diegoami/angband-tooling/issues/1).
The decisions below are based on inspection of the pinned default-branch
source. Import candidates still need license, input, and fixture checks.

| Pinned source | Purpose | Disposition |
| --- | --- | --- |
| [borg-fights](https://github.com/diegoami/borg-fights/tree/544d968224ae308b3b9ffa949f6db8b4495046c4) | `tools/run_checkpoint_pilot.py` measures checkpoint capture on and off, and `tools/audit_checkpoint_{pilot,reload}.py` audit equivalence. Evidence import builds a SQLite library with read-only queries. | Defer the pilot and database workflow. The pilot depends on external registries and the full database build needs a large evidence cache. Revisit the receipt checks if checkpoint support lands. |
| [patched-borg-c (also checked out as better-borg-c)](https://github.com/diegoami/patched-borg-c/tree/c06ea80861862434fbd4383876d0538cb3686bae) | `tools/{brand,haste,crush-injury,recall-rest}-scenario.c` and their `verify-*.py` checks exercise individual changes. `docs/audit/c-reports/*/scenario.c` holds additional per-finding fixtures. | Reuse the pinned engine/Borg when selected. Import individual fixture and verifier pairs with attribution when a scenario needs them and their build pins and controls can be qualified. |
| [borg-cemetery](https://github.com/diegoami/borg-cemetery/tree/90a7f3685a169d1c3b6067632b3bc002494ddfb7/scripts) | `save_catalog.py` indexes saved characters and retrieves a save by pinned Git ref. `import_zoo_character_saves.py` retains representative checkpoints. `import_zoo_survivor_saves.py` retains verified final saves from Zoo cells. | Defer catalogue retrieval and both importers. They depend on the Cemetery layout or Zoo artifact receipts. Revisit receipt validation if Save Manager adds a local artifact importer. |
| [borg-zoo](https://github.com/diegoami/borg-zoo/tree/4c9faf07093059278a93315b09d3920ca893b2ac/zoo) | `autopilot.py` dispatches paired runs for labelled Parametrized-Borg PRs. `gamedate.py` pins and checks native calendar time. `town_start.py` prepares wallet variants of a pinned town save. `town_ccw.py` analyzes first Cure Critical Wounds purchase opportunities from planner receipts. | Consider importing the date control with its native shim and a receipt test when suite reproducibility requires it. Defer autopilot because it relies on Zoo's Actions setup, and defer the two town tools until their native save layout and planner receipt pins are in use. |
| [borg-rs](https://github.com/diegoami/borg-rs/tree/bc847e9e26a5bd5d2a1e1ff8bba118b1b850f1e0/harness) | `vanilla/check.sh` checks pinned upstream Angband against frozen smoke references. `track-o/check.py` compares a frozen Rust donor and candidate down to keys, messages, state, and final saves. `make-fixtures.sh` creates synthetic endgame saves. `scenarios/` generates and verifies endgame and glyph scenarios across C and Rust. | Reuse the vanilla and scenario harnesses from the selected, pinned Borg if qualifying parity. Defer Track O's full gate because its reference suites include a separate Zoo pin. Consider copying an attributed fixture and verifier if a toolkit scenario needs standalone parity evidence. |
