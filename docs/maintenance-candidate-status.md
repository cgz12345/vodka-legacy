# Maintenance candidate status — 0.10.1 follow-up

Updated 2026-12-31 UTC. The public version remains [0.10.1](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.10.1), based on Continued 1.1.3. This branch contains ordered source-only maintenance changes, not an additional release. Experimental software BVH has not been reintroduced.

## Exact verified baseline

The 29-leaf candidate at [workflow run 52944317789](https://github.com/cgz12345/vodka-legacy/actions/runs/52944317789) passed all mandatory Windows build and regression stages, three exact two-block paging tests, the earlier draw/upload and launcher budget tests, 564 launcher frontend tests, source/tree reconstruction and portable package checks. Verified source tree `a3492226c9410702445e3b7802db528485e71225`, package BUILD-ID `b927a4009319-20261231102255`; five shader cache profiles contain 25,904 program keys each. Runtime and launcher identities match, artifact and portable ZIP hashes/CRCs independently verified. The new paging option is default-off, exactly two ascending whole blocks, preserving the sole large fit only when an already-free smaller block serves the first request. No new allocation or retry introduced. Not a physical compatibility or frame-rate result.

The 30-leaf workflow now tests the [#374 native 67df 8 GiB geometry workaround](../research/polaris-67df-374/README.md) in addition to the verified baseline. It defaults to existing scalar prep for this selected capacity/PCI profile only, not all Polaris. The user reported geometry improved with grouped prep disabled, but a later device reset and poor performance remain unresolved. Until its complete package and manifest gates finish, the new leaf is not independently verified.

## What is included in maintenance

| Area | Source behavior | Evidence and boundaries |
| --- | --- | --- |
| Save safety | Protective changed-save snapshots, explicit migration source selection, bounded full-file retirement comparison | Automated fixtures, not proof against every disk or user action. See [save-safety](../research/save-safety-349/README.md) and [legacy save compare](../research/legacy-save-compare-1047/README.md). |
| AMD invalid geometry | Narrow scalar mesh-prep compatibility on specifically corroborated PCI IDs; other cards keep current path | RX 590 GME native 6fdf [#365](https://github.com/cgz12345/vodka-legacy/issues/365), Radeon VII MI50 mod 66a1 [#242](https://github.com/cgz12345/vodka-legacy/issues/242), RX 5700/5600 731f and RX 5500 7340 physical user reports. Native 67df 8 GiB #374 reported recovery; candidate CI pending. Does not imply every Polaris/Vega device or all missing faces are fixed. |
| Frame generation | Shared history, dropped/presented-frame and native TAAU receipts, narrow pacing changes | Do not call generated-present metrics native FPS or actual display scanout. #18 and #371 still need specific gameplay comparisons. |
| CPU work | Exact four-core/eight-thread SMT translator selection, bounded fallback safety, upload-block single lookup | Existing explicit overrides remain. Only upstream and synthetic measurements, no universal gain. |
| Memory | Texture ownership/release checks, residency/arena pressure guards and isolated AMD trials, sparse backing fix, paging removal sentinel protection | NVIDIA page diagnostics, RDNA1 residency, Vega20 wide ring and sparse placement tuning are experiments with explicit scope; no blanket memory-budget or performance claim. |
| Diagnostics | Exact indirect refusal receipts, FSR pacing/NGX origin/cache disk and Windows memory information | Helps identify failures, does not itself fix visual defects. |
| PR contribution | All seven old-base PRs reviewed for equivalent existing implementation or focused compatible ports | [PR audit](../research/pr-integration/README.md). Old branches are not merged wholesale into the new 1.1.3 wrapper. |

## Physical verification priorities

1. **Visuals:** the known bed brightness and local reflection/flicker defects need matched screenshots with the current normal non-RT path at the same scene/camera/settings. No generic lighting fix is claimed. For selfie reports [#346](https://github.com/cgz12345/vodka-legacy/issues/346), [#18](https://github.com/cgz12345/vodka-legacy/issues/18), compare the actual default and working filters, preview freshness and saved gallery images in one matched session. Separate whole-PC freeze reports require existing fault evidence, not deliberate crash repetition.
2. **Adapter stability:** review actual native AMD 731f/7340/66a1/6fdf/67df (8 GiB class) and Pascal/Volta reports separately. Specific grouped-preparation-off evidence supports the scoped workaround, not every older card. MI50 heads remain unresolved; the two known water shader refusals do not prove a head failure. Radeon VII 66af Wine/RADV ring remains a bounded opt-in candidate, not a verified speedup.
3. **Memory and frame time:** distinguish system commit headroom, physical RAM, dedicated/shared GPU budget and native vs generated frames. The GTX 1070 Ti [reported session](https://github.com/cgz12345/vodka-legacy/issues/346#issuecomment-8249277039) has low system commit headroom and an abrupt end, not a recorded GPU-device-removal root cause. Record comparable route/scale/cache/camera and actual frame intervals; do not use unlike sessions as proof of improvement.
4. **Safe ordinary install:** matching executable/shader/cache identities, full source/ZIP checks, normal launch and exit, preserved saves. Avoid driver/DLL changes or broad flags solely for diagnosis. The publicly available rollback packages remain separate.

Development workflow: [guide](DEVELOPING_CONTINUED_LEGACY.md) and [exact patch ledger](../.github/workflows/post-0101-maintenance.yml). Physical test results should name the exact release/candidate, build ID, adapter and settings, and must distinguish untested from failed. No new public version is implied by this document.
