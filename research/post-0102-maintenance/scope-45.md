# 45-leaf candidate scope and acceptance ledger

Internal review only, not release notes for a published version. This ledger groups the exact ordered maintenance workflow at commit `32be23b9de345d044761e5e461323551b3b47e95`, source tree `c0c38b1be114f5d8cb60ab101e558cfa03aef628`. All 44 prior remote patch bytes were independently re-fetched and strict-replayed against exact 0.10.2; leaf 45 bytes were independently verified and replayed after leaf 44. [Full CI](https://github.com/cgz12345/vodka-legacy/actions/runs/53288078782) and artifact identity are documented in [README](README.md).

A leaf is a patch, not necessarily a fixed player problem. **18 behavior changes, 5 UI/advice changes, 15 evidence/diagnostic changes, 5 opt-in experiments, 1 test-only leaf, 1 separate service-source leaf.** Counts classify the principal purpose, not lines of code. This keeps experimental gains and diagnostics out of claims of ordinary gameplay fixes.

| Leaf | Scope | Change |
|---:|---|---|
| 1 | UI | [DittoSR + frame-generation setting guidance](../ditto-fg-hint-384/ditto-fg-hint.patch) |
| 2 | Behavior | [DittoSR readiness check avoids pre-host false failure](../ditto-readiness-384/ditto-readiness.patch) |
| 3 | Evidence | [FSR copy/extent receipts (#242); no MI50 geometry repair](../fsr-copy-extent-242/copy-fsr-receipts.patch) |
| 4 | Evidence | [Graphics indirect refusal: bounded, opt-in; does not admit rejected draws](../mi50-graphics-indirect-242/indirect-graphics-receipts.patch) |
| 5 | Behavior | [Refuse further title buffer allocation after confirmed device loss](../terminal-buffer-loss-261/terminal-buffer-loss.patch) |
| 6 | UI | [Correct memory-pressure advice; avoid claiming unused VRAM](../pressure-warning-242/pressure-warning.patch) |
| 7 | Behavior | [Recover an unusable custom shader selection only with verified paired bundle](../shader-folder-sky-261/shader-folder-repair.patch) |
| 8 | Evidence | [Ambient miss-layer/coverage receipts; no visual claim](../ambient-miss-coverage-18/ambient-miss-coverage.patch) |
| 9 | Behavior | [FG history uses recorded origin token instead of delayed copy token; actual FPS pending](../fg-record-frame-18/fg-record-frame.patch) |
| 10 | Opt-in | [Extend existing focus allocation experiment to exact 1664×936; default unchanged](../focus-1664-18/focus-1664.patch) |
| 11 | UI | [NVIDIA Wine disk-cache limit notice only; no shared cache deletion](../nv-wine-cache-735/nv-wine-cache.patch) |
| 12 | Behavior | [512 MiB minimum ordinary launch budget; separate diagnostic cap retained](../launch-budget-min-1174/launch-budget-min.patch) |
| 13 | Evidence | [XeSS FG accepted-tag/present outcome pairing; no generated-frame policy change](../xefg-092-0102-18/xefg-paired.patch) |
| 14 | UI | [Fixed-page popover layout](../fixed-page-popover-1201/fixed-page-popover.patch) |
| 15 | Evidence | [SR SDK lifecycle ownership/destroy receipts; no leak correction claimed](../sr-lifetime-389/sr-lifecycle.patch) |
| 16 | Evidence | [Alias layout retirement and final-release journal](../alias-lifetime-389/alias-lifetime.patch) |
| 17 | UI | [Release-note formatting and rollback display](../release-notes-1197/release-notes.patch) |
| 18 | Opt-in | [Controller trigger-rumble fallback on known no-trigger-motor backend](../trigger-rumble-390/trigger-fallback.patch) |
| 19 | Behavior | [Narrow native PCI 731f 5–6.5 GiB live-switch settling/memory guard; not all RDNA1](../sr-switch-gate-389/sr-switch.patch) |
| 20 | Opt-in | [Explicit XeSS source render clock; normal clock retained when off](../xess-render-clock-18/cumulative.patch) |
| 21 | Evidence | [Opt-in XeSS source-clock provenance; no display quality result](../xess-render-clock-18/provenance-cumulative.patch) |
| 22 | Evidence | [Opt-in FSR reset audit](../fsr-reset-audit-388/reset-audit.patch) |
| 23 | Evidence | [Crash-time bounded DRED mismatch context](../dred-mismatch-1244/window.patch) |
| 24 | Evidence | [Opt-in thin submission timing audit](../thin-submission-347/thin-audit.patch) |
| 25 | Evidence | [Opt-in subrender crash phase/context](../subrender-crash-347/context.patch) |
| 26 | Evidence | [Opt-in video writeback counters; no camera/video fix](../video-writeback-18/audit.patch) |
| 27 | Test | [WARP mapped staging / repeated set fixture](../video-writeback-18/warp-test.patch) |
| 28 | Evidence | [Bounded OM/PSO typed-format refusal receipt; no camera recovery](../camera-om-refusal-391/refusal.patch) |
| 29 | Behavior | [Preflight missing shaders.rpf before actual launch](../shaders-rpf-1264/preflight.patch) |
| 30 | Behavior | [Particle shadows restart-only; Pro preset preserves manual choice](../particle-shadows-1263/restart.patch) |
| 31 | Opt-in | [Bounded chromatic ambient probe experiment; no bed/lighting fix](../ambient-bounded-colour-18/colour.patch) |
| 32 | Behavior | [Quarantine damaged-only save versions without overwriting older valid data](../damaged-slot-1258/quarantine-corrected.patch) |
| 33 | Behavior | [Retry aborted driver-cache pressure scans without extra cooldown/spin](../upstream-beta2-driver-retry/driver-retry.patch) |
| 34 | Behavior | [Map-only DualSense adaptive-trigger release](../upstream-beta2-map-trigger/map-trigger.patch) |
| 35 | Behavior | [Retry exact unasked preload terminal OOM on first real demand](../upstream-beta2-pso-oom/pso-oom.patch) |
| 36 | Behavior | [Redact shareable logs while preserving raw local history](../upstream-1272-shareable-log/privacy.patch) |
| 37 | Behavior | [Bound save metadata and compare backups without recursive traversal](../upstream-1273-save-bounds/save-bounds.patch) |
| 38 | Behavior | [Local-only automatic save search; explicit source selection remains](../upstream-1274-local-save-search/local-saves-cumulative.patch) |
| 39 | Service | [Relay sender/global limit; source/mock tests only, no deployment](../upstream-1275-relay/relay.patch) |
| 40 | Evidence | [Optional Vega 20 CPU arena replay extension](../vega20-native-392/arena-probe.patch) |
| 41 | Evidence | [Synchronous startup checkpoints; no old CPU compatibility fix](../title-startup-393/startup.patch) |
| 42 | Behavior | [Keyboard bicycle pedal controls](../upstream-1283-bicycle/bicycle.patch) |
| 43 | Behavior | [Preserve retired implicit texture SRV view dimension](../upstream-1285-retired-srv/retired-srv.patch) |
| 44 | Opt-in | [Explicit Wine hardware-RT coarse BLAS placement; no tested leak correction](../upstream-1288-wine-rt/rt-place.patch) |

| 45 | Behavior | [Reject null/wrapping arithmetic in RT descriptor walks](../upstream-83-rt-descriptor-span/rt-span.patch); existing caps unchanged, valid no-RT answers preserved |

## Remaining acceptance

- First test stock configuration without experimental flags, exact matching runtime/launcher/cache, independent saved-game copy, same route and weather. Track clean exit, black screens, severe geometry, freeze/hang and same-route native FPS/1% lows. Compare to official 0.10.2, not a separate older experimental package. CI, WARP and synthetic CPU tests do not establish those results.
- #18: FG recording-origin changes are functional; check old vs new native FPS/output cadence/reset reasons and use the separate explicit clock only in a controlled comparison. Do not present generated pictures as native FPS.
- #389: live switch guard is scoped to the exact native adapter and memory class only. Confirm ordinary single switch and recovery without deliberate repeated OOM or system freeze; no blanket AMD claim.
- #242/#392: head/geometry corruption, FX and low throughput are still unresolved. Receipts are for discrimination, not a visible correction. No blanket Vega group or translator admission change.
- #385/#391/#346: camera missing image and phone emissive exposure are distinct. OM refusal and video counters cannot restore missing screen content. Keep the separate shader experiment and alternate typed PSO out of ordinary scope without physical evidence.
- #393/#261: startup receipts distinguish actual returned stages, not AVX1 support. Do not equate synthetic bridge execution with game boot.
- Core scene: Jason's bed, moving-camera sill/building highlights, night interiors, wetland/water reflections and phone preview require visual evidence; no BVH reintroduction.
- Keep release authorization and actual version/package identity separate from this candidate. Do not deploy relay changes, modify tags/default branch or distribute internal builds by virtue of CI. Stable 0.10.2 remains unchanged.
