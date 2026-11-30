# Source attribution

The staged copy and SHA-256 comparison in `save-manager` adapt [patched-borg-c's
`tools/borg-saves.py` at
`cc4c3e43aa0a863ad2fc4adab8f930277d181900`](https://github.com/diegoami/patched-borg-c/blob/cc4c3e43aa0a863ad2fc4adab8f930277d181900/tools/borg-saves.py).
The [parallel borg-rs helper](https://github.com/diegoami/borg-rs/blob/d75e17a5ae743114c9b745934d36721800216f45/tools/borg_saves.py)
credits the same script from the earlier better-borg-c name at
`08a5cd0198b2a2a9ceb426d4cc4704fd5364d519`. The adapted code is distributed under
[GPL version 2](GPL-2.0.txt), one option in the
[upstream terms](https://github.com/diegoami/patched-borg-c/blob/cc4c3e43aa0a863ad2fc4adab8f930277d181900/docs/copying.rst).
The angband-tooling save-manager maintainers own updates to this adaptation.

The legacy helpers rotate backup slots alongside a game save and restore into a
named session under its lock. M1 uses external, independent backup bundles and
creates a fresh destination. The inventory's [game listing helper](https://github.com/diegoami/patched-borg-c/blob/cc4c3e43aa0a863ad2fc4adab8f930277d181900/list_games.py)
is a collection and recording catalogue. It served as a historical reference.

The native header and block layout come from the [Angband wire format
documentation in `src/savefile.c`](https://github.com/angband/angband/blob/c14fa18b0c94c29904ce834f243a5d2af1152935/src/savefile.c).
The fixture was created for this milestone in that engine.
