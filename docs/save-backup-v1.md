# Save Manager schemas

Save Manager writes a backup bundle for the local `backup` operation.
A bundle holds `manifest.json` and the native payload named `save`. Keep both
files together when moving a bundle. See the [component README](../components/save-manager/README.md)
for the storage and restore commands.

## Backup receipt

| Field | Meaning |
| --- | --- |
| `schema` | `angband-tooling/save-backup/v1` |
| `tool`, `operation` | Tool ID `save-manager`, its version, and operation `backup` |
| `created_at`, `source_name` | UTC ISO 8601 timestamp and original filename |
| `format`, `bytes`, `sha256` | Format `angband/native-vnla`, positive byte count, and lowercase SHA-256 of the entire payload |
| `artifacts` | Maps the role `save` to the relative filename `save`. Early v1 receipts may omit this field and use the same fixed filename. |
| `provenance` | Sidecar status, engine and Borg identity objects or the string `unknown`, and the optional executable hash |

The tool version identifies the offline reader and writer. The operation has
no game adapter or game configuration. `verify` reports `verified: true`
and `verification_scope: "save_content"` when the payload matches the
receipt's hash and size and passes native framing checks. The receipt is
trusted local input. Both `verify` and `restore` emit
`receipt_authenticated: false`. Treat the returned build identities as
metadata supplied by that receipt.

## Provenance sidecar

An optional sibling file named `<save-name>.provenance.json` supplies build
metadata for a native file in a save directory.

| Field | Meaning |
| --- | --- |
| `schema` | `angband-tooling/save-provenance/v1` |
| `sha256` | Lowercase SHA-256 of the entire save |
| `engine`, `borg` | Optional objects with a nonempty `id` and a 40-character lowercase hexadecimal Git `revision` |
| `executable_sha256` | Optional lowercase SHA-256 of the game executable |

A matching hash binds the supplied metadata to the payload. Status values
are `missing`, `invalid`, `hash_mismatch`, and `hash_matched_sidecar`.
With a valid schema and matching hash, each identity is read independently.
A missing or invalid role is `unknown`. An invalid optional executable hash
is omitted. See the [disposable fixture's sidecar](../components/save-manager/fixtures/M1Fixture.provenance.json).
