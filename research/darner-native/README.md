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

## Stage 12: native already-copied Texture2D SRV (experimental)

Exact stage11 base 4d21e373c5db40abcc204544368ed9551b560918; new source 3b769384b04482759f1a7c967db106c54e072184.
The actual legacy direct recorder admits the current resource generation of a native copied-only title texture, confirmed by the copied-address book and current texture Arc with matching shape and mip extent. It uses the actual Tex::view description and checks actual D3D12 resource format/flags/size, exact native plane-0 mip range, and the existing Tracker's Common/Home state with no target alias. The conservative set is non-array single-sample Texture2D R32_FLOAT/R8G8B8A8_UNORM only, ordinary scalar/float binding, no casts, depth, UAV, streaming or synthesized texture. Unsupported or changed generation/state refuses before dispatch. Actual format support is queried once per renderer/device on demand, not every draw. Existing native hardware route and requirements unchanged; existing GPU state and copy ordering are preserved with no extra runtime GPU copies/readbacks/waits. The native texture Arc and backing resource are both held through the actual Submission fence.

Real SDK DXC/WARP fixture creates a two-mip texture, performs an actual copy to mip 1, then uses the actual native view and mixed raw/typed/texture table with the existing two immutable base slices. Reads must equal 126 and 140 (base 3/17, prior inputs, plus actual mip 1 value 23); wrong generation and invalid mip/format/plane refused. Actual Submission fence test additionally requires weak native texture Arc to remain live before its queue fence and release thereafter. Pure CPU mip range and all previous native gates retained. This does not yet support arbitrary textures/streaming/target writes, UAVs, root-address/system/indirect mesh or actual no-Mesh game launch. No release.

## Stage 13: immutable exact native sampler runs (experimental)

The native direct recorder now admits only explicit sampler runs that
name the engine's real sampler heap by number (slot 0xff), with every
entry inside the 128 title slots actually written by a successful current
native sampler record. Startup default samplers, invalidated/unwritten
slots, dynamic sampler tables and out-of-range or incomplete runs refuse.
Take an immutable snapshot of the same native descriptor words that the
ordinary title callback created, including its native filter, address,
comparison and LOD policy. A private per-flight shader-visible sampler
heap allocates at most 256 nonoverlapping descriptors. Heap switch
requires existing exact no-direct-heap-indexing proof; restore both native
heaps and invalidate bound roots immediately afterwards. Original native
route, descriptor state and hardware gates unchanged.

A real SDK DXC/WARP fixture uses the same previously copied mip-1 float
texture plus point clamp and border sampler descriptors with distinct
out-of-range sample results (23 and 1). Replacing their source records
after preflight cannot change the immutable GPU bindings; existing
mixed-buffer and spilled-root results now must equal 150/164. Also
reject dynamic/unwritten/overflow runs and require actual Submission
fence retention of the sampler heap. CI pending; no game/no-Mesh launch
or performance claim, no release.

## Stage 14: exact native HDR half-float texture views (experimental)

Stage13 passed full Windows and Linux CI including actual WARP readback.
Expand the already copied-only ordinary float Texture2D subset to the
native R16_FLOAT, R16G16_FLOAT and R16G16B16A16_FLOAT formats alongside
R32_FLOAT and R8G8B8A8_UNORM. Use one exact capability-bit table for both
format admission and device capability checks. No typeless/integer/depth,
cast, array, multisample, target alias, plane or changed mip/generation
relaxation. Preserve old native descriptors and real fence ownership.

The actual SDK DXC/WARP mixed title/immutable sampler fixture repeats for
all five resource formats, using a native mip 1 copy with known float or
UNORM texels and a distinct multi-component payload. Hardware Load and
clamp sample must both return the first channel (23 for float, 1 for
UNORM); border remains 1. Exact GPU results are 150/164 and 106/120,
respectively, with independent format-specific receipts required by CI.
CPU tests reject unsupported formats and prove independent cached bits.
This is not complete old-GPU game integration or game performance.

## Stage 15: exact native copied Texture2DArray SRV (experimental)

