# Cemetery Manager M1

Use `cemetery-manager` to retain an observed death and its evidence in an
ordinary external directory. The standalone command requires Python 3.9+
and a Unix filesystem with directory locking and atomic rename. Put this
directory on `PATH` or copy the executable to your preferred bin directory.
The workflow is local and needs no Git configuration, network, game
installation, Save Manager, or cemetery checkout.

```sh
death-report /external/runs/attempt-123 --output /external/reports/death.md
cemetery-manager --cemetery /external/cemetery import \
  --attempt /external/runs/attempt-123 --report /external/reports/death.md
cemetery-manager --cemetery /external/cemetery list
cemetery-manager --cemetery /external/cemetery get CASE_ID --verify
```

Use the ID returned by import or list in place of `CASE_ID`. All commands print JSON. Import returns a case ID and either `imported` or
`already_registered`. List returns the registered IDs in sorted order. Get
returns the case manifest. Each retained path resolves relative to
`<cemetery>/cases/<case_id>/`. Pass `--verify` to rehash every retained file.
List and ordinary get check the case manifest and that inventoried files are
present at the recorded sizes. Input, conflict, and verification errors exit
2 with a diagnostic on stderr. List skips invalid case directories and
reports them on stderr.

## Dossier inputs

Supply a finalized C runner `angband-tooling/run/v1` `fresh_run` or `record` attempt
whose `outcome.status` is `death`, plus the Markdown made from that attempt
by `death-report`. The report is retained as supplied. Pair it with the
correct attempt. The importer recognizes the schema, producer and
operation across runner versions. The compatibility table records the
versions and input combinations exercised.

- The manager retains the original run manifest, native observer result,
  harness log, terminal log, observer trace, and terminal frame stream
  where available. It uses the artifact paths declared in the manifest
  or the C producer's standard paths. It also picks up the observer's
  named saves (`start.save`, `recent.save`, `autosave.save`, and
  `final.save` under `native/`) and regular files directly in `native/save/`. Nested directories and other
  non-file entries in that folder are skipped.
- Use repeatable `--save PATH`, `--recording PATH`, and `--log PATH` for
  additional files. Each option retains the source basename within its
  attachment role. Use distinct basenames within each role. Saves,
  recordings, and logs are copied as opaque bytes.
- Use `--build-receipt PATH` for the original build receipt. If the run
  supplies its SHA-256, the bytes must match. Locations in the build
  provenance are informational and are never followed to find files.

Missing optional files are recorded under `missing_optional`. The manifest
records the expected attempt path for each absent stream, plus a gap for
saves and the build receipt when those categories have no retained file.
Supplying an additional recording fills the recording gap. An explicit
file argument that cannot be read, an invalid file type, or a reference
outside the attempt causes the import to fail. The manifest preserves the
available runner, engine, Borg, adapter, build, configuration, seed and
outcome provenance. Unavailable run fields are `null`. Original local
paths in provenance and file entries are informational.

## Identity and storage

The case ID is `death-` followed by the full SHA-256 of the original run
manifest bytes. The run manifest usually includes a runner-assigned attempt
name and build provenance. Byte-identical Markdown from different run
manifests yields different case IDs. Byte-identical run manifests yield the
same ID, and editing or reformatting the run manifest changes the ID.

A repeat import requires the same retained logical paths, roles, sizes,
hashes, and optional gaps. It verifies the existing case's hashes and keeps
the first registration's provenance. Changing the report or adding,
removing, or changing attachments for the same run manifest is a conflict
and leaves the original case intact.

The case directories are the index. The manager copies and hashes into a
hidden staging directory, writes the manifest, and publishes the completed
directory in one rename. Concurrent imports serialize publication. An
interrupted writer can leave a hidden `.import-*` directory. It is invisible
to list and get and can be removed after the importing process has stopped.
Staging and published case directories are owner-only (mode `0700` before
the umask). This controls access to the dossier, including saves and logs.
Files and nested directories inside the case use the process umask.
Move the whole cemetery directory to relocate it. All retained paths are
relative, and the original source paths are needed only at import time.

## Reproduce the milestone

Run from the repository root with a POSIX shell, Python 3.9+, and GNU coreutils. This
combines the [observed death reporter fixture](../death-report/fixtures/README.md)
with [synthetic attachments](fixtures/README.md). Every write is external
to the checkout.

```sh
set -eu
toolkit=$(pwd)
export PATH="$toolkit/components/cemetery-manager:$toolkit/components/death-report:$PATH"
work=$(mktemp -d /tmp/cemetery-m1.XXXXXXXX)
cd "$work"
cp -R "$toolkit/components/death-report/fixtures/death" attempt
chmod u+w attempt/native
cp "$toolkit"/components/cemetery-manager/fixtures/native/* attempt/native/
cp "$toolkit/components/legacy-c-frame-viewer/fixtures/two-frames/frames.jsonl" attempt/native/
chmod -R a-w attempt
death-report attempt --output inputs/death.md
chmod -R a-w inputs
find attempt inputs -type f -print0 | sort -z | xargs -0 sha256sum > sources.sha256

case_id=death-$(sha256sum attempt/manifest.json | cut -d ' ' -f 1)
cemetery-manager --cemetery cemetery import --attempt attempt --report inputs/death.md
cemetery-manager --cemetery cemetery list
cemetery-manager --cemetery cemetery get "$case_id" --verify > retained.json
cat retained.json

cemetery-manager --cemetery cemetery import --attempt attempt --report inputs/death.md
cemetery-manager --cemetery cemetery list
mv cemetery relocated
cemetery-manager --cemetery relocated get "$case_id" --verify > relocated.json
cmp retained.json relocated.json

# A different report for the same run manifest conflicts.
cat inputs/death.md > conflicting.md
printf '\nConflicting report.\n' >> conflicting.md
if cemetery-manager --cemetery relocated import --attempt attempt --report conflicting.md; then
  exit 1
else
  test "$?" -eq 2
fi
cemetery-manager --cemetery relocated list
cemetery-manager --cemetery relocated get "$case_id" --verify > after-conflict.json
cmp retained.json after-conflict.json
sha256sum -c sources.sha256
```

The expected result is one case with the same ID before and after the
duplicate, relocation, and conflict. The case retains six files. The
harness log, observer trace, and build receipt appear as optional gaps.


Run the public CLI suite from the repository root:

```sh
python3 -B components/cemetery-manager/test_cemetery_manager.py
```

The suite copies the commands to a read-only toolkit directory and supplies
only Python on its PATH. It also checks a synthetic 0.4.0 `record` manifest
that follows the C runner's envelope and declares a terminal frame file.
The recording is kept byte for byte and the archived provenance identifies
the original frame format.
