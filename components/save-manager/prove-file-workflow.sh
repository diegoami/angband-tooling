#!/bin/sh
# Exercise the public commands with the repository's disposable fixture.
set -eu

tool_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
export PATH="$tool_dir:$PATH"
cd "${1:?usage: prove-file-workflow.sh EMPTY_EXTERNAL_DIRECTORY}"
root=$(pwd -P)
mkdir input restore
cp "$tool_dir/fixtures/M1Fixture" "$tool_dir/fixtures/M1Fixture.provenance.json" input/
cp input/M1Fixture input/Unknown
printf 'unrelated file\n' > input/notes.save
ln -s M1Fixture input/Symlink
chmod a-w input input/*
fixture=input/M1Fixture

save-manager list input > list.json
python3 - list.json <<'PY'
import json
from pathlib import Path
import sys
entries = json.loads(Path(sys.argv[1]).read_text())
assert [entry["path"] for entry in entries] == ["input/M1Fixture", "input/Unknown"]
assert entries[0]["provenance"]["engine"]["id"] == "angband"
assert entries[0]["provenance"]["borg"]["id"] == "original-c-borg"
assert entries[1]["provenance"] == {
    "status": "missing", "engine": "unknown", "borg": "unknown",
}
print(json.dumps(entries, indent=2))
PY

backup_path() {
    python3 -c 'import json, sys; print(json.load(sys.stdin)["backup"])' < "$1"
}

save-manager backup "$fixture" --output-dir "$root/backups" > backup.json
backup=$(backup_path backup.json)
save-manager verify "$backup"
save-manager restore "$backup" restore/Restored
cmp "$fixture" "$backup/save"
cmp "$fixture" restore/Restored
test ! "$fixture" -ef restore/Restored
test ! "$backup/save" -ef restore/Restored
sha256sum "$fixture" "$backup/save" restore/Restored

# Record both files before either failure. Check both again after each failure.
printf 'occupied destination\n' > restore/Occupied
sha256sum "$fixture" restore/Occupied > protected.sha256
cat protected.sha256
cp -R "$backup" "$root/corrupt"
printf '\000' | dd of="$root/corrupt/save" bs=1 seek=0 conv=notrunc status=none

expect_failure() {
    expected=$1
    shift
    status=0
    "$@" > failure.stdout 2> failure.stderr || status=$?
    test "$status" -eq 2
    test ! -s failure.stdout
    grep -F "$expected" failure.stderr
    sha256sum -c protected.sha256
}

expect_failure 'SHA-256 mismatch' save-manager verify "$root/corrupt"
expect_failure 'SHA-256 mismatch' save-manager restore "$root/corrupt" restore/Corrupt
test ! -e restore/Corrupt
expect_failure 'restore destination already exists' save-manager restore "$backup" restore/Occupied
test -z "$(find restore -name '.save-manager-*' -print)"
save-manager verify "$backup" > /dev/null

# Two writers can back up to one ordinary directory and verify both receipts.
save-manager backup "$fixture" --output-dir "$root/backups" > first.json &
first=$!
save-manager backup "$fixture" --output-dir "$root/backups" > second.json &
second=$!
wait "$first"
wait "$second"
first_backup=$(backup_path first.json)
second_backup=$(backup_path second.json)
test "$first_backup" != "$second_backup"
test "$first_backup" != "$backup"
test "$second_backup" != "$backup"
save-manager verify "$first_backup" > /dev/null
save-manager verify "$second_backup" > /dev/null
printf 'Concurrent backups verified in distinct bundles.\n'
