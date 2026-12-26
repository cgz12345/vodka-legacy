# LMB Legacy development progress

## 2026-12-24 — original upstream baseline and first build repair

The original unmodified LMB v0.8.1 tree (82a3657af3d76bd4daaa305663344a59ff32d8b5) was reconstructed exactly in [Windows CI 51642648341](https://github.com/cgz12345/vodka-legacy/actions/runs/51642648341). Results:

- Shader CPU fixtures: 778 passed, 9 ignored, 0 failed.
- Native Rust launcher typecheck: passed.
- Launcher settings and policy fixtures: 57 + 11 passed.
- Full runtime typecheck: failed in the upstream native Opus build. clang-cl failed to resolve the quoted `x86/x86cpu.h` include; the logged paths use the Windows verbatim `\\?\` prefix.

The header is present in the exact tagged LMB source tree and matches official [Xiph Opus v1.5.2](https://github.com/xiph/opus/tree/v1.5.2), object 1e5b6a4cb34611681ad0d47fe005538a744f6dc3 (SHA-256 82297f62289e349b30f6d0d01e07a3dce2b162d1b8c2754c5751bcc459134f52). This is not evidence of a missing vendor header. No vendored code, decoder ISA flags, or native support is removed or replaced.

The first candidate patch uses Cargo's absolute manifest-directory parents to construct the Opus path without adding a Windows verbatim prefix. This is a targeted hypothesis for the include failure, not a confirmed Windows fix until the next CI. Fresh local reconstruction passed at source tree f68404d3d70bfcc79e2747600d2c8fced01c817c (synthetic source 2378e1e5853cf1966bc8af8686f9a0823d712056). The CI now verifies the header digest independently, typechecks the reconstructed candidate, runs HLE/shader and launcher fixtures, and attempts optimized builds. No package or release is published.

Reconstruct with `python tools/prepare-lmb081.py --lmb /path/to/pinned-checkout --out /path/to/new-worktree --ledger lmb-ledger.json`. Each patch's SHA-256 and intermediate Git tree are verified. Next: establish green native baseline and port translation plus GPU mesh emulation with separate LMB cache identities.

## First NoMesh geometry ABI stage

The latest unchanged LMB plus Opus path repair has passed the complete Windows workspace typecheck in [CI 51647064467](https://github.com/cgz12345/vodka-legacy/actions/runs/51647064467); remaining tests and optimized build are still running at this checkpoint.

The first shader port introduces a checked geometry-record layout, conversion of real translation signature metadata to packed vertex/per-primitive records, and validation of the packed primitive-index optimization. Real mesh lowering and GPU submission still require integration; this stage does not claim NoMesh gameplay support.

**Important:** LMB already uses register space 3 for `FLAT_TABLE_SPACE` root CBVs. Vodka Legacy's old NoMesh space 3 would collide. The new LMB-specific scratch ABI reserves **space 52**, independent of LMB spaces 0–4, existing layer constants 50, native rect draw constants 51 and NVAPI space 99. Every future shader and runtime binding must use the same exported constant. Added unit tests check non-collision, record bounds/overflow, native signature conversion and packing. The fresh source replay passed, but the new Rust fixtures require native CI before claims. No change to actual native mesh routing or feature detection.

## 2026-12-24 — verified baseline and private shader-binding stage

[CI 51647064467](https://github.com/cgz12345/vodka-legacy/actions/runs/51647064467) is wholly successful: shader tests 778 passed/9 ignored; HLE tests 863 passed/7 ignored; native launcher policy 57+11 passed. Full runtime typecheck and optimized engine and native launcher build both succeeded. This confirms the Opus path fix without changing its decoder sources or optimization flags.

The geometry ABI follow-up [CI 51648079267](https://github.com/cgz12345/vodka-legacy/actions/runs/51648079267) has passed its full runtime typecheck and CPU shader suite; remaining baseline checks were still running at this checkpoint.

The next source patch implements private raw scratch t0/t1, u0/u1, and b0 root constants, all in space 52, and emits matching DXIL resource metadata and PSV binding records. It includes scratch views in finalized shader raw-buffer and UAV-count flags. A dedicated synthetic compute shader uses both LMB's unchanged flat table b0 space3 and NoMesh scratch b0 space52 simultaneously, consumes both SRVs and writes both UAVs; tests require the six exact PSV bindings and real native DXIL validation in Windows CI. Native mesh/fallback selection is not switched on yet.

## Direct compute-to-raster unpack VS

The next patch produces a real non-indexed triangle vertex shader reading the shared raw scratch ABI. It checks signed byte addressing and complete triangle counts, rejects out-of-bounds indices and invalid linkage, checks all three vertices for non-finite positions before rasterization, writes finite off-screen degenerate positions for culled triangles, and preserves mapped vertex/primitive attributes and pixel signature rows. The current route deliberately rejects missing/ambiguous semantics, mixed-interpolation rows, and primitive-ID/barycentric inputs pending their later compatibility paths. The runtime does not select this route yet.

Local Rust 1.98.1 focused tests passed (three unpack tests and one scratch binding test). Microsoft DXC 1.10.2611.19 dxv validated three actual generated DXIL files: a compute shader exercising both space3 and space52, a depth-only unpack VS, and a linked varying/primitive unpack VS. The independent validator found two fixture issues before these results: write masks require unused raw-store components to be undef, and flat and interpolated elements may not share a signature row. The fixtures now obey both rules, and the linker explicitly rejects mixed-interpolation rows. These are shader-emission results, not actual game or GPU execution. The new candidate supersedes the pending scratch-only fixture run, which would otherwise fail its native validator.

Additional full Linux shader regression: 762 passed, 9 existing ignored, 0 failed (Windows-only fixtures are not included).

## Direct compute scratch writer

The next stage emits the real direct compute scratch writer, rather than only declaring bindings. It uses local GroupID for scratch byte addresses, b0 root constants for the original title group ID, and lane-bounded guarded stores. Every primitive starts culled, and vertex/primitive records are cleared so reused scratch cannot give stale attributes. Unwritten positions use raw-memory NaN sentinels; the separate unpack VS checks all corners and emits finite degenerate culls before rasterization. Primitive indices preserve LMB's existing selectable 9-bit edge-flag or 10-bit compatibility policy and reject unwritten vertices. Record bounds and the maximum mesh-output size are checked before emitting code.

The actual generated compute fixture passes DXIL validation with Microsoft DXV. A Windows-target cross-typecheck of the full shader test crate also passes (pure BLAKE3 implementation in cross-check only; this does not replace native Windows compilation). The new native WARP fixture validates and signs the compute shader, creates a real root signature and compute pipeline with space52, dispatches one group, reads back the exact intermediate indices, three vertex records and primitive title group ID (42), and compares every dword. Execution of that native fixture is pending CI. No actual title mesh lowering or GPU recorder has been enabled yet.

Full Linux shader regression on this source: 764 passed, 9 existing ignored, 0 failed; all four generated fixture DXIL validated independently.

## Real title mesh lowering to direct compute

The explicit, uncached `translate_mesh_emulated` / `emit_mesh_emulated` entry points now connect LMB's actual title mesh IR to the space52 scratch writer. They return the compute DXIL and its checked layout together, retaining title mesh root/static binding semantics. The normal native shader cache and native entry points remain unchanged. The direct route preserves lane-index and mesh export semantics, clamps both output maxima to the original thread count, and refuses unsupported topology/signatures or any invocation that would add executable lanes. Mesh counts and native export operations never enter the new compute shader; position arithmetic remains strict. Private scratch UAV writes do not advertise a write into title memory. The paired unpack shader remains independently validated.

A new synthetic console-instruction fixture exercises the actual opcode decoder, IR, resource tracking, per-primitive and vertex export lowering, original group-ID stride/rebase and native MS translation before and after the NoMesh request. Both actual emitted DXIL containers pass Microsoft DXV. Native Windows CI must run the signed compute shader on WARP and compare all 14 scratch dwords; the group offset is multiplied by the original title stride (42 × 32), not the scratch slot number. No GPU pipeline selection or game runtime activation has been added yet. Next: separate root/PSO construction, bounded chunk dispatch, scratch ownership/barriers, raster submission and indirect commands.

The direct chunk planner now splits a title mesh draw without truncating geometry: each chunk has a rebased title group, scratch byte count and exact triangle-list draw vertex count. It checks the D3D12 65,535 dispatch-group limit, signed scratch byte addresses, draw count overflow, explicit available slice capacity and reserved indirect group sentinel; zero work produces no dispatch. Full Linux shader regression for the combined source: 766 passed, 9 existing ignored, no failures. The actual runtime still needs resource lifetime, barriers and separate PSO/root binding integration; no playable build is claimed.

## Explicit direct runtime experiment and paired raster validation

[CI 51654906946](https://github.com/cgz12345/vodka-legacy/actions/runs/51654906946) completed successfully: the actual direct scratch compute shader executed on native Windows WARP, its 14 dwords read back exactly, and 789 shader tests passed (9 existing ignored), full HLE/settings regression and optimized engine/launcher builds succeeded. The separate title-lowering/chunk candidate is running its native checks.

This stage adds actual private paired compute and graphics PSOs: explicit uncached title mesh translation, pure translated pixel signature and linked unpack vertex shader, separate space52 UAV/constants and VS-only SRV root bindings, exact 64-DWORD root budget, and an explicit lean fallback instead of translating the wrong target. Native/canonical cache identities are unchanged. A new synthetic no-assets end-to-end test generates and validates real compute/vertex/pixel DXIL, executes two WARP chunks using one scratch buffer with explicit transitions and rebased title groups, and asserts integer render target pixels for groups 42 and 43. All three new generated DXIL pass Microsoft DXV on Linux; native raster execution is pending.

The opt-in internal developer flag `LMB_NOMESH_DIRECT_EXPERIMENT=1` connects only direct mesh draws to the paired PSOs, preserves title graphics binding bank on compute host, tracks private list-held scratch reuse and transitions, and refuses unsupported indirect or quad-mask cases rather than issuing a native mesh command with a non-mesh PSO. The direct experiment rejects title mesh writes/unsupported static-view ABI; it is not a playable feature, and is OFF by default. No device capability checks have been bypassed. Next: exact indirect DispatchMesh argument/count preparation, full feature compatibility (ray/barycentric and shader linkage), native WARP integration and hardware-specific tests.

## Single-record indirect mesh command

The actual title lowering/chunk planner completed its native [CI 51658482221](https://github.com/cgz12345/vodka-legacy/actions/runs/51658482221), including the full runtime typecheck, shader/HLE/launcher fixtures and optimized engine/launcher build. The direct paired PSO and raster fixture candidate [CI 51661568717](https://github.com/cgz12345/vodka-legacy/actions/runs/51661568717) is running.

The next opt-in runtime stage now accepts one title D3D12 DispatchMesh indirect record, with or without an independent GPU count buffer. A GPU prep shader reads the actual 12-byte argument record, bounds the X/Y/Z using LMB's native policy, preserves its existing per-list work budget, and writes one 32-byte paired dispatch/draw/count packet per worst-case chunk, without modifying title memory or reading back CPU values. Its last packet carries only the remaining groups; all inactive packets have zero command count, including when the title count is zero. The recorder keeps original per-chunk group numbering, reuses the private geometry scratch with explicit transitions, binds compute versus raster roots independently, and uses real ExecuteIndirect dispatch and draw signatures. Multi-record title commands and the distinct console DispatchMeshX indirect-pointer ABI remain explicitly unsupported, not silently clamped to one record. Native mesh and the default-off flag remain unchanged.

A mandatory native WARP test creates GPU-local argument/count copies, runs the real prep shader, executes actual indirect compute commands using the generated packets and counts, and verifies every packet word and total executed group count, including zero count, invalid/unfilled arguments, partial final chunk, and exhausted budget. This test, native PSO creation and full Windows build are pending. No actual game compatibility or performance result is claimed. Next: multi-record arguments (preserve independent per-record group IDs) and remaining shader/device compatibility paths.

## Native GPU test loader correction

The previous direct candidate's [native Windows CI 51661568717](https://github.com/cgz12345/vodka-legacy/actions/runs/51661568717) passed the actual shader validation and two-chunk WARP raster test, the HLE/launcher fixtures, and workspace typechecking. The separate larp-gpu root fixture, however, failed before root serialization with HRESULT 0x887E0003 (D3D12 SDK version configuration invalid); two other root/bank tests passed. The library's test executable exports Agility SDK version 620 and expects a side-by-side D3D12Core.dll that the hosted runner does not contain. The shader crate's successful WARP tests use the system runtime.

For the specific NoMesh native GPU fixture step, use the OS D3D12 runtime instead (build-only LMB_TEST_SYSTEM_D3D12=1). This conditionally removes the test linker exports; the real application still exports its Agility version/path and selects its runtime. Tests verify both PE exports are absent in their running process, then actually serialize roots and create/execute WARP PSOs. A real cross-linked PE probe confirmed default exported symbols versus no exports in system mode. No native GPU tests are skipped, no production device capability changes. Native Windows validation remains pending.

## Mapped title GroupID for packed indirect records

Real mapped compute translation is now separate from the direct title shader. The original title GroupID reads an explicit raw SRV t0 space52 when requested and used by the title; the scratch address continues using the local dispatched group ID. Independent records can therefore restart their original group numbering even while their scratch records occupy consecutive slots. Native MS and direct CS translation remain unchanged and private, and a mapped shader with no GroupID input does not add the map binding. The actual title opcode fixture now emits native MS, direct CS and mapped CS for the same original program, checks exact mapped PSV bindings (raw t0 and raw u0, no b0), and requires WARP readback of three mapped groups [42, 0, 7] times the console group stride into distinct scratch records. The unpack raster ABI is identical.

A separate host pair builder selects the mapped translation and adds only the required map SRV plus scratch UAV (four DWORDs instead of six for direct base constants plus UAV). Root budget/visibility tests cover boundary and over-budget cases, and serialize the mapped root next to LMB's flat CBV. The original direct and single-record recorders explicitly reject mapped root metadata. The mapped target is not selected until the GPU multi-record prep and recorder are implemented; no multi-record gameplay claim.

Full Linux shader suite 767 passed, 9 existing ignored, 0 failures; all ten generated fixture DXIL validated with Microsoft DXV, including the actual mapped title program. Full Windows-target Rust GPU/shader library and test typecheck passed, with native C/SEH compilation omitted only in the local cross-check copy. Native Windows tests and runtime compatibility remain pending.

## 2026-12-24 — native mapped shader verification and packed-indirect recorder

[CI 51669680800](https://github.com/cgz12345/vodka-legacy/actions/runs/51669680800) completed successfully. The 792 shader tests (9 existing ignored) include the native title mesh to direct/mapped compute translation, native WARP mapped GroupID readback and two-chunk raster fixture. The five actual native root/bank/single-indirect tests passed with zero ignored; the HLE, launcher, and both optimized builds also passed. No playable artifact or release was made.

The next [multi-window prep CI](https://github.com/cgz12345/vodka-legacy/actions/runs/51673851904) validates the three private GPU programs: prefix ends per original record (bounded native whole-record budget), parallel compute/raster packets with zero inactive counts, and an actual GPU-generated indirect dispatch that writes a per-chunk GroupID map. The two buffers have independent UAV/read states. The actual map is padded to a 16-byte stride boundary for every raw root SRV, even with odd chunk capacity. Original source/count ranges are checked; inactive titles' records are not read by the GPU. This CI was still in progress when the packed recorder was developed.

The packed recorder connects the separate mapped PSO to these windows, preserving the title graphics binding bank while using the host compute binding point on the same direct queue. Geometry scratch is ordered between compute and raster packets; the private arguments and map are reused only after their previous reads. The direct and single-record routes remain independent. The actual native fixture additionally reads each chunk's mapped GroupID through the per-packet root SRV and compares both executed group count and GroupID sum.

**Developer experiment only:** `LMB_NOMESH_DIRECT_EXPERIMENT=1` and `LMB_NOMESH_MULTI_EXPERIMENT=1` must both be set to select packed multi-record mesh execution. Both default off. Unsupported title mesh/pixel stores, incompatible static views, quad masks, nonstandard indirect signatures, or commands requiring more than 16,384 worst-case recorded packet pairs are explicitly refused, not silently truncated. This provisional CPU-recording bound is not a performance solution; optimize and test real dense scenes before any default enablement. The separate console DispatchMeshX pointer ABI remains unsupported. LMB still requires genuine enhanced barriers; legacy barrier integration, no-DXR clean miss handling, barycentrics and real old-GPU gameplay are outstanding. No release or V100-ready claim.


## No-DXR traversal fallback and replacement contract

Ported the clean-miss concept from Vodka Legacy and the GPL-compatible community work of cicicitroen/pascal-gtx10, adapting it to the newer LMB site planner and SSA effects. Real selected adapters below DXR tier 1.1 use deterministic misses for **verified registered traversal sites** by default; the offline translator remains native. `LARP_RT_MISS=1` explicitly selects the miss path, `=0` retains the old behavior, and `LARP_SOFTWARE_RT=1` takes precedence. No hardware capability is spoofed. Unknown/failed site plans still retain the existing diagnostic and translation fallback.

The shader lowering defines every register required by the current SSA contract (including the Trace/Proceed counter, guards, extended committed fields and candidate scalar registers) without declaring DXR handles or emitting RayQuery operations or counters. Native, original walks and clean misses have distinct cache identities. A shader replacement is selected using its real heap/driver/SM variant; on no-DXR or explicit clean-miss profiles, a variant requiring RT via its SFI0 flag, acceleration-structure bindings, or structure-view metadata is refused. An absent/malformed SFI0 flag is not considered proof of compatibility.

Tests cover the mode policy, every registered site's applicable SSA writes, isolated synthetic production lowering of the Query and body paths for wave32/wave64, and selection of actual replacement metadata. No game assets or binaries are included. The current port does not reconstruct the lighting effects of ray tracing; native DXR is unchanged when available and selected. Enhanced barrier/legacy resource support, barycentrics and real old-GPU game validation remain open.


## Legacy D3D12 resource and transition adapter foundation

This stage adds ordinary `ID3D12Device::CreateCommittedResource`, `CreatePlacedResource`, and `CreateReservedResource` adapters plus an explicit per-subresource history. A texture is created in a real initial legacy state; UNDEFINED becomes COMMON **only at creation**, not when planning a later transition. Known before-layouts must agree with actual state history, partial subresource ranges are checked, and mixed histories cannot be compressed into a whole-resource barrier. Access-only KEEP/UNDEFINED pairs retain the known state; UAV ordering uses a resource-specific UAV barrier, and same-state non-UAV writes use an explicit COMMON round-trip when representable. Unsupported access/queue combinations are rejected rather than faked. Aliasing activation requires actual placement evidence; activation of RT/DS requires explicit later initialization. Legacy private buffer tracking also enforces immutable upload/readback states and valid direct/compute/copy queue ownership.

The first standalone native WARP fixture uses only the original D3D12 APIs: real upload/default/readback buffers and a committed/placed texture, actual alias activation, explicit state transitions, GPU copy and exact readback of the expected rows. CI requires all five Legacy adapter tests, including that native fixture. Same-family cast lists are represented by a real legacy typeless format; the native fixture creates both typed UNORM/sRGB SRVs. Cross-family casts, incompatible clear formats and sampler-feedback DESC1 fields are conservatively refused; the reserved texture tile mapping path is still a separate task.

**Not yet enabled for title rendering.** The host's enhanced-barrier capability gate is deliberately unchanged. Integration still requires actual title texture allocation and layout history across submissions, buffer ownership, all recording/transfer paths, queue fallback and barycentrics. These helpers are not a claim of old hardware gameplay support.

## Production allocation and command-list API routing

The actual title texture creation function now routes committed, alias-pool placed, and reserved texture allocations through one explicitly selected device backend. Enhanced allocations preserve the original Device10 calls, cast list, initial layout, clear value, pool accounting and retry behavior; ordinary allocations use the initial D3D12 state and checked descriptor conversion. The placed-RT optimization stays enhanced-only. Title cross-family casts continue to use the existing alias/copy fallback on Legacy pending a complete typed/default-view audit. The streaming allocator's enhanced COMMON sentinel is converted to an ordinary COMMON state only when the selected backend is Legacy, including relocation. GPU-owned title buffers now use this same selected backend too: UNDEFINED on enhanced creation and real COMMON for ordinary creation, without changing committed memory/residency accounting. The native fixture transfers known bytes through both committed and placed title buffers.

A single immutable host barrier mode also controls which interface is held on each host command list. Non-barrier operations (mesh dispatch, depth bounds, resolve region and immediate buffer writes) use their real List6/1/2 interfaces independently; on Enhanced they borrow the already-held interface, without per-call QueryInterface. An unported enhanced barrier on a Legacy list fails explicitly, not silently. The native allocation fixture now exercises the same shared allocator used by the runtime, with real ordinary and enhanced allocations where the corresponding hardware/OS capability is present, and verifies actual List1/2/6 queries without storing List7 in Legacy mode.

**Enhanced hardware remains mandatory for the full title path.** The device gate is unchanged, and Legacy mode is not selectable for gameplay. Remaining work includes submission-ordered actual legacy states for title textures (not the last layout recorded on another open list), real global/buffer/texture barrier dispatch, queue ownership and all private enhanced transfer paths, barycentrics and hardware gameplay. This change is production plumbing, not a playable old-GPU package.

## Legacy title buffer transfers and dedicated readback

The real title buffer-to-buffer copy, buffer footprint source, texture readback into owned memory and dedicated buffer copyback now have an explicit ordinary D3D12 route. A per-native-list tracker inside the fused recorder accepts only positively tagged committed title buffers, real immutable upload/readback heaps, or a freshly allocated private scratch. It records whole-buffer transitions, validates resource-relative bounds and both legs before issuing a same-resource memmove, and restores default buffers to COMMON at native close. The resource references remain live until reset and are released outside the fused lock. Duplicate Shadows of one underlying resource use scratch rather than overlapping direct copy on either backend. The enhanced copy's title buffer stays in the enhanced barrier model; only its ordinary private scratch transitions and CopyBetween orders source/destination accesses.

Private slab/suballocation reuse is disabled in the provisional Legacy path until its reuse/alias initialization and queue ownership are migrated; actual title alias placements remain distinct and their unproven ordinary state is refused. Unsupported default buffers, alias placements, non-direct queue ownership and unported title texture copyback fail explicitly, rather than making up state or using a global UAV barrier in place of a transition. The dedicated buffer copyback selects the actual barrier mode, not whether the command-list COM object happens to implement List7.

The native fixture exercises the same production transfer tracker on actual tagged buffers: known bytes, repeated writes, same-buffer overlapping copy through scratch, both directions of a texture footprint, immutable readback and a second standalone tail list after COMMON restoration. Unknown/default/placed resources and invalid ranges are rejected before recording. These are real D3D12 paths, but full title shader binding state aggregation, texture layout/alias history, split/queue synchronization and additional private paths remain unported. **The enhanced hardware gate stays unchanged; no old-GPU playable package yet.**


## Submission-ordered ordinary texture journal

Actual eligible Legacy committed allocations now carry one-time creation-state evidence from the D3D12 call itself, rather than from an enhanced layout observed after recording. The title HostTexture consumes that evidence before publication for non-alias, non-filled textures without a depth twin. Simultaneous-access, placed, reserved, row-major, aliased and independently filled textures are not accepted into this state owner. Enhanced creation and the host's capability gate remain unchanged.

The new journal separates first required state and last recorded state by subresource for each independently recorded list. A known first-before state must match the actual previously submitted state. An undefined first-before with no access is permitted only with a real submission prologue that reconciles the previous actual state to the list's first state; it never treats UNKNOWN as COMMON without an explicit transition. Mixed subresources remain distinct, and only a uniform whole-resource transition is compressed. Invalid ranges, alias/discard initialization, unknown access-only first use, incompatible prior states and stale/cross-resource submission plans are rejected. Planning has no effect on submitted state; the submission owner validates the journal, records the prologue and commits only after ordered execution. A resource's owner also rejects a different direct queue until explicit handoff is implemented.

The existing native WARP fixture now records two real graphics lists in reverse order, writes known texture bytes with the earlier-submitted list, explicitly reconciles its COPY_SOURCE result to COMMON in a separate prologue, reads back through the later-recorded list, and checks bytes and D3D12 errors. It checks one-time creation evidence, no placed-resource evidence, stale ticket refusal and queue ownership. Two new CPU fixtures cover ordered state, independent mip histories, no partial journal mutation on failure, and whole-range compression. CI requires seven Legacy adapter tests.

**Not yet the title submission path.** The state owner and actual creation handoff exist, but the multi-resource title barrier recorder, ordered host submission prologue batches and retirement lifetime, direct queue routing, alias/clear initialization and private texture accesses still require integration. No gameplay gate is loosened or portable release produced.


## Preliminary one-DIRECT-queue backend policy

The selected barrier mode is now published once immediately after the verified device selection, before queue creation or GPU work. Ordinary mode will force all title queue kinds onto the existing graphics DIRECT queue regardless of the optional LARP_ONE_QUEUE environment setting, preserving the same physical producer for title signals, waits and submissions. Enhanced retains its existing queue selection. A non-owner physical queue at the actual ordinary submit boundary fails explicitly instead of being silently remapped after fence planning.

The separate T4 P78 and asynchronous BLAS environment switches, asynchronous prelude split, deep enhanced barrier refinement, store provenance elision, collapsed copy barriers, parallel RT barrier batching, in-place prelude coalescing and submission splitting are refused on ordinary mode even if an environment switch enables them. This avoids carrying enhanced ordering assumptions into the new journal. Cached environment choices are never used to override the backend mode. A native Windows unit-test job explicitly checks all title queue kinds under both modes and both one-queue settings.

The actual strict enhanced capability gate remains unchanged. This only establishes the title queue selection and disables unsafe enhanced optimizations for the provisional backend; the private true COPY queue, its upload/readback state ownership, alias/clear and texture submission paths, private FG/pacer and RT work still need auditing and adaptation before enabling Legacy.


## Strict ordinary multi-texture barrier recording

The actual title Barrier entry point now has a separate ordinary-device parser for texture-only groups. It first checks all raw groups, record counts, flags, split scopes, sync/access pairs and unsupported displayed/undefined transitions, then resolves only positively owned non-aliased textures without depth twins or layer-owned state. It does not invoke enhanced refinement, zero/copy injection, alias/discard or a generic FULL fallback. Buffer/global groups and unported cases fail explicitly. The ordinary journal batch builds all per-texture plans on copies of the previous history, validates each range and owner, then emits native transitions in supplied order only after every request succeeds. Invalid requests cannot partially record commands or mutate the previous per-list state. Identity is the actual COM allocation with one retained HostTexture state owner. List reset drops journal resources outside the fused gate.

The native WARP fixture now creates two actual textures, attempts a group with a bad second subresource (the group must leave the journal and native list untouched), then uses the same batch recorder to write and transition both, validates both submitted-state plans, reads known bytes from both and checks the ordinary debug layer. A new CPU parser test rejects unsupported raw flags/split/display-like and invalid handle cases. CI requires eight Legacy adapter tests.

**Still deliberately not runnable for gameplay.** The real host submission boundary refuses any ordinary list holding a texture journal until its multi-resource ordered prologue, allocator retirement/fence lifetime and state publication are fully integrated. The driver feature gate remains unchanged. The next work is batch submission across actual list boundaries and other title/global/buffer/copy/alias accesses, not relaxing this refusal.

## Provisional state chain across ordered command lists

A single texture owner can now preflight a whole ordered sequence of independently recorded title lists without mutating the submitted state or cloning the live owner. Each list uses the previous list's virtual final subresource states. An invalid append leaves the chain unchanged; a stale, foreign, empty or overflowed chain cannot publish any state. Each list's prologue is materialized from its verified virtual history before queue execution. The native adapter retains the direct queue and the actual title lists, refuses conflicting physical resources or queue changes, and will not record a prologue onto any title list in the chain.

The native WARP fixture preflights both actual texture owners, rejects the wrong owner and invalid prologue index, records the second-list prologue while the live state is still COMMON, and sends the earlier title list, prologue and later title list together in their actual execution order. Only after enqueue are the two final owner states published; real readback and debug-layer validation remain. The added CPU fixture checks failed append rollback, unrelated owner, stale chain, untouched mip, mixed states and sequence overflow. CI requires nine Legacy adapter tests.

The real host untouched-list predicate now also preserves ordinary texture and buffer journals. A barrier-only/transfer-only list must not be discarded merely because it did not add enhanced named-texture state or deferred work. Enhanced-mode elision is unchanged.

This is the submission planning primitive, not yet the game-host integration. The existing host submission refusal and enhanced feature gate are unchanged; the host must still assemble prologue batches, retain actual owners and allocator leases through retirement, and guard unported private accesses.

## Multi-owner actual title submission batch

The actual HostTexture journal can now be snapshotted per native title list, and a preflight batch groups by real physical COM identity in deterministic owner-lock order. It rejects conflicting owners and invalid/stale tickets. Sparse original title-list positions map to each owner's dense state chain; a fence/empty/unrelated list cannot accidentally shift the later texture prologue. Every owner ticket and command-list identity is checked before any prologue commands are recorded. After actual enqueue and signal, all owner locks are held and every ticket is checked before publishing any final state; the committed batch returns its retained HostTexture owners so the host can keep resources until retirement.

The native WARP fixture extends its indexed-chain test to real HostTexture creation evidence and the production TitleTextures/TitleTextureSubmission batch. It preflights two physical owners across a sparse list sequence, rejects a title list as its own prologue and out-of-range positions, executes the actual lists and prologue, reads both known textures back, rejects a different queue and checks the D3D12 debug layer. The same nine-test CI gate covers this enlarged fixture.

The host still refuses ordinary title texture submissions until it actually brackets the native lists, attaches the small-list allocator and owner lifetimes to submission retirement, and routes all remaining private texture uses. The enhanced hardware gate remains intact.

## Actual host submission of ordinary texture journals

The host's ordinary DIRECT submission boundary now consumes the real per-list journals under its existing submission lock. It snapshots eligible lists and preflights every resource before recording any native work for that submission. Every needed small DIRECT prologue is allocated, recorded and closed before the actual submission begins. When its submission number is allocated, the existing small-list retirement mechanism owns each allocator lease through completion. The prologue attaches immediately before its corresponding native title list, after any ordinary buffer prelude. Sparse list positions and fence groups stay intact; even a journal with an empty prologue cannot be silently elided or released after preflight.

The ordinary path does not advance enhanced layout entries. It explicitly refuses repeated-list enhanced synchronization and unsupported enhanced metadata. Late submissions commit their batched actual resource states only after successful queue signal and a device acceptance query, and retain their HostTexture owners in both Sent-to-Flight paths until the real fence lands. Synchronous submissions publish after waiting and before title-visible completion callbacks. No state is committed on a failed submit. Enhanced submissions do not build ordinary snapshots or prologues.

The native WARP multi-owner batch uses the same actual host sparse-position helper to assemble its lists/prologue; a new pure fixture rejects omitted journalled lists, unrelated prologues and missing positions. CI requires ten Legacy adapter tests. Ordinary object texture uploads and texture copybacks are still explicitly refused before enhanced layout bracket calculation; their copy-destination/source brackets, private draw/clear/present paths, global/buffer barriers, alias initialization and broader descriptor/shader support remain development work. The **enhanced hardware capability gate remains unchanged**. This is actual submission plumbing, not a playable package.

## Ordinary private title texture uploads and copyback brackets

The host's object uploads now use explicitly tracked per-subresource ordinary COPY_DEST transitions on positively journaled textures, in actual event order, restoring the real live submitted state after each copy. A same-state COPY_DEST write receives an explicit COMMON round-trip on both sides; no implicit promotion/decay or cross-queue assumption. The source buffer must be an actual immutable UPLOAD heap. The original enhanced batching stays unchanged.

Ordinary texture readback tails use the exact virtual final state of an included title journal (or the live submitted state of an unrelated positively owned texture). They explicitly bracket flattened subresource 0 for COPY_SOURCE, retaining compatible existing read states, and restore it after copying into a verified READBACK buffer. Preparation validates every range, owner/physical identity and queue before recording commands. Private brackets do not advance the owner journal. The actual host retains copyback owners through the submission's retirement, including owners absent from the current title batch. Unsupported alias, unknown/untracked objects, custom buffer heaps or queue mismatches fail explicitly; the enhanced metadata path is never used for ordinary copies.

The existing real native WARP HostTexture batch now writes one texture only through an ahead-of-title private upload (restoring COMMON), then reads it from its actual title list. A second texture is copied behind the title lists using their virtual final state, restoring COMMON. Both exact readbacks, mixed live/virtual state and invalid range/queue/heap cases are verified, alongside the submission preflight and debug-layer checks. One added pure fixture checks per-mip source/destination preservation and same-state write ordering; CI now requires eleven Legacy adapter tests.

This extends actual submission transfers but does not enable ordinary gameplay: global/buffer barrier and shader-use state aggregation, private clear/resolve/present/RT and alias/initialization paths, broader descriptor support, barycentric emulation and hardware validation remain. The enhanced hardware capability gate is unchanged.

## Strict mixed ordinary title barriers and UAV access ordering

The raw title barrier ABI now recognizes explicit texture barriers interleaved with a narrowly representable UAV-only global or whole-buffer dependency. Both access sides must be exactly UAV and both synchronization scopes valid for UAV work; split, copy, indirect, mixed SRV, COMMON, unknown bits and non-whole guest buffer ranges remain refused. A guest buffer reference may have multiple physical backing allocations, so it is not dereferenced as a native host resource or assigned a fabricated state. The actual native action is a resource-less D3D12 UAV barrier, conservatively ordering all UAV accesses as specified by [Microsoft](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/ns-d3d12-d3d12_resource_uav_barrier). It cannot substitute for other access pairs or state transitions.

All raw groups and records are checked before resolving textures. The per-list texture planner clones affected journals and builds the complete ordered sequence of native texture transitions and global UAV actions before emitting any command. A bad later texture, including a bad range after a valid UAV entry, neither records the earlier commands nor advances any texture journal. A global-only list remains nonempty for submission/elision; it requires no texture prologue or fictitious texture owner. The standard enhanced route is unchanged.

The raw-policy regression verifies mixed group order and rejects unsupported accesses, scopes and buffer ranges. The production native WARP fixture validates the planned texture → global UAV → texture sequence, rejects a bad later texture transaction, and records actual ordinary UAV ordering between two clears of a real UAV buffer with an exact readback of the last clear. Debug-layer errors remain failures. CI requires twelve Legacy adapter tests; these native checks must actually complete before this stage advances. Actual non-UAV global/buffer access, private draw/clear/present, shader view ranges and the broader enhanced capability gate remain unported. This is not a playable build.

## Explicit NoMesh synthetic barycentric producer (not enabled)

The actual LMB direct non-indexed scratch-to-raster producer has a separate opt-in linked-shader entry for a future paired translated pixel shader. It emits an interpolated three-component LARPBARY value: the actual corner of each non-indexed triangle emits a different one-hot basis, rather than a constant one-third guess. LARPV1/LARPV2 are flat values loaded from the true indexed vertex records (or the same primitive record for primitive attributes), using the validated packed triangle indices and the existing all-three-position guard.

The producer requires an exact allocated synthetic input row, valid weight mode and dimensions, full-width compatible components and one unambiguous original pixel input/mesh output. It refuses malformed names, missing/ambiguous original inputs, unsupported interpolation/component types, native SV_Barycentrics, and overlapping signature rows rather than fabricating attributes. The existing default linked entry cannot opt in. This stage does NOT select a host mode, translate real title pixel programs, adapt the ordinary VS/GS producer, or relax the hardware gate. The runtime cannot yet use this standalone producer to claim legacy barycentric support.

Five actual mesh unpack shader tests passed on Linux; the new fixture creates a real pixel container with the synthetic input ABI, exercises the public explicit producer, checks output signature linkage and refuses malformed cases. Official DXV successfully validated the emitted synthetic producer and the existing depth-only/regular fixtures. The disassembly shows distinct true-corner scratch loads, flat corner semantics and three one-hot comparisons/selects. Windows native validator and the real GPU/raster interpolation fixture remain required. Next: adapt the actual LMB lowerer for explicit emulated signatures (including packed half inputs), segregate the LMB shader-cache profile, then use this producer only with a proved matching pixel consumer, plus an independent ordinary raster VS/GS path.

## Scoped paired barycentric pixel consumer (development experiment)

The actual LMB pixel lowerer now supports an explicit, thread-local private mesh-pixel mode, restored on scope exit. It removes native barycentric inputs only if they are a tail of the source signature, preserving all earlier input IDs; non-tail entries and reserved-semantic collisions fail explicitly. Native barycentric VGPR reads become the interpolated LARPBARY signature with the original interpolation mode. Per-vertex attribute loads use the real flat LARPV1/LARPV2 corner records, not constant weights or attributeAtVertex. The original provoking-vertex record supplies corner 0. New private rows cannot masquerade as original title inputs, and row exhaustion/unsupported full-width components are refused.

The real packed-half lowering selects each synthetic corner with the same packed-word load and half conversion; it marks the new corner IDs for exactly the same final uint32 signature conversion as the original packed pair. Tests cover native and synthetic full-width and packed consumers linked to compatible synthetic mesh scratch layouts, plus an actual decoded console VGPR-to-export program lowered through the normal IR pipeline. The real scratch producer still refuses a title's incompatible packed/native-half mesh output; the synthetic packed fixture is not evidence of universal title mesh packing support.

The actual private NoMesh raster pair enables this scoped consumer and explicit linked producer only with both `LMB_NOMESH_DIRECT_EXPERIMENT=1` and `LMB_NOMESH_BARY_EXPERIMENT=1` and a real pixel stage. It translates that private pixel container directly (not through the native persistent translation cache); the actual PSO blob identity includes the root signature and shader bytecode. Existing default/native translation, graphics pipelines and hardware gates are unchanged. Unsupported signatures or failed pairing are rejected, not replaced by fake render data.

The new native WARP raster regression uses two actual compute-to-raster chunks with distinct material IDs and reads back true triangle interpolation weights at fixed interior pixels, distinguishing a real one-hot producer from constant one-third weights. It uses actual generated DXIL, real scratch, DIRECT queue and existing fence/readback fixture. The original raster regression remains. CI now requires nine NoMesh root/bank/indirect/window/policy checks, full shader-library tests and native validator/WARP success. The separate ordinary vertex/geometry-shader compatibility path, automatic hardware selection and physical GPU compatibility are not enabled by this stage.

Local exact-source Linux regressions: three consumer/scope/actual-VGPR tests and two direct raster-generation tests passed. Official DXV validated all fifteen emitted native, emulated, packed, actual-console-VGPR, normal raster and barycentric raster CS/VS/PS containers. This verifies the DXIL and static linkage, not the Windows WARP pixel values, which remain gated by CI.

## Actual packed title mesh exports in private scratch

The LMB native translator's existing standalone FP16-pair selection is now also used by the private NoMesh mesh producer. The scratch layout is projected from the original title OSG1 before allocation; only selected vertex rows reduce their logical component count to packed uint32 words. The original signature and element IDs remain available to the actual console export decoder. The private compute stores the identical packed half words via the existing bitwise packing logic instead of round-tripping through widened floats. Ordinary widened half rows, primitive records, native mesh translation and the explicit opt-in barycentric consumer remain unchanged. A partial write that starts with only a high half or omits a required partner is rejected rather than overwriting an earlier partner half.

A new real native-program fixture decodes sixteen title attributes exceeding the existing 60 scalar limit, including a four-component FP16 export (two packed words). It verifies the actual packed scratch size and neighboring row offset, links the emitted compute layout to the paired packed barycentric pixel and generated vertex shaders, and separately decodes an incomplete packed export which must fail with the specific missing-partner error. The native Windows fixture additionally validates the three shader containers and reads back the exact two raw words and all adjacent full-width rows for three vertices through the existing DIRECT WARP scratch test. No gameplay or ordinary VS/GS path is enabled. Matching consumer and producer types are still required; mismatches fail closed.

Local full Linux shader suite: 777 passed, 9 ignored, zero failures. Targeted checks: all 16 mesh shader fixtures and three paired barycentric consumer fixtures passed (including the actual packed export and incomplete-export regression). Official DXV validated all 25 generated containers. The clean deterministic source replay matched all four changed Rust files. Windows shader/test-target cross-typecheck with the pure BLAKE3 dependency passed; native Windows full-workspace and WARP checks are still required.

## Explicit ordinary triangle geometry adapter for paired barycentrics

The ordinary triangle path now has its own geometry builder, based on the GPL-licensed Vodka Legacy geometry approach, adapted to the LMB signature and PSV parser. It accepts actual translated host vertex and paired private pixel containers with verified stage kinds. It emits exactly the three original ordered triangle corners; each produces one-hot LARPBARY weights, while synthetic flat LARPV1/LARPV2 inputs read the corresponding actual vertex attributes. The original provoking-vertex attribute is preserved, including an exact full-width packed uint word. Position and clip/cull outputs not consumed by PS still reach the rasterizer. Front-face/sample-index inputs remain rasterizer-generated, with allocated rows reserved when adding uncovered system outputs.

The builder refuses native barycentric PS flags, missing weight ABI, malformed or reserved semantic collisions, ambiguous/missing producer values, incompatible types/widths/interpolation, overlapping or exhausted rows, unsupported system inputs (including primitive ID), incomplete position and excess geometry scalar count. It never fabricates zero attributes, guesses from semantic names, expands rectangles or changes primitive order. The generated stage is included in the translator source identity. The existing native rectangle GS and NoMesh mesh unpack paths are unchanged.

The new native WARP fixture uses an actual generated ordinary vertex shader and paired synthetic pixel shader with three distinct packed vertex words, two title group bases, and the new GS. It verifies actual provoking and two flat corner inputs by a pixel-side check, then reads the correct material and analytical barycentric weights from both tiles while retaining existing coverage and fence/readback checks. Negative source-plan tests reject wrong stage, type, width, row, mode, absent/malformed corner, native system input, half precision, duplicate and reserved semantics. Local exact-source full Linux shader tests: 779 passed, 9 ignored, 0 failures; official DXV validated 34 emitted containers, including the CS, VS, GS and PS of the new fixture. Windows actual shader and test target typechecks passed normal and diagnostics, using pure BLAKE3 dependency. Native WARP execution is still pending.

This is a verified shader-stage candidate, not yet a selectable game pipeline. The production ordinary triangle PSO still needs the scoped private PS translation, exact matching GS/PS pair, state/topology guard and cache-key isolation; do not remove its ordinary feature gate, use it for strips/rectangles, or silently fall back to an unmatched consumer. No gameplay package or hardware performance claim.


## Private ordinary triangle VS/GS/PS pipeline pairing

The ordinary-triangle adapter now has a private host PSO builder, not yet called by the title selector. It translates the original two exact title programs independently from the shared shader registry. VS keeps its ordinary input ABI; only PS applies the scoped barycentric consumer ABI. Resident leases preserve the exact translated bytes and the linked GS is verified once before PSO work and again from the final bytecode leases just before creating the graphics PSO. The cache identity includes the actual root, VS, PS and GS with a distinct ordinary-barycentric domain. The existing rectangle fallback cannot discard the required GS. Private root-budget retries regenerate both stages explicitly in lean mode instead of re-entering native translation; dual/uber substitution is disabled on this path.

The pair rejects incomplete pipeline streams, stream-output subobjects, non-triangle graphics states, strip-cut enabled states, non-exact stage pairs and incompatible signatures. The draw guard requires an explicitly set triangle-list topology and an unmodified quad sample mask; indirect execution is refused. Existing native, rectangle and mesh pipeline selection remains unchanged. Two Windows fixture tests enforce graphics-state eligibility and the required-GS refusal policy; the previous native WARP shader-pair readback remains in the suite.

This is source and host pipeline plumbing, not a game-capable ordinary path. Actual original title draw coverage, unsupported-state accounting, and capability selection still require proof before enabling any new path. The enhanced-barrier and shader capability gates remain unchanged.


## Positive ordinary title texture use requirements

A title draw or transfer can use an existing native resource state without changing it. The journal now represents those reads separately from explicit barriers: first ordinary read requirements aggregate only compatible read bits. At submit they must be contained in the real earlier live/virtual state; the existing state and all of its additional bits are preserved, and no prologue is emitted. A later explicit barrier can establish the earlier exact before state only if it satisfies every preceding read requirement. Unknown/KEEP before after a use, conflicting read/write states, COMMON as a use, unsupported mixed state combinations and wrong resource flags refuse. First writes and special states are exact, with no promotion. Per-subresource groups are validated atomically before publishing any journal.

The private TitleTextures::require_group entrypoint accepts only positively resolved exclusive journal owners, exact native list/shape identity and validated ranges; it emits no native transitions, retains the owners, and reuses actual ordered submission planning. A WARP fixture now records a use-only readback list before the list establishing the original state, refuses live COMMON, then executes after the earlier title transition with no prologue and validates all bytes. A pure state test covers read aggregation, strict before, mip isolation, rollback, first exact write and no state replacement.

This is a private preflight API, not yet called by title descriptor binding/draw/copy selectors. The next step is range-aware conversion of actual resolved SRV/UAV/RTV/DSV/copy views and an explicit failure path at command preflight. Do not mistake HostList::uses's existing changed-class Boolean for a success result or enable legacy title hardware before these coverage and ownership contracts are complete.


## Explicit ordinary 2D native descriptor ranges

The state preflight now has a private converter for actual explicit native Texture2D and Texture2DArray SRV/UAV descriptors. It uses the selected typed union members, checks immutable native dimensions/mips/array/plane and flags against the actual HostTexture shape, and produces an exact journal range. SRV all-remaining-mips is expanded explicitly; null/default, zero, invalid or overflowing counts, array sentinel, wrong planes/shapes, depth/twin/alias/placement, simultaneous/MSAA and unsupported dimensions are refused. UAVs require one mip and actual UAV permission. The private TextureSide bridge checks current physical owner identity before the real host descriptor's existing format/bounds validation. HostList gets an explicit Result-based atomic use-group entrypoint, leaving the existing changed-class use Boolean intact.

The native WARP fixture now creates real 3-mip/3-slice ordinary texture descriptors, writes only array slice1 mip0 using a native UAV clear after exact range state validation, refuses a conflicting three-mip SRV requirement, and verifies the exact subresource's readback and unchanged neighboring mip state. Two new independent range/native-union policy tests, plus existing state/queue/descriptor tests, guard the strict interpretation. This is not yet a title draw/descriptor-bind selector and will not enable a hardware capability gate.


## Actual ordinary title texture copy preflight

The title's actual CopyResource, CopyTextureRegion (both texture and footprint variants), and explicit texture-to-buffer read_back recording paths now use the ordinary state journal when the real native list is ordinary. The copy request checks exact resolved native COM identity against the retained HostTexture owner, bounds the flattened subresource or whole range, and requires the appropriate COPY_SOURCE subset / exact COPY_DEST state. CopyResource additionally verifies actual shape, samples and compatible format family. Multiple texture sides are checked atomically before the native copy; layer-owned resting-state textures retain their original own_use/own_back handling. Unsupported title resources or states refuse explicitly rather than silently dropping the copy or recording against guessed COMMON state. Existing enhanced copy path and diagnostics use semantics are unchanged.

The previous WARP subresource-copy fixture now uses the same actual copy owner/range helper, rejecting a neighboring out-of-range subresource and a different native COM allocation. Added exact flattened-range CPU fixture. The separate private copy_into_block path can occur without a title COPY_SOURCE transition; until the record-local private bracket is wired, its ordinary title texture route explicitly refuses before recording enhanced barriers. No hardware gate is removed.


## Record-local ordinary private texture readback

The title's actual copy_into_block private readback can occur between title barriers. Instead of consulting enhanced layout metadata, it now uses a native round trip derived from an exact locally established ordinary journal state. The helper verifies the retained physical owner, exact native list identity, shape and flags. A source already in a proven COPY_SOURCE state (or an existing compatible read-subset requirement) needs no transition; another known state transitions to COPY_SOURCE and restores the original state after the copy. Unknown local first-state history, wrong resource/list or unsupported range refuses explicitly. No submitted-state lock is acquired during recording, and the temporary bracket does not alter the title state history. The destination is the layer's actual immutable native READBACK heap. The enhanced path and layer-owned rest behavior remain unchanged.

The native array UAV fixture now reads the exact mip/slice into a separate real readback buffer through a record-local private UAV→COPY_SOURCE→UAV round trip, then independently changes title state and reads it again. Both byte readbacks must match; neighboring subresource and original local UAV state remain verified. A CPU test covers exact local state, same-state destination ordering, unknown history, mip isolation, read-subset proof and history preservation. This continues real ordinary copy integration without enabling the hardware/game capability gate.

### Stage 15: recover the exact source pin after upstream metadata rewrite (2026-12-25 UTC)

The GTAHub official and GitHub mirror HEAD and peeled v0.8.1 tag changed from `82a3657af3d76bd4daaa305663344a59ff32d8b5` to `eb5ba05611369b495a6cdffde0dd7fe9fd794485`. Both commits were fetched and have exactly the same tree `52cc80ae81eef6891def36861bb824ea835d0864`; git diff is empty. Commit metadata changes parent and timezone only, with the same release text and Unix timestamp. [Stage 14 CI](https://github.com/cgz12345/vodka-legacy/actions/runs/51734341954) failed before compilation because the old tag-based shallow fetch no longer contained the prior commit, and independent commands then failed solely because the reconstructed directory did not exist.

Pin the current verified commit in the manifest, reconstruction and audit; preserve all 14 exact overlay patches, intermediate source trees and final source tree. Fetch the pinned SHA directly, with the official mirror fallback, rather than assuming a mutable tag provides the commit. Keep strict commit/tree validation; only run independent tests after source reconstruction succeeds. No source-code change, no gate bypass, and no claim of playable NoMesh.

### Stage 16: actual ordinary full colour MSAA resolve preflight

The title's actual resolve command now independently supports the ordinary route only for two distinct exclusive title textures, validated native 2D shapes, single planes, single-sample destination and full multisample source, exact selected extents, and a compatible typed colour format supported by the host. It preflights exact flattened RESOLVE_DEST/RESOLVE_SOURCE requirements as one transactional group before native recording. Unknown/aliased/layer-owned/stand-in resources, partial or incompatible resolves, incompatible formats and missing owners fail explicitly; no reliance on `HostList::uses` as a success flag. The enhanced route and its optional strict/compatibility setting are unchanged.

The actual native WARP adapter fixture is extended to a 4x multisampled array, clear slice 1 green, full ordinary resolve into single-sample array slice 1, copy to readback, exact RGBA pixel checks and untouched neighboring slice. It refuses wrong index, resource alias, incompatible format and premature resolve from RENDER_TARGET. No game or capability gate enabled; Windows native WARP remains to be run by CI.

### Stage 17: explicit ordinary RTV clear ranges

The title's ordinary ClearRenderTargetView path now acquires the exact current retained title texture, validates the actual explicit native RTV description with the host validator, maps its typed 2D/2DArray or MSAA 2DMS/2DMSArray union to a finite mip/slice range, and preflights RENDER_TARGET state. Actual native descriptor creation uses the validated explicit view; it cannot fall back to a null RTV. Missing descriptors/colour/rectangles, alias/layer/stand-in resources, unsupported ranges or format casts fail explicitly. Enhanced typed-null fallback and ordinary gate are unchanged.

Extended existing union range fixtures for ordinary and MSAA RTV and the actual WARP 4x resolve test to use the same positive RTV checker and range requirement for the green clear. Wrong native owner, implicit default and excessive array range are refused before clear. DSV and bind selector coverage remain pending; no playable package.

### Stage 18: ordinary depth-only clear on exact native DSV range

The ordinary actual ClearDepthStencilView path accepts only an explicit writable single-plane D32_FLOAT or D16_UNORM DSV, depth-only flags, finite depth in [0,1], and valid rect pointer. Native format, exact actual owner and typed 2D/array (including MSAA) mip/slice validation precede a transactional DEPTH_WRITE requirement and native clear. Read-only depth, stencil/multi-plane, twins, alias/placed/stand-in or missing owners, default views and unsupported ranges fail explicitly. Enhanced path unchanged.

The existing typed range fixture tests a depth array, read-only, stencil and multi-plane refusal. The actual WARP adapter fixture additionally creates a D32_FLOAT depth array, clears slice 1 to 0.5, uses the native device's copy footprint for readback and asserts every float and untouched neighboring slice. It rejects default, read-only and mismatched owners before recording. Actual WARP execution pending; no game selector or release enabled.

### Stage 19: actual ordinary output-merger target proofs

The ordinary target-binding route now creates real native RTVs at their actual scratch slots with the same exact range/owner validator as ordinary clears. Positively typed null RTV slots remain in place with no texture requirement; missing live views, unknown handles, invalid implicit views and stand-ins fail explicitly. Single-plane writable and read-only native DSVs use exact DEPTH_WRITE or DEPTH_READ requirements respectively; read-only clear remains refused. State retains the actual bound owners/ranges, refreshes them when OM views are recreated, and drops them on reset. Every actual ordinary target use (regular and NoMesh raster routes) checks the current owner and preflights all simultaneous target requirements as one transaction before drawing, without guessing from the old use-cache key or silently allowing an invalid target. Existing native descriptor binding and target accounting are preserved on the enhanced route.

The existing WARP depth fixture extends actual DSV creation to a read-only target; it proves that the writable state is rejected, transitions to DEPTH_READ and binds the actual readonly view before the verified depth readback. Native test execution is still pending. SRV/UAV draw/dispatch binding, arbitrary dynamic views and other unported resources remain separate gates. No game selector or release enabled.

### Stage 20: explicit ordinary texture binding proof scope

The ordinary draw/dispatch binding route collects explicit native SRV/UAV title texture requests in a per-thread scope tied to the actual command list. Only a successful bind may finish the scope, validate the exact retained native owners and transactionally apply requirements before native use. An abandoned or unwinding bind discards the pending proofs; an unresolved placed texture is refused. Ordinary explicit texture reads do not claim the old Steady cache result, and ordinary fast-bind is disabled. Enhanced binding is unchanged.

An owner/discard fixture checks scope lifetime and identity. This is not complete proof coverage of dynamically indexed, static-view and reused descriptor-table paths; those remain to be audited. The ordinary game/compatibility selector remains closed and this is not a playable package.

### Stage 21: keep ordinary texture proofs fresh across binding caches

Ordinary texture slots cannot report an old Seen ready result. Disable stage-elision, transient table memo and fast carry across fills, own derived-table caching and byte-view cached reuse for ordinary binding only. Standing tables retain their existing owed-entry machinery so explicit texture reads remain owed per use. Static-view alias bindings, heap structures and directly indexed ResourceHeap user-data paths are conservatively refused until the actual descriptors and state requirements are accounted for. Enhanced mode retains its existing cache behavior.

This is a conservative coverage guard, not a performance optimization or an assertion that all descriptor access is proved. Further work must cover static/dynamic views, actual null/unsupported descriptor handling, non-table shader access and native integration. The ordinary runtime selector remains closed.

### Stage 22: validate the actual retained ordinary texture descriptor owner

The staged descriptor exposes the native resource actually retained by its slot; ordinary explicit texture use verifies this resource against the current title texture owner's native identity rather than trusting the TextureSide metadata alone. Fresh own-list and byte-view allocations likewise validate the actual native resource returned by the descriptor maker, and refuse native-null fallback for real textures. Unknown placed texture descriptors, incompatible binding kind, refused texture staging or texture half-twin access fail explicitly. Genuine typed null descriptors remain distinct. Enhanced mode is unchanged.

Further integration still needs proof coverage of standing scratch slot identities, failed or gone records, native mirror paths and the previously refused dynamic/static resource paths. This is not a full proof of shader binding correctness and does not open the runtime selector.

### Stage 23: exact ordinary scratch descriptor receipts

Own-list ordinary texture descriptor allocations retain an exact view description and held native resource index against the title heap, native paging identity and slot. Standing list reads must recover that exact receipt (or the actual matching staged descriptor); a changed view, disappeared staging record, stale slot or missing actual texture owner is refused. Receipts are cleared with the corresponding dynamic slots and pruned across heap generation changes. Ordinary Seen readiness is disabled since the quick texture flag does not classify every UAV. The receipt map is boxed and allocated on the ordinary route only; enhanced binding is unchanged.

The new fixture compares exact view words and owner identity rather than accepting the same resource alone. The ordinary selector stays closed: native mirror, static-view, dynamic heap and other unsupported access paths still need coverage.

### Stage 24: ordinary-compatible list shader profile

The immutable selected host binding backend now informs shader translation. Ordinary binding uses the existing normal table-list lowering instead of the as-yet unproved static-view promotion (including PS space4), even if an option requests promotion. The explicit ordinary profile salt separates shader cache and certificate identities; enhanced mode preserves upstream promotion policy. This is a translation-level fallback, not merely dropping promoted draws or changing reported GPU capability.

A real CPU lowering fixture forces promotion on for a heavy SRV/UAV shader and checks that ordinary mode emits list-based heap handles while enhanced mode still promotes all 12 views. The new fixture passed on the local native CPU; the complete shader library suite also passed 780 tests with 9 ignored (Linux CPU run, not native Windows DXIL/GPU validation). Independently supplied replacement shaders with unproved static views remain refused by the runtime guard. The ordinary device/game selector remains closed.

### Stage 25: explicitly guard unproved mirror and direct heap routes

Ordinary table mirrors are restricted to the actual sampler heap, a sampler declaration and in-range host slot; the ordinary resource table must use the verified list route. Missing root tables and incompatible mirror records fail the bind instead of accidentally reading a different native texture descriptor. Direct resource-heap usage declared in native shader metadata is also explicitly refused at the ordinary bind.

The shader lowering of actual scalar and per-lane direct non-sampler resource heap loads now refuses this unproved ordinary access even when native reflection/user-data metadata is incomplete. A real CPU lowering fixture mutates a heavy shader to directly index the resource heap and verifies ordinary refusal and enhanced success. The actual local CPU fixture passed; the full shader library suite passed 781 tests with 9 ignored. Native Windows runtime checks are separate. This is a deliberate temporary unsupported-path guard: bindless direct descriptor ownership and state tracking remain to be implemented before the ordinary device/game selector opens.


### Stage 26: ordinary native presentation

Add an actual ordinary direct-queue presentation route, using the original LMB native copy and plane-composition shaders rather than enhanced texture barriers. The native swapchain uses the GRAPHICS queue only, without a frame-generation proxy or separate present queue. Source planes must have an actual journaled single-sample 2D owner. The title's COMMON display handoff is verified against real submitted state; enter/leave barriers transition only the required reads and restore COMMON. Repeated physical planes are merged, allowing a copy and shader read of the same source without contradictory transitions. The sampled native format is checked independently of CopyResource format-family compatibility. Submissions complete synchronously to retain plane descriptors and sources before reuse.

The existing native WARP fixture records the production plane bracket and reads back exact bytes, checks combined copy/shader requests, restores the title owner, and refuses a non-COMMON owner at submission. A separate native-target fixture checks typed versus typeless sampling compatibility. This is a correctness baseline; the entire display path on a real swapchain has not yet been tested and is not advertised as playable. Ordinary FG, capture, diagnostic/ingame overlay and other private presentation passes remain to be adapted; enhanced presentation remains the upstream route. Direct non-sampler heap shader access still needs actual binding proof. The runtime selector remains closed.


### Stage 27: first finite ordinary directly indexed resource heap path

Support actual scalar fixed, aligned Texture2D<float4> SRV loads from the title resource heap. The translator supplies the known title index through a dedicated host user-data word, and the host snapshots that exact live explicit view in a *fresh list-owned native slot*. The actual retained resource, single-array 2D view range and a narrow set of four-channel floating/normalized view formats are checked, and the usual ordinary bind journal validates state and owner before the draw. A direct mirrored title descriptor is not used by this ordinary shader; out-of-range, null, unsupported, replacement, per-lane, dynamic and other direct descriptor shapes still refuse. The cache profile is distinct. Enhanced lowering retains direct heap slots and the upstream profile.

The actual CPU fixture verifies eleven fixed direct SRVs use the dedicated ABI at their exact title indices 1–11, the enhanced route remains native, and unsupported direct UAV loads still fail. The existing WARP fixture adds explicit native float4 SRV format/shape acceptance and wrong/implicit view refusal. This is the first bounded direct heap implementation, not general bindless support or real-device performance evidence; native execution and full game coverage remain pending. The ordinary game selector is still closed.


### Stage 28: finite direct ordinary float4 UAV binding

Extend the verified fixed direct heap path from SRVs to scalar aligned RWTexture2D<float4> UAV reads and writes. The separate shader ABI selects a fresh private native UAV slot with exact resource owner and ordinary UAV-state journal proof. Explicit counter-free 2D UAV range and its four-channel floating/normalized format must match the actual native resource. Device-reported typed UAV load AND store support is checked and cached before creating the view; unsupported, integer, sRGB, ROV, unrelated, dynamic, or per-lane cases remain refused. The ordinary profile cache identity changes; enhanced behavior is unchanged.

Actual shader fixture exercises native image load/store of the fixed direct UAV, exact private index, f32 operations, distinct enhanced behavior, and integer refusal. Full local CPU shader suite: 782 passed, 9 ignored; fresh Windows normal scoped typecheck passed (2m55s), and diagnostics passed (1m31s). The native WARP fixture additionally checks an actual UAV-capable resource and refuses a resource without UAV flags, a counter, and sRGB. Native WARP execution, actual game and performance remain pending; ordinary runtime selector stays closed.


### Stage 29: finite direct ordinary float4 2D array SRV and UAV

Add the actual DXIL Texture2DArray/RWTexture2DArray kind 7 to bounded aligned scalar direct resource heap lowering. The array SRV and UAV have distinct private descriptor user-data tags, never interchangeable with the single 2D shape. The host validates the explicit native array view, exact mip/slice/plane range, format, actual retained resource and ordinary state journal; typed UAV read/write support checks remain. Cube/3D/integer, dynamic and per-lane direct accesses remain unsupported. Enhanced translation and its profile are not changed.

The actual CPU fixture lowers native 2D array image load and store, checks distinct array private bindings and f32 instructions; full CPU suite 783 passed, 9 ignored. Scoped Windows runtime/HLE/shader tests typechecked normal 40.52s and diagnostics 32.09s. Native WARP fixture validates the actual array view against the matching native array, rejects a non-array declaration, and keeps prior exact range tests. The entire ordinary game selector remains closed: native CI and hardware playback are still required.

### Stage 30: exact unsigned typed direct 2D and array bindings

Add distinct fixed direct unsigned SRV and UAV private-slot ABIs (2D and 2D array). Only explicit unsigned DXGI formats matching the native retained texture and proven mip/slice/plane range qualify; signed/float/normalized substitution is refused. Native typed UAV load and store capability remains mandatory. Enhanced shader lowering is untouched.

The new real shader fixture exposed a previously hidden bug: a direct heap image read and write at the same proved fixed index generated both SRV and UAV handle classes, which cannot both describe the actual title slot. Ordinary fixed-index image reads now reuse the UAV class when that same image is written by the shader; the existing float and new unsigned fixtures assert no conflicting SRV class. Full local CPU shader suite 784 passed, 9 ignored; scoped Windows normal 36.36s and diagnostics 23.10s passed. Native WARP tests cover actual R32_UINT and reject wrong owner/format classes. This is not proof of real-game coverage. The ordinary runtime selector remains closed.

### Stage 31: user-root-constant indexed ordinary texture reads

Support a bounded scalar direct 2D/array float or unsigned SRV whose actual scalar load address is the resource-heap root plus a single root constant shifted by 5, plus a nonnegative aligned immediate displacement. The proof traces the actual SMEM operands, requires a zero upper base and exact root-constant origin, and does not flatten first-lane or arbitrary GPU sums into a guessed index. Dedicated private handle ABI packs only the proved expression. At bind, resolve the correct title graphics/compute bank, require the specific root word actually written (not a zero-filled gap), reject wrapping arithmetic/out-of-range heap indices, and use the already verified fresh native descriptor and resource-state journal.

The real CPU shader fixtures verify lowering of float and unsigned root-indexed SRVs, reject wrong shift/alignment/nonconstant root, and retain enhanced behavior. The pure actual root-word validity fixture passed 1/1; full CPU shader suite 786 passed, 9 ignored. Scoped Windows normal 47.04s and diagnostic 38.01s checks passed; native Windows CI will execute the new root-bank and missing/explicit-zero/spill fixture. Arbitrary GPU/lane-dependent direct indices, root-indexed UAVs and raw buffer/CBV paths still need distinct proofs. Ordinary game selector remains closed.

### Stage 32: exact root-indexed ordinary texture UAV read/write

Extend the proved scalar root-constant-plus-displacement expression to ordinary float and unsigned 2D/array UAVs. Read and write typing now keys on the same fixed index or the same exact root-constant expression (including root slot, constant dword and displacement), independently of descriptor-load instruction identity. A read of the same proved image written by the shader uses its UAV declaration; integer load/store inference uses that same key. Distinct GPU-dependent expressions are not conflated. The host continues to use fresh actual typed native descriptors with the prior UAV load/store capability check and resource-state proof; no ROV or arbitrary GPU indexing.

The real CPU fixture exercises float/unsigned 2D/array read and write, one exact root expression/ABI and rejection of a wrong shift. Full shader CPU suite 787 passed, 9 ignored; scoped Windows normal 1m45s and diagnostics 1m16s passed. Native WARP and real GPU execution remain separate. Raw buffer/CBV direct indexing and other game coverage remain open; ordinary game selector remains closed.

### Stage 33: coherent ordinary finite direct scalar buffer reads

Scalar Direct ResourceHeap loads (the upstream meshlet-culling path) may now use fixed indices or the already proved root-constant-times-32 expression. Their private descriptor slot, raw/CBV class and raw byte shift come from one actual title descriptor and the same retained native buffer copy; the two shader branches create handles only for the actual class, not a mutable title heap or independently sampled stride table. The raw window checks explicit raw or structured SRV dimensions, full title extent, physical allocation/slice boundaries, 4-byte alignment and 16-byte native view alignment. Native CBVs are initially restricted to complete 256-byte-aligned, 256-byte-sized multiples up to 64 KiB. Reads refresh/hold the very same native copy rather than resolving a second owner. Typed SRVs, UAVs, arbitrary GPU indices, short/unaligned CBVs and general vector direct accesses remain unsupported by this new scalar route.

Actual CPU shader fixture proves both raw and CBV branch lowering, coherent three-word ABI for fixed and root-derived scalar addressing, rejected wrong shift/alignment and unchanged enhanced path. Complete shader suite 788 passed, 9 ignored; scoped Windows normal 1m41s and diagnostics 1m15s passed. Exact range/window class tests typechecked; native execution, broad ordinary shader state coverage and game playback remain pending. Ordinary runtime selector stays closed.

### Stage 34: padded ordinary scalar CBVs from actual immutable UPLOAD

Support short or unaligned scalar CBVs when their retained native source is positively proven to be an immutable UPLOAD buffer. Use a fresh private default allocation, plan source and zero-buffer copies plus final native CBV transition together through the ordinary list's tracked buffer owner, zero-pad to the exact rounded 256-byte range, and restore COMMON on close. No enhanced buffer barrier, no guessed default/GPU-written source state, and no uninitialized padded tail. Aligned direct CBVs keep the prior path; unproved default or custom-heap short/unaligned sources remain refused.

Local pure production buffer-state planner and explicit sequence passed 10/10; scoped Windows normal 31.87s and diagnostics 36.19s passed. A native WARP fixture validates exact 17 bytes plus 239 zeros, actual CBV-to-copy transition, and rejection of unknown default source/reused scratch. Native tests have not been executed locally. Shader code is unchanged from Stage 33 (788 passed / 9 ignored). Game selector remains closed; general buffer state ownership remains under development.

### Native stage 32 CI gate correction before stages 33–34

Stage 30–32 run 51757683259 executed all 21 actual Legacy adapter tests successfully (including the native WARP readback); the job failed only because its PowerShell wrapper demanded exactly 20, with an outdated nineteen-test message. The other native NoMesh, NoDXR, direct queue, HLE and launcher test steps also succeeded. Update the wrapper to require at least 23 successful non-ignored tests for stages 33–34 (all 23 names present), zero failures, and explicit successful root-index, scalar native-buffer and padded UPLOAD CBV fixtures as well as the previous WARP and submission-order gates. No runtime test is removed, no failure is suppressed, and the optimized build gate is unchanged. Native stage 33–34 still requires execution.

### Stage 35: finite ordinary direct vector raw/structured reads on UPLOAD

Lower read-only MUBUF dword vector accesses whose descriptor index is the proved fixed/root-constant expression. The actual retained native descriptor snapshot now carries raw byte stride 1 or the complete structured element stride instead of a boolean; scalar reads continue to branch on zero/nonzero. Separate vector ABI triples select actual private native slot, stride and shift with indexed versus fixed-byte-offset requirements. Indexed reads must have a nonzero DWORD-aligned structured stride, with nonwrapping bounded byte arithmetic; overflow selects a positively out-of-range raw access. The host initially accepts only finite actual UPLOAD buffers with immutable GENERIC_READ state and a descriptor bound no greater than the shader OOB sentinel. CBV, raw arbitrary indexed access, dynamic offen/soffset, typed conversion, UAV, narrow, writable and unproved GPU-dependent descriptor paths remain refused. The enhanced profile is unchanged; ordinary cache ABI v9.

Actual CPU shader fixture uses four live DWORDs for fixed and root-derived descriptor addresses, both offset and structured-index variants, proves private ABI without SLOT_STRIDES/SLOT_SHIFTS and rejects unsupported accesses. The first fixture exposed an incorrect floating compare predicate; corrected to unsigned integer and reran full CPU suite 789 passed / 9 ignored. Extracted actual native vector eligibility policy 1/1 passed; final scoped Windows normal 40.37s and diagnostics 33.11s typechecks passed. Native execution and actual game behavior not yet verified; ordinary game selector stays closed.

Base c2faa3513f134388dcc9e2e5e6420f66eaa3b645, output a24bfea1b9e10a92ef5a36da9b988785f5c397db.

### Stage 36: native ordinary vector buffer fixture

Extend only the Windows shader test harness: the actual translated direct ResourceHeap MUBUF dwordx2 shader consumes the host-provided private descriptor, shift and stride with both loaded DWORDs contributing to the result. A real UPLOAD buffer has a sentinel prefix and two title words; its native RAW SRV spans exactly those three DWORDs. Poison the old mutable title stride metadata deliberately. The test runs byte-offset and actual structured stride-8 cases and requires the exact XOR of both words for the valid record, zero for out-of-range indices including an offset multiplication that would wrap without the new guard. No production behavior changed from Stage 35.

Local scoped Windows normal 29.07s and diagnostics 20.87s passed. Native GPU execution is pending GitHub CI; the previous CPU suite is unchanged (789 passed, 9 ignored). This is a test fixture, not evidence yet of actual WARP success or playable GPU support.

Base a24bfea1b9e10a92ef5a36da9b988785f5c397db, output 3d0d30f04ceb1c8856a7b5a3653275d41407962b.

### Stage 37: ordinary private constant staging and restaging

Route ordinary card_constants_at and stage_promoted_cbv away from enhanced copy barriers and the legacy global-UAV fallback. Stage in fresh private native DEFAULT scratch using positively identified native UPLOAD or a same-recording fully initialized private constant owner whose exact current read state was proved by the state tracker; never guess arbitrary title DEFAULT/GPU-written state. Preflight source/zero and destination ranges, copy legs and final states as one group. Copy or zero-pad to checked 256-byte extent; raw/constant combined reads get both CBV and pixel/nonpixel SRV states; repeated private-source staging restores its previous read state, and close restores COMMON. Zero-only staging supported. Refuse the CPU-fill fallback only for an actual GPU-only title region; existing system-backed deferred fills retain upstream landing order. Enhanced copy behavior unchanged apart from checked title end.

Actual local BufferState, shape and existing planner fixtures 10/10 passed, final scoped Windows normal 29.02s and diagnostics 26.69s passed. Extended the actual native padded CBV WARP fixture using native UPLOAD, combined read destination, same-list restaging, source restoration, zero-only copy, exact bytes and rejected unknown/reused/invalid resources. Native execution pending. No shader modification or playable gate change.

Base 3d0d30f04ceb1c8856a7b5a3653275d41407962b, output 9a8c0fe0e070e6af9af65945a621e28dd44cdda5.

### Stage 38: ordinary direct native buffer read proof

Preflight compatible CBV/SRV accesses together for the actual retained native buffer object, merging read masks by exact COM identity. Actual UPLOAD can enter the state owner as GENERIC_READ; DEFAULT must already have a proven native state in the same recording (e.g. a real title copy or private constant stage). Reject unknown default, non-buffer, UAV/write and invalid native flags. No native transition or new tracker is published until the whole group is validated and the binding is about to succeed; stale preflight is refused. Direct scalar/raw and vector snapshots, including privately padded CBVs, now record this exact read proof in the existing binding scope, before the draw/dispatch can run. An unproved default read refuses the bind rather than assuming COMMON. This does not yet prove every ordinary table, root, UAV or IA path; their implementation remains necessary before the game selector can open.

Actual pure state tests 10/10 incl merged incompatible/read access, combined state and restore; scoped Windows normal 31.89s and diagnostics 35.06s passed. Extended actual native WARP fixture for grouped CBV+SRV, UPLOAD read, unknown default/UAV refusal, stale preflight and combined native state before exact buffer readbacks. Native execution still pending.

Base 9a8c0fe0e070e6af9af65945a621e28dd44cdda5, output 60751e8205bb7c3233ed7c17657cef214f92d673.

### Stage 39: ordinary root CBV full native reach

A root CBV has no descriptor size field; bind a direct native address only when the full 64 KiB aligned reach is proven within the exact retained native owner. Short or unaligned windows use exact native private staging and zero padding, or actual UPLOAD for system-backed memory only. Explicit null views bind a real zero buffer; unbound or unproved ordinary CBVs refuse instead of keeping a stale root. Record the read proof and retain the native upload owner before publishing any deferred raw-pointer fill. No enhanced copy barriers or GPU-only CPU fallback on the ordinary route. Other root/table paths remain to be migrated; game selector is still closed.

Pure root reach matrix 1/1 passed; final scoped Windows normal 29.92s / diagnostics 29.40s checks passed; explicit fixture and minimum 24 required by native CI. Real title hardware not yet covered.

Base 60751e8205bb7c3233ed7c17657cef214f92d673, output eb570ae19c6344d3fb41a70ef18b9483e14c77e2.

### Stage 40: fix normalized quotient precision reported by local hardware

The local report 687e8632 logged 8-bit UNORM 3/255 returning 0x3c40c0c2 rather than exact 0x3c40c0c1. Reproduced these exact bit patterns on CPU: collapsing the two split reciprocal terms to one rounded reciprocal gives the reported wrong value; separately rounded products and addition give the expected result. The translator applies global fast flags and an explicit non-strict FMad pass. Mark the exact three operations in IR, exclude them from contraction and strip the internal flag from LLVM emission; retain fast math elsewhere. CPU test now exercises the actual reciprocal constants for every code of widths 1–16, not only the historical integer model. Added native full-fast GPU regression with unchanged expected bits.

Actual CPU targeted 2/2, full shader 791 passed / 9 ignored, scoped Windows normal 39.17s diagnostics 24.01s passed. Native hardware and WARP execution await CI/retest; no claim of physical fix yet. Source digest invalidates the affected shader cache. No release.

Base eb570ae19c6344d3fb41a70ef18b9483e14c77e2, output 6d1a4d9758598ab26f96dff53e7f1f5a3b8d1e37.

### Stage 41: real enhanced-device NoMesh selection and byte-reverse workaround

The local V100 runtime logs prove Enhanced Barriers were already available (copy enhanced batching enabled, native D3D12 host created); the missing native Mesh Shader gate, not the ordinary barrier migration, blocked title mesh. Select the implemented direct compute/raster route automatically when the actual enhanced device lacks native mesh; use its bounded packed sibling on the automatic compatibility route. Native mesh hosts retain their original default, explicit developer switches remain respected, and the unfinished ordinary backend remains closed. Query real D3D12_OPTIONS3 barycentric capability; only where necessary automatically use the existing emulated mesh pixel linkage, preserving a positive native capability. The actual hardware mesh feature bit is never falsified. Unsupported quad, title stores, resource bindings and native pipeline refusals still refuse rather than pretend to draw. These are development changes, not a claim the world renders on V100 yet. Existing native WARP direct/packed fixtures remain mandatory. Added a separate exact policy fixture and lowered queue contention by using per-commit CI concurrency (never cancel existing builds).

For hardware permutation failure on literal 0x04050607: reproduced actual emitted DXIL via the original fixture and disassembled it; the four shift/or operations were mathematically correct (including lshr by 24), while reported hardware returned low byte 0x04 instead of 0x81. Replace the exact two byte-reverse selector idioms with explicit DXIL Ubfe byte extracts, preserving all other selectors and unchanged bit-exact hardware tests. CPU actual shader lowering fixture passed; physical hardware driver behavior still unverified.

Local route policy pure 2/2, actual reverse literal shader fixture 1/1, scoped Windows normal 34.80s / diagnostics 28.88s passed. Native WARP and actual game validation pending. No release; retaining user's V100 reports.

Base 6d1a4d9758598ab26f96dff53e7f1f5a3b8d1e37, output 4b863d2063202f433da9562c2b8867e6fc76dc2d.

### Stage 42: deliver a standalone development test artifact

Stage 41 native critical shader, NoMesh WARP, NoDXR, Legacy state, HLE
and launcher fixtures passed in Windows CI 51770567604. CI now packages
the actual optimized engine and its native launcher into a separate fresh
ZIP, all generated default shader sidecars and required compiled heap
variants, shader tuning table, source ledger, license and attribution.
The packaged executable must report the exact reconstructed source SHA
via settings-schema, the extracted launcher must pass its no-spawn
self-test, and every extracted file must match its checksum. A second
ZIP supplies the exact GPL source. No title files, prior binaries, cache
or vendor DLLs are included; use native/TAAU, FG off for the initial
test on Windows with its existing D3D12 runtime. Optional vendor
features are not part of this minimal artifact. The real-world GPU
test remains outstanding; this is not a release. Local packaging
guard test passed, full Windows packaging/smoke awaits CI.

### Stage 42 packaging correction

Windows CI 51773072275 passed the entire native runtime, WARP, HLE,
launcher and optimized engine/launcher build; the package guard alone
failed because it incorrectly assumed that LMB ships HLSL overrides.
The pinned 0.8.1 source has only `shaders/replace/README.md`, explicitly
declaring zero shipped HLSL replacements and built-in shader translation.
The corrected packager verifies this declared empty set, refuses stale
foreign generated binaries and orphan sidecars, and records the actual
override count in BUILD.json. Both strict nonempty and declared-empty
fixtures passed locally, and the real reconstructed tree returns an empty
override set. No runtime changes or validation skip. The exact Stage 41
package retry is restricted to source tree
4b863d2063202f433da9562c2b8867e6fc76dc2d and synthetic commit
c019538480e906eef261c8962c27140c22bc9bef, both already passed full native
gates; the regular full validation also runs independently. No release.

### Stage 43: V100 world-entry report, exact half-I/O linkage mismatch

The actual V100 report d545b18 proves the Stage 41 automatic enhanced
NoMesh route enters the world, but only 0.1–0.2 FPS; 19,684 of 20,026
reported raster-link refusals are unsupported unpack component type.
The source-level incompatibility is reproducible: the emulated mesh
producer explicitly widens half inter-stage outputs to 32-bit scratch
(comp 4/5/9), whereas the private pixel translator still uses ordinary
native FP16 I/O (comp 2/3/8) when native16 is available, as on the V100.
The unpacker correctly refuses the inconsistent interface.

Add a private, scoped pixel translation policy that uses the exact
widened scratch ABI (including existing packed-pair logic) without
changing the native title signature path or disabling internal 16-bit
arithmetic. Do not bypass any interface compare. Synthetic barycentric
corners may copy a logically half but physically widened float only
under that scoped policy; when the highest register is occupied, use
an actually vacant row instead of incorrectly rejecting all holes.
True row exhaustion still refuses, and no unrelated native layout is
altered.

The real emitted native half-float, signed and unsigned half pixel
fixture reproduces the old unpack refusal; the paired widened fixture
now links to its exact scratch layout and restores native policy on
return. Tests for vacant row reuse and widened half corner scope also
pass. Full Linux shader tests: 794 passed / 9 ignored / 0 failed.
Windows validation and V100 retest outstanding. This fixes an observed
correctness blocker, not a measured speed improvement.

The raw log also shows roughly 900–950 missing-pipeline and 3,100–4,400
indirect drops per world frame with zero pipelines being made. The
current indirect recorder emits commands and scratch barriers for all
potential packets for 65,535 groups even when the actual indirect count
is zero; that is a concrete high-overhead source path requiring separate
work. Do not truncate actual groups or guess the current GPU count.

### Stage 44: share private title translations during cold compilation

The actual LMB cold start compiled around 60,632 PSOs and repeated many
mesh/pixel link refusals for the same title shader. Native shader
containers already share a full-content-hash registry, but the private
NoMesh compute and pixel translations bypassed that memoization and
were repeated for each graphics state. Add independent, lazy per-title
variant cells for compute (lean/mapped) and pixel (lean/barycentric).
Build each precise choice once, including deterministic translation
refusals; preserve ordinary/native shader caching and PSO state keys.
Private variants do not reference the owner Arc, and raster linkage uses
the exact resident DXIL lease after sealing.

The actual extracted concurrent cell test passed: eight threads
requesting all four variants performed exactly four initializations.
Disposable Linux cross-target Rust typechecks for Windows GPU tests
passed in normal and diagnostics configurations (4m24s/2m26s);
the unavailable Windows C++ SDK build step was omitted only in the
disposable copy. Native CI remains authoritative. Exact source replay
matched. This targets the long cold compile, not the 0.1 FPS world
frame-rate problem; that requires reducing recorded mesh packets.

### Stage 45: adaptive private indirect mesh scratch

The existing recorder prepares potential packets spanning the complete 65,535-group
envelope even when the real GPU count is small or zero. Preserve the envelope,
layout, group mapping and raster ordering; increase the private per-list scratch
slice only if both translated programs are proven read-only with no static view,
root UAV, replacement, or sibling. A dedicated 12+ GiB GPU with adequate
DXGI local headroom may select 64 MiB; 8 GiB selects 32 MiB and 6 GiB selects
16 MiB. Low/unknown budget, integrated devices and unproven programs retain
8 MiB; failed growth falls back before recording title commands. Direct draws
retain the earlier 8 MiB chunking even when an existing buffer is larger.

The extracted actual budget/planning unit fixture passed; the illustrative
32 KiB/group layout uses 256 versus 32 packets across the same 65,535 groups
on 8 versus 64 MiB. Windows-target Rust typechecks for normal and diagnostics
tests passed (disposable SDK-free copy, pure BLAKE3). This is a static
command-count reduction, not measured gameplay FPS. Full native validation
and real V100 retest remain required. Further work must eliminate inactive
packets rather than infer or truncate the GPU-generated group count.

### Stage 46: reuse proven group-independent packed pipeline

Cold compile previously constructed two private compute/raster pairs for each
title mesh graphics state when packed execution was enabled. If the exact direct
layout does not consume GroupID, neither compute nor raster scratch roots
contain group constants or a map, and both translated programs are read-only,
the packed recorder can use that same resident pair. Do not change the GPU
prefix count, group ordering, geometry or raster state. When any predicate is
unproven, retain the existing independently built mapped sibling or refusal.
The pure selector fixture exercises all five required conditions. This reduces
redundant translation/link/PSO work, not proven gameplay frame time.

Normal and diagnostics Windows-target Rust checks passed; exact source replay
matched. Native validation's old fixed eleven-test assertion would reject a
successful run merely for adding tests. Require at least fourteen passing,
zero failed/ignored, and explicitly name the three new Stage 44–46 fixtures
as well as retaining both mandatory exact WARP readback checks.

### Stage 47: exact ordinary triangle barycentric PSO recovery

Stage 41's V100 log has 1,258 E_INVALIDARG failures, all vertex/pixel pairs,
and explicitly reports native barycentrics=false. The exact ordinary
triangle GS producer existed but was not selected by normal graphics
pipeline creation. After the native PSO fails, try that adapter only on
an exact triangle graphics state with native barycentrics explicitly false,
two actual nonreplacement original stages, and a translated pixel
DXIL SFI0 0x20000 requirement. Keep the existing conservative triangle-list
and whole-quad direct checks, unsupported linkage rejection, and indirect
refusal; no blanket retry, capability spoof, or replacement bypass.

The parser fixture checks stage and exact feature word. A synthetic actual
VS/PS pair now emits the exact GS weight/position signature and performs
mandatory DXIL validation on Windows CI. Linux full shader library: 795
passed, 0 failed, 9 ignored; normal and diagnostic Windows-target Rust
typechecks passed (56.96s/37.84s, SDK-free disposable copy). No claim that
all 1,258 PSOs or real gameplay are fixed; actual native CI and hardware
retest still required.

### Stage 48: omit unused packed GroupID map work

A GroupID-independent packed program has no map SRV root but the old
recorder still allocated a per-window map, dispatched the per-group map
kernel and transitioned the unused allocation. Use the exact already-proven
layout.mapped_group_id and retain prefix, budget and packet generation.
Only mapped programs allocate/use a GroupID map; an existing map can remain
unused across unmapped windows without a state change. The original WARP
fixture now tests both modes, compares the same real prefix/packet counts
and dispatch group count, checks exact mapped GroupID sums, and verifies an
external sentinel map remains unchanged on the unmapped path. No extra
title metadata, no generation-count inference. Windows-target normal and
diagnostics Rust typechecks passed 30.49s/34.86s; native WARP and V100
gameplay remain pending.

### Stage 49: opt-in recorder and indirect-drop attribution

Set LMB_NOMESH_METRICS=1 for hardware profiling. The usual interval log now
also records NoMesh single/packed calls, refused calls, summed CPU recording
time, actual *recorded* compute and raster packet commands (including partial
recording), mapped/unmapped windows and maxima for scratch bytes, original
record count and packet count. Existing bounded indirect-drop identity/reason
summary is emitted at info level with this opt-in so missing pipelines and
other non-NoMesh failures are included in the same capture. Metrics are not GPU
active counts, GPU timings, or per-frame wall time; no CPU readback, fence, or
new GPU command is inserted for telemetry. Default remains off. The extracted
aggregation fixture checks distinct compute/raster counts after a partial
failure, total CPU time and maxima.

Final Windows-target Rust normal and diagnostics checks both passed (1m03s
for each, SDK-free disposable copy), and exact source replay matched. The
Stage 44 and 45 native logs confirmed all 12 and 13 selected tests respectively
passed, including both WARP readbacks, before the obsolete fixed-eleven gate
rejected the successful result. The newer workflow fixes that assertion and
keeps named fixture and zero-failure requirements.

### Stage 50: exact ordinary barycentric indirect triangle draw

The Stage 47 recovered ordinary triangle GS previously refused every
ExecuteIndirect command, despite exact direct triangle support. Allow only
native Draw/DrawIndexed with explicit triangle-list topology and a whole
quad; preserve the existing prepare_bound_pipeline check, original argument
and count buffer, vertex/index ordering and native D3D12 signature. Do not
permit rectangles, strips, partial quad, dispatch or mesh kinds. The exact
shape-policy fixture passed. Existing native GS raster fixture now also
generates actual counted Draw and DrawIndexed commands with real GPU-visible
argument/count/index allocations and checks unchanged corner/material/weight
pixel readback, second viewport and outside-triangle coverage. Windows-target
shader test typecheck passed (2m18s), Linux generated shader fixture passed.
Native execution will be validated on Windows, not inferred from Linux.

Windows-target GPU normal and diagnostic Rust test typechecks passed
(46.58s/39.83s, SDK-free disposable copy). Exact replay matched.

### Stage 51: parallel single-record packet preparation

Previously one GPU lane initialized every potential single-record packet
serially (including zero-count packets). One 32-lane workgroup now retains
the same lane-zero title argument/count validation and one exact original
budget charge; shared total and a group barrier distribute independent
packet writes by lane stride. Every inactive packet remains explicitly
initialized, no geometry/order/count limit changes or CPU readbacks.
Expanded the real WARP packet/indirect-count/budget test from small
four-packet geometry to also exercise a 517-packet envelope with multiple
writer strides. Pure exact lane ownership/capacity fixture passed.
Windows-target normal and diagnostic Rust typechecks passed (30.10s,
39.08s, SDK-free disposable copy); native HLSL compilation and WARP
readback still require Windows CI. Not a measured FPS result.

### Stage 52: parallel initialization of inactive packed prefix tail

The bounded packed prefix kernel formerly looped over all potential
records even when the GPU count was zero or small. Lane zero still reads,
sanitizes and budgets every active record in the original sequential order;
it publishes exactly the same prefix total and map dispatch header. A
32-lane group initializes only the inactive tail in disjoint strides after
a shared group barrier. No title source reads for inactive records, no
change to the active budget policy or geometry. The existing native WARP
fixture now has 40 actual source records (including valid zero-X records)
instead of six and distinct source/count/budget/map offsets; small counts
exercise >32 inactive tail records. Both mapped and no-map paths retain
exact prefix/packet/group/material-map and budget readback. Extracted
ownership fixture passed; Windows-target Rust normal and diagnostics
typechecks passed (31.32s/32.85s, SDK-free disposable copy). Native HLSL
compilation, exact WARP tests and V100 performance remain pending.

### Stage 53: recover adaptive indirect sizing on mixed command lists

Stage 52's native-tested source is the exact base. The most recent real
V100 world run remains the Stage 41 report (0.1–0.2 FPS); there is no newer
physical frame-time measurement. Stage 45's adaptive scratch selection
was being bypassed whenever the list already had an 8 MiB allocation
from an earlier direct draw or side-effect indirect. Such a baseline
allocation is not yet a decision about a subsequent read-only draw.
On a mixed list, this can retain 8× the worst-case recorded packets,
PSO/root binds and scratch transitions that the 64 MiB route would use
for a 32 KiB/group layout.

Track whether the read-only adaptive decision has actually occurred on
the current recording. Make the existing serial, live-budget-gated
growth attempt once on the first eligible read-only indirect, even if a
baseline resource already exists. Preserve prior resource lifetime and
its recorded commands, reuse it if the growth is refused, and memoize
the resulting size (including allocation fallback). Side-effect draws
still receive the original 8 MiB packet envelope; no changed group
count limit/order, no CPU/GPU readback, no changed ordinary/native mesh
route. A new mixed-list test exercises the actual growth/reuse policy
and the real production chunk planner: 256 vs 32 packets cover the
same complete 65,535 groups at 32 KiB/group, with exact group IDs and
vertex counts. This proves bounded packet reduction on the synthetic
shape, not user FPS or the cause of the previously observed stall.
The extracted actual Rust production helpers, production chunk
planner and both mixed/base sizing tests passed 2/2 under pinned Rust
1.98.1, with official compiler/std archive checksums verified.
Independent source reconstruction reproduced the exact patched tree
and changed file. The Windows gate requires this specific test alongside
prior native WARP fixtures. Whole-runtime Windows typechecking and
physical V100 verification are pending. No release or gameplay claim.

### Stage 54: parallel active argument staging in the packed GPU prefix

In the current packed NoMesh prefix shader a single lane fetched all
three words of each active title argument (up to 1,024 records per
window), then performed 3–4 global telemetry atomics per record in
addition to the mandatory saturating budget reservation. That is a
concrete serialized GPU preparation cost. The last physical V100 world
measurement is still Stage 41 (0.1–0.2 FPS); this cost has not been timed
on the latest build and is not claimed to explain all of the stall.

One 32-lane group stages the actual active records into 8 KiB of bounded
group-shared storage plus two scalar words. All lanes use the exact
same GPU count-derived active prefix, never reading inactive arguments.
Lane zero retains the original per-record budget CAS (including its
reservation granularity, original title order, saturating refusal, and
prefix output), so the new path does not shrink the geometry envelope
or guess GPU counts. The four telemetry words are associative max/add
operations read at list completion; aggregate them once per nonempty
window, with exact modulo-u32 addition semantics. This avoids up to
3,068–4,092 global telemetry atomics for a 1,024-record window, without
weakening budget reservation or any barriers. Zero-count windows still
initialize every prefix word and the header, but return without title
reads or budget/statistics writes. Packet construction and optional
packed GroupID map are unchanged.

The extracted actual Rust test passed under official Rust 1.98.1,
comparing staged versus serial prefix and all telemetry words over
representative and randomized inputs, inactive/active boundaries, max
window size, invalid axes/counts, saturated/nonaligned budget and
counter wrap. Actual HLSL was compiled to CS 6.0 by checksum-verified
DXC 1.10.2611 and validated by DXV; compiled DXIL contains both bounded
group-shared arrays, existing CAS, and the four aggregated budget-stat
atomics. The Windows native WARP fixture now uses 70 title records with
valid/invalid entries across lane 31/32 and 63/64 boundaries; active
count clips, zero count, saturated budget, wrapped real telemetry
words, exact packet arguments and mapped/unmapped actual group readback
are required. This is not a Windows FXC/WARP result yet; the native CI
will run those actual fixtures before packaging. No formal release.

### Stage 55: tile-coherent original GroupID lookup in mapped NoMesh

Current packed NoMesh map generation launches one GPU lane per accepted
group, and each lane independently binary-searches the immutable prefix
table (up to 1,024 records). Long runs of groups are normally owned by
the same original mesh dispatch, so those repeated lookups are not
needed. This is a concrete GPU work reduction for the mapped route only;
the unmapped GroupID-independent route already avoids map generation
entirely.

Each existing 64-lane workgroup now has lane zero find the exact first
original owner and, when the tile crosses a record boundary, its exact
last owner. Five shared words publish the two owner intervals. Lanes in
the first or last owner compute their original GroupID from the shared
original prefix start; only genuinely intermediate owners search the
strictly bounded interior interval. Repeated zero-length prefix entries
are still skipped by the exact same upper-bound rule. All lanes of a
partial final tile synchronize before inactive lanes return. No
changed title group count, budget reservation, ordering, packet/map
stride, resource state, or inactive padding. No new resource allocation
or GPU pass.

The extracted exact tile algorithm test passed under pinned Rust 1.98.1:
independent upper-bound oracle, repeated zero prefix entries,
single/two/many-owner tiles, 63/64/65-group tails, odd map stride,
randomized windows and untouched padding. For the synthetic one-owner
65,535-group case with 1,023 empty records, search calls are exactly
1,024 versus the previous 65,535; this is an algorithmic count, not
a measured GPU speedup. Actual MAP HLSL compiled to CS6.0 with the
checksum-verified DXC1.10.2611 and passed DXV. The native WARP fixture
extends the actual counted argument / packet / map / marker dispatch
and sentinel readback with exact full-owner tile boundaries followed by
multiple tiny owners and empty prefix entries; the Windows gate
explicitly requires the new tile test and the prior WARP execution.
Stage54's native WARP test was already verified; Stage55 native Windows
FXC and hardware execution are pending. Last real V100 world report
remains Stage41; no claim to have fixed actual FPS and no formal release.

### Stage 56: preserve structurally uniform FXC map synchronization

Stage55 native CI [51963804949](https://github.com/cgz12345/vodka-legacy/actions/runs/51963804949)
had 19 successful NoMesh tests and one actual packed-window WARP failure
at creation of the window PSOs, before map execution,
HRESULT 0x80004005. Stage54's unchanged PREFIX and PACKETS shaders had
passed actual WARP. The Stage55 map shader introduced a mathematically
uniform early return (`id.x - lane`) ahead of a group synchronization,
but the OS FXC cs5.1 compiler may not prove the expression convergent.
DXC CS6.0 had accepted the shader; that does not prove FXC acceptance.

Use native SV_GroupID for the uniform tile base, initialize the five
shared endpoints in the lane-zero block (with a guarded lookup for
nonempty tiles), and execute the group synchronization on **all lanes
before any return**. This leaves the proven map owner bounds unchanged.
Propagate actual FXC diagnostic bytes and label PREFIX, PACKETS, or MAP
failure in the original HRESULT so native tests no longer report only
an unspecified failure. This is a conservative targeted repair;
the compiler hypothesis still needs confirmation, and no WARP pass is
claimed yet.

All three exact shader strings compile/validate with official DXC
CS6.0; the extracted actual tile-policy Rust test remains green.
The new fast Windows compiler workflow independently reconstructs the
exact candidate and runs the **actual OS D3DCompile cs5_1** entry point,
with the runtime entry and flags, over the exact three HLSL strings;
it reports the actual compiler error if any, independently of the full
Windows runtime job. The existing actual
WARP map/packet/marker/sentinel fixture and >=20 exact NoMesh gate
remain intact. No weakening of test, geometry coverage, or safety.

### Stage 57: share exact live private compute PSO/root objects across graphics states

The title creates tens of thousands of PSOs during startup. The Stage44
translation cache already retains the private compute bytecode per exact
original title shader and mode, but `nomesh_pair_target` still rebuilt a
complete native scratch compute PSO and root signature for every compatible
graphics state. That compute pipeline takes no pixel or graphics state.
Share its live `Arc<HostPipeline>` per original shader (full content registry
identity, not short log hash), lean/mapped slot, exact private shader Arc
and exact scratch ABI. This also makes consecutive bindings of the same
root object possible. Raster pipeline creation and layout/proof checks
remain unchanged. An expired weak entry is recreated normally, failures are
retryable, and the dynamic HDR/vignette, replacement, fallback, specialized
or otherwise exceptional root variants never enter the cache.

Actual extracted Rust production helper test passed: eight simultaneous
same-source users and four modes create exactly four objects, retain exact
identity, do not share across different source owners and recover after
weak expiry, failure and ineligible object creation. Mandatory Windows
NoMesh tests additionally create actual native WARP compute PSO and
root objects and assert COM identity on reuse, separate mode ownership
and expiration/recreation. Both new fixtures are required by name and
the gate increases to >=22 passed, no skips; existing indirect GPU
readback fixtures stay unchanged. No physical V100 launch or FPS gain
has been measured by Stage57 itself.

### Stage 58: use the existing budget-aware adaptive geometry envelope for large direct mesh commands

The earlier scratch-growth fix applied only to indirect title mesh
commands. The direct path still limited every dispatch/draw pair to 8 MiB,
even if the same list already held a 64 MiB geometry allocation. For a
32 KiB/group shape and 65,535 direct groups the old planner emitted 256
complete compute/raster pairs; the available 64 MiB slice needs only 32.
That is an exact reduction of packet recording and transitions, not a
physical FPS measurement.

Keep direct requests at their known small size when they fit 8 MiB.
Only larger commands with the existing exact read-only compute/raster
proof use the same one-time per-list budget-aware allocation/growth
decision as indirect commands. The original side-effect and one-group
size restrictions remain unchanged. Unsupported layouts, allocation
failure, unknown adapter/low VRAM, pressure, or ineligible shaders
retain the previously proven behavior; no changes to the geometry
layout, title group IDs, queue, raster PSO, or intervening resource
barriers. The actual planner fixture proves identical complete group
coverage for both envelopes on boundaries through 131,073 groups and
requires 256 -> 32 packets for the 65,535-group example.

Mandatory grouped direct native shader fixture uses actual generated
compute/unpack/pixel DXIL and system WARP to render distinct title group
IDs 42 and 43 in different halves of one viewport, both as separate
one-group packets and as a single two-group packet. The two exact
integer pixel readbacks must agree with the independent expected
material IDs and outside-triangle sentinel for both layouts. The
Windows mandatory shader/native gates explicitly require the new fixture
by name; no previous fixture or validation requirement is relaxed.

### Stage 59: reuse actual private scratch root arguments across mesh packets

All NoMesh recorders (direct, single-record indirect, packed indirect)
previously wrote the same space52 geometry UAV and SRV on each packet.
They also wrote all four unchanged/cumulative GroupID root constant words
and the mapped SRV outside the already-proven `Sent` cache. Those direct
D3D12 calls repeatedly dirty root arguments even when they remain the
same at their independent compute/graphics bind points. For a 256-packet
list with a stable pair and allocation that is 512 geometry root view
sets before map/constants; the cache can elide unchanged values.

Use the normal `Sent::set` and `Sent::constants` paths for those exact
private volatile root arguments, including the HostList GPU-write log
synchronization. The existing bind routine still resolves all title
resources, flushes barriers, sets PSOs, handles root/heap/list changes and
synchronizes root epochs before private scratch binding. Foreign prep
still calls `host_compute_lost`; the actual indirect command signatures
contain only DISPATCH or DRAW with no root arguments. No geometry,
resource transition, ID mapping, raster coverage, or draw order is
changed.

A portable actual FastSent suite passed 9/9 including a new private-root
epoch and invalidation test. The mandatory native WARP fixture compiles
the real private direct/mapped compute root ABIs and vertex-space SRV,
then emits the same raw native `Sent` methods used by production.
Ten counted compute/draw indirect packets alter scratch data, GroupID,
map GPU VA and scratch GPU VA; foreign compute-only, graphics-only and
whole-root invalidation are exercised. It must read exact R32_UINT
pixels [642,643,643,77,88,88,88,88,647,647] and count exactly 12 slot
elisions and one whole-constant elision for both existing Sent
implementations. Both fixtures are required in the >=25 no-skip NoMesh
gate. No physical V100 FPS measurement is asserted.

### Stage 60: correct the Stage59 native fixture PSO descriptor

Actual Stage59 Windows CI run 51976943927 reached the WARP fixture but
failed before recording any packets, at `CreateGraphicsPipelineState`
with E_INVALIDARG; 24 other mandatory NoMesh tests passed. The fixture
had zero-initialized blend/stencil/compare enumerators, whereas the
production GraphicsState initializes valid values even for disabled
features. Set all eight blend targets to legal disabled ONE/ZERO/ADD
and NOOP state, and explicitly set disabled depth/stencil with valid
comparison, KEEP operations, and masks; provide a legal rasterizer,
empty input layout, disabled strip cut and unknown depth format. Keep
SV_Position and TEXCOORD0 in identical VS-output and PS-input order,
with the position input live (full-screen clip w=1); the expected pixel
IDs remain exactly the same.
Enable system debug diagnostics when available and print all native
InfoQueue messages on PSO creation refusal. Debug-layer availability
does not gate or skip the actual native WARP test.

Only the fixture changes. The production Stage59 root-cache behavior,
ten actual counted compute/draw packets, expected exact integer pixel
values, both existing cache implementations, exact 12 root-view and
one constant elision counts, and >=25 mandatory native gate are unchanged.
The explicit descriptor correction is targeted to the fixture refusal;
it needs re-execution under actual WARP, not an assumed pass.
