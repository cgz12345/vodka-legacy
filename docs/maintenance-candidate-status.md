# Maintenance candidate status — 0.10.1 follow-up

Updated 2026-12-31 UTC. The public version remains [0.10.1](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.10.1), based on Continued 1.1.3. This branch contains ordered source-only maintenance changes, not an additional release. Experimental software BVH has not been reintroduced.

## Exact verified baseline

The 32-leaf candidate at [workflow run 52967161289](https://github.com/cgz12345/vodka-legacy/actions/runs/52967161289) passed every mandatory Windows build and regression stage, five exact texture-policy/heap-trim/preload tests, 564 launcher frontend tests (zero failures), complete five-profile 25,904-key manifests, exact source reconstruction and portable package checks. Verified source tree `9a1433f5f3cb1922390c850ca5799dbb799cbcb0`, package BUILD-ID `ed1062d41458-20261231130751`, portable ZIP SHA-256 `9fa3353066e42108e122cc827d4c30b79c97b63262fe3c5e1d941d2fa93fe8bf`. Runtime and launcher identities match; both ZIP CRCs and the outer digest independently verified.

The default-off [near-camera texture detail experiment](../research/near-textures-466/README.md) preserves one adaptive mip for two near detail bands only at low/moderate pressure, honoring manual detail and existing high/emergency policy. Exact regression coverage also verifies existing heap-trim and preload safeguards reviewed in the [upstream PR 1052/935 audit](../research/upstream-1052-935/README.md). The prior [same-budget Polaris arena trial](../research/polaris-67df-arena-374/README.md) remains default-off, two 128 MiB arenas instead of four 64 MiB under exact PCI, capacity, budget and headroom gates. Both trials require physical comparison; neither establishes visual recovery or improved FPS. The #374 occasional device reset remains unresolved.

The 33-leaf build adds [consistent XeSS presentation observations](../research/xefg-consistent-present-373/README.md): the shared latest multiplier now uses the same validated receipt as the rate counter, including failed queries, failed generation or plain presents. This is a concrete stale-state correction, not a proven stutter or FPS fix. CI is pending.

## What is included in maintenance

| Area | Source behavior | Evidence and boundaries |
| --- | --- | --- |
| Save safety | Protective changed-save snapshots, explicit migration source selection, bounded full-file retirement comparison | Automated fixtures, not proof against every disk or user action. See [save-safety](../research/save-safety-349/README.md) and [legacy save compare](../research/legacy-save-compare-1047/README.md). |
| AMD invalid geometry | Narrow scalar mesh-prep compatibility on specifically corroborated PCI IDs; other cards keep current path | RX 590 GME native 6fdf [#365](https://github.com/cgz12345/vodka-legacy/issues/365), Radeon VII MI50 mod 66a1 [#242](https://github.com/cgz12345/vodka-legacy/issues/242), RX 5700/5600 731f and RX 5500 7340 physical user reports. Native 67df 8 GiB #374 reported recovery; candidate CI passed. Does not imply every Polaris/Vega device or all missing faces are fixed. |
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
