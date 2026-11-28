# Backlog

Use the [17-repository source inventory](https://github.com/diegoami/angband-tooling/issues/1)
for original entry points, provenance and non-default branches. Keep
independent installation and versioned dependencies visible in
[#2](https://github.com/diegoami/angband-tooling/issues/2), and external
storage, retries and explicit publication in
[#3](https://github.com/diegoami/angband-tooling/issues/3).

| Capability | Qualification |
| --- | --- |
| Original C Borg, Rust and Neo runners | Pin each implementation and engine, exercise a seeded bounded run and selector mismatch, and document tick units. Rust targets are borg-rs and borg-reborn-rs. Neo targets are the original Neo Borg and Mandos. [#4](https://github.com/diegoami/angband-tooling/issues/4) |
| Recorder and player | Qualify recorder hooks, offline playback by format without an engine, and verified replay against exact executable, data, configuration and streams. Share readers when formats permit. [#4](https://github.com/diegoami/angband-tooling/issues/4) |
| Save restore and takeover | Qualify compatible checkpoints, native save restoration and the interactive frontend. Preserve the original save and recording and test incompatible inputs. [#4](https://github.com/diegoami/angband-tooling/issues/4) |
| Death reports, debuggers and evidence producers | Exercise C and Rust investigations, legacy and current offline inputs, missing streams, and live mismatches. Include Cemetery tools and the tracker's native C evidence suite on `task/c-evidence-tooling`. Preserve the distinction between synthetic checks, observed incidents and verified reruns. [#5](https://github.com/diegoami/angband-tooling/issues/5) |
| Scenarios | Qualify generated cases and Cemetery incidents separately. Compare pinned before, after and control builds on copies of identical input bytes and reject incompatible targets. [#6](https://github.com/diegoami/angband-tooling/issues/6) |
| Zoo statistics | Qualify runner and metric compatibility, a same-family paired experiment and a descriptive native/Neo comparison. Preserve evidence identity, counts, exclusions and legacy missing fields in external output. [#7](https://github.com/diegoami/angband-tooling/issues/7) |