Stage14 passed all Linux and Windows CI, five typed texture formats with
actual WARP readback. Admit shader-declared ordinary float Texture2DArray
(shape 7) only with an explicit current native descriptor of array view
kind 5. Require exact native mip and slice ranges, actual current backing
array extent, non-MSAA sampled-only exact format, plane 0, default
component mapping and zero LOD clamp; ordinary Texture2D still requires
one slice and view kind 4. Existing generation, copied-only object,
Home/alias check for every named subresource and actual fence retention
are unchanged. No synthetic resource, texture contents or native hardware
route changes.

A separate SDK DXC/WARP fixture copies real data into physical mip 1 of
slice 1 of a three-slice texture, with a zero sentinel in slice 0 mip 1.
The private SRV starts at slice 1, mip 1, and shader loads and samples its
relative slice 0/mip 0 for all five existing formats. Require actual
150/164 (float) or 106/120 (UNORM) readbacks, plus mismatch and invalid
array-range tests. All prior 2D and sampler tests retained. Game/old-GPU
compatibility and performance remain unverified. No release.

## Stage 16: exact native copied cube texture sampling (experimental)

Stage15 full Linux/Windows CI passed. Accept ordinary float TextureCube
(shape 5) only with explicit native view kind 9, square backing, exactly
six real faces and exact mip range, independent on-device cube-format
support. No cube arrays, typeless/integer/depth, writes, aliasing, partial
or fabricated faces. Existing copied-object generation, every named face
Home proof, default component mapping and no LOD clamp are unchanged.

The SDK DXC/WARP fixture uploads six distinct float faces (1..6) or
alternating normalized faces (0/1) into actual mip 1, then samples all six
cube directions using the two proved sampler records. Weighted actual
readback is 424/438 for float, 145/159 for UNORM; CI requires receipts for
all five tested formats and retains previous 2D/array tests. Reject wrong
cube size, face count, mip, view kind and missing independent cube
capability. No claim of game progress or GPU speed from this fixture.

### Stage 17: explicit copied native volume SRV

Stage 17 retains the already-validated exact 2D, array and cube paths, and adds float Texture3D only for an explicit native volume descriptor with proven current copied backing, exact dimensions/depth/mip interval and independent per-device 3D load/sample support. A volume mip is one subresource, not an array of independent depth planes; the retained Home-state proof covers all named volume mips. Writable targets, typeless/cast aliases, unordered views and missing current records remain refused. The native WARP fixture creates a real 2×2×4 volume, uploads distinct z texels to mip1, reads both relative depth coordinates plus existing clamp/border samples for five exact formats, and checks ownership, invalid extent and descriptor refusals. CI must pass before claiming native verification. No retail launch or FPS claim.

Source tree: `a81edefe2ddd7f74b73d016400ee90361d59b03d`. Reconstruct with `python research/darner-native/prepare_stage17.py --out darner-source`.

### Stage 18: real private single-record indirect compute/raster pair

The GPU prep reads the proven 12-byte mesh argument span and emits a full bounded packet envelope containing dispatch args, a shared 0/1 command count, exact unpack root constants and conventional raster args. Each packet runs the actual paired compute shader with its original chunk base, followed by the actual paired vertex/pixel pipeline using a D3D12 ExecuteIndirect signature that sets the unpack group-count root constants from GPU memory. Both counted commands skip empty packets. The private scratch and packet buffer transition between their actual states; source, PSOs, signatures and buffers must remain live through the submission fence. A non-1 Y/Z dimension or X exceeding the complete proven bound yields an invalid header and all zero counted work, not a fabricated valid draw. The entire envelope must be admitted before recording, no partial/truncated title draw. GPU readiness, ownership and recording order must be separately proven before enabling the title hook.

Native CI compiles the dedicated SM6.0 shader with the official SDK DXC, creates the actual GPU-local source with a poisoned prefix and nonzero byte offset, and runs valid, zero, malformed and overbound cases against the real native pair. The two-group scratch chunk has three worst-case packets; the test compares every output word and actual raster samples (including a partial last live chunk and stale-output clearing). Only a synthetic fixture supplies the small bound; a retail path must prove its complete bound and source state. The title recorder is deliberately not connected yet, nor are hardware capabilities bypassed. This is not retail launch or performance validation.

