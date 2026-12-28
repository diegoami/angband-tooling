# Attribution

## Scenario fixture

The bundled `killpower-662` scenario was extracted from historical
project sources into this repository so a clean toolkit checkout needs
neither of them at runtime:

- Fixture programs `savegen.c` and `saveplay.c` are from
  [diegoami/angband-scenarios](https://github.com/diegoami/angband-scenarios)
  at `42292ec145c7a7c1b1358ef42a28c7369c84382e`, path `killpower-662/`.
  They are byte-identical to that revision except one documented
  deviation: the `zero` mode's header comment in each file, which
  upstream describes as a control where "both variants agree (identical
  logs)" against a third zero-cap build this manifest does not pin. The
  comments now describe the shipped contract (the base tracks 0, the
  fix tracks the bar's 1, so the two builds disagree). No code changed.
- The scenario notes in the fixture README are adapted from that
  package's README: the case table was re-pinned to the two consumer
  builds, and the provenance and adaptation record was added.
- The Borg configuration `borg.txt` is from
  [diegoami/neo-angband-tracker](https://github.com/diegoami/neo-angband-tracker)
  at `753c2969f1c4fd445561332e5d2666bac7326112`, path
  `docs/audit/c-reports/killpower-662/profile/borg.txt`. Its content is
  unchanged.
- The manifest `scenario.json` is a documented adaptation of the source
  package's manifest: build pins were moved from the tracker revisions
  to the patched-borg-c consumer revisions (each with the official
  Angband import as `upstream_revision`), the `zero` build and its
  entries were dropped, the `cross` base expectation was pinned to the
  measured product behaviour, and `borg_config` points at the bundled
  file. The fixture README records each adaptation.

The source issue is
[neo-angband-tracker#662](https://github.com/diegoami/neo-angband-tracker/issues/662).
Both repositories are historical sources; the finished workflow needs
only the pinned game repository.

## Additional authored scenarios

The unmodified `savegen.c` and `saveplay.c` for `flowkillhall-98`,
`killspeed-663`, `recallpoison-661`, `speedmodel-648`, and `statcurse-645`
are from [angband-scenarios at `42292ec1`](https://github.com/diegoami/angband-scenarios/tree/42292ec145c7a7c1b1358ef42a28c7369c84382e).
`lightmap-644` is from [angband-scenarios at `6246e51a`](https://github.com/diegoami/angband-scenarios/tree/6246e51aee0adf9fa2fa144d0127b560fce81f3a/lightmap-644),
which contains all seven requested cases. Each adjacent `scenario.json`
records the full source revision and path and the exact tracker revision and
path for its unchanged `borg.txt`. Those repositories supplied source files.
Preparation and comparison use only the selected patched-borg-c repository.

The toolkit manifests retain the historical case identifiers and save names.
They replace the historical build pins, remeasure the assertion counts and
observable outcomes on the new pairs, and retain the observed identical-log
controls. The [qualification table](README.md#authored-scenario-imports)
describes the changes between pins and the results they support.

## Pending upstream fix scenario

`ownfoe-721/savegen.c` and `ownfoe-721/saveplay.c` adapt the tracker’s
in-memory evidence to generate a native save and replay disposable copies.
The [fixture README](fixtures/ownfoe-721/README.md#provenance) identifies
the pinned tracker source, save scaffolding, and profile.

## Runner

The `scenario-creator` runner is adapted from
[diegoami/angband-scenario-creator](https://github.com/diegoami/angband-scenario-creator)
at `7673c88a27e1b3313aea2a4cd060a52185198604` (`scenario.py` and
`scenario-targets.cmake`), and from the pinned saved-scenario verifier
`tools/verify-killpower-662.py` in
[diegoami/patched-borg-c](https://github.com/diegoami/patched-borg-c)
(the carried-fix measurement at
[8f4ea49e8](https://github.com/diegoami/patched-borg-c/commit/8f4ea49e8bc783f41a8b859b893afd1437036946)).
The retained mechanics: the manifest structure (cases, per-build
expectations, byte-identical log comparisons), the generation-then-
disposable-copy flow with save hash checks, the `SCENARIO_PROFILE`,
`SCENARIO_MODE` and `SCENARIO_SAVE` fixture contract, the CMake fixture
targets, and the expectation that an observer must not modify its save
copy. The runner was rewritten for this toolkit: builds are prepared
offline from permitted repositories with receipts instead of exporting
tracker worktrees, fixture programs are recompiled per scenario against
a prepared build, scenarios resolve by name or filesystem path, outputs
go to a caller-selected external root with unique attempts, and
incompatible targets and inputs are rejected with exit 2 before any
launch. Each receipt also pins the exported source tree the fixture
programs compile from (verified before every comparison), the fixture
refresh takes the same lock as the build, each manifest build declares
its upstream Angband revision, and the observer records its binary and
fixture source hashes in every result.

## Licenses

The fixture programs, the Borg configuration, the scenario-targets CMake
fragment and the game sources they compile against are derivative works
of Angband and its Borg, distributed under the terms of the
[copying notice](fixtures/killpower-662/COPYING.rst) and the
[GPL version 2](fixtures/killpower-662/GPL-2.0.txt). The license texts
shipped with the fixture are Angband's own. The scenario repositories
above do not carry a separate license file; their content is Angband
evidence tooling. Each selected game's source and data remain under its
own license.

## Update ownership

The scenario-creator maintainers own adapter updates: validating fresh
scenario fixtures, extending the manifest schema compatibly, and
qualifying new pinned builds and repositories for the comparison
operation. New scenario pins require their own compatibility evidence.
