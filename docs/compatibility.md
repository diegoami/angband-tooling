# Compatibility

Rows apply to the exact operation, implementation, revision and input or hooks.
C specimens combine the engine and Borg at one source commit. The patched-borg-c
build's upstream Angband base is `574b618c3bfec595f3503a58f8e488b1c4ae3a46`.

| Operation | Borg and revision | Engine and revision | Format or hooks | Cap unit | Status and evidence |
| --- | --- | --- | --- | --- | --- |
| Fresh run | Original C Borg `c14fa18b0c94c29904ce834f243a5d2af1152935` | Upstream Angband `c14fa18b0c94c29904ce834f243a5d2af1152935` | Native test frontend and bundled observer, specimen v1 | Absolute engine ticks | Verified with the [default selector](../components/headless-runner-c/README.md#example-1--vanilla-angband). Seed 42, tick 1 to 1,000, 131 Borg decisions and exit 0. |
| Fresh run | patched-borg-c `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Angband (patched-borg-c build) `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Native test frontend and bundled observer, specimen v1 | Absolute engine ticks | Verified for the [seeded run](../components/headless-runner-c/README.md#example-2--patched-borg-c). Seed 42, tick 1 to 1,000, 131 Borg decisions and exit 0. |
| Fresh run | Original C Borg selector | Angband / patched-borg-c specimen above | Specimen declares patched-borg-c | — | Unsupported combination. Selector conflict exits 2 before engine launch or output creation. |
| Fresh run | patched-borg-c selector | Upstream Angband / original C Borg specimen above | Specimen declares original C Borg | — | Unsupported combination. Selector conflict exits 2 before engine launch or output creation. |
| Fresh run | Either C Borg at other revisions | Corresponding Angband revision | Native frontend or observer to qualify | — | Untested |
| Fresh run | borg-rs `d75e17a5ae743114c9b745934d36721800216f45` | Angband in borg-rs `5e6cd07565d145d8d5044d4c31536318ba38f785`, tree `3ea7a65540064ba31fca43b12aee1b0d070b8f7f` | Native `borgh` frontend, Rust measurement overlay, `-exact-turns`, specimen v1 | Absolute engine ticks | Verified on the Rust executable below. Seed 42, tick 1 to 1,000, 131 Borg decisions, 261 keys and exit 0. Prepared offline and run from an unrelated directory with a read-only toolkit. [Reproduction](../components/headless-runner-rust/README.md) |
| Fresh run | borg-reborn-rs selector | Angband / borg-rs specimen above | Specimen declares borg-rs | — | Unsupported combination. Selector conflict exits 2 before launch or output creation. |
| Fresh run | Parametrized-Borg `c75c62e6f7dc5275136cfbfb9799795eacf4baec`, core `reborn` | Upstream Angband `574b618c3bfec595f3503a58f8e488b1c4ae3a46` with Reborn's integration tree `061ad3b43f0c8766b426e4fd37cb384be575eb52` from the same Reborn commit | Reborn's `borgh` frontend, `exact` harness flag, `reborn-default.txt` profile, specimen v1 | Absolute engine ticks | Verified on the Reborn executable below. Seed 42, tick 1 to the absolute cap of 1,000, 101 player turns, 110 Borg decisions, 291 keys and exit 0. Prepared offline and run from an unrelated directory with a read-only toolkit. [Reproduction](../components/headless-runner-rust/README.md#parametrized-borg-specimen-m2) |
| Fresh run | borg-rs selector | Angband / Parametrized-Borg specimen above | Specimen declares borg-reborn-rs | — | Unsupported combination. Selector conflict exits 2 before launch or output creation. |
| Fresh run | Original Neo Borg and Mandos, pins pending | Pins pending | Matching Neo headless host and API | — | Untested |
| Offline death report | Original C Borg `c14fa18b0c94c29904ce834f243a5d2af1152935` | Upstream Angband `c14fa18b0c94c29904ce834f243a5d2af1152935` | C runner 0.3.1 run v1 manifest and optional native observer result | — | Verified for an observed natural death, a missing cause, and non-death controls. Read-only inputs and external Markdown output. [Reproduction and fixture provenance](../components/death-report/README.md#verify-the-milestone) |
| Offline list, backup, verify, and restore | Original C Borg `c14fa18b0c94c29904ce834f243a5d2af1152935`, or unknown identity | Upstream Angband `c14fa18b0c94c29904ce834f243a5d2af1152935`, or unknown identity | Native `SaveVNLA` framing and save-backup v1 receipt | — | Verified on the disposable save with matching and missing provenance. Damaged backup and occupied destination rejected. [Commands and hashes](../components/save-manager/README.md#verify-the-milestone) |
| Play a restored copy | Original C Borg `c14fa18b0c94c29904ce834f243a5d2af1152935` | Upstream Angband `c14fa18b0c94c29904ce834f243a5d2af1152935` | Native `SaveVNLA`, matching game data and curses frontend | — | Verified for the M1 fixture. Loaded its level 1 Human Warrior in town and descended to 50 feet. [Build and observations](../components/save-manager/README.md#play-the-restored-copy) |
| Play a restored copy | Other implementations or revisions | Other builds or game data | Native `SaveVNLA` | — | Untested |
| Save Manager file operations | Any | Any | Legacy save formats or variant headers other than `SaveVNLA` | — | Unsupported in M1 |
| Offline Zoo statistics | Original C Borg `c14fa18b0c94c29904ce834f243a5d2af1152935` | Upstream Angband `c14fa18b0c94c29904ce834f243a5d2af1152935` | C runner 0.4.0 `angband-tooling/run/v1`, `fresh_run` | Absolute engine ticks | Verified with 2 M1 attempts (1 death, 1 tick cap) and 2 pilot attempts (2 tick caps). [Zoo statistics M1 evidence](../components/zoo-report/README.md#runner-output-qualification) · [Zoo native C pilot evidence](../components/zoo-suite/README.md#local-qualification) |
| Offline Zoo statistics | patched-borg-c `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Angband (patched-borg-c build) at the same commit | C runner 0.4.0 `angband-tooling/run/v1`, `fresh_run` | Absolute engine ticks | Verified with 2 real attempts (2 tick caps). [Zoo native C pilot evidence](../components/zoo-suite/README.md#local-qualification) |
| Offline Zoo statistics | borg-rs `d75e17a5ae743114c9b745934d36721800216f45` | Angband in borg-rs `5e6cd07565d145d8d5044d4c31536318ba38f785`, tree `3ea7a65540064ba31fca43b12aee1b0d070b8f7f` | Rust runner 0.1.0 `angband-tooling/run/v1`, `fresh_run` | Absolute engine ticks | Verified with 2 real attempts (2 tick caps). [Zoo statistics M1 evidence](../components/zoo-report/README.md#runner-output-qualification) |
| Offline Zoo statistics | Parametrized-Borg `c75c62e6f7dc5275136cfbfb9799795eacf4baec`, core `reborn` | Angband integration at the same commit, tree `061ad3b43f0c8766b426e4fd37cb384be575eb52` | Rust runner 0.3.0 `angband-tooling/run/v1`, `fresh_run` and `synthetic_run` exclusion | Absolute engine ticks | Verified on fresh seeds 42–44, all capped at tick 1,000. A successful depth-5 synthetic control added one unsupported attempt and left the three natural caps unchanged. [Commands and evidence](../components/zoo-report/README.md#parametrized-borg-fresh-runs-and-synthetic-control) |
| Offline Zoo statistics | Neo Borgs and historical Zoo producers | Varies by producer | Neo manifests and legacy Zoo JSONL | — | Outside M1 input support |
| Named-save resume | Original C Borg `c14fa18b0c94c29904ce834f243a5d2af1152935` | Upstream Angband `c14fa18b0c94c29904ce834f243a5d2af1152935` | Native `SaveVNLA` preflight and C runner 0.5.0 `save_run`, absolute engine tick cap | Absolute engine ticks | Verified with scenario save `killpower662-cross.sav` (SHA-256 `7c2403313dd12d484968d5894c89bd4805f7861a5fecdeffec8a1e1cfb5f1935`, starting tick 1) at seed 42 and cap 50: reached tick 50 with 5 Borg decisions, exit 0, original save unchanged. Two runs produced byte-identical `native/trace.txt` (SHA-256 `5b842f3556237b724a14f8dd05e1e5e62c608ef46aa97210075c60e3d2e45136`); caps at/before the save tick, damaged or incompatible saves, and preflight-passing engine load rejection are reported with build and reason. [Commands and evidence](../components/headless-runner-c/README.md#starting-from-a-native-save) |
| Named-save resume | patched-borg-c `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Angband in the patched-borg-c product tree at the same revision, upstream import `574b618c3bfec595f3503a58f8e488b1c4ae3a46` | Native `SaveVNLA` preflight and C runner 0.5.0 `save_run`, absolute engine tick cap | Absolute engine ticks | Verified with the same scenario save bytes at seed 42 and cap 50: reached tick 50 with 5 Borg decisions, exit 0, two runs produced byte-identical `native/trace.txt` (SHA-256 `c1fa7a5f58072d12489755dcc748a70e4e1d2a7d057698e5d36d3a26e5305923`) and the original save hash was unchanged. Fresh seeded runs without `--save` matched the previous fresh trace. A preflight-passing save with an invalid `object memory` count was rejected by the real engine with `Savefile corrupted - Couldn't load block object memory` recorded as `save_rejected`. [Commands and evidence](../components/headless-runner-c/README.md#starting-from-a-native-save) |
| Synthetic save start | borg-rs `d75e17a5ae743114c9b745934d36721800216f45` | Angband in borg-rs `5e6cd07565d145d8d5044d4c31536318ba38f785`, tree `3ea7a65540064ba31fca43b12aee1b0d070b8f7f` | Rust runner 0.3.0 `synthetic_run`, `--save` copied to `input.save`, harness `save=input.save` via `SAVE_ROOT`, `-load`, absolute engine ticks | Absolute engine ticks | Verified with C-generated save `c-fresh-start.sav` (SHA-256 `210623ec87a4fd936223a15398ca42bf423a3e9a26623a5b6fb4867363f28253`, start tick 1), seed 42, cap 50: reached tick 50 with 5 decisions and 5 keys; two runs gave identical `keys.log` (SHA-256 `7b6b4ec3154d7ecf036d598d2692261f73e9e9b8fc572e557bab326ac63668ee`) and the original save stayed unchanged. A scenario C save `killpower662-one.sav` loaded but stopped `borg_stopped` (outcome `harness_failure`); the Human Mage scenario save was rejected by the race/class load check. The synthetic C save is labelled `synthetic_run` with `starting_conditions` and is not a natural fresh run. [Commands and evidence](../components/headless-runner-rust/README.md#synthetic-starts-saves-depth-monsters-and-character-records) |
| Synthetic save start | Parametrized-Borg `c75c62e6f7dc5275136cfbfb9799795eacf4baec`, core `reborn` | Upstream Angband `574b618c3bfec595f3503a58f8e488b1c4ae3a46` with Reborn's integration tree `061ad3b43f0c8766b426e4fd37cb384be575eb52` | Rust runner 0.3.0 `synthetic_run`, `--save` copied to `input.save`, harness `save=input.save` via `SAVE_ROOT`, `exact`, absolute engine ticks | Absolute engine ticks | Verified with `c-fresh-start.sav` at seed 42, cap 50: reached tick 50 with 5 decisions and 10 keys; two runs gave identical `keys.log` (SHA-256 `5305a9630f2eeead287fa912d54de88225d377ccb1019c8d66852372746da0d9`), original unchanged, `starting_conditions.observed` recorded `loaded: true`, `loaded_turn: 1`. Scenario save `killpower662-one.sav` also loaded and reached tick 50 with 6 decisions. [Commands and evidence](../components/headless-runner-rust/README.md#synthetic-starts-saves-depth-monsters-and-character-records) |
| Synthetic depth and monsters start | Parametrized-Borg `c75c62e6f7dc5275136cfbfb9799795eacf4baec`, core `reborn` | Upstream Angband `574b618c3bfec595f3503a58f8e488b1c4ae3a46` with Reborn's integration tree `061ad3b43f0c8766b426e4fd37cb384be575eb52` | Rust runner 0.3.0 `synthetic_run`, `--start-depth 5 --start-monsters floating_eye:2`, harness `start-depth`/`start-monsters`, `synthetic-start@2`, absolute engine ticks | Absolute engine ticks | Verified at seed 42, cap 100: placed 2 of 2 monsters at depth 5, reached tick 100 with 10 decisions and 26 keys; two runs gave identical `keys.log` (SHA-256 `b4135d356192722d3a498ba3d81a54914d3794886d7b66acb112d6232200f9bd`). Example definition: [`examples/depth5-monsters.json`](../components/headless-runner-rust/examples/depth5-monsters.json). |
| Synthetic character record start | Parametrized-Borg `c75c62e6f7dc5275136cfbfb9799795eacf4baec`, core `reborn` | Upstream Angband `574b618c3bfec595f3503a58f8e488b1c4ae3a46` with Reborn's integration tree `061ad3b43f0c8766b426e4fd37cb384be575eb52` | Rust runner 0.3.0 `synthetic_run`, `--start-depth 5 --start-build FILE`, harness `-start-build`, `synthetic-start@2`, absolute engine ticks | Absolute engine ticks | Verified with `warrior-level5.build` (SHA-256 `d2e5957bede9901b5e9294ce627d0feeec4ae558cf36622fe1f2cbf44c8a0ac4`), seed 42, cap 100: `start_build=record` with matching hash, two runs gave identical `keys.log` (SHA-256 `0790d6fdc0e69029f3433189271a6e7ecd6da376c32dd70759e0609cd1a83281`). |
| Synthetic starts | borg-rs `d75e17a5ae743114c9b745934d36721800216f45` | Angband in borg-rs above | Rust runner `--start-depth`, `--start-monsters`, `--start-build` | — | Unsupported for borg-rs. Exit 2 with a clear unsupported-option message before output creation; only `--save` is accepted. |
| Paired scenario suite | patched-borg-c `2787c59470c447f765315c0c8b6c1ff5d2bd0958` and `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Angband in each pinned product tree | Native `SaveVNLA`, C runner `save_run`, external scenario suite v1 definition | Absolute engine ticks | Verified on identical `killpower-662` save bytes, seeds 42 and 43, all four cells capped at tick 50 with matching pairing evidence. Rust synthetic definition and failure handling exercised with offline stubs. [Commands and evidence](../components/scenario-suite/README.md#qualification) |
| Terminal recording | patched-borg-c `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Angband (patched-borg-c build) at the same revision | Native test frontend and toolkit terminal hooks via `prepare --record`, plain legacy C JSONL | Absolute engine ticks | Verified on the recorder executable below. Seed 42, tick cap 1,000, 131 decisions, 158 frames and exit 0 from an unrelated directory with a read-only toolkit. [Reproduction](../components/headless-runner-c/README.md#c-recorder-milestone-1) |
| Terminal recording | patched-borg-c `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Angband (patched-borg-c build) at the same revision | Observer-only build without terminal recording hooks | — | Unsupported. Exit 2 with a rebuild diagnostic before launch or output creation. |
| Terminal recording | Other C Borg builds | Corresponding Angband revision | Recording hooks to qualify | — | Untested |
| Offline frame dump (`--turn --dump`) | Real game recorded with the patched-borg-c recorder build below | No engine required for viewing | Plain `frames.jsonl` with full frames and deltas | — | Verified at ticks 1 (town) and 990 (first dungeon level). [Commands and observations](../components/headless-runner-c/README.md#c-recorder-milestone-1) |
| Offline frame dump (`--turn --dump`) | Toolkit-authored fixture in the legacy native C Borg format | No engine required | Legacy `frames.jsonl` or `frames.jsonl.gz`, one full terminal frame followed by a cell delta | — | Verified for exact and between-turn seeks from read-only inputs. A delta-first stream is rejected. [Fixture and reproduction](../components/legacy-c-frame-viewer/README.md#milestone-1) |
| Interactive offline viewing | Legacy native C Borg recordings | No engine required | Terminal frames, colors and optional panels | — | Untested |
| Offline cemetery import, list, and get | Original C Borg `c14fa18b0c94c29904ce834f243a5d2af1152935` | Upstream Angband `c14fa18b0c94c29904ce834f243a5d2af1152935` | Markdown from death-report, C runner 0.3.1 fresh-run v1 death manifest, optional opaque attachments | — | Verified for the observed 0.3.1 fixture with synthetic attachments. A non-death attempt is rejected. [Reproduction](../components/cemetery-manager/README.md#reproduce-the-milestone) |
| Offline death report and cemetery import, list, and get | Synthetic patched-borg-c death envelope using `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Synthetic Angband identity at the same revision | C runner 0.4.0 `record` run v1 shape and declared terminal frames | — | Verified with the [public CLI fixture suite](../components/cemetery-manager/README.md#reproduce-the-milestone). Live recorded-death output is untested. |
| Verified replay | Each C Borg at its fresh-run pin | Corresponding Angband revision | Matched executable, data, configuration and streams | — | Untested |
| Scenario comparison | patched-borg-c `490e8aca0e194484863f4d799c7e373a167606ba` (before) and `8f4ea49e8bc783f41a8b859b893afd1437036946` (after, adding the tracked-health carry `0147`) | Angband in the patched-borg-c product tree at the same revisions, official import `c14fa18b0c94c29904ce834f243a5d2af1152935` | Bundled `killpower-662` fixture: `savegen.c` and `saveplay.c` from angband-scenarios `42292ec145c7a7c1b1358ef42a28c7369c84382e`, `borg.txt` from the tracker `753c2969f1c4fd445561332e5d2666bac7326112`, scenario build receipts pinning the exported source tree | — | Verified: one generation per case, recorded save hashes, disposable copies of identical bytes, 30/30 observations (15 cases × 2 builds) and three byte-identical full-health controls. [Reproduction](../components/scenario-creator/README.md#milestone-1-qualification) |
| Scenario comparison (`run`) | patched-borg-c before/after pins listed in the [authored scenario table](../components/scenario-creator/README.md#authored-scenario-imports) | Angband in each pinned product tree | Six bundled authored scenarios with their pinned configuration and measured expectations | — | Verified on 37 generated saves and 74 observations with unchanged copies. All 13 designated controls were byte-identical. The Recall pair demonstrates the measured Recall-rest change and retains two expected assertion failures. |
| Scenario observation (`observe`) | patched-borg-c `8f4ea49e8bc783f41a8b859b893afd1437036946` | Angband in the patched-borg-c product tree at the same revision | The same fixture observer on a caller-supplied savefile | — | Verified: loads the generated save with the observer binary and fixture source hashes recorded; a savefile whose block version the engine cannot load is rejected with exit 2, a fixture setup failure with exit 1, and the original bytes stay intact |
| Scenario exploration (`explore`) | patched-borg-c `c06ea80861862434fbd4383876d0538cb3686bae`, upstream Angband original C Borg `df767401d73577d5164d635fe8203eb5c95d0470`, and local unpushed checkout commit `beadc3a61585dda46b8007969c79877a439d61b3` | Angband in each build's tree at the same revision | Bundled `killpower-662` fixture, free build labels, explicit `--generator`, `angband-tooling/scenario-exploration/v1` result | — | Verified: 15 saves generated once, 30/30 observations loaded and passed 1/1 with unchanged disposable copies and exit 0; all pairwise log comparisons showed readable differing lines, and the local `--source` build matched `product` byte-for-byte on `one` with `{"kind": "local_checkout", "path": ...}` provenance. Offline tests verify compile/load failures report per build while others complete (exit 1) and assertion/log differences exit 0. [Reproduction](../components/scenario-creator/README.md#exploratory-comparison-milestone-2) |
| Scenario comparison | angband (original C Borg) build, patched-borg-c at any other revision, or a build whose exported source tree changed after prepare, offered as a scenario build | — | Manifest declares the two patched-borg-c pins above; the receipt pins the source tree | — | Unsupported combination. Exit 2 naming the affected target, its repository and revision, the pinned revision, or the changed source file, before output creation. |
| Scenario play (`play`) | patched-borg-c `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Angband in the same pinned tree | Native `SaveVNLA`, `killpower-662` case `one`, opt-in curses frontend | — | Two launches loaded separate copies of the same starting bytes and exited 0 after saving. The generated save stayed unchanged. [Commands and evidence](../components/scenario-creator/README.md#play-or-record-a-generated-save) |
| Scenario recording (`record`) | patched-borg-c `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Angband in the same pinned tree | Bundled C terminal recorder and `--keep-save-rng` observer | Absolute engine ticks | The same `one` save reached tick 50 in two real game-loop recordings with byte-identical 8-frame logs. The offline viewer rendered the last frame at tick 15. [Commands and evidence](../components/scenario-creator/README.md#play-or-record-a-generated-save) |
| Human takeover | Each C Borg at its fresh-run pin | Corresponding Angband revision | Matched build, checkpoint/save and interactive frontend | — | Untested |

The original C Borg and patched-borg-c fresh runs were verified on Linux
x86-64 with Debian GCC 14.2.0. Their independent review reproduced both runs
and selector rejections on Ubuntu x86-64 with GCC 15.2.0.
[C runner review](https://github.com/diegoami/angband-tooling/pull/9#pullrequestreview-6100147162)

The borg-rs fresh run was verified on Linux x86-64 with Debian GCC 14.2.0,
Rust 1.100.1 and CMake 4.4.5. Its independent review reproduced the offline
build, exact-tick run and selector rejection on Linux x86-64 with Debian GCC
12.2.0, Rust 1.100.1 and CMake 3.25.1.
[Rust runner review at `184c50e`](https://github.com/diegoami/angband-tooling/pull/13#issuecomment-7277006985)

The scenario comparison was verified on Linux x86-64 with Ubuntu GCC 15.2.0,
CMake 4.2.3, Make 4.4.1 and Python 3.14.4, run from an unrelated directory
with a read-only toolkit checkout and builds fetched from the permitted
patched-borg-c and angband repositories. Each scenario build used its own
exported source tree; the receipt pins every file under that tree and the
comparison verifies them, so a post-prepare edit to the build's engine or
Borg sources is rejected with exit 2 instead of measured. The same
qualification ran at the first review head and was independently reproduced
by the reviewer on Debian GCC 12.2.0 and CMake 3.31.6: the save hashes are
toolchain-independent and matched exactly.

The Reborn implementation build used Linux x86-64, Debian GCC 14.2.0,
Rust 1.100.1, and CMake 4.4.5. Independent reproduction on Linux x86-64
with Debian GCC 12.2.0, Rust 1.100.1, and CMake 3.25.1 matched the
seeded run and both selector checks. The review executable hash was
`3eceb127932a3434fa2ab12cdcebf79ec654c9c6197cd206cb12cb554d3a6a44`.
[Reborn review at `7a8e4e48`](https://github.com/diegoami/angband-tooling/pull/14#issuecomment-7287251602)

Each implementation build used its own source checkout with repository
fetching disabled. The run manifest records the hash of the actual executable.
[Run manifest reference](run-manifest-v1.md)

| C runner fresh-run qualification build | Executable SHA-256 |
| --- | --- |
| Original C Borg | `33292bedfe28c55f4b5e8da2032482501ed2bb0c1b173f050b958a4782331592` |
| patched-borg-c | `9fa82cba8a8fb65df8ef7046fffcb59786352a904cabae0ecf884124b2cd5bea` |

| C recorder M1 qualification and mismatch control (Linux x86-64, Debian GCC 14.2.0) | Executable SHA-256 |
| --- | --- |
| patched-borg-c with toolkit terminal recording hooks | `ef50be2475b1a6a61157aed2799ac645d18d5561e19a7c1da6b0f8f636568639` |
| patched-borg-c observer-only control | `ed2ce3c1f63e52ad02894f3b3afa098c5b0926e3d5fa31da8bbd4e71ffeccac0` |

The fresh-run and recorder executable hashes above predate the 0.5.0
save-run observer update. Existing pre-0.5.0 specimens remain usable for
fresh runs and recording through the accepted previous observer/harness
hashes, but a `--save` run requires re-preparing the specimen with 0.5.0.

| C save-run qualification build (Linux x86-64, GCC 15.2.0, CMake 3.31.10) | Receipt SHA-256 | Executable SHA-256 |
| --- | --- | --- |
| patched-borg-c `cc4c3e43` `angband` | `f78cc391601e018f031d0ffb272b2ede0f31af90ecc37624b989813a111e4a07` | `3f86ff3b927dac459cfa961e8820ccbc2de3acbd55f00185ca11d33e38f538ac` |
| angband `c14fa18b` `angband` (original C Borg) | `eb635c49a7b6bcb59e3bd9c5647e9b4ed81b64cde90b2e236bdd48c4e7fb738c` | `44dd10cfcbdbf08423bd05750fb2db725cd58c145d32f288527d1c4b1e80bc5e` |

| Rust runner M1 implementation build (Linux x86-64, Debian GCC 14.2.0, Rust 1.100.1) | Executable SHA-256 |
| --- | --- |
| borg-rs with `borgh` fresh-run harness | `5720466c0ae5e50b379a0fbdf6719661bf6309f35cc836779acf45d2c7656bcb` |

| Rust runner M2 Reborn build (Linux x86-64, Debian GCC 14.2.0, Rust 1.100.1, CMake 4.4.5) | Executable SHA-256 |
| --- | --- |
| Parametrized-Borg with its `reborn` core and `borgh` fresh-run harness | `c738afb9db63dbe4aa47d9fd3b2a1f3212b620c925a489f969fa69ae4d210594` |

| Zoo native C pilot build (Linux x86-64, GCC 14.2.0, CMake 4.4.5) | Build receipt SHA-256 | Executable SHA-256 |
| --- | --- | --- |
| Original C Borg | `4df5590e4c7152212bfb6e8836cecab5cfa7778f3cdd6ab6d81866b18b66744d` | `853e7a841b4b4a9f112f6957ba5d892a57f0958363e00f7a6f0b2b77b87434f1` |
| patched-borg-c | `d22238308bb7c891ca2933505682c232bacde5a2cd4c51a6a6835527fcf9169d` | `83b11d7aaff3fb85a43acf0038d206e61e17719a1874ed36f9a971b0463eccde` |

| Scenario Creator M1 qualification build (Linux x86-64, Ubuntu GCC 15.2.0, CMake 4.2.3) | Executable SHA-256 |
| --- | --- |
| patched-borg-c `490e8aca0` `angband` (before) | `2dd381a259886ea27fcde2b68253e7558a135bc953e56bb2d45419de954d3642` |
| patched-borg-c `8f4ea49e8` `angband` (after) | `1a1ae275668cbc9a2f50ad7caf42cd46e8ba13493285524a3e66682cdf998798` |
| `killpower-662/saveplay` observer recompiled on the before build | `2a20ad8415da9ff519e9da3a631d35f403435915219f5d2f5df6c839b94033d3` |
| `killpower-662/saveplay` observer recompiled on the after build | `90b3eeaf23b1f0781fd0283c291545777b24a9a856c880eecf7cc81f3f9ecb28` |

| Scenario Creator M2 exploration build (Linux x86-64, GCC 15.2.0, CMake 3.31.10) | Executable SHA-256 |
| --- | --- |
| patched-borg-c `c06ea808` `angband` | `7650811305037e7a0571cf607302935807f78154422c4a35d234b7d63427cb29` |
| angband `df767401` `angband` (original C Borg) | `78e0cc5f1160bb2cd965728ccd9b7d1ffb56b24b8685f038db937800cd3d21e2` |
| local `--source` patched-borg-c commit `beadc3a6` `angband` | `cfd5aebbd79b0ed7ea2ec5ca04622d280147708f21bc0c4c47bd623d9da150ae` |
