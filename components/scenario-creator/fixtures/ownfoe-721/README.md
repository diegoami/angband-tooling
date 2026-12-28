# Remembered monster on the Borg's own square

An invisible monster can disappear while the Borg still has it in memory.
If the Borg then stands on the monster's last square, it should forget
the record. The upstream code checks whether the monster would be visible
before checking whether the Borg stands there. The patch prioritizes the
same-square check. [Tracker issue #721](https://github.com/diegoami/neo-angband-tracker/issues/721)
· [Patch #722](https://github.com/diegoami/neo-angband-tracker/pull/722)

`savegen.c` uses seed 721 to save a level 30 Warrior with temporary
see-invisible. A sleeping poltergeist or wolf is one square away in a
depth-5 room. `saveplay.c` loads that save through Angband's loader and
lets the Borg record the monster. The observer removes the effect and
the monster, moves the Warrior onto the vacated square for the two
same-square cases, and runs five production Borg updates.

The fixture directly removes the monster and moves the player to isolate
the stale record. The recorded outcome covers that decision. The original
report describes a longer incident in a natural game.

## Reproduce

Run this from a checkout containing the fixture. Set `work` to a new
external directory for the source checkout, builds, saves, and results.
GitHub CLI retrieves the tracker commit's patch by full SHA. Both builds
are exports of commits from the local Angband checkout. Scenario Creator
acquires `/tmp/angband-validation.lock` internally.

```sh
toolkit=/absolute/path/to/angband-tooling
work=/absolute/path/to/external-work
runner="$toolkit/components/scenario-creator/scenario-creator"
base=df767401d73577d5164d635fe8203eb5c95d0470
patch=a42206c72410bec07aad23e9e35ee9299037e176

git init -q "$work/angband"
git -C "$work/angband" fetch --no-tags --depth=1 https://github.com/angband/angband.git "$base"
git -C "$work/angband" checkout --detach "$base"
gh api "repos/diegoami/neo-angband-tracker/commits/$patch" \
  -H 'Accept: application/vnd.github.diff' > "$work/ownfoe-721.patch"
git -C "$work/angband" apply --index "$work/ownfoe-721.patch"
git -C "$work/angband" commit \
  -m 'Apply ownfoe-721 for upstream scenario qualification' \
  -m "Patch: https://github.com/diegoami/neo-angband-tracker/pull/722 at $patch."
candidate=$(git -C "$work/angband" rev-parse HEAD)
test "$(git -C "$work/angband" rev-parse 'HEAD^{tree}')" = 21965d4f2a8b19e30a25b7aa8be678a493405898

cd "$work"
"$runner" prepare --repo angband --source "$work/angband" --revision "$base" \
  --scenario ownfoe-721 --build "$work/base-build" --jobs 6
"$runner" prepare --repo angband --source "$work/angband" --revision "$candidate" \
  --upstream-revision "$base" --scenario ownfoe-721 --build "$work/candidate-build" --jobs 6
"$runner" explore --scenario ownfoe-721 --generator before --build "before=$work/base-build" \
  --build "candidate=$work/candidate-build" --output-dir "$work/results" --jobs 6
```

`scenario.json` is a draft because the candidate is local. Recreating the
candidate may change the commit SHA. The tree must match patch #722's
tree `21965d4f2a8b19e30a25b7aa8be678a493405898`. A successful exploration
exit confirms that the fixture ran and the saves loaded. Review the
assertion counts and `OUTCOME` lines for the behavior change.

## Observed results

Verified on Linux x86-64 with Debian GCC 14.2.0 and CMake 3.31.10.
The upstream parent is `df767401d73577d5164d635fe8203eb5c95d0470`.
The local candidate is `52e4c6662ba3cd8170a9631a30dce67ee20d96ce`.
The downloaded patch SHA-256 was
`743ef56d4fda7fed97789dfd24bf5286baf30155174f953791b1d77fe0fce39d`.

| Case | Upstream parent | Local candidate |
| --- | --- | --- |
| `under`, poltergeist at `(19,12)` under the Borg | `still_remembered=1`, 0/1 assertions | `still_remembered=0`, 1/1 assertions |
| `elsewhere`, poltergeist at `(19,12)` and Borg at `(18,12)` | `still_remembered=1`, 1/1 assertions | Identical log, 1/1 assertions |
| `visible`, wolf at `(19,12)` under the Borg | `still_remembered=0`, 1/1 assertions | Identical log, 1/1 assertions |

`explore` exited 0. Each of the three cases generated one save. All six
observations loaded their disposable copies and left them byte-identical
to the originals. The two poltergeist saves had identical bytes because
the observer chooses whether the Warrior steps into the empty square
after loading.

| Generated save | SHA-256 |
| --- | --- |
| `ownfoe-721-under.sav` | `ca68ffb1d6e35e91bb2c4fedaed2eecc4cc74368a8121b06e17ffddff09f0b87` |
| `ownfoe-721-elsewhere.sav` | `ca68ffb1d6e35e91bb2c4fedaed2eecc4cc74368a8121b06e17ffddff09f0b87` |
| `ownfoe-721-visible.sav` | `a5a71886bad6b78fe2e6b18eee85cbc14c29829e955ae6be5a6279c619be5e65` |

## Provenance

The character setup and missing-monster observation adapt
`docs/audit/c-reports/ownfoe-721/scenario.c` at tracker commit
`ff66a9c9a26e53e552b8ceadae13284fdb8fba33`. The save and loader setup
adapt the toolkit's `flowkillhall-98` fixture from angband-scenarios at
`42292ec145c7a7c1b1358ef42a28c7369c84382e`. The bundled `borg.txt` keeps
the engine defaults and explicitly disables the death override.
[Tracker evidence](https://github.com/diegoami/neo-angband-tracker/blob/ff66a9c9a26e53e552b8ceadae13284fdb8fba33/docs/audit/c-reports/ownfoe-721/scenario.c)
· [Toolkit attribution](../../ATTRIBUTION.md)
