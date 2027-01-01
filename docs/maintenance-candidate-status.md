# Maintenance candidate status — 0.10.1 follow-up

Updated 2027-01-01 UTC. The current public release is [0.10.2](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.10.2), based on Continued 1.1.3; the development replay below still begins at exact 0.10.1 source. This branch contains ordered source-only maintenance changes, not an additional release. Experimental software BVH has not been reintroduced.

## Released conservative branch (0.10.2)

The 33-leaf integration baseline below is **CI-verified but did not clear physical qualification**. It is a development replay reference, not a player recommendation. A separate, more conservative qualification branch, [`vodka-0102-conservative-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-0102-conservative-dev), has passed full Windows CI ([run 53038460691](https://github.com/cgz12345/vodka-legacy/actions/runs/53038460691)). It was published on 2027-01-01 at 04:20 UTC by maintainer decision after automated verification; the new build has not yet been demonstrated to pass ordinary physical gameplay acceptance.

| Identity | Conservative qualification build |
| --- | --- |
| Wrapper commit | `2bc2a506c6fce97f769b4a6994b7593564436ae6` |
| Source tree | `64254516e68f8eda12054fb2be9fb9eebf2bf8f0` |
| BUILD-ID | `31f52fbb7c9f-20261231212525` |
| Portable ZIP SHA-256 | `530f0d82f8d3a1271c2cee03a1c60bfa8c6cf98e9ee8a8b4bc2b223ac50da8dd` |

The five complete shader-cache profiles, source reconstruction, matching launcher/runtime package and Windows tests were verified for this separate build. See its [scope ledger](https://github.com/cgz12345/vodka-legacy/blob/vodka-0102-conservative-dev/research/release-0102/conservative.md): several experimental resource-lifecycle/paging/sparse backing and upload lookup changes are deferred or narrowed, while supported compatibility and safety work remains. The variants are not interchangeable and neither a CI pass nor a source comparison proves the device-removal issue fixed. The official 0.10.2 tag points to the exact conservative wrapper above; 0.10.1 is retained as a rollback. No 33–37-leaf research package distribution is implied. Continue ordinary 0.10.x contributions on `vodka-continued-dev`; do not add research changes to the pinned qualification branch.

## First post-release hardware observation

[Native Vega 20 / MI50 66a1 #242](https://github.com/cgz12345/vodka-legacy/issues/242#issuecomment-8273203435) verified the exact official 0.10.2 build on stock defaults: grouped prep is now false without manual override and colored triangles disappeared. Some heads render but others remain absent; no general visual/stability or performance improvement is established. An optional bounded receipt capture is requested on the same published package, which includes the diagnostic. See [evidence and procedure](../research/mi50-indirect-242/README.md).

## Pending integration leaf (37)

[#242 graphics indirect refusal receipts](../research/mi50-graphics-indirect-242/README.md) extend the existing opt-in diagnostic to indexed and mesh draws, with a separate bounded budget for each graphics signature kind. Preserves the compute receipt, original admission checks and GPU work. Source replay and independent patch application verified, exact tree `0e4961d62714e4628cbacd86d2ecf4fd2b1957dc`; [Windows CI 53107673646](https://github.com/cgz12345/vodka-legacy/actions/runs/53107673646) is pending. The reporter confirms the old warnings were exact self-copies and the severe visual melt test changed both Balanced and RCAS sharpening. Female heads remain absent/fractured in gameplay but can render normally in cutscene close-ups; the known Wine/RADV rig shader is not enabled on native Windows. No shader root cause or actual geometry fix is established. No player distribution.

## Latest verified integration leaf (36)

[#242 copy and FSR extent diagnostic correction](../research/fsr-copy-extent-242/README.md) separates same-resource copies from genuine incompatible geometry warnings and records the actual FSR title dispatch extent or inadequate host-resource geometry only on bounded existing rejection paths. No resource copying or FSR validation is relaxed. [CI 53095093249](https://github.com/cgz12345/vodka-legacy/actions/runs/53095093249) passed all mandatory stages, including both exact new tests with nonzero passes. Verified source tree `f02d501bd6d1a33596134ea3873cd67a97a6aaf5`, BUILD-ID `38a0da44e737-20270101055250`, portable ZIP SHA-256 `09dd1412e4a5ea71237ea1fe025252aaa6bea436cb26c5f84582b93b6981faeb`, both ZIP CRCs, matching binaries, five complete 25,904-key profiles and 566/566 frontend tests. The comparison is confounded by a simultaneous change in sharpening; root cause and physical verification remain open.

## Prior verified integration leaf (35)

[Windows CI run 53082680228](https://github.com/cgz12345/vodka-legacy/actions/runs/53082680228) passed every stage for the cumulative 35-leaf source tree `bf50928e400836f46026325cb811bf057375a20b`, BUILD-ID `8ba04f004332-20270101035336`, portable ZIP SHA-256 `1dece44f4f5c0a20b8ca799814edf9312946efbb64533d1e297c8ebbe722c5a6` and five complete 25,904-key profiles. Outer artifact digest and both ZIP CRCs independently verified; both binaries embed the matching BUILD-ID. The actual DittoSR readiness test passed its nonzero one-test result and the launcher passed 566/566. [#384 diagnostic receipt](../research/ditto-readiness-384/README.md) preserves the first real lazy-load refusal without changing runtime readiness decisions or probing absent hosts. This is an internal follow-up, not part of the shipped conservative 0.10.2, not a gameplay fix or a proven FG/Focus repair.

## Prior verified integration leaf (34)

[Windows CI run 53077062732](https://github.com/cgz12345/vodka-legacy/actions/runs/53077062732) passed all stages for the cumulative 34-leaf source tree `967148948c2bf89a77372d65bd4b6dc359b353ef`, portable BUILD-ID `73bfb41de270-20270101025641`, portable ZIP SHA256 `49bddbf3f41f78db1e1859779d6102549dceb20c539966ca87925e7e135d7fe9` and five complete 25,904-key cache profiles. [#384 DittoSR configuration hint](../research/ditto-fg-hint-384/README.md) fixes launcher guidance and the 2× tooltip; both actual new frontend tests passed within 566/566. It does not change runtime backend decisions or prove DittoSR FG compatibility. The new screenshot confirms actual TAAU fallback and unavailable FG, despite selected DittoSR, with Focus corruption still present. This is not a release qualification or a change to the pinned conservative candidate.

## Prior verified integration baseline (33)

The 33-leaf candidate at [workflow run 52973886686](https://github.com/cgz12345/vodka-legacy/actions/runs/52973886686) passed every mandatory Windows build and regression stage, including the exact XeSS failed/plain-to-recovered presentation receipt test, 564 launcher frontend tests (zero failures), complete five-profile 25,904-key manifests, exact source reconstruction and portable package checks. Verified source tree `23aad1d963bacc478c11e927a6e00e3dd2f655b8`, package BUILD-ID `b01dd4316234-20261231135126`, portable ZIP SHA-256 `61d975ac13e8e7c637ce53f8103aa60889fc428daf2619236c1d70f724867875`. Runtime and launcher identities match; both ZIP CRCs and the outer digest independently verified.

The default-off [near-camera texture detail experiment](../research/near-textures-466/README.md) preserves one adaptive mip for two near detail bands only at low/moderate pressure, honoring manual detail and existing high/emergency policy. Exact regression coverage also verifies existing heap-trim and preload safeguards reviewed in the [upstream PR 1052/935 audit](../research/upstream-1052-935/README.md). The prior [same-budget Polaris arena trial](../research/polaris-67df-arena-374/README.md) remains default-off, two 128 MiB arenas instead of four 64 MiB under exact PCI, capacity, budget and headroom gates. Both trials require physical comparison; neither establishes visual recovery or improved FPS. The #374 occasional device reset remains unresolved.

The verified 33rd leaf adds [consistent XeSS presentation observations](../research/xefg-consistent-present-373/README.md): the shared latest multiplier now uses the same validated receipt as the rate counter, including failed queries, failed generation or plain presents. This is a concrete stale-state correction, not a proven stutter or FPS fix. The #373 GTX 1080 Ti follow-up log actually exercises a mixed external proxy/Streamline route, not the native XeSS or bundled FSR FG path.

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

[Historical 33-leaf physical qualification plan](maintenance-physical-qualification.md) defines the matched build identities, smoke/route/visual checks, optional single-variable tests and report criteria. It is not a dispatched task or a shared trial package. Its identities are not the conservative qualification build above; use the exact conservative 0.10.2 package for its own separate acceptance.

1. **Visuals:** the known bed brightness and local reflection/flicker defects need matched screenshots with the current normal non-RT path at the same scene/camera/settings. No generic lighting fix is claimed. For selfie reports [#346](https://github.com/cgz12345/vodka-legacy/issues/346), [#18](https://github.com/cgz12345/vodka-legacy/issues/18), compare the actual default and working filters, preview freshness and saved gallery images in one matched session. Separate whole-PC freeze reports require existing fault evidence, not deliberate crash repetition.
2. **Adapter stability:** review actual native AMD 731f/7340/66a1/6fdf/67df (8 GiB class) and Pascal/Volta reports separately. Specific grouped-preparation-off evidence supports the scoped workaround, not every older card. MI50 heads remain unresolved; the two known water shader refusals do not prove a head failure. Radeon VII 66af Wine/RADV ring remains a bounded opt-in candidate, not a verified speedup.
3. **Memory and frame time:** distinguish system commit headroom, physical RAM, dedicated/shared GPU budget and native vs generated frames. The GTX 1070 Ti [reported session](https://github.com/cgz12345/vodka-legacy/issues/346#issuecomment-8249277039) has low system commit headroom and an abrupt end, not a recorded GPU-device-removal root cause. Record comparable route/scale/cache/camera and actual frame intervals; do not use unlike sessions as proof of improvement.
4. **Safe ordinary install:** matching executable/shader/cache identities, full source/ZIP checks, normal launch and exit, preserved saves. Avoid driver/DLL changes or broad flags solely for diagnosis. The publicly available rollback packages remain separate.

Development workflow: [guide](DEVELOPING_CONTINUED_LEGACY.md) and [exact patch ledger](../.github/workflows/post-0101-maintenance.yml). Physical test results should name the exact release/candidate, build ID, adapter and settings, and must distinguish untested from failed. No public release beyond 0.10.2 is implied by this document.
