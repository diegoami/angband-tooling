# Native measurement adapter

The original [measurement driver and observer](https://github.com/diegoami/patched-borg-c/tree/cc4c3e43aa0a863ad2fc4adab8f930277d181900/tools)
are from diegoami/patched-borg-c at `cc4c3e43aa0a863ad2fc4adab8f930277d181900`.
The original paths are `tools/measure-native.py`, `tools/native-observer.c`
and `tools/native-observer.h`. The two observer sources retain their original
contents and notices. The driver was adapted to archive a user-selected local
Git revision, load its observer sources from this component and record harness
provenance without an upstream Git checkout at runtime. The source project's
in-place observer refresh command was omitted.

The build and native result record `harness.source_revision` for the upstream
origin and `harness.sha256` for the bundled Python driver used. The
`harness_commit` field retains the upstream revision for existing readers.

The licenses are documented in the original [copying notice](COPYING.rst) and
the [GPL version 2 text](GPL-2.0.txt). Each selected game's source and data
remain under its own license. The toolkit's C runner maintainers own adapter
updates and validate fresh-run compatibility for each supported revision.
