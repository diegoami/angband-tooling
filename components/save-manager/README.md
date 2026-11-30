# Save Manager

Save Manager lists, backs up, verifies, and restores native Angband saves.
It runs offline on POSIX with Python 3.11 or later and the standard library.
Add this directory to your PATH or invoke `save-manager` by its path.

```sh
save-manager list /path/to/saves
save-manager backup /path/to/saves/Character --output-dir /external/backups
save-manager verify /external/backups/backup-XXXXXXXX
save-manager restore /external/backups/backup-XXXXXXXX /external/play/CharacterCopy
```

All commands print JSON. Use the `backup` path returned by the backup command
as the input to verify and restore. `list` scans direct regular files by
the `SaveVNLA` header and block boundaries. File extensions are optional.
Unreadable or changing entries are skipped with a warning on stderr.
Close the game before backing up a save. Save Manager opens source and
backup data read-only. Backup payloads and restored files are created with
mode `0600` before the umask.

| Exit | Meaning |
| --- | --- |
| `0` | Success. A listing may include warnings on stderr. |
| `2` | Invalid arguments, unsupported Python version, or an operation error. An occupied restore destination is preserved. |

## Storage and provenance

- Paths come from the command line. Supply an ordinary external directory
  with `--output-dir` and an unused restore path whose parent already exists.
  The tool has no environment or config override and performs local writes only.
- Each backup creates a unique `backup-*` directory holding `save` and
  `manifest.json`. The receipt declares the tool version, format, source
  filename, size, SHA-256, provenance, and artifact path. The receipt is written last.
  Move the entire bundle to relocate it. A forcibly interrupted backup can
  leave an incomplete bundle without a receipt. A retry creates a new bundle.
- Restore verifies the receipt and stages a checked copy in the destination
  directory. Publishing uses a hard link to that temporary copy, so it
  requires a filesystem that supports hard links. The result is a separate
  file from the backup. An existing file, directory, or symlink blocks the
  restore, including when another process wins the race to create the path.
  A forcibly interrupted restore can leave a hidden `.save-manager-*`
  staging file in the destination directory.
- A `<save-name>.provenance.json` sidecar can record the build for that save.
  Use schema `angband-tooling/save-provenance/v1`, the save's `sha256`, and
  optional `engine` and `borg` objects with `id` and a full Git `revision`.
  `executable_sha256` is optional. See the [fixture sidecar](fixtures/M1Fixture.provenance.json).
  A matching hash binds supplied metadata to the bytes. A missing, invalid,
  or stale sidecar leaves both identities unknown. Within a matching sidecar,
  a missing or invalid role leaves that role unknown. The native format
  identifies the variant but carries no exact engine or Borg revision.
  Backup retains the provenance and restore reports it in JSON. A later
  listing of the restored file needs its own matching sidecar.

Save Manager trusts the local receipt. `verify` reports
`verification_scope: "save_content"`. Both `verify` and `restore` report
`receipt_authenticated: false`, so build identities should be treated as
claims supplied by the receipt. [Receipt and sidecar schemas](../../docs/save-backup-v1.md)

SHA-256 detects changes relative to the receipt. Loadability depends on the
game, data, and save contents. The CLI recognizes the container framing.
Older formats, other variant headers, and conversion are outside M1.
See the [compatibility table](../../docs/compatibility.md) for the tested build.

## Verify the milestone

From the repository root, copy only the component into a read-only directory
and run the public-command reproduction. The Linux proof uses GNU coreutils
and `strace` to deny socket creation and log network calls. The script can
also run directly without tracing.

```sh
toolkit=$PWD
python3 -B "$toolkit/components/save-manager/test_save_manager.py"
work=$(mktemp -d /tmp/save-manager-m1.XXXXXXXX)
mkdir "$work/toolkit-readonly" "$work/offline"
cp -R "$toolkit/components/save-manager" "$work/toolkit-readonly/"
chmod -R a-w "$work/toolkit-readonly"
strace -f -qq -e trace=%network -e signal=none \
  -e inject=socket,socketpair:error=ENETUNREACH -o "$work/offline.network" \
  "$work/toolkit-readonly/save-manager/prove-file-workflow.sh" "$work/offline"
test ! -s "$work/offline.network"
```

