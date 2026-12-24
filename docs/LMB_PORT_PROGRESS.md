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
