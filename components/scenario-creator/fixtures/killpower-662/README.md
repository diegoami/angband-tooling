# killpower-662 · kill power and the 1-hp boundary

Native C savefile scenario: both monster-tracking paths routed the known
true hp through a rounded percentage and back, so a floating eye at 1 of
its hit points was tracked as **0 power** — no health worth attacking,
attack cap 0 — while the game keeps a monster alive at exactly 0 hp (its
death test is `hp < 0`). Source issue:
[neo-angband-tracker#662](https://github.com/diegoami/neo-angband-tracker/issues/662).

The generator (`savegen.c`) writes the issue's situations as real
savefiles: an open lit arena with a Human Warrior (or a level-1 Mage for
the crossing and decision cases) and one awake floating eye whose true hp
is set by the mode before saving. The observer (`saveplay.c`) loads each
save through the production loader (`savefile_load`), applies the game's
post-load level and view setup, activates the Borg and runs its real
per-turn observation passes (`borg_update()`) or, for the live cases, the
game's own command loop. Both programs are excluded from the source fix;
they are evidence tooling only, and they are unchanged from the pinned
scenario source revision.

## Builds compared by this fixture

| Build | Repository | Revision | What it is |
| --- | --- | --- | --- |
| `base` | [patched-borg-c](https://github.com/diegoami/patched-borg-c) | `490e8aca0e194484863f4d799c7e373a167606ba` | The consumer product tree with the official Angband import `c14fa18b0` **without** the tracked-health fix |
| `fix` | [patched-borg-c](https://github.com/diegoami/patched-borg-c) | `8f4ea49e8bc783f41a8b859b893afd1437036946` | The same tree **with** exactly the tracked-health fix chain (carry `0147`, the cumulative source patch ending at `d13398c3f`) |

The difference between the two pins is exactly the scenario's fix: the
two cherry-picked source commits `587048663` (estimate from the true hit
points) and `8f4ea49e8` (estimate from the health bar), documented in
[patched-borg-c's KILLPOWER-662 measurement](https://github.com/diegoami/patched-borg-c/blob/main/docs/measurement/KILLPOWER-662.md).
Saves are generated once on the `base` build and observed on disposable
copies of the identical bytes on both builds.

## Cases

| Case | Situation | Base (490e8aca0) | Fix (8f4ea49e8) |
| --- | --- | --- | --- |
| `cross` | mage travelling east, eye at 1 hp beside the path | no shot is priced: `OUTCOME crossed=0 cast=0 x=11` (fails) | stops at x=11 and **casts** `*p366665maa5` (`cast=1`) — the eye dies on her route |
| `cross-full` | mage travelling east, eye at full health | casts `*p366665maa5` at the same step | identical log (control) |
| `shoot` | mage, eye at 1 hp, three grids east | finds nothing worth casting — `acted=0 keys=0`, `cast_spell=0` | fires Magic Missile `*p6665maa5`, `cast_spell=1`, cap 2 |
| `shoot-full` | mage, eye at full health | fires the same shot | identical log (control) |
| `one` | warrior, eye at 1 hp (bar: 1 star) | tracked power 0, cap 0 (fails) | power 1, cap 2 |
| `two` | warrior, eye at 2 hp (bar: 2 stars) | tracked power 1 (fails) | power 2, cap 4 |
| `full` | warrior, full health | tracked correctly | identical log (control) |
| `zero` | warrior, exactly 0 hp alive (bar: 1 star) | tracked as 0 (fails) | power 1, the bar reading |
| `live-cross` | the crossing in the **real game loop** (eye at 1 of 13 hp; seed 4) | paralysed by the gaze chain and **killed by the floating eye** | casts from x=11, never gazed |
| `live-cross-full` | real loop, eye at full health | two missiles kill it | same |
| `shoot-hp0` | the shot, 9-hp eye at 0 hp | no shot | no shot (the 0-hp boundary needs the separate damage-cap fix, tracker draft #679) |
| `live-cross-hp0` | the live crossing at 0 hp | killed by the floating eye | killed by the floating eye (power still 0) |
| `play-cross` | the `live-cross` save, saved with the RNG state the **real game** dies from (seed 4) | observer: same as `live-cross`; real game: killed at game turn 238 | casts, never gazed |
| `dragon-sleep` | baby blue dragon (maxhp 102) at 1 hp, asleep | power 0: no shot | power 10: no shot |
| `dragon-awake` | the same dragon, awake | power 0: no shot | power 10: casts `*p6665maa5` |

`full`, `shoot-full` and `cross-full` are the controls: the manifest
requires their raw logs to be byte-identical between the two builds.

## Editing the scenario

Scenario parameters live in `savegen.c`; the expected observations live
in `scenario.json`. To author a variant, copy this directory, edit,
regenerate and pin what you measure:

1. Copy the fixture somewhere writable:

   ```sh
   mkdir my-killpower && cd my-killpower
   cp /path/to/angband-tooling/components/scenario-creator/fixtures/killpower-662/{savegen.c,saveplay.c,scenario.json,borg.txt} .
   ```

2. Edit one documented parameter. The eye's true hp is set by the mode
   in `mode_hp()` — the `two` case writes 2 hp:

   ```c
   if (streq(mode, "two")) return 2;   /* change 2 to 3 */
   ```

3. Regenerate and compare the `two` case on both builds:

   ```sh
   scenario-creator run --scenario my-killpower --case two \
     --build base=... --build fix=... --output-dir ...
   ```

   The save's hash changes, and both builds FAIL their pinned
   expectations with the measured lines in the logs: on `base` the
   observer now reports `KILLINFO ... game_hp=3 borg_power=2 ... attack_cap=4`
   and `OUTCOME power_ok=0 borg_power=2`; on `fix` it reports
   `borg_power=4` and `attack_cap=8`. The base still mis-tracks (power
   below the true hp); the fix still matches the health bar.

4. Pin the new behaviour in `scenario.json` by updating the `two`
   case's `matches` to the measured lines. The run then passes.

That loop — edit `savegen.c`, run, read the observer log, pin the
expectations in `scenario.json` — is how every case in this fixture was
authored. See the component
[README](../../README.md) for the full command walkthrough.

## Provenance and adaptations

Fixture source: [diegoami/angband-scenarios](https://github.com/diegoami/angband-scenarios)
at `42292ec145c7a7c1b1358ef42a28c7369c84382e`, path `killpower-662`.
The scenario notes above are adapted from that package's README.
Borg configuration (`borg.txt`): [diegoami/neo-angband-tracker](https://github.com/diegoami/neo-angband-tracker)
at `753c2969f1c4fd445561332e5d2666bac7326112`, path
`docs/audit/c-reports/killpower-662/profile/borg.txt`. Licensing and the
update owner are recorded in the component
[ATTRIBUTION](../ATTRIBUTION.md).

The fixture programs are byte-identical to the pinned revision except
one documented deviation: the `zero` mode's header comment in each file,
which upstream described as a control where "both variants agree
(identical logs)" against its third zero-cap build. This manifest does
not pin that build, and the two pinned builds disagree on the case, so
the comments now describe the shipped contract. No code changed; the
deviation is recorded in the component
[ATTRIBUTION](../ATTRIBUTION.md).

The manifest (`scenario.json`) was adapted for this toolkit:

- The three tracker build pins (`574b618c`, `d13398c3f`, `446ddac23`)
  are replaced by the two pinned-borg-c consumer builds above, which
  carry the same fix and declare the official Angband import
  `c14fa18b0c94c29904ce834f243a5d2af1152935` as their
  `upstream_revision`. The `zero` build and its expectations and log
  comparisons are dropped (that boundary is the separate damage-cap
  fix, tracker draft #679).
- The `cross` case's base expectation is pinned to the measured product
  behaviour (`OUTCOME crossed=0 cast=0 x=11`): the source kit's pristine
  upstream base `574b618c` walked the whole crossing to x=15, while the
  product base stops at x=11 without casting — the same no-cast defect.
  This pin matches patched-borg-c's own verifier, which measured the
  product coordinate.
- `borg_config` points at the bundled `borg.txt` instead of a tracker
  `commit:path`.

The scenario's full authoring history, live-play notes, seed sweep and
gdb traces are in the source package's README.
