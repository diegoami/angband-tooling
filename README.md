# Angband tooling

Install only the tool you use. Engine-bound runners select an implementation
with `--borg` and a local, pinned build with `--specimen`.

| Component | Status |
| --- | --- |
| [headless-runner-c](components/headless-runner-c/README.md) | Seeded fresh runs with vanilla Angband by default and an explicit patched-borg-c option, bounded starts from native saves, with [opt-in terminal recording](components/headless-runner-c/README.md#c-recorder-milestone-1) |
| [save-manager](components/save-manager/README.md) | Offline list, backup, verification, and separate restore of native Angband saves |
| [death-report](components/death-report/README.md) | Offline Markdown reports from C runner natural deaths |
| [cemetery-manager](components/cemetery-manager/README.md) | Offline death-case import, listing and retrieval in a plain directory |
| [Legacy C frame viewer](components/legacy-c-frame-viewer/README.md) | Offline terminal frames from retained C recordings |
| [headless-runner-rust](components/headless-runner-rust/README.md) | Seeded fresh runs plus synthetic save, depth, monster and character-record starts on pinned borg-rs and Parametrized-Borg, the Borg built for gameplay parameter tuning |
| [zoo-report](components/zoo-report/README.md) | Offline attempt counts by Borg and exact build from C and Rust runner manifests |
| [zoo-suite](components/zoo-suite/README.md) | Bounded native C seed suite with raw attempts and an offline report |
| [scenario-creator](components/scenario-creator/README.md) | Generate native C scenario saves for pinned or exploratory comparison, terminal play, and recording |
| [scenario-suite](components/scenario-suite/README.md) | Paired outcomes on two pinned builds of the same Borg from identical synthetic starts |
| headless-runner-neo | Planned for the original Neo Borg and Mandos |

The [compatibility table](docs/compatibility.md) tracks evidence by operation,
implementation, engine and Borg revisions, and required hooks or input format.
The [backlog](docs/backlog.md) links to the source inventory and qualification
criteria.

The C runner ships with its native measurement adapter. Fetch or supply only
the game source selected for a build. The adapter retains its source attribution
and license terms.
Keeping the adapters independently installable lets the tools share format
readers and compatibility documentation. A tool with a stable independent
consumer base and release process can retain its existing upstream distribution.
