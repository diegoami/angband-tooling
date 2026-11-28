# Legacy C recording frame viewer

Browse or dump terminal frames from a retained native C Borg recording. The
viewer accepts a directory containing `frames.jsonl` or `frames.jsonl.gz`.
Use Python 3 and a terminal with curses for interactive viewing.

```sh
./view-recorded-frames /path/to/recording
./view-recorded-frames /path/to/recording --turn 5000 --dump
```

Viewing displays the stored frames. Verified replay requires the original
build, data and streams. The viewer comes from
[patched-borg-c](https://github.com/diegoami/patched-borg-c/blob/cc4c3e43aa0a863ad2fc4adab8f930277d181900/tools/borg-replay-viewer.py)
and retains its [Angband licence terms](https://github.com/diegoami/patched-borg-c/blob/cc4c3e43aa0a863ad2fc4adab8f930277d181900/docs/copying.rst).
