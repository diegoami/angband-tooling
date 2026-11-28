# Compatibility

Rows apply to the exact operation, implementation, revision and input or
hooks. The C specimen combines the game and Borg in one fork revision.
The engine revision is the actual fork source used for the build.
Its upstream Angband base is `574b618c3bfec595f3503a58f8e488b1c4ae3a46`.

| Operation | Borg and revision | Engine and revision | Format or hooks | Status and evidence |
| --- | --- | --- | --- | --- |
| Fresh run | better-borg-c `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Angband (better-borg-c build) `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Native test frontend and observer, specimen v1 | Verified for the [seeded run](../components/headless-runner-c/README.md#run-from-another-directory). Seed 42, absolute cap 1,000, tick 1 to 1,000, 131 Borg decisions and exit 0. Repeated with a read-only toolkit checkout. |
| Fresh run | Original C Borg selector | Angband / better-borg-c specimen above | Same observer build | Unsupported combination. Selector conflict exits 2 before engine launch or output creation. |
| Fresh run | Original C Borg, pin pending | Pin pending | Native frontend or observer to qualify | Untested |
| Fresh run | borg-rs and borg-reborn-rs, pins pending | Pins pending | Respective Rust and native Angband harnesses | Untested |
| Fresh run | Original Neo Borg and Mandos, pins pending | Pins pending | Matching Neo headless host and API | Untested |
| Named-save resume | better-borg-c at the fresh-run pin | Angband at the fresh-run pin | Save and resume hooks | Untested |
| Recording | better-borg-c at the fresh-run pin | Angband at the fresh-run pin | Matching recorder hooks and stream schema | Untested |
| Offline viewing | better-borg-c at the fresh-run pin | Angband at the fresh-run pin | Recognized recording stream schema | Untested |
| Verified replay | better-borg-c at the fresh-run pin | Angband at the fresh-run pin | Matched executable, data, configuration and streams | Untested |
| Human takeover | better-borg-c at the fresh-run pin | Angband at the fresh-run pin | Matched build, checkpoint/save and interactive frontend | Untested |

Verified on Linux x86-64 with Debian GCC 14.2.0. The tested observer executable
had SHA-256 `340db569ce3b57cf837e06404c299a65a153278ec4ee6e7047e82ee6563de9c9`.
A rebuilt executable receives its own hash in the external manifest.
