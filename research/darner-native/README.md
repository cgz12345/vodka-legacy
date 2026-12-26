# Darner Native Legacy (independent experimental branch)
This is a development branch, not a playable release. The engine source is reconstructed from [TrustNo1/Darner](https://git.gtahub.st/TrustNo1/Darner) at exact commit **b71ed8599c0f9f07d39a3141ee0c099b9b441eae**, tree **1a8ce4c4d33f81cd9457086eedcc2916cb4df140**, 2026-12-25. Preserve Darner's GPL-3.0-or-later licence, NOTICE, CREDITS, third-party notices and existing source provenance. This branch's wrapper ancestry is Vodka Legacy for common repository administration; the reconstructed runtime is Darner Native, never a Vodka executable with a new name. Do not merge into vodka-dev or lmb-dev. No game files, game-derived shader packs, console binaries, proprietary SDKs or user saves are included. Never download them for development.

## What actually needs porting
- Native replaces whole engine graphics functions; pipeline creation is in native/crates/darner-pc/src/render/pipelines.rs and the direct/indirect mesh execution in recorder.rs. The root workspace's darner-pack converts the user's locally supplied shaders into HUSTLER2 render.pack; it contains mesh DXIL and native VSH5 binding data. Current converter no longer has the Vodka MeshEmu lowering. Pack reader, binding plan and shader key must evolve together; do not mix old formats.
- Both apps/darner/src/native/card.rs and native/.../render/card.rs require shader model 6.6, binding tier 3, tiled resources tier 2, Mesh Shader tier 1 and enhanced barriers. NoMesh alone will not support older drivers lacking binding/model/barriers; implement each real replacement BEFORE changing eligibility. Existing no-RT forms and shader fallback are source reference, not proof of legacy DXR compatibility.
- Main milestones: 1) checked group-output ABI and chunking, 2) port mesh codegen to compute and unpack VS with exact linked pixel semantics/lifetime, 3) integrate pack forms/cache identity and native pipeline/binding plan, 4) actual direct + indirect recorder paths, state transitions and exact pixel readbacks on WARP, 5) older shader model/view/barrier capability fallback and no-RT light, 6) build/real V100, GTX10 and RX5000 tests. Preserve existing native-hardware path unchanged. Verify no silent geometry truncation or fake capabilities.

## Stage 1 (this commit)
Proposed private group-output layout and checked streaming chunk planner integrated as source module, no renderer use yet. Synthetic layout validates max declared outputs, index topology, checked byte regions, 256B group step, allocated scratch limit and 65,535 group dispatch limit; chunks cover all requested groups including full u32 range. Tests reject impossible shapes and undersized scratch. Actual converter and recorder integration **not yet implemented**, so no bypass of adapter checks, no claim of gameplay. Linux standalone pure Rust test and Windows actual native crate typecheck/tests are gated.
Exact patched tree **10837365f38bb7c52a2ff599e67c45d26397299f**, raw SHA256 **79d9685f782a5c7484f48d202854ae83ec3ecd4e38071beade4c1ec1cc3a60c2**, gzip SHA256 **1ab60d775228435e700259ebdd2a84b2161e3e1d904c7cad20150668a6faec9b**.