The [proof script](prove-file-workflow.sh) lists one save with matching build
metadata and a second copy with unknown provenance. It invokes `backup`,
`verify` and `restore`, compares the three files byte for byte, and checks
that restore produced a separate file. It runs both failure cases and
verifies the protected files after each one. It also checks two concurrent
backups in one external directory.

| Observed file | SHA-256 |
| --- | --- |
| Original, backup, and restored copy before play, each 39,432 bytes | `e34d4e58658fb3110c8b486edffd7963aeecb2313e419a10de9c0827616a92bb` |
| Deliberately corrupted backup, first byte changed to zero | `c0ccfeeac71e53a1f3afa5db42b7c70e714ec670f49550034b198e4a29f8dd78` |
| Occupied destination before and after each failure | `72dc7f00b6e310fd2cab5bf8d10190bff9bd98a6fed15252220af01c9ec754f0` |

Corrupted `verify` and `restore` both reported `SHA-256 mismatch` and
exited 2. `restore/Corrupt` stayed absent. The occupied destination restore
reported `restore destination already exists` and exited 2. Both the
original and occupied destination passed their SHA-256 checks after each
failure, and the good backup still verified.

### Play the restored copy

The fixture was created for M1 in upstream Angband with the original C Borg
compiled in, both at `c14fa18b0c94c29904ce834f243a5d2af1152935`. It was
generated by starting a fresh Human Warrior named `M1Fixture` and saving
in town. The file proof uses the checked-in bytes, so it needs no game
installation or character generation.

Continue from the same `work` directory used above. With CMake, GCC, make,
and ncurses development headers installed, build the selected game in that
external directory.

```sh
git clone https://github.com/angband/angband.git "$work/angband"
git -C "$work/angband" checkout --detach c14fa18b0c94c29904ce834f243a5d2af1152935
cmake -S "$work/angband" -B "$work/build" -DSUPPORT_BORG=ON \
  -DSUPPORT_GCU_FRONTEND=ON -DSUPPORT_TEST_FRONTEND=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/build" --target OurExecutable --parallel 6
cmake --install "$work/build" --prefix "$work/game"
sha256sum "$work/game/angband" "$work/offline/restore/Restored"
mkdir -p "$work/game-state"
cd "$work/game"
env TERM=xterm LC_ALL=C.UTF-8 strace -s 512 -e trace=%file -o "$work/game-load.trace" \
  ./angband -mgcu "-dsave=$work/offline/restore" -uRestored \
  "-duser=$work/game-state/user" "-darchive=$work/game-state/archive" \
  "-dscores=$work/game-state/scores" "-dpanic=$work/game-state/panic"
```

Press Space at the title screen, then `C` in town to see the character
sheet. Press Escape, then `>` to descend the staircase. Dismiss messages
with Space and use Ctrl-X to save and exit.

The qualification build on Linux x86-64 used GCC 14.2.0, CMake 4.4.5, and
ncurses 6.5 (Debian `6.5+20250216-2`). The ncurses headers were extracted
into the external work directory. Its CMake invocation also specified
`-DCURSES_INCLUDE_PATH="$work/ncurses/usr/include"`,
`-DCURSES_NCURSES_LIBRARY=/usr/lib/x86_64-linux-gnu/libncursesw.so.6`,
`-DCURSES_EXTRA_LIBRARY=/usr/lib/x86_64-linux-gnu/libtinfo.so.6`, and
`-DCMAKE_LIBRARY_PATH="$work/ncurses/usr/lib/x86_64-linux-gnu"`, and
`-DCMAKE_EXE_LINKER_FLAGS=`.
The tested executable SHA-256 was
`363852f910691f64a9a33e9319bb4c971d5b68e087856e9e6af57e7ba6ee37e3`.

The title identified `4.2.6-297-gc14fa18b0`. The file trace showed
`openat(..., ".../offline/restore/Restored", O_RDONLY) = 3`. The character
sheet showed `M1Fixture`, Human Warrior, level 1, with max depth Town.
After `>`, the status line changed from `Town` to `50' (L1)` and
`Up staircase`. Ctrl-X saved and the game exited 0. The played copy's
SHA-256 was `0efbadf1de1c75c47baf51638c2952b2653d5883ec0cc52201400ff2a8a86007`.
The original and backup retained their pre-play hashes.
This qualifies play on the named build with the curses frontend. Other
revisions, Borg implementations, save blocks, and game data remain untested.
