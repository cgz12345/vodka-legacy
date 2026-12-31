# Physical qualification of the unpublished 33-leaf candidate

This is a proposed future test plan, not a released build, a queued hardware task or permission to distribute a package. The public 0.10.1 stays installed separately. Use this plan only when an authorized tester is available. Do not re-run or deliberately trigger a whole-system freeze.

## Candidate identity and preparation

* [Verified Windows CI](https://github.com/cgz12345/vodka-legacy/actions/runs/52973886686), wrapper `47ed282979dbc6804458a65c24c40bec5e4451a8`, final tree `23aad1d963bacc478c11e927a6e00e3dd2f655b8`, build `b01dd4316234-20261231135126`.
* Candidate portable ZIP SHA-256 `61d975ac13e8e7c637ce53f8103aa60889fc428daf2619236c1d70f724867875`; launcher/runtime match this build, all five 25,904-key profiles present. Published 0.10.1 comparison ZIP SHA-256 `ef5ae42e29e7d9c091de6033ee25f5c7101acc399a0f813631a8964691f0842e`. Do not mix packages, third-party runtimes or shader folders.
* Use separate directories, verified saves copied from the same backup, independent/cache-warmed installations, identical tuning, output resolution, driver and actual GPU. Record exact settings and backend, note any external interception. Leave optional experiments disabled for both ordinary comparisons. Do not change a working installation or remove its saves/cache.
* Record the actual launch receipts (PCI/device adapter, noMesh, noRT, grouped/mixed/fast use, budget, texture policy, and FG), version/BUILD-ID and normal exit. Use a short first smoke before a long session. Stop on unexpected device reset, system instability, repeated crash or severe corruption, retain existing log.

## Minimum acceptance matrix, ordered to protect tester time

| Pair | Scope | Required checks |
| --- | --- | --- |
| A/B: public 0.10.1 vs 33-leaf default | Same supported physical GPU and same ordinary settings, FG off | Start, load, normal exit, stable world geometry, UI and minimum visual route below. Exact settings and both logs. |
| A/B/B/A: repeat only after first pair works | Same reproducible 60-second route, identical cache and camera | Native frame times (median, p95/p99, >50/100ms), GPU/CPU/thin/Reflex waits, actual VRAM/commit budget, mesh flush reason counts per native frame. Report raw intervals separately from any generated metric. A substantial repeated regression or new instability blocks promotion. |
| One optional FG pair, if useful | Use exactly one selected native supported backend and constant 2x, same save, camera and output, no third-party interception for bundled-path claims | Compare FG off vs on, native frame times, actual SDK/FG receipts, accepted inputs and reset/miss/spacing counts; do not infer display FPS from SDK snapshots or application present counters. |
| Exact narrow volunteer cases | Only if specifically approved and safe | RX580 native 67df 8 GiB, RX590 GME 6fdf, Vega20 66a1/66af, RDNA1 731f/7340 according to scope. Do not ask every player to test experimental flags. |

Minimum visual route: Jason's bed in daylight at two fixed camera angles and moving between them; adjacent window sill and exterior building brightness while moving; road/black ground; phone preview and selfie default/filter 8 if reachable; wet/reflective surface; a short high-speed driving streaming segment and a room-to-exterior transition. Save same-angle screenshots from both builds, no UI overlay obstruction where practical. Mark unvisited cases as untested, do not treat a normal outside screenshot as bedroom proof. Prior bedside glow is unresolved; it is not a requirement to call every visual limitation fixed. User should decide subjective image quality after reviewing paired captures; automated pixel deltas help identify changes but cannot establish improvement.

## Optional single-variable trials (only after default acceptance)

* Same-budget Polaris/RDNA1 arena: compare default vs exact admitted experimental flag on corresponding PCI and memory class; preserve scalar mesh compatibility if default selected. Require admission, actual capacity/count and unchanged nominal footprint in logs, and compare native FPS/flush distribution/streaming, fail on geometry changes or poorer overlap.
* Near texture priority: default vs `LARP_NEAR_TEXTURE_PRIORITY=1`, same pressure and camera, same route with near/far texture changes. Require trial receipt; watch missed/dropped mips, budget and memory pressure; do not pressure memory intentionally. No claim if scope was not entered.
* XeSS observer regression: compare F9/overlay/backend last accepted state with exact native SDK receipts across natural menu crossings and recovery. This tests consistent reporting, not a promised improvement to stutter.
* Don't enable multiple experimental toggles at once, fake adapter classification or change clocks, power, drivers, DLLs, firmware, or global system settings. Never induce a whole-PC freeze.

## Report contract

Provide build and package digests, PCI identifier, driver, settings, exact route/time, launch/exit and any crash or refusal log, paired screenshots, native per-frame/SDK counters and a concise pass/fail/untested table. A/B comparisons must be same scene and configuration. Clear distinction between source correctness, synthetic WARP, actual gameplay, and user visual judgment. Keep personal paths and raw capture data private. Public report may contain only consented logs and evidence.