## Stage 2: compiler export plan
Stage 1 passed both Linux standalone layout tests and Windows darner-pack/native renderer checks ([run 51951577571](https://github.com/cgz12345/vodka-legacy/actions/runs/51951577571)). The new compiler function consumes actual locally supplied mesh containers via the existing translator and validates their OSG1/PSG1 signature rows, contiguous masks, types, unique float4 position, duplicate/overlapping semantics and declared geometry counts. It uses exactly the same checked native scratch layout module, not a separate stride formula. The pack exposes this checked plan for the eventual private compute/vertex pair; ordinary Native pack and capability requirements remain unchanged. Currently rejects unsupported system semantics rather than creating an incorrect linked pipeline. No GPU mesh emulation or gameplay claim yet. Tests use the compiler's actual signature writer and parser. Exact new tree bc82e6511545ef3d1138040c8f51653fd2796a4e. Reconstruct with prepare_stage2.py.

## Stage 3: actual mesh-to-compute scratch producer
Stage 2 was verified by Linux and Windows [run 51955115168](https://github.com/cgz12345/vodka-legacy/actions/runs/51955115168). This stage adds an explicit compiler API for locally supplied triangle mesh containers. GFX10 mesh instructions still traverse the original spill, structure, resource and export lowering. Instead of mesh-specific DXIL operations, the new variant emits actual compute shader UAV stores for the checked group count header, triangle indices (including culls), and initialized signature rows at private root UAV u251, space1. Local chunk scratch addressing is separate from original title group indexing via USER_GROUP_BASE. Native mesh output and default pack selection remain unchanged. This first variant keeps strict floating point because private output stores cannot reuse the native graphics-position strict-cone analysis. The caller must bind a real validated scratch span and issue an appropriate barrier/state transition before reading it. SM 6.6 is still required; no legacy adapter gate was loosened. There is not yet an unpack vertex shader, pack form, recorder integration or playable candidate. Windows CI requires real DXIL validation and three-group WARP scratch readback with count, culled indices, position data, title group offset and untouched guard bytes. Exact patched tree 2baa2987a962fdb3fe0ed2afb76a6e61f4f5b581. Reconstruct with prepare_stage3.py.

## Stage 4: real compute-to-vertex raster pair
Stage 3's Windows compiler and actual WARP scratch regression passed [run 51959232984](https://github.com/cgz12345/vodka-legacy/actions/runs/51959232984). This stage adds a true SM6.6 scratch-consuming vertex shader. It revalidates the shared plan and chunk span, uses SV_VertexID to expand each triangle, checks local group, actual counts, validity and all three indices before reading attributes, and returns a degenerate triangle for unused/culled/invalid output. The same primitive attributes are duplicated to every corner and matched by semantic to the translated pixel shader's actual constant-input signature, while vertex attributes retain that consumer's interpolation/register mapping. The producer's u251 and consumer's t127 in space1 refer to the same private allocation; t248–251 are already reserved for RTAS SRVs. Actual raw offsets are capped by the compiler, so chunks now respect 0x7fff_ffc0 bytes. This first raster-capable variant requires proven whole-group counts; an unanalyzed native maxima fallback is explicitly refused, not presented as complete emulation. It invalidates a recycled header until valid counts are provided, and never changes native mesh lowering or eligibility. The standalone WARP gate executes actual GFX10-derived compute, transitions scratch to SRV, draws conventional triangles through the new VS and checks 1,024 interpolated color samples and 992 flat primitive values. The local official Microsoft Linux DXIL validator passed compute, vertex and pixel bytecode; local Windows cross-target typecheck and five compiler plus two ABI tests passed. Native WARP raster execution is required by CI, not claimed locally. Normal pack forms, cache identity, runtime binding/recorder and hardware gates are still to be integrated. Exact source tree e05909bd492871bead3ac2942ab75475e7639825. Reconstruct using prepare_stage4.py.

## Stage 5: explicit paired pack ABI and cache identity
Stage 4 passed the actual compute-to-classic-raster WARP gate [run 51961177251](https://github.com/cgz12345/vodka-legacy/actions/runs/51961177251). This stage adds one independently selected HUSTLER2 form-4 Mesh record carrying both actual compute and unpack VS bytecodes, checked scratch layout, ordinary VSH5 title binding data and separately specified private u251/t127/group-count binding ABI. The original native/quad/joined/raw/ordinary forms never select it. The selector includes the title mesh hash, card profile, actual translated pixel code digest and its explicit usual/quad form (or no pixel). Reader verifies the full selector, source digest, layout, stages, section sizes and full versioned pair/cache digest, not just its 64-bit index key. The new pack writer does not reuse the native journal namespace, publishes only complete records to a new separate path and the strict CLI validates every compiled shader. It does not guess pairings by signature similarity.

To make an experimental sidecar from locally supplied game/shader data, use `make-pack <created-shaders.bin or game-folder> <new render.legacy-mesh.pack> --legacy-mesh-pairs <manifest.txt> --legacy-pixel-pack <ordinary render.pack> [--no-rays] [card options]`. Each manifest line is a mesh hash for a depth-only pair, or `mesh_hash pixel_hash pixel|quad` (hexadecimal). The pixel program is fetched from the actual ordinary pack; the runtime reader refuses other code bytes or variants. This is not a replacement for the ordinary pack. The sidecar writer requires an actual SDK validator, refuses unknown/unproved inputs and cannot overwrite an existing output.

The local real pack writer test passed, with synthetic console XDAT/XBCH/FSSM and actual GFX10 compilation. The actual CLI using Microsoft's Linux libdxil validator emitted a byte-for-byte identical two-pair sidecar, and Microsoft's official dxv accepted compute, depth/linked vertex and PS shader bytes. Isolated native Pack/bindings Windows-target Rust typechecking passed; full local native workspace cross-check cannot build the unrelated Opus C dependency without MinGW, so Windows CI must execute the real native reader against the actual writer/CLI fixture and ordinary regression. No pack selection is wired into gameplay, no native recorder binding, PSO creation or adapter-gate bypass is installed yet. Next integrate physical scratch binding and lifetime, pipeline creation, direct and indirect recorder, then real old hardware. Exact source tree 31414ae05980944df17fc667d8f35cda311dab1a. Reconstruct with prepare_stage5.py.

### Stage 6: native explicit compute/raster pair and checked direct recorder

Exact stage-5 successor source tree `77831ccd55b8a6dc9ad9d3f04692ecc1c57fd7d1`
(`prepare_stage6.py` independently verifies the patch/archive and exact base/tree).
The native renderer now has `LegacyDraw`, using the same ordinary title root-signature
builder/Plan for producer and pixel bindings and reserving private u251, t127 and
unpack b0 separately. The real compute and non-Mesh graphics PSOs use the actual paired
DXIL and exact selected PS, with disjoint full identity including the paired pack cache,
fixed state and both root signatures. Checked dedicated scratch and all chunk counts
feed Dispatch, UAV→non-pixel SRV transition, DrawInstanced, SRV→UAV transition.
Zero groups do not issue work and overflow/invalid scratch/direct-list mismatch
refuse before work is recorded. The caller must hold the pair, scratch and title resources
until its list's queue fence, preflight title roots, bind both ordinary plans, and override
the producer's FirstGroupX with the supplied chunk base. No native adapter capability,
ordinary PSO selection, or title dispatch logic has been changed.

Windows CI requires actual packed synthetic console producer and Quad/depth-only
VS pipeline construction, native two-chunk WARP raster occlusion count (2048 samples),
final scratch header (4 vertices, 3 primitives, valid), exact chunk callback bases,
negative pair and scratch cases; no missing fixture or skipped test counts as GPU evidence.
Local verification: Windows-target typecheck of actual renderer helper/root builder
and fixture (isolated modules, no GPU), exact independent patch replay. WARP results
await the workflow; this is not real-game execution. Remaining: title Recorder integration,
title resource/state binding preflight, in-flight ownership and indirect emulation, then
actual device/game validation before considering its hardware requirements.

### Stage 7: first title Recorder route, strictly constant-only

Source tree `6765ca446d452b627c49e4a3ff034965cf765631`, independently applied to
exact Stage 6. Opt-in `DARNER_NATIVE_LEGACY_MESH_PACK=<sidecar.pack>` is read
once per renderer. Actual device vendor/architecture/wave-lane/RT profile
and current native Made recipe must select the exact explicit paired record;
ordinary current PS bytes must match, joined/mask-alone/missing forms refuse.
The original ready native route is still required for the experimental A/B
test; adapter requirements and default behavior are unchanged. No claims of
old GPU complete support. A title direct mesh Work::Groups is now eligible
only on the graphics list with no special render role or reconstruction and
with all ordinary roots proved as valid root constants (exact title graphics
slot/dword extent, no descriptors/UAVs/CBVs/tables/unknown sources). The
producer uses the title graphics constants and exact chunk FirstGroupX;
the raster uses the same title root snapshot and current QuadMask. Unsupported
data falls through to the normal native draw, never a fake blank binding.
After a successful pair the recorder invalidates both root caches, PSO
identity and topology; later native work binds anew.

Each open list retains one dedicated 1 MiB scratch and the used PSO pairs,
bounded by 64 simultaneous flights. Submission transfers ownership before
execution and releases at that queue's actual fence completion or if the list
never submits. No cross-list scratch alias reuse. CI requires actual native
WARP raster with the real title root preflight and 2048 occlusion samples,
negative root tests, and a real blocked queue/fence lifetime test proving
retention and release. Local CPU preflight and the full native Windows-target Rust test typecheck
passed (all actual modules/tests and forwarder DLL, cross compiler; no stubs).
Full actual game execution remains untested.
Still missing: general descriptor/address/table roots, joined/mask-only variants,
indirect mesh work, whole-frame coverage, no-Mesh device launch and performance.

### Stage 8: proved ready-table ordinary CBVs and raw SRVs

Source tree `112e3b8ecbc4cf2791596f1fa4c2e5337fea66e8`, independent exact
Stage 7 replay. Native opt-in direct route now accepts promoted Root CBVs
only from exact ready-table Constant records of the right layout kind and
a permanent, matching, 256-byte aligned GPU address/extent (size multiple
of 256, at most 64 KiB). Explicit raw SRV runs require exactly all described
entries, no holes, actual live title buffer generation, raw unstructured
R32 typeless view, default channel mapping, zero shift and precise object
and stable backing bounds. Missing/ambiguous slots, bad handle alignment,
oversized ranges, stale objects, unsupported data, dynamic tables, texture
or UAV/root-address inputs refuse and execute the unchanged native path.
No guessed null or silently truncated views.

A dedicated shader-visible heap is monotonically allocated up to 256
descriptors per command list and retained with exact referenced COM
resources and PSOs until its submission fence. Shader SFI0 feature metadata
must prove absence of direct resource/sampler-heap indexing for a private
heap switch. After compute and unpack graphics it restores both original
heaps and invalidates both root/PSO/topology caches. Capability checks and
default route remain untouched; no whole-game/old-GPU claims.

CI compiles original synthetic HLSL with official SDK DXC and verifies on
real WARP actual CBV plus two raw SRVs produce 64, then restored heap and
rebound roots produce 23, with invalid ranges/entries refused. Also verifies
the actual Submission fence retains private heap and ordinary COM resource.
Local exact ready-record/raw-range CPU test and Windows-target binder/fixture
typecheck passed. Full native cross-typecheck rebuilding; no local WARP.
Remaining: dynamic tables, typed/texture/shifted descriptors, direct heap/system
tables, root addresses/UAVs/samplers, indirect draws and full game validation.

### Stage 9: proved dynamic title slots, copied CBVs, shifted and promoted raw SRVs

Source tree `aaf1abce319d981873ba8b0e5395c6ba8e356194`, independently replayed
from exact Stage 8. Ordinary direct title lookup now accepts a dynamic table
only when its unique declared layout line resolves to an already-materialized
live slot in the correct context array; wrong kind, missing/ambiguous root,
null, out-of-array or lazy slots refuse without invoking the title resolver,
modifying title state, or substituting a null view. Ready-table coverage remains.

Small or unaligned CBVs may be copied from the actual CPU-mapped title bytes
(granule by granule, never file fallback or GPU-only guessed bytes), into
256-byte-aligned non-overlapping upload slices; only padding is zeroed. Each
open list owns a bounded 1 MiB upload arena until its actual submission fence.
Raw SRVs accept the compiler's exact shift word only if the required aligned
prefix lies inside the same live title buffer, and the full logical range and
backing are proven. Duplicate or absent nonzero shifts refuse. Promoted raw
root SRVs (which have no hardware descriptor bounds) require the compiler's
nonzero fixed access bound to fit the exact logical view and bind the proven
root GPU address. Unsupported typed/texture/UAV/sampler/direct-indexing
resources still fall back to native; default route and all capability
checks unchanged.

CI uses original synthetic HLSL compiled by SDK DXC on actual WARP. A fixture
with exact dynamic title record slots and actual GPU resources copies a
4-byte CBV, then reads a shifted raw table and bounded promoted root SRV
(with wrong prefix sentinels), verifies GPU result 64, and rejects lazy/null
slots, missing/duplicate shift words and zero/oversize root bounds. Existing
Stage 8 ordinary heap restoration, real pair raster, and submission fence
tests remain; upload arena ownership is also checked. Local CPU logic tests
2/2 and isolated native Windows target binder/fixture typecheck passed.
Full native cross-typecheck rebuilding; actual game and WARP not run locally.

## Stage 10: ordinary R32_FLOAT typed buffer SRV (experimental)
Exact stage9 base aaf1abce319d981873ba8b0e5395c6ba8e356194; new source e0aac846bf0816090f018a7b42f11bc861924e5d.
The actual direct title recorder resolves the live current SRV record and its resource generation, admits ordinary scalar-float R32_FLOAT/R32_TYPELESS-as-float only, verifies native 4096-byte slack within that same title object's extent and permanent mapped backing, checks the D3D12 BUFFER/SHADER_LOAD capabilities, creates the actual typed SRV in the same private heap as raw entries and retains its backing to the submission fence. Exact native default and adapter requirements unchanged. Other formats, integer bindings, textures, lazy or stale records, missing stride/address and unproven slack refuse without fallback data.
Real SDK DXC/WARP fixture mixes actual copied 4-byte CBV, shifted raw table, bounded raw root and typed table. The shader reads the first AND last native slack texel: 64 + 17 + 19 = 100. Negative range/typed flag/generation/bound checks. Windows WARP must execute the exact test and receipt in CI; no user hardware/actual game coverage claims. Remaining ordinary texture/UAV/sampler/root-spilled/system and indirect mesh paths remain unimplemented. No release.

## Stage 11: immutable uploaded root words for native signature spills (experimental)

Exact stage10 base e0aac846bf0816090f018a7b42f11bc861924e5d; new source 4d21e373c5db40abcc204544368ed9551b560918.
The actual legacy direct recorder admits its native b0,space0 spilled-root-CBV plan after ordinary title input proof. Each varying producer chunk's exact FirstGroupX is derived from the same checked scratch layout as the real direct dispatch, preflighted and copied into its own immutable aligned 256-byte slice before recording. Nonvarying words use one slice for all chunks of the draw. There are no GPU readbacks or new synchronization waits in runtime. The existing bounded 1 MiB per-flight upload arena and actual submission fence ownership are preserved; excess, duplicate, unordered, out-of-bounds or unproved data refuse before drawing. Existing native default and hardware requirements unchanged.

The WARP fixture forces a 64-DWORD ordinary b0 spill, mixes the actual current copied CBV, shifted raw table, bounded raw root SRV and R32_FLOAT SRV, then dispatches two immutable base slices (3,17) in one list. GPU readback must equal 103,117, not the same last-written base. CPU exact byte/static reuse and malformed-base tests, actual layout chunk coverage and native raster regressions remain enabled. This is not device or game compatibility; full texture/UAV/sampler/direct system/root-address and indirect mesh workloads still require real proof. No release.
