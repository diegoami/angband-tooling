# Native measurement adapter

The original [measurement driver and observer](https://github.com/diegoami/patched-borg-c/tree/cc4c3e43aa0a863ad2fc4adab8f930277d181900/tools)
are from diegoami/patched-borg-c at `cc4c3e43aa0a863ad2fc4adab8f930277d181900`.
The original paths are `tools/measure-native.py`, `tools/native-observer.c`
and `tools/native-observer.h`. The two observer sources were initially retained with their original
contents and notices; `native-observer.c` now also reseeds a loaded save
from `BORG_MEASURE_SEED` at the first command boundary before play, activates
Borg natively for a loaded save and skips startup `-more-` prompts before
that boundary. The
driver was adapted to archive a user-selected local Git revision, load its
observer sources from this component, expose a bounded save-resume run and
record harness provenance without an upstream Git checkout at runtime. The
source project's in-place observer refresh command was omitted.

The build and native result record `harness.source_revision` for the upstream
origin and `harness.sha256` for the bundled Python driver used. The
`harness_commit` field retains the upstream revision for existing readers.

The licenses are documented in the original [copying notice](COPYING.rst) and
the [GPL version 2 text](GPL-2.0.txt). Each selected game's source and data
remain under its own license. The toolkit's C runner maintainers own adapter
updates and validate fresh-run compatibility for each supported revision.

## Terminal capture

`terminal-recorder.c` adapts the terminal capture and JSONL full/delta encoding
from `record_frame` in the original native C recorder, including its palette
handling and full-frame cadence. The command-boundary hook follows the donor
measurement driver's `recording_profile`, which calls the recorder after
`pre_turn_refresh`. The donor is diegoami/patched-borg-c at
`a4084032485a7c7f29153d0b37ce63dede3e4d5a`.
[Capture source](https://github.com/diegoami/patched-borg-c/blob/a4084032485a7c7f29153d0b37ce63dede3e4d5a/tools/native-replay.c)
[Hook source](https://github.com/diegoami/patched-borg-c/blob/a4084032485a7c7f29153d0b37ce63dede3e4d5a/tools/measure-native.py)

The extraction retains the donor's GPL-2.0-or-later or Angband license
notice. The bundled adapter builds against the selected engine and Borg
source. The original recorder repository is a historical source.
