# death-report

Write a Markdown report for an observed natural death in an existing
`headless-runner-c` attempt. The command uses Python 3.9 or later and its
standard library. It reads local JSON. Angband, Git, a compiler, and network
access are unnecessary.

## Install and run

With `toolkit` set to the absolute path of the angband-tooling checkout:

```sh
work=$(mktemp -d /tmp/angband-death-report.XXXXXXXX)
mkdir -p "$work/bin" "$work/unrelated"
install -m 755 "$toolkit/components/death-report/death-report" "$work/bin/"
export PATH="$work/bin:$PATH"
cd "$work/unrelated"

death-report /path/to/attempt-123 --output /external/reports/death.md
```

`--output` is required. Choose a new file outside the toolkit and the input
attempt. A plain directory or a separate results checkout works on a
filesystem that supports hard links. For a death, the command creates the
parent directory as needed and publishes the complete report atomically.
An existing destination is kept, including when concurrent invocations
choose the same file. The report is created with owner-only permissions
(`0600` before the umask). Each invocation writes locally. Publication is
a separate action.

| Exit | Meaning |
| --- | --- |
| `0` | The natural-death report was written. Missing facts are marked in the report. |
| `1` | The attempt recorded another outcome, such as a cap, stall, or harness failure. The diagnostic identifies the outcome. The output path is untouched. |
| `2` | The input format, required outcome, or output path was invalid, or the report could not be written. An existing destination is untouched. |

## Input and observations

The attempt must have a `manifest.json` with schema
`angband-tooling/run/v1`, tool ID `headless-runner-c`, operation
`fresh_run` or `record` and a recorded `outcome.status`. The command produces a report
for `death`. It checks the status before opening any optional artifact or
creating output.

The manifest supplies the operation, Borg and engine identities and
revisions, seed, character, final engine tick, Borg decision count and
cause. The report includes the recording frame format when the manifest
provides it. The optional
path in `artifacts.native_result` is relative to the attempt. The current
runner writes `native/result.json` with the `test` frontend and
`headless-observer` run kind. A matching native death result supplies
dungeon depth from its terminal death state and fills missing observation
fields. The report names the source for each recorded fact. Engine ticks,
Borg decisions and dungeon levels are separate quantities.

An absent, unreadable or incompatible native result yields a partial report
with a note that uses the attempt-relative reference. When the records
disagree on seed, engine revision, final tick, decision count, character or
cause, the note lists the conflicting fields and the report uses the
manifest alone. The report uses `cause not recorded` when neither usable
source supplies a cause.

The Markdown is a summary of the supplied records. Retain the original
attempt and build receipt for provenance. Different attempts or fixtures
with the same reported facts can produce identical summaries. Evidence
packaging, causal diagnosis and replay are separate operations.

## Verify the milestone

The checked-in fixtures are self-contained. The main fixture reduces the
JSON from a real vanilla Angband death. The other cases cover a missing
cause and non-death outcomes. [Fixture provenance](fixtures/README.md)

From the unrelated directory created above, with the copied executable on
`PATH`:

```sh
death-report "$toolkit/components/death-report/fixtures/death" \
  --output "$work/reports/death.md"
cat "$work/reports/death.md"

python3 -B "$toolkit/components/death-report/test_death_report.py"
```

The fixture's engine and original C Borg both use vanilla Angband revision
`c14fa18b0c94c29904ce834f243a5d2af1152935`. The reporter was exercised on
the reduced fixture and its original C runner 0.3.1 attempt, including an
external run with the toolkit and input read-only. The test suite checks
read-only operation and, where `strace` and `ptrace` are available, file,
process and network calls. Other combinations that declare the supported
C format, including `record`, can be summarized with an
untested-compatibility note in the report. Other producers and historical formats need their own fixtures
and qualification.
