# Compatibility

Rows apply to the exact operation, implementation, revision and input or hooks.
C specimens combine the engine and Borg at one source commit. The patched-borg-c
build's upstream Angband base is `574b618c3bfec595f3503a58f8e488b1c4ae3a46`.

| Operation | Borg and revision | Engine and revision | Format or hooks | Status and evidence |
| --- | --- | --- | --- | --- |
| Fresh run | Original C Borg `c14fa18b0c94c29904ce834f243a5d2af1152935` | Upstream Angband `c14fa18b0c94c29904ce834f243a5d2af1152935` | Native test frontend and bundled observer, specimen v1 | Verified with the [default selector](../components/headless-runner-c/README.md#example-1--vanilla-angband). Seed 42, tick 1 to 1,000, 131 Borg decisions and exit 0. |
| Fresh run | patched-borg-c `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Angband (patched-borg-c build) `cc4c3e43aa0a863ad2fc4adab8f930277d181900` | Native test frontend and bundled observer, specimen v1 | Verified for the [seeded run](../components/headless-runner-c/README.md#example-2--patched-borg-c). Seed 42, tick 1 to 1,000, 131 Borg decisions and exit 0. |
| Fresh run | Original C Borg selector | Angband / patched-borg-c specimen above | Same observer build | Unsupported combination. Selector conflict exits 2 before engine launch or output creation. |
| Fresh run | patched-borg-c selector | Upstream Angband / original C Borg specimen above | Same observer hooks | Unsupported combination. Selector conflict exits 2 before engine launch or output creation. |
| Fresh run | Either C Borg at other revisions | Corresponding Angband revision | Native frontend or observer to qualify | Untested |
| Fresh run | borg-rs and borg-reborn-rs, pins pending | Pins pending | Respective Rust and native Angband harnesses | Untested |
| Fresh run | Original Neo Borg and Mandos, pins pending | Pins pending | Matching Neo headless host and API | Untested |
| Named-save resume | Each C Borg at its fresh-run pin | Corresponding Angband revision | Save and resume hooks | Untested |
| Recording | Each C Borg at its fresh-run pin | Corresponding Angband revision | Matching recorder hooks and stream schema | Untested |
| Offline viewing | Each C Borg at its fresh-run pin | Corresponding Angband revision | Recognized recording stream schema | Untested |
| Verified replay | Each C Borg at its fresh-run pin | Corresponding Angband revision | Matched executable, data, configuration and streams | Untested |
| Human takeover | Each C Borg at its fresh-run pin | Corresponding Angband revision | Matched build, checkpoint/save and interactive frontend | Untested |

Verified on Linux x86-64 with Debian GCC 14.2.0. Both examples were built
with repository fetching disabled, each with only its own source checkout.
Each rebuilt executable receives its own hash in the external manifest.

| Tested observer build | Executable SHA-256 |
| --- | --- |
| Original C Borg | `f6e46dbad41dd73786684686612097f64d083e58ce8974316b0a811de31ee4f8` |
| patched-borg-c | `ac66e6017165332c45c31ca4179c2386d5c49b56d7c3324e8da21d51f34006f5` |