Source tree: `7d2637f8c601a8c5f966b3ea1ae7b4189c041832`. Reconstruct with `python research/darner-native/prepare_stage18.py --out darner-source`.

**Stage 18 validation receipt (rechecked 2026-12-31).** [Run 52067484085](https://github.com/cgz12345/vodka-legacy/actions/runs/52067484085) passed both Windows and Linux jobs. The actual Windows job output includes GPU-local offset arguments with complete three-packet envelope and exact raster samples, zero/malformed/overbound reset; actual Submission fence retention, release after signal and never-submitted cleanup; real CBV and two raw SRVs reading 64 with restored heap reading 23; actual GFX10 producer and unpack VS matching 1,024 varying samples and 992 flat primitive attributes. The companion ordinary bounded layout workflow [52067483986](https://github.com/cgz12345/vodka-legacy/actions/runs/52067483986) also passed. This is actual WARP execution, not a physical Pascal/Volta/RDNA game test.

Next integration must establish title-side GPU argument resource and byte-span provenance; native read state and transitions; root-table/PSO and texture/sampler ownership; complete worst-case packet/scratch allocation and command count; submission fence retention; and restoration of recorder context. Unknown or malformed inputs must be refused before recording; do not replace missing title data with synthetic bounds, zero work, guessed descriptors or feature-check bypasses. Keep the native hardware path untouched. No ordinary retail NoMesh package or FPS claim until the title hook is connected and the exact title path has real validation.

## Stage 19: real title object/argument span provenance (diagnostic only)

The actual live-object `draw_mesh_from` hook now can observe the exact registered API resource generation and logical engine buffer extent, including engine stride × element count, suballocation offset, the 12-byte indirect argument range, canonical arena aliases and alignment. It rechecks the same named resource before/after a non-mutating backing lookup; checks the already-known permanent arena/shown window and actual D3D12 buffer width, byte offset, room and GPU VA. The raw direct-address `draw_mesh_at` hook has no object proof and remains untouched. No `reach`, mapping, dispatch, copy, GPU reads, queue or fence changes. Ordinary native address calculation and hardware path remain unchanged. Opt-in `DARNER_LEGACY_MESH_PROVENANCE=1` prints at most one receipt per outcome; default off. Positive receipt is address provenance, explicitly **not** contents, state, producer/fence order, ownership retention or complete worst-case group bound. It cannot enable the private pair.

CPU fixture uses an actual registered title API buffer and texture, tests suballocation bounds, canonical alias incl last byte, alignment, wrong resource kind, stale generation and post-destruction refusal. Explicit WARP fixture uses an actual committed D3D12 buffer, tests exact width/offset/VA/room and overflow refusal, and checks that unknown title backing is refused without creating a mapping. Previous Stage18 actual GPU-local indirect pair and native lookup tests remain in the Windows CI. Windows compile/test pending; no physical game or FPS claim.

Source tree `75abcf65f342bbe39e8313587c37a5bb590bb538`, raw patch SHA `9bc940f6be3c77ed0f1af0f01ce46151638eef16dcf1c22689dbef547658440a`, gzip SHA `6ceb56a7408a2632732ea279930e7528e3ba665fab56a0663f01414d24fe6feb`. All previous 18 SHA/tree checked, whitespace/reverse-reapply passed; local Rust unavailable. Reconstruct with `python research/darner-native/prepare_stage19.py --out darner-source`. No user distribution or release.

### Stage 19 validation receipt

[Run 53185166592](https://github.com/cgz12345/vodka-legacy/actions/runs/53185166592) passed Linux and Windows. Real registered title resource generation, exact logical span, canonical alias, alignment, stale owner, actual WARP width/offset/VA/room and absent backing refusal passed the two exact tests. All prior private pair, root/texture and fence checks passed. Not physical game acceptance.

## Stage 20: synthetic compute producer ordering and private indirect flight ownership

The previous indirect fixture uploaded its three words by a CPU-to-GPU copy. A separate SDK DXC test producer writes all four words (poison prefix and three XOR-decoded arguments) directly into a default-heap UAV at byte offset 4. No CPU map/read of the argument source, then explicit UAV-to-NON_PIXEL_SHADER_RESOURCE transition on the same direct queue. The actual private prepare/compute/raster pair must read the correct seven valid/zero/malformed/overbound cases and all three packet slots; raster sample counts and actual GPU packet words must match, including prior-case clearing. Keep the Stage18 copy-based fixture too. This establishes a concrete same-queue producer pattern in the synthetic native harness only.

LegacyFlight can now own the complete private indirect packet, source COM resource, signatures, prep and scratch through the existing Submission fence. Bound to eight retained packet objects and 256 KiB packet bytes per flight (64-flight existing limit); refuse further reservations before recording. Actual WARP Submission test retains eight objects, refuses a ninth, drops other source/pair references, compares retained source VA and counts before the fence, proves release after signal and never-submitted cleanup. This proves object lifetime, not title backing map or content stability. Existing stage19 address-only check also refuses any span split across heterogeneous backing or loose/named granules that can move; bounded refusal tests cover either endpoint. No changes to the title dispatch hook, ordinary hardware path, or any GPU feature checks.

Stage20 exact source tree `2e17d20b7b62dce7ab4cdf0fbca8da05de524833`, raw SHA `0da260377c713ef2c79a50fcc84998415af9298639e7f812b9f747bc6125a46b`, gzip SHA `1f8ed75caea97736edc17e13430b1609de1d9e2fdc68223802f05fa78c1db68d`. Reconstruct `python research/darner-native/prepare_stage20.py --out darner-source`. Windows WARP CI pending. No retail/physical test, performance or playability claim. Before private title hook connection, prove actual title producer access and ordering, real backing and generation at recording (including fence retention/remap), complete draw bound and preflight root/PSO state.

### Stage 20 validation receipt

[Run 53192337994](https://github.com/cgz12345/vodka-legacy/actions/runs/53192337994) passed both Linux and Windows, including real GPU-written indirect packet/raster readback, bounded private flight retention through the actual submission fence, and split/mutable span refusals. This still does not prove title producer order.

## Stage 21: carry live title argument provenance through native recording (diagnostic only)

The existing opt-in live-object hook now carries its exact generation, canonical address, backing resource identity, buffer offset and GPU VA through the synchronous draw call. Rechecks before the ordinary native reach call and after obtaining the actual native ExecuteIndirect resource; a changed name/span, alias or backing produces a refusal observation. No guessed mapping is created by the checker. Record observations only after the ordinary native ExecuteIndirect call, including native command list type, at most once per outcome. Failed or skipped native draws cannot produce positive recorded receipts. Raw-address and compute hooks carry no receipt. Native dispatch behavior, barriers and capability checks are unchanged; no private emulation enabled. Resource identity retained only through the synchronous call, not through submission. Neither matching identity nor command list type proves GPU producer ordering, contents, title remap exclusion or a complete group bound.

The new WARP fixture uses distinct actual committed host buffers to check exact resource identity/VA/offset, mismatch and short room refusals, absence of existing title backing and stale generation. The prior private compute/raster and fence tests remain. This is an incremental diagnostic bridge, no game validation. Windows and Linux CI pending.

Exact tree `0163999e248090c6cb4e2b786ab871848cda84ba`, raw patch SHA `13af82749b284fb416e08238034451b9b0e20b3340a3eb3aaf97d7971797e240`, gzip SHA `7aae7685271404610af3a5bc0d80cfb3ee7864da995ded9b81653919b186dcde`. Reconstruct with `python research/darner-native/prepare_stage21.py --out darner-source`.

### Stage 21 validation receipt

[Run 53202824517](https://github.com/cgz12345/vodka-legacy/actions/runs/53202824517) passed Linux and Windows, including the actual WARP backing stamp mismatch/refusal test, all previous pair and fence tests, and native lookup. Still no title producer proof.

## Stage 22: bounded prior same-list single UAV observation

Opt-in provenance now records candidate prior direct dispatch bindings only after the ordinary dispatch was recorded. Only actual selected single descriptor UAV table runs with no half/shift replacement and a live named buffer, matching descriptor slot VA metadata, bounded complete logical interval in already known stable backing, and access flags are considered. No root UAV, copied multi-descriptor run, unnamed/loose or oversized range is guessed. At a successful Stage21 native indirect observation, compare exact named generation, 12-byte containment, backing identity metadata, offset and VA to up to 64 recent recorded candidates (at most 16 per dispatch). Reset on a newly opened list; no cross-list/queue proof. Report whether a global COMMON-to-COMMON barrier was actually recorded by the existing tracker between the two; this is not a buffer-specific access-state transition, write proof, ownership proof, or GPU fence proof. No native command ordering, barriers or dispatch behavior changed. No private title pair enabled. Absence of a candidate is not absence of a producer.

The exact WARP test uses two real committed buffers for containment, wrong backing, insufficient range, zero dispatch, bounded journal, stale generation and list reset, plus a real existing tracker global barrier submitted to WARP. This verifies diagnostic mechanics; synthetic candidate input is not a real title dispatch or proof of producer writes. Previous actual native private producer tests still run separately. CI pending; no game or FPS claim.

Exact tree `7fab4957a145c01de36d745b1e75200fa2782359`, raw SHA `df73940d158065e5051fb4552864ca7176c988b960d22da0878fde51423f523d`, gzip SHA `9ca78a54569a473ba10a9713c478f549a9cb9b0477cc8945f4f60c94868a6fca`. Reconstruct with `python research/darner-native/prepare_stage22.py --out darner-source`.

## Stage 23: bounded multi-slot UAV binding observation

Observe actual selected original source slots of small (<=64) contiguous in-place UAV runs, or newly copied fragmented runs only after checking the same source record and candidate before and after the real copy. No observation for reused/cached copies, duplicate/half/unknown entries, or oversized plans. Destination copy slots carry no reliable VA metadata. Report distinct route categories, only after the native direct dispatch, with existing 16 pending/64 recorded limits. Real WARP fragmented descriptor copy and two distinct readbacks exercise the copy and rejecting changed snapshots; no title write/state/ownership proof; private pair remains disabled.

Exact tree 467740e2a9f096164b25baecd757e0478a6b2d77, raw SHA 0e21f2f8cf2e70ee9c932a7d6c911307aec133e1d7df77b7719854fd17d95c80, gzip SHA 5bb22da73223745f40c03881280717cdb028bf06fac32e4db355c7581e5e09ae. Reconstruct with python research/darner-native/prepare_stage23.py --out darner-source.

### Stage 23 validation receipt

[Run 53210884023](https://github.com/cgz12345/vodka-legacy/actions/runs/53210884023) passed Linux and Windows. Real fragmented WARP descriptor copying and both independent readbacks passed; source snapshot refusal and bounded journal tests passed. No proof of title producer writes.

## Stage 24: correlate exact translated UAV coordinates with indirect mesh consumer

The diagnostic journal now preserves the base register from the actual serialized root signature plan, each selected descriptor's sparse run offset, exact translated UAV register (space 2), root parameter and title table slot/entry/shape. It records the binding only on the existing verified source routes (single, contiguous, fresh copy), checks the same binding across a fresh copy, and logs the actual ordinary mesh program hash and relative 12-byte argument offset. Earlier matching candidates are not assumed to be writers; up to 64 distinct process-wide program/mesh/binding/route/barrier combinations are admitted using a nonblocking lock, with no buffer addresses or resource content logged. Missing observations and unknown programs are not positive proofs. Default disabled, no changes to root signature bytes, descriptors, ordering or private pair execution. These receipts allow a later exact local shader store/operand audit if the real title path is available; they do not prove writes or fence lifetime.

Native CI will deserialize a real D3D12 sparse u7..u10 space2 root signature, test exact register coordinates and duplicate/out-of-range rejection, deduplication and cap, and check root signature plan drift, as well as the Stage23 real WARP copy/readbacks. No physical game result. Exact tree 50505f7a513c198d0c7dd0a16f91961e4d857b83, raw patch SHA 8652b5ceb86c5720462c12e0d51cc1d4600a958a8d555f25f510afa9d65a8419, gzip SHA 2845ab45f60926b79736c3314328404fc4293a9959168c5ee45f1f3b84b73c5d. Reconstruct with `python research/darner-native/prepare_stage24.py --out darner-source`.

### Stage 24 validation receipt

[Run 53213495597](https://github.com/cgz12345/vodka-legacy/actions/runs/53213495597) passed Linux and Windows, including native serialized u7..u10 space 2 root signature, duplicate/invalid coordinate refusal, 64-record cap, plan-drift and WARP prior-copy/indirect regressions. This is still not title producer proof.

## Offline producer store-site preflight (research, no runtime change)

Use `producer-scan/scan.py` on an already-authorized local DXC text disassembly matching the Stage24 program hash and exact register/space plus recorded relative argument offset. The scanner deliberately accepts only singleton bound handles with exact literal index (same convention as Darner's `shader.rs::table_handle` and `lean_singleton_binding`), exact raw writable UAV annotation, constant aligned byte offset, and rawBufferStore.i32's actual component mask and defined stored values. It rejects dynamic/heap/array/phi/select/unknown handles, unknown/dynamic offsets, unaligned or overflowing addresses, and scopes SSA definitions to each function. No raw instruction values, asset bytes or addresses copied to output; dump SHA, function/line and candidate dword overlap only. Other known registers are distinguished. A static store-site or even a complete single-site footprint is **not proof** of execution, correct argument values, full-scene bounds, state synchronization or fence ownership. Unknown sites do not mean absence of a producer; inspect actual title behavior separately. Run with `python scan.py local.txt --register 7 --space 2 --args-byte-offset 4`. Do not upload retail DXIL or disassembly. Windows CI compiles only an original small synthetic HLSL fixture with SDK DXC and compares actual emitted store sites; local refusal tests also run. No production pair enabled.

### Independent stage 22 and offline scanner receipts (rechecked 2027-01-02)

[Stage 22 run 53206517669](https://github.com/cgz12345/vodka-legacy/actions/runs/53206517669) passed Linux and Windows, including the actual WARP backing, exact containment, bounded journal, real global barrier, stale generation and list-reset fixture. The output explicitly states this is not producer proof.

[Offline scanner run 53215541436](https://github.com/cgz12345/vodka-legacy/actions/runs/53215541436), Windows job 164793990081, passed both parser tests and the actual SDK DXC fixture: its exact raw UAV at u7 space2 covered candidate dwords at byte offsets 4, 8, 12; u10 space2 was distinct; a dynamic store remained unresolved. No retail input, native hardware change, title execution or FPS validation. The remaining blocker is actual title producer evidence at the selected binding and relative offset, plus real state/ownership and complete mesh bound. Do not infer it from this fixture or ship an empty private path.


## Stage 25: expire stale streamed texture registrations

Adapted upstream Continued Native [#1093](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1093) to the pinned Darner source. An expired handle is distinct from a live texture that is not ready yet: the expired path invalidates its previous slot registration before staging a null view. Live/coming textures retain the ordinary registration behavior. Production patch tree `a9b8913532953095d2e84f961f42ce0e698d10fd`, SHA-256 `195e33f10f01a3d8fb6590963a1b1b062468f1884b2159a6a8e6accda8bda9e5`. Reconstruct with `python research/darner-native/prepare_stage25.py --out darner-source`.

[Run 53297921623](https://github.com/cgz12345/vodka-legacy/actions/runs/53297921623) passed all three individual native GPU tests and cargo check. A bounded test-only fixture uses actual D3D12 descriptors, buffers and file/view registration operations: a live texture produced nonzero readback, release invalidated its previous registration, and stale/null slots read back zero. No ignored tests. The earlier full title-window fixture failed at reserved 4-GiB allocation before its stale-handle assertions on the hosted adapter; the new fixture does not change production allocations or claim full title-window coverage. Test-only patch SHA-256 `511db57d4dfa9d51eb6f0f9eb09873a57cd4c122b0bbcb4476ad6f4f97c171bb`, tree `dfe5a857aa75ae02f96562c4a16501a17033bf25`. Artifact 18466266835 independently verified SHA-256 `c68225c340419c04b50a486bb33cd821c0690c7664d4ababd5e84eb48024e24c`, all 3 archive entries passed CRC, exact source tree and test receipts matched. This is a narrow Native streaming correctness test, not real game acceptance, NoMesh support or performance evidence.
